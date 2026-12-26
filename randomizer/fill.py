"""Puts every reward somewhere the player can get to: the logic of a seed. Needs logic.json (research/tools/logic/export.py). Runs on any Python 3.

`Logic.walk` says what is within reach with some things. It starts in Sparta like a new game, goes through the rules of every room, opens a gate as soon as
its switches are within reach, and beats each boss he gets to. He can always go back to where he has been: the griffin comes anywhere and flies to every camp.
`fill` is an "assumed fill": the things that open something are placed one by one, each where he can get to with all those that are not placed yet.
"""
import collections, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
GODS = ("apollo", "artemis", "hestia", "demeter", "dionysus", "nike")
TROPHIES = ("loot_boss_ichor", "loot_boss_ancient_evil", "loot_boss_skolopendra", "loot_boss_tyrant", "loot_boss_satyr_twins")  # each buys one thing from the Kerkopes, and nothing else
# What the Armorer and Circe ask for, with how many there are (places.py, SHOPS)
SPENT = {"loot_currency": 20, **dict.fromkeys(("loot_common_wing", "loot_common_fang", "loot_common_shell", "loot_rare_feather", "loot_rare_tail", "loot_rare_fur", "loot_epic_siren", "loot_epic_gorgon",
                                               "loot_mythic_lost_boy", "loot_mythic_boar_jr", "loot_mythic_ladon", "loot_boss_cyclops"), 6)}
WEAPONS = ("Sling", "Sword", "Branch", "Sickle")
# What a thing opens: ID in the seed -> the words of the rules, for the first copy, the second, the third
WORDS = {"NPC_BustBase": ("Bust",), "Get_Knife": ("Xyele",), "Altar_BustEyes": ("Eyes",), "SculptorBust_Ears": ("Ears",), "SculptorBust_Mouth": ("Mouth",), "SculptorBust_Lantern": ("Lantern",),
         "Get_Jug": ("Jug",), "sandals": ("rush", "double jump", "Ascent"), "Get_Nike1": ("rush",), "Get_Nike2": ("double jump",), "Get_Nike3": ("Ascent",),
         "loot_boss_little_bull": ("Bronze Cog",), "loot_boss_big_bull": ("Obsidian Cog",),
         **{thing: (thing,) for thing in (*(f"quest_feather_key_0{n}" for n in (1, 2, 3)), *(f"quest_granary_key_0{n}" for n in (1, 2, 3)), *(f"quest_citadel_key_0{n}" for n in range(1, 5)))},  # plumes, tablets, tiles
         **{"SubWeapon_" + w: (w, w + "+") for w in WEAPONS}, **{w.lower() + "_upgrade_1": (w + "+",) for w in WEAPONS},
         **{f"loot_mythic_{god}": tuple(f"loot_mythic_{god}*{n}" for n in (1, 2, 3)) for god in GODS},
         **{f"loot_epic_{god}": tuple(f"loot_epic_{god}*{n}" for n in (1, 2, 3, 4)) for god in GODS}, **{trophy: (trophy,) for trophy in TROPHIES},
         **{thing: tuple(f"{thing}*{n}" for n in range(1, most + 1)) for thing, most in SPENT.items()}}


def words(things):
    """The words of the rules for these things: a Counter of IDs."""
    got = {word for thing, n in things.items() for word in WORDS.get(thing, ())[:n]}
    got -= {w + "+" for w in WEAPONS if w not in got}
    if "Ascent" in got:
        got |= {"Descent"} | ({"Charge"} if "rush" in got else set())
    return got


def opens(gives):
    """The things in a reward that open something."""
    return collections.Counter({item: count for _, item, count, *_ in gives if item in WORDS})


