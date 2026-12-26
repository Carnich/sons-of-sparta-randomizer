"""Shuffle what the chests and the other places give, and write the seed file the mod reads.

    python randomize.py [--seed NAME] [--out FILE] [--spoiler] [--chests-only] [--with collectibles idols lexicon sculptor]
                         [--without NAME ...: any of DEFAULT, such as sling, jug, health, olives, armorer, circe, kerkopes, fights, hunting] [--start-with sling ...]

Every reward stays in the game exactly once; only the place that holds it changes. The logic (fill.py) puts them so that everything can be found. What only the skipped story gives (world.LOST) is
a place too, paid at the start of a new game. The places outside of chests are in places.py. Kept as in the normal game: chests that start hidden for a reason
we do not know, and chests in an area without a way in. The player starts with the things in START_WITH.
Needs research/dump/chest_list_<build>.json and things_<build>.json (research/tools/level_objects.py, chest_list.py and
level_things.py). Runs on any Python 3.
"""
import argparse, collections, json, os, pickle, random, secrets, sys

import fill
import places
import world

HERE = os.path.dirname(os.path.abspath(__file__))
START = "River_Chunk_3"  # the area of the first save point
EXTRA = {"Sparta_Chunk_1_Interiors"}  # reached through doors inside Sparta, not through an area exit
START_WITH = ("belt_slot_data",  # Belt of Tyche: without it no charm can be worn
              "Gryphon_FastTravel")  # the griffin; the mod gives it back when the story takes it away
# Chests that start hidden, but open for everybody at some point: object they are under, or their flag
HIDDEN = {"HasSpirit": "Locked by a spirit: needs Anemos (bust mouth)", "BustEarHearable": "Buried: needs Otos (bust ears)",
          "BuriedChest": "Buried: needs Otos (bust ears)",
          "EncounterRewardContainer": "Appears after a graveyard fight", "SHR_Combat": "Appears after a combat chamber of the Sanctuary",
          "sBirdTrio": "Appears after the fight with the three birds"}
# Sets to collect, by the ID of their items. Only shuffled when asked for (the game is long enough). The Lexicon's shards are
# what every red monolith gives.
# GIFTS are the tools of the story, shuffled unless left out.
OPTIONAL = {"idols": "collect_CirceCat_", "collectibles": "collect_", "lexicon": "shard_"}
GIFTS = places.TOOLS | places.POWERS
DEFAULT = (*GIFTS, *places.CHAINED, "olives", *places.SHOPS, "fights", "hunting", *places.QUEST)
EXTRAS = (*OPTIONAL, "sculptor", *DEFAULT)
WITH_STORY = (*places.POWERS, "jug")  # the logic only knows the world after the story. In a game with the prologue only these are shuffled: no path needs them
BLOOD_ORBS = "loot_orb_red"  # orbs type 0


def load(build):
    dump = os.path.join(HERE, "..", "research", "dump")
    with open(os.path.join(dump, f"chest_list_{build}.json"), encoding="utf-8") as f:
        chests = json.load(f)
    with open(os.path.join(dump, f"chests_{build}.json"), encoding="utf-8") as f:
        exits = json.load(f)["exits"]
    with open(os.path.join(dump, f"things_{build}.json"), encoding="utf-8") as f:
        things = json.load(f)
    under, tables, others = collections.defaultdict(str), collections.defaultdict(set), collections.defaultdict(set)
    for r in things:
        for p in r["parts"]:
            flags, given = ({n for n, k in p["refs"] if k == kind} for kind in ("FlagData", "RewardTable"))
            if p["kind"].endswith("ContainerBehaviour"):  # a chest can have several copies
                for flag in flags:
                    under[r["scene"], flag] += " " + r["under"]; tables[flag] |= given
            elif r["active"] and "Container" not in p["kind"]:
                for table in given:
                    others[table].add(r["scene"])
    for c in chests:
        where = under[c["scene"], c["flag"]] + " " + c["flag"]
        c["hidden"] = next((text for sign, text in HIDDEN.items() if sign in where), "")
        c["moved"] = sorted({s for t in tables[c["flag"]] for s in others[t]})  # areas where something else gives its reward
    return chests, exits


def areas(exits):
    ways = collections.defaultdict(set)
    for e in exits:
        ways[e["from"]].add(e["to"])
    seen, todo = {START}, [START]
    while todo:
        for area in ways[todo.pop()] - seen:
            seen.add(area); todo.append(area)
    return seen | EXTRA


def reward(chest):
    """The chest's reward as the mod writes it: ((kind, ID, count, English name), ...)."""
    out = []
    for g in chest["gives"]:
        if g["kind"] == "orbs":
            assert g["id"] == "0", chest["flag"]
            out.append(("item", BLOOD_ORBS, g["count"], "Blood Orbs"))
        else:
            out.append((g["kind"], g["id"], g["count"], g["name"]))
    return tuple(out)


def pool(chests, exits):
    """{chest flag: (area, reward)} of the chests that take part. Copies of a chest share its flag, so they are one."""
    reached, found = areas(exits), {}
    for c in chests:
        if not (c["active"] or c["hidden"]) or c["scene"] not in reached:
            continue
        gives = reward(c)
        if not gives:
            continue
        if c["flag"] in found and found[c["flag"]][1] != gives:
            raise SystemExit(f"{c['flag']} has copies with different rewards")
        found.setdefault(c["flag"], (c["scene"], gives))
    gear = [g[1] for _, gives in found.values() for g in gives if g[0] == "flag"]
    assert len(gear) == len(set(gear)), "the same gear is in two chests"
    return found


def others(build, reached, extra=()):
    """{place flag: (area, reward, [key in the seed file])} of the places outside of chests, with the `extra` sets of OPTIONAL."""
    def left_out(gives):
        sets = [next((name for name, start in OPTIONAL.items() if g["id"].startswith(start)), None) for g in gives]
        return any(name and name not in extra for name in sets)
    out = {}
    for flag, p in places.load(build, reached).items():
        if not p["fixed"] and not left_out(p["gives"]):
            out[flag] = p["scene"], reward(p), p["keys"]
    for tool in (places.TOOLS[name] for name in extra if name in places.TOOLS):
        steps = tool.get("steps", ())
        copy = "tool", tool["flag"], 1, "Progressive: " + tool["short"] if steps else tool["name"]
        out[tool["flag"]] = tool["scene"], (copy, *tool["also"]), ["table:" + tool["table"] + "@flag"]
        for flag, _ in steps:
            out[flag] = tool["scene"], (copy,), ["set:" + flag]
    for group in (places.CHAINED[name] for name in extra if name in places.CHAINED):
        copies = {member: ("tool", chain, 1, "Progressive: " + text) for chain, text, members in group["chains"] for member in members}
        for tool in group["tools"]:
            if "table" in tool:
                out[tool["flag"]] = tool["scene"], (copies[tool["flag"]], *tool["also"]), ["table:" + tool["table"] + "@flag"]
            for flag, _ in tool.get("steps", ()):
                out[flag] = tool["scene"], (copies[flag],), ["set:" + flag]
    out[places.DOG["flag"]] = places.DOG["scene"], places.DOG["gives"], ["mark:" + places.DOG["mark"]]
    out[places.CHAMBER["flag"]] = places.CHAMBER["scene"], places.CHAMBER["gives"], ["flag:" + places.CHAMBER["gives"][0][1]]
    out[places.SISTERS["flag"]] = places.SISTERS["scene"], places.SISTERS["gives"], ["item:" + places.SISTERS["gives"][0][1]]
    for flag, (scene, _, key, trophy) in places.BOSSES.items():
        if flag in places.PLUMES:
            if "plumes" not in extra:
                continue  # its plume is all it gives
            trophy, key = places.PLUMES[flag][:2]
        out[flag] = scene, (trophy,) if trophy else places.DOG["gives"], [key or "set:" + flag]
    for flag, (scene, _, _, table) in places.NESTS.items():
        out[flag] = scene, (("item", "loot_currency", 1, "Iron Bar"),), ["table:" + table]
    for flag, (scene, key, cog) in places.COGS.items():
        out[flag] = scene, (cog,), [key]
    if "olives" in extra:
        out |= trees()
    if "tablets" in extra:
        out |= {flag: (area, (tablet,), ["set:" + flag]) for flag, (area, _, _, tablet, _) in places.CAMPS.items()}
    if "globes" in extra:
        out |= {flag: (area, (("flag", zone, 1, name),), ["flag:" + zone]) for flag, (area, _, _, zone, name) in places.GLOBES.items()}
    out |= {flag: (area, gives, keys.split("|")) for flag, (group, area, _, _, gives, keys) in places.SOURCES.items() if group in extra}
    for shop in (name for name in places.SHOPS if name in extra):
        area, _, _, sells = places.SHOPS[shop]
        out |= {"Shop_" + flag: (area, (("flag", flag, 1, name),), ["flag:Shop_" + flag]) for flag, (name, _) in sells.items()}
    if "sculptor" in extra:
        quest = places.SCULPTOR
        out[quest["place"]] = quest["scene"], (("flag", quest["flag"], 1, quest["name"]),), ["flag:" + quest["flag"]]
    for power in (places.POWERS[name] for name in extra if name in places.POWERS):
        out[power["place"]] = power["scene"], (("flag", power["flag"], 1, power["name"]),), ["flag:" + power["flag"]]
    return out