class Logic:
    def __init__(self, path=os.path.join(HERE, "logic.json")):
        with open(path, encoding="ascii") as f:
            data = json.load(f)
        self.areas, self.needs, self.start = data["areas"], data["needs"], tuple(data["start"])
        self.bars = {p: int(need[0][0].split("*")[1]) for p, need in self.needs.items() if need[0] and need[0][0].startswith("loot_currency*")}  # slots of the Armorer, and what they cost
        self.leads, self.also = {p: tuple(to) for p, to in data["leads"].items()}, data["also"]

    def walk(self, have, state=None):
        """(places, ways in, gates, switches) within reach with these words. `state`: the answer for fewer things, to go on from."""
        places, seen, gates, marks = map(set, state) if state else (set(), {self.start}, set(), set())
        holds = lambda t: t in have or t in marks or (t.startswith("flag:") and t[5:] in places)
        met = lambda need: any(all(map(holds, n)) for n in need)
        while True:
            before = len(places) + len(seen) + len(gates) + len(marks)
            for area, room in self.areas.items():
                for gate, need in room["gates"].items():
                    if (area, gate) not in gates and met(need):
                        gates.add((area, gate))
            todo = list(seen)
            while todo:
                area, way = todo.pop()
                room = self.areas.get(area)
                if not room:
                    continue
                into = []
                for goal, need in (*room["ways"].get(way, {}).items(), (way, [[]])):
                    if goal in places or (area, goal) in seen and goal != way or goal in marks:
                        continue
                    if not any(all(w in have or (area, w) in gates for w in n) for n in need):
                        continue
                    if goal.startswith("at:"):
                        marks.add(goal)
                    elif goal in self.needs:
                        if met(self.needs[goal]):
                            places |= {goal, *self.also.get(goal, ())}
                            into.append(self.leads.get(goal))
                    else:
                        if goal.startswith("@"):
                            into.append((area, goal))
                        into.append(room["exits"].get(goal))
                for to in map(lambda t: t and tuple(t), into):
                    if to and to not in seen:
                        seen.add(to); todo.append(to)
            if len(places) + len(seen) + len(gates) + len(marks) == before:
                return places, seen, gates, marks

    def collect(self, things, placed, free=()):
        """What he can reach, picking up everything on the way: yields (places, things) after each round. `placed`: {place: reward}. `free`: places that pay by themselves.
        The Iron Bars are spent: the slots of the Armorer that hold something that opens a way count when there are bars for all of those."""
        good = {p for p in self.bars if p in placed and opens(placed[p])}; ask = sum(self.bars[p] for p in good)
        have, done, state = collections.Counter(things), set(), None
        while True:
            state = self.walk(words(have), state)
            within = state[0] if have["loot_currency"] >= ask else state[0] - good
            new = {p for p in (*within, *free) if p not in done and p in placed}
            yield within, have
            done |= new
            more = sum((opens(placed[p]) for p in new), collections.Counter())
            if not more:
                return
            have = have + more

    def reach(self, things, placed, free=()):
        for got in self.collect(things, placed, free):
            pass
        return got


def fill(logic, rewards, fixed, start, free, luck):
    """{place: reward}. `rewards`: {place: its own reward}, all shuffled among these places. `fixed`: {place: reward} that stay. `start`: IDs he has from the beginning.
    `free`: places that a new game pays by itself."""
    flags = sorted(rewards)
    pool = [rewards[f] for f in flags]
    luck.shuffle(pool)
    keys, rest = [r for r in pool if opens(r)], [r for r in pool if not opens(r)]
    logic.again = []  # why a shuffle was thrown away, one line each
    for _ in range(50):
        placed, left = {}, list(keys)
        while left:
            reward = left.pop()
            have = sum(map(opens, left), collections.Counter(start))
            within, _ = logic.reach(have, {**fixed, **placed}, free)
            spots = [f for f in flags if f not in placed and (f in within or f in free)]
            if not spots:
                logic.again.append(f"no free place within reach for {', '.join(opens(reward))}")
                break
            placed[luck.choice(spots)] = reward
        else:
            # Play it through: a key that went into a slot of the Armorer late raises the Iron Bars that he asks for, and can shut what was fine before.
            within, _ = logic.reach(collections.Counter(start), {**fixed, **placed}, free)
            if all(f in within or f in free for f in placed):
                placed.update(zip([f for f in flags if f not in placed], rest))
                return placed
            logic.again.append("cannot be finished: out of reach at the end " + ", ".join(sorted(f for f in placed if f not in within and f not in free)[:5]))
        luck.shuffle(keys)
    raise SystemExit("no way found to put everything within reach")


def rounds(logic, placed, fixed, start, free):
    """[[(place, reward), ..], ..]: what can be found in each round, only the things that open something. For the spoiler file and the test."""
    both, out, done = {**fixed, **placed}, [], set()
    for within, _ in logic.collect(collections.Counter(start), both, free):
        now = [(p, both[p]) for p in sorted({*within, *free}) if p in both and p not in done and opens(both[p])]
        done |= {p for p, _ in now}
        out.append(now)
    return [r for r in out if r], within