def trees():
    return {flag: (area, (places.olive(god),), ["table:" + table for table in tables.split("|")]) for flag, (area, god, _, _, tables) in places.TREES.items()}


def keeps(build, reached, chests, found, keys):
    """What gives its own reward on purpose: chests outside of the shuffle, and other places that give the same reward as a
    place in it. Written into the seed file, so that the mod can tell them from a mistake."""
    out = [c["flag"] for c in chests if c["flag"] not in found]
    return sorted(set(out)) + places.twins(build, reached, [k for names in keys.values() for k in names])


def begins():
    """{place: (area, reward, [key])} of what a new game pays by itself: what the skipped story would have given."""
    return {"New_" + thing[1]: (world.BEGIN[0], (thing,), ["begin:" + thing[1]]) for thing in world.LOST}


def own_things(build, reached, found, extra, start):
    """{place: reward} of what opens something and is not shuffled: it stays at its place in the story."""
    tools = [t for name, t in places.TOOLS.items() if name not in (*extra, *start)] + [t for name, group in places.CHAINED.items() if name not in extra for t in group["tools"]]
    own = {flag: (("tool", flag, 1, tool["name"]),) for tool in tools if "table" in tool for flag in (tool["flag"], *(step for step, _ in tool.get("steps", ())))}
    own |= {flag: gives for flag, (group, _, _, _, gives, _) in places.SOURCES.items() if group not in extra}
    own |= {} if "plumes" in extra else {flag: (plume,) for flag, (plume, *_) in places.PLUMES.items()}
    own |= {} if "tablets" in extra else {flag: (camp[3],) for flag, camp in places.CAMPS.items()}
    return own | ({} if "olives" in extra else {flag: gives for flag, (_, gives, _) in trees().items()}) | {flag: gives for flag, (_, gives, _) in others(build, reached).items() if flag not in found and fill.opens(gives)}


def shuffle(found, seed, fixed=None, start=(), free=(), say=False):
    """{place: reward}. With `fixed` (own_things) by the logic, without it anything can be anywhere."""
    luck = random.Random(f"sons-of-sparta places 5 {seed}")
    if fixed is not None:
        logic = fill.Logic(); placed = fill.fill(logic, {f: gives for f, (_, gives) in found.items()}, fixed, start, free, luck)
        if say:  # never a silent retry: it should be seen where the shuffling fails
            print("The logic took the first shuffle." if not logic.again else f"The logic threw {len(logic.again)} shuffles away before this one:", *logic.again, sep="\n  ")
        return placed
    flags = sorted(found)
    rewards = [found[f][1] for f in flags]
    luck.shuffle(rewards)
    return dict(zip(flags, rewards))


def shop_slot(flag, gives, orbs=1):
    """How a shop shows what it sells: "<item whose icon it has>:<name>|<text>". Items have no text of their own. All "-": a piece of gear, which the game can show by itself."""
    if len(gives) == 1 and gives[0][1].startswith("unlock_"):
        return "-:-|-"
    kind, item, _, name = gives[0]
    icon = item if kind == "item" else places.ICONS.get(item, places.ICONS["*"])
    text = " and ".join(name if kind != "item" or n == 1 else f"{round(n * orbs) if thing == BLOOD_ORBS else n} {name}" for kind, thing, n, name in gives).replace("Progressive: ", "")
    normal = next(sells[flag][0] for *_, sells in places.SHOPS.values() if flag in sells)
    return f"{icon}:{text}|In this seed, this is sold here in place of {normal}.".replace("\u2019", "'")


def quest_blocks(placed):
    """The plumes and tablets that the game would still give by itself, as items and as tables, and what the third camp sets off."""
    out = [other for flag, (_, _, other) in places.PLUMES.items() if flag in placed] + [places.CHAMBER["opens"]]
    camps = [thing for flag, (*_, tablet, table) in places.CAMPS.items() if flag in placed for thing in (tablet[1], table)]
    return out + camps + (list(places.RITUAL) if camps else [])


def write(path, build, seed, placed, keys=None, keep=(), start=(), story=(), orbs=1):
    lines = [f"sos-seed\t2\t{build}\t{seed}"]
    given = {item for gives in placed.values() for kind, item, _, _ in gives if kind == "tool"} | set(start)
    powers = {p["flag"]: f"{p['card']}:{p['name']}" for p in places.POWERS.values()}
    lines += [f"start\tflag\t{flag}\t1" for flag in START_WITH] + [f"start\t{'flag' if flag in powers else 'tool'}\t{flag}\t1" for flag in start]
    lines += [f"name\t{flag}\t{powers[flag]}\t1" for flag in powers if flag in start or any(g[1] == flag for gives in placed.values() for g in gives)]
    shuffled = {item for gives in placed.values() for kind, item, _, _ in gives if kind == "tool"}
    chained = [group for group in places.CHAINED.values() if any(chain in shuffled for chain, _, _ in group["chains"])]
    members = {t["flag"] for group in chained for t in group["tools"]}; given |= members; shuffled |= members
    tools = [*places.TOOLS.values(), *(t for group in chained for t in group["tools"])]
    lines += [f"tool\t{t['flag']}\t{t['message']}:{t['card']}:{t['name']}\t1" for t in tools if t["flag"] in given]
    lines += [f"step\t{t['flag']}\t{flag}:{card}:{t['short']}, upgrade {n} of {len(t['steps'])}\t{n}" for t in tools
              if t["flag"] in shuffled for n, (flag, card) in enumerate(t.get("steps", ()), 1)]
    lines += [f"chain\t{chain}:{text}\t{member}\t{n}" for group in chained for chain, text, all_of_it in group["chains"] for n, member in enumerate(all_of_it, 1)]
    lines += [f"with\t{owner}\t{flag}\t1" for t in tools if t["flag"] in given for owner, flag in t.get("with", ())
              if owner == t["flag"] or t["flag"] in shuffled]
    if keys:
        lines += [f"lock\t{places.TOOLS['bust']['flag']}\t{x},{y}:{places.LOCKED}\t1" for x, y in places.ALTARS.values()]
    lines += [f"stay\t{until}\t{since}@{x},{y}:{places.STAY_TEXT}\t1" for until, since, (x, y) in places.STAY if not story]
    lines += [f"open\t{scene}\t{solved}\t1" for scene, solved in places.ROOMS]
    lines += [f"story\t{flag}\t-\t1" for flag in story] + [f"begin\t{world.BEGIN[0]}\t{world.BEGIN[1]},{world.BEGIN[2]}\t1"] * bool(story)
    lines += [f"ignore\t{thing}\t{flag}:{place}:{needs}\t1" for thing, flag, place, needs in world.IGNORE if story]
    lines += [f"show\t{thing}\t{flag}:{child}:{place}\t1" for thing, flag, child, place in world.SHOW if story]
    lines += [f"hide\t{thing}\t{flag}:{until}\t1" for (thing, until), flags in world.HIDE.items() for flag in flags if story]
    lines += [f"pretend\t{thing}\t{flag}\t1" for thing, flag in (sorted({*world.PRETEND, *world.leftovers(story)}) if story else ())]
    lines += [f"pull\t{area}\t{flag}:{','.join(map(str, box))}:{x},{y}\t1" for area, flag, box, (x, y) in world.PULL if story]
    lines += [f"leave\t{thing}\t{flag}:{place}\t1" for thing, flag, place in world.LEAVE if story]
    lines += [f"block\t{flag}\t-\t1" for flag in (*(world.BLOCK if story else ()), *(flag for shop, flags in places.SHOP_BLOCK.items() if any(f"Shop_{sold}" in placed for sold in places.SHOPS[shop][3]) for flag in flags))]
    lines += [f"block\t{thing}\t-\t1" for thing in quest_blocks(placed)]
    lines.append(f"combine\t{places.CHAMBER['opens']}\t-:{','.join(places.TILES)},flag:{places.CHAMBER['after']}\t1")
    if any(flag in placed for flag in places.CAMPS):
        lines.append(f"combine\t{places.RITUAL[1]}\t{places.RITUAL[0]}:{','.join(camp[3][1] for camp in places.CAMPS.values())}\t1")
    lines += [f"name\t{zone}\t-:{name}\t1" for *_, zone, name in places.GLOBES.values() if any(g[1] == zone for gives in placed.values() for g in gives)]
    lines.append(f"limit\t{BLOOD_ORBS}\t-\t{places.ORB_LIMIT}")
    lines += [f"shop\t{flag}\t{shop_slot(flag, placed['Shop_' + flag], orbs)}\t1" for *_, sells in places.SHOPS.values() for flag in sells if "Shop_" + flag in placed]
    lines += [f"price\t{flag}\t{BLOOD_ORBS}\t{n}" for flag, n in places.FLINT_PRICES.items() if flag in placed] + [f"orbs\t*\t-\t{round(orbs * 100)}"]
    lines += ["skip\t*\t-\t1"] * bool(story) + [f"skip\t{thing}\t{x},{y}\t{after}" for thing, (x, y), after in world.SKIP_LATER if story]
    lines += [f"altar\t{place}\t{x},{y}\t1" for place, (x, y) in world.SCENE_ALTARS.items() if story]
    lines += [f"seen\t{card}\t-\t1" for card in (world.cards() if story else ())]
    lines += [f"keep\t{place}\t-\t1" for place in keep]
    lines += [f"place\t{flag}\t{key}\t1" for flag, names in (keys or {}).items() for key in names]
    lines += [f"{flag}\t{kind}\t{item}\t{count}" for flag, gives in placed.items() for kind, item, count, _ in gives]
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="ascii", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def gather(a, extra):
    """All places with what they give, and what the logic has to know, from research/dump."""
    chests, exits = load(a.build)
    found, keys = pool(chests, exits), {}
    if not a.chests_only:
        for flag, (area, gives, names) in others(a.build, areas(exits), extra).items():
            if flag in found and not names[0].startswith("flag:"):  # the chest and the thing that replaces it
                raise SystemExit(f"{flag} is both a chest and another place")
            # an altar that is a chest too gives both things together
            found[flag] = area, (*(found[flag][1] if flag in found else ()), *gives); keys[flag] = names
    if not a.with_story:
        for flag, (area, gives, names) in begins().items():
            found[flag] = area, gives; keys[flag] = names
    start, free = [GIFTS[name]["flag"] for name in a.start_with], [flag for flag, names in keys.items() if names[0].startswith("begin:")]
    fixed = None if a.with_story else own_things(a.build, areas(exits), found, extra if not a.chests_only else (), a.start_with)
    return chests, exits, found, keys, start, free, fixed


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", default=None); ap.add_argument("--build", default="1.01")
    ap.add_argument("--out", default=os.path.join(HERE, "seed.txt"))
    ap.add_argument("--spoiler", action="store_true", help="also write where everything is, next to the seed file")
    ap.add_argument("--chests-only", action="store_true", help="leave everything outside of chests as in the normal game")
    ap.add_argument("--with", dest="extra", nargs="+", choices=EXTRAS, default=(), help="sets that stay as in the normal game unless named here (tools are shuffled anyway)")
    ap.add_argument("--without", nargs="+", choices=DEFAULT, default=(), help="leave these as in the normal game")
    ap.add_argument("--with-story", action="store_true", help="a new game starts with the prologue, as in the normal game, and not after the story")
    ap.add_argument("--start-with", nargs="+", choices=GIFTS, default=(), help="tools the player has from the beginning, for tests")
    ap.add_argument("--orbs", type=float, default=1, help="how many times its value every Blood Orb is worth, 0.1 to 100; skills and gear for more orbs come on top. Can be changed later: the line `orbs` of the seed file, in hundredths")
    ap.add_argument("--pack", help="also write the file with which a copy without research/dump makes the same seeds (bundle.py)")
    a = ap.parse_args()
    if not .1 <= a.orbs <= 100:
        raise SystemExit("--orbs goes from 0.1 to 100")
    if set(a.extra) & set(a.start_with):
        raise SystemExit("a tool is either shuffled or there from the beginning")
    if set(a.extra) & set(a.without):
        raise SystemExit("--with and --without name the same thing")
    extra = [name for name in EXTRAS if name in a.extra or name in (WITH_STORY if a.with_story else DEFAULT) and name not in (*a.without, *a.start_with)]
    seed = a.seed or f"{secrets.randbelow(10 ** 9):09d}"
    if not seed.isascii() or not seed.isprintable():
        raise SystemExit("the seed name can only have plain letters, digits and signs")
    packed = os.path.join(HERE, "seed_data.pickle")  # only in the package for others (bundle.py): what this script works out of research/dump, ready
    ready = os.path.exists(packed)
    if ready:
        if a.chests_only or a.extra or a.without or a.with_story or a.start_with or a.build != "1.01":
            raise SystemExit("this copy only makes normal seeds: --seed, --orbs, --out and --spoiler")
        with open(packed, "rb") as f:
            (found, keys, start, free, fixed), (story, own, stay, cards, left) = pickle.load(f), pickle.load(f)
        world.cards, world.leftovers = lambda: cards, lambda _: left
    else:
        chests, exits, found, keys, start, free, fixed = gather(a, extra)
    before = pickle.dumps((found, keys, start, free, fixed)) if a.pack else b""
    placed = shuffle(found, seed, fixed, start, free, say=True)
    if not ready:
        story = () if a.with_story else world.flags(world.own_places(a.build, areas(exits)) | {c["flag"] for c in chests} | set(placed))
        camera = places.POWERS["camera"]
        # Not shuffled: its scene is skipped, so the altar gives it.
        own = {camera["place"]: [("flag", camera["flag"], 1, camera["name"])]} if story and camera["place"] not in placed else {}
        stay = keeps(a.build, areas(exits), chests, found, keys)
    if a.pack:
        with open(a.pack, "wb") as f:
            f.write(before); pickle.dump((story, own, stay, world.cards(), world.leftovers(story)), f)
    write(a.out, a.build, seed, {**placed, **own}, keys, stay, start, story, a.orbs)
    if a.spoiler:
        with open(os.path.splitext(a.out)[0] + "_spoiler.txt", "w", encoding="utf-8") as f:
            for chest, gives in sorted(placed.items(), key=lambda p: (found[p[0]][0], p[0])):
                f.write(f"{found[chest][0]:<26} {chest:<42} {', '.join(f'{n} x {name or i}' for _, i, n, name in gives)}\n")
            if fixed is not None:
                f.write("\nOne way through: what opens something, in the order in which it can be reached\n")
                for n, now in enumerate(fill.rounds(fill.Logic(), placed, fixed, start, free)[0], 1):
                    f.writelines(f"{n:>3}  {found[p][0] if p in found else '':<26} {p:<42} {', '.join(name or i for _, i, _, name in gives if i in fill.WORDS)}\n" for p, gives in now)
    print(f"Seed {seed}: {len(placed) - len(keys)} chests and {len(keys)} other places shuffled, {sum(g[0] == 'flag' for r in placed.values() for g in r)} with gear")


if __name__ == "__main__":
    sys.exit(main())
