"""The world a new game of the randomizer starts in: the story is over, the player's own work is not done.

    python world.py          prints the flags, by group

STORY flags are set in a new game: scenes, talks, quests, tutorials, events. Not set, even when a finished save has them:
the big bosses, who are alive again;
the places of the seed, and what the player does himself: barriers, levers, cages, camps, griffin points, areas seen, the lexicon,
mini bosses. Those need the tools, so without them no tool would be worth finding. More in research/design.md.
"""
import functools, json, os, re

import places

HERE = os.path.dirname(os.path.abspath(__file__)); DUMP = os.path.join(HERE, "..", "research", "dump")
# The finished story as far as the developers' own steps know it. A real finished save has more scenes: SCENES adds them.
STEP = "4000_AllFastTravelUnlocked"
SCENES = re.compile(r"^(Act|act)\d|^Epilogue_")
STORY = re.compile("|".join((
    r"^(Act|act)\d", r"^Epilogue_", r"^XPL_", r"^SYS_", r"^PostGame_Sparta8_s005$", r"^EisCineChecker$", r"^EisAvailable$",
    r"^(Sub)?Quest_", r"^Feat_.*_HasStarted$", r"^TUT_", r"^NPC_", r"^Kill_", r"^FlagData_Spear$",
    r"Tutorial", r"^Event_", r"^WorldEvent_", r"^ZoneEvent_", r"_FountainTD$", r"^Defeat_Sbird3$", r"^Spawn_Ichor$", r"^With_It_Or_On_It$",
    r"^(GetFastTravel|Griffin_Deshackle|FallAfterBossRespawn|Citadel_Elevator_Reset|PoisonMistNeutralizerTorch_Permanent 1)$",
    r"^(AR|GR)_CH1_Respawn$", r"^Cistern2_Breakaway", r"^CS_CH2_Elevator_", r"^SHR_CH2_Elevator_Floor0$", r"^CS_CH6_Deerblock_Stop$", r"^Gate_RV3$",
    # the puzzles of the four weapon temples
    r"Challenge_Complete$", r"^FR_CH1_SpinnerCageTemple\d$", r"^GR_CH1_Gordian$")))
# Named like scenes, but a gate that takes an item, or a scene that a place of the seed cannot do without.
# Mountain 1: the knife on the ground is only drawn before s030. Forest 2: Sandals II. The last four: Branch, Sickle, Sling.
# Shipwreck 1 s050: the Satyress Twins are not beaten yet, and it gives their map (places.SISTERS).
# The Branch needs s070 too: s050b ends by starting it, and its flag hides the priestess; without it the controls stay locked.
GATE = re.compile(r"_CogGate_|_BronzeGate_|^Act1_Sparta1_s030$|^Act1_Mountain1_s030$|^Act1_Ruins2_s010b$|^Act2_Forest2_s040$"
                  r"|^act1_cistern1_s050b$|^act1_cistern1_s070$|^Act2_Granary1_s100$|^Act1_Forest1_s026$|^Act3_Shipwreck1_s050$"
                  # The thorns in the low passage of Cistern 4 burn away in this scene: they are the player's own work
                  r"|^act1_cistern1_s100$"
                  # Circe's talk after each payment at her pedestal: its flag is what makes the Flint Rock better
                  r"|^XPL_CirceConjures_s020[abc]$")
# Talks the developers' step leaves open, but whose people stand in the way of a place: a second Eleonora and Deimos in the temples.
# And small talk in Sparta that gives nothing: with their friend Eis, and what the people on the street say about the last boss.
# And meeting Circe: until that talk is over her shop, the pedestal for the Flint Rock (its own talk is CirceConjures s010) and the altar for the idols do nothing.
CIRCE = {*("XPL_WestIsland_" + s for s in ("s010", "s020", "s020b", "s025", "s030", "s030_vendorcheck", "s030_2ndVisit")), "XPL_CirceConjures_s010", "XPL_CirceCats_s030"}
# The five cyclopes that escape when the mirror of the Port is fired, a scene that is skipped: without their quest the caves stay shut for good.
ESCAPED = {"SubQuest_Data_TheEscaped_Encounter_HasStarted", "SubQuest_Data_TheEscaped_Encounter_Objective_HasStarted"}
EXTRA = {"SYS_EleonoraOptional_s020", "SYS_EleonoraOptional_s040", "SYS_Eis_s020", "SYS_Eis_s030", "SYS_Eis_s050", "SYS_Misc_s065_10"} | CIRCE | ESCAPED
# Objects of the levels that hide the scene of a place after a later part of the story: they do not hear of that flag until the place is done.
# (object, flag, place, what the player needs first: without it the scene stays away) [seen in the game, tools/test/why_off.py]
SCULPTOR = ("Sparta_Chunk_1_Cinematics", "Prologue_Sparta1_s030", "HideSculptor")
IGNORE = (# hands the Xyele over as soon as the area loads, when the talk before it is over
          ("KnifeBackup", "Act1_Mountain1_s020", "Get_Knife", "*"),
          # The Sculptor sits in his office until the player has been there for the bust, also when the first bird, which sends him away, is
          # already dead (Kratos talked to an empty chair).
          *((thing, "Kill_SBird1", "NPC_BustBase", "*") for thing in SCULPTOR))
# The room of the Cyclops has the fixed camera of the fight for as long as he lives, also at its entrance on the right, where Kratos is off the
# screen and outside the walls of the arena: in the story he wakes up between them. So whoever comes in is taken to the spot where the game puts
# him after dying in this fight. (area, until, box x0 y0 x1 y1, where to) [level files]
PULL = (("River_Chunk_1", "Kill_Cyclops1", (-244, -38.3, -214, -28), (-257.8, -37.5)),)
# And he is gone from there once he has given it and the player has left the house, whether the bird is dead or not: he is in his Gallery then
#. (object, flag it hears of, place that has to be done first); only when the area is loaded.
LEAVE = tuple((thing, "Kill_SBird1", "NPC_BustBase") for thing in SCULPTOR)
# What lies ready in a level, but only a skipped scene would switch on: (an object that looks at a flag on loading, that flag, what to switch on, place). The Xyele is picked up next to
# the camp then, without the talk.
SHOW = (("KnifeBackup", "Act1_Mountain1_s020", "Act1_Mountain1_s030_1/BlankFlaggedInteract", "Get_Knife"),
        # The Camera: the altar's own prompt, instead of the talk next to it, which is part of the story.
        ("Ruins_Chunk_3_Cinematics", "Kill_AncientEvil", "BustAltar_Base/ActiveInteract", "Act1_Ruins2_s010"),
        # The Eyes: the altar, which only the scene with Deimos would open.
        ("BustAltar_Eyes", "NPC_BustBase", "BustAltar_Eyes/ActiveInteractParent", "Altar_BustEyes"),
        # And its prompt, which waits for the bust: with it, the altar shows that it is locked.
        ("BustAltar_Eyes", "NPC_BustBase", "BustAltar_Eyes/ActiveInteractParent/ActiveInteract", "Altar_BustEyes"),
        # The Mouth: only its scene uses the altar, so the prompt is there but not working.
        ("BustAltar_Mouth", "SculptorBust_Mouth", "BustAltar_Mouth/ActiveInteract", "SculptorBust_Mouth"))
# Altars that give nothing of their own; using them counts as the scene that was skipped: {place: position}
SCENE_ALTARS = {"Act1_Ruins2_s010": (172.13, 9.97)}
# People of the story who are left over, and scenes next to a place that only get in its way: these objects are switched off when they look at
# one of the flags. With a place, only until it is done; after that the game knows by itself. "place:child" switches off only that part of it.
# {(object, place or "*"): flags}
HIDE = {("Act1_cistern1_s080", "*"): ("SubWeapon_Branch", "act1_cistern1_s080"),        # Deimos in front of Hestia's door
        ("Act1_cistern1_s080b", "*"): ("SubWeapon_Branch", "act1_cistern1_s080"),
        ("Act1_Cistern1_s050", "SubWeapon_Branch"): ("SubWeapon_Branch",),              # the talk on walking up to Hestia's altar
        # The altar of the Eyes comes with walls that keep Kratos there until he has used it: without the bust he could never leave.
        ("BustAltar_Eyes", "Altar_BustEyes:ActiveInteractParent/ActiveInteract/Walls"): ("NPC_BustBase",),
        ("Act2_Artemis1_s040", "SubWeapon_Sword"): ("Act2_Artemis1_s040", "SubQuest_Data_TempleAltars_Artemis_HasEnded")}  # a second scene about the Sword
# What the game gives to make up for a scene that was skipped: the charm Shepherd's Wishbone, on entering Sparta. It is in LOST instead.
BLOCK = ("unlock_charm_22",)
# What only the skipped story gives: that charm. A place that a new game pays by itself, a few seconds after the arrival in Sparta: the player
# gets what the seed put there, and the charm is somewhere else. The trophies come from the bosses, who are alive again.
# And the Iron Bar that the Sculptor pays for his tools (Act1_Ruins1_s010): the shops need all 20.
LOST = (("flag", "unlock_charm_22", 1, "Shepherd's Wishbone"), ("item", "loot_currency", 1, "Iron Bar"))
# What the game only sets after a big boss is dead: the end of the fight in its room runs as in the normal game, with the lift out of the
# Citadel, the fall out of the Granary and the two cogs of the Arsenal. What comes before a fight stays set, as after dying in it.
AFTER_BOSS = re.compile(r"^Defeat_Sbird3$|^Act3_Quarry3_s0[67]0$|^Act3_Quarry4_s010(_Spawn)?$|^Act2_Port3_S0(50|60|65)$|^Act2_Citadel1_S060$|^Act2_s060_ElevatorMoveUp$"
                        r"|^Citadel_Elevator_Reset$|^Act3_Arsenal1_S0(55|60|70)$|^Act3_Arsenal_(BullGear\d|GetGoldGear)$|^Act3_Granary2_Fall|^FallAfterBossRespawn$"
                        # The ending, after Koteros: with these set, its procession is taken away on loading.
                        r"|^Act3_Junkyard1_S050$|^Act3_Laconia_S5$|^Epilogue_Sparta7_s010$|^PostGame_Sparta8_s005$"
                        # The scene right after the first bird and after Ipotane: without it the dead boss just stood there.
                        r"|^Act1_Forest1_s130$|^Act3_Granary2_S080B$", re.I)
# What comes right before a fight stays open too: the scene starts the fight. Set, the room is as after dying in it, and that only works for who
# also died there (Ipotane and Koteros stood there without a fight, the lift to Fylaki was locked). From the developers' own
# steps before each boss (room_flags.py AREA --diff 3075 new). Laconia 4: with it set, the scene that ends the third bird is switched off.
# The bulls' chase through the Arsenal (missing). NOT Act2_Port3_S030, the talk with the griffin in Skolopendra's room: without it
# her fight only starts after walking to the far end and back. Deimos was missing there because of the port's shortcut for skipping lines (mended in its 0.3.0), not because of it.
BEFORE_BOSS = re.compile(r"^Act1_Mountain1_s(090|100)$|^Act3_Arsenal1_S050B?$|^Act3_Chase_End$|^Act3_Laconia4_s010$|^Act2_Citadel1_S040$|^Act2_s040_ElevatorMoveDown$|^Act3_Granary2_S0[68]0$|^Act3_Junkyard1_S0[23]0$")
# People and scenes far from a boss that only go away when it is dead: Eis, the talks at the save point and the port. The
# people around Eis in Sparta wait for the place of the Camera instead. These objects hear that it is done, always: (object, flag) [level files, boss_rooms.py]
# Deimos at the thorns of Cistern 4: he appears between the scene before them (s020) and their own, which now waits for the player to burn them.
PRETEND = (("YD_Safety", "act1_cistern1_s100"), ("YD_Enable", "act1_cistern1_s100"), *((thing, "Kill_SBird1") for thing in ("Prologue_Sparta1_s010_end", "CisternConvoEnable")),
           ("Sparta4", "Kill_SBird2"), *((thing, "Act1_Ruins2_s010") for thing in ("Sparta4", "Act1_Sparta4_s020", "Act1_Sparta4_s030")), ("Port1", "Kill_SBird2"), ("EisCineChecker", "Kill_Koteros"), ("Act1_Sparta4_s030", "Kill_Koteros"),
           ("Sparta2", "Kill_Ichor"), ("SYS_CalliopeVO", "Kill_Ichor"), ("Sparta4", "Kill_AncientEvil"), ("s110_Citadel_Check", "Kill_AncientEvil"),
           # The altar of the Eyes switches its own prompt off without the bust, right after SHOW: from the second visit on it was dead. The lock decides who can use it.
           ("BustAltar_Eyes", "NPC_BustBase"),
           ("Act3FastTravelPreventCheck", "Kill_Ipotane"),  # else nobody could fly out of the Granary without beating him
           # Two regions that the story only enters by a scene, and that a new game could not enter at all (found with the logic): the far
           # Granary with the Junkyard and Koteros, whose gate waits for the boss behind it; and the Arsenal, whose way in closes behind the player
           # until the Master Lever is pulled. Both are open from the start, as in a finished save.
           # the Muses' doors take the plume, wherever it comes from, and don't wait for the bird as well
           ("GreenDoors", "Kill_SBird1"), ("BlueDoors", "Kill_SBird2"), ("YellowDoors", "Kill_Sbird3"),
           ("GranaryGate", "Kill_Ipotane"), ("BacktrackBlocker", "AR_CH3_Master_Lever"),
           *(("Ruins_Chunk_3_Cinematics", "Kill_" + boss) for boss in ("Ichor", "AncientEvil", "Bull", "Koteros")))
# Story scenes play, and the player can skip them by holding Jump, the game's own "Cinematic Skip". These few end by
# themselves: (object, position, milliseconds) [level files, scenes_skip.py]. Eyes and Lantern without their talk, when the head is back on
# Kratos' belt (at the Eyes 8.28 s, before that it flew off); the Branch at once (1), it waits forever for somebody who is not there; and the talk
# after the third bird's plume.
SKIP_LATER = (("BustAltar_Eyes", (-69.1, -8.38), 8350), ("Convo", (99.98, -190.46), 6600), ("Timeline", (185.39, -114.28), 1), ("Timeline", (387.63, 77.7), 1),
              # burning the thorns of Cistern 4 starts a scene with Deimos and takes the controls away until it is over
              ("Burnable Base", (0, 0), 1), ("invoker", (-15.57, -109.98), 1))
CARDS = re.compile(r"^\d{2,3}_[A-Za-z].*")


def cards():
    """The tutorial cards that a new game counts as seen: all but those of the tools, which show when the tool is found."""
    tools = [*places.TOOLS.values(), *places.POWERS.values(), *(t for group in places.CHAINED.values() for t in group["tools"])]
    keep = {card for tool in tools for card in tool["card"].split("|")}
    with open(os.path.join(DUMP, "catalog_keys_1.01.txt"), encoding="utf-8") as f:
        return sorted({line.strip() for line in f if CARDS.match(line)} - keep)

# Where a new game starts: in Sparta, where the developers put their own step after the prologue.
BEGIN = ("Sparta_Chunk_1", 26.42, -5.05)


def flags(taken):
    """The flags a new game starts with. `taken`: the flags of all places, also of those that are not shuffled."""
    with open(os.path.join(DUMP, "story_steps_1.01.json"), encoding="utf-8") as f:
        done = set(next(s for s in json.load(f) if s["name"] == STEP)["flags"])
    with open(os.path.join(DUMP, "flag_uses_1.01.json"), encoding="utf-8") as f:
        done |= {row["flag"] for row in json.load(f) if SCENES.match(row["flag"])}
    return sorted(f for f in done | EXTRA if STORY.search(f) and not GATE.search(f) and not AFTER_BOSS.search(f) and not BEFORE_BOSS.search(f) and f not in taken)


# Many scenes start when exactly one of two flags is set: what comes before them, and their own. With our flags the scene is over but the boss
# or place before it is not, so it started, and again on every loading of the area (Sparta). `leftovers` finds them all in
# the level files; those objects then hear of the missing flags too, as in the finished story. Not these, which are the place itself:
OWN_SCENES = {("Temple_Apollo_Chunk_1", "Act1_Apollo1_s026")}
STARTS = re.compile(r"(Convo|Conversation|NPC|Trigger|Interact|Actor|Timeline|Cine|Act?\d|Scene|SYS_|XPL_|Amazon|Fanboy|Objects)[^;]*\.SetActive\(True\)")


def leftovers(have):
    """{(object, flag)}: the object hears that the flag is set. `have`: the flags of a new game."""
    return _leftovers(frozenset(have))


@functools.lru_cache(maxsize=4)
def _leftovers(have):
    import sys
    tools = os.path.join(HERE, "..", "research", "tools")
    if tools not in sys.path:
        sys.path.append(tools)
    import room_flags as rooms
    with open(rooms.OUT, encoding="utf-8") as f:
        rows = json.load(f)
    done, out = rooms.state("done"), set()
    hidden = {thing for (thing, until) in HIDE if ":" not in until}

    def starts(row, flags):
        now = rooms.holds(row, flags)
        return now, {call for event, calls in row["do"].items() if event in rooms.LOADING and ("dead" in event) == now for call in calls if STARTS.search(call)}
    for row in rows:
        name = row["path"].split("/")[-1].removesuffix("(off)")
        flags = {f for c in row.get("conditions", ()) for f in c[2] if not c[0].startswith("Toggle")}
        if not row["custom"] or not flags & have or name in hidden or (row["scene"], name) in OWN_SCENES:
            continue
        (now, here), (after, there) = starts(row, have), starts(row, done)
        missing = (flags & done) - have
        if now is not None and now != after and here - there and not any(BEFORE_BOSS.search(f) for f in missing):
            out |= {(name, f) for f in missing}
    return out


def own_places(build, reached):
    """Every flag that is a place, shuffled or not."""
    out = set(places.load(build, reached)) | {*places.BOSSES, *places.COGS, *places.TREES, *places.CAMPS, *places.GLOBES} | {p["place"] for p in places.POWERS.values()} | {p["flag"] for p in places.POWERS.values()}
    for tool in (*places.TOOLS.values(), *(t for group in places.CHAINED.values() for t in group["tools"])):
        out |= {tool["flag"], *(flag for flag, _ in tool.get("steps", ())), *(flag for _, flag in tool.get("with", ()))}
    return out


if __name__ == "__main__":
    import randomize
    chests, exits = randomize.load("1.01"); reached = randomize.areas(exits)
    taken = own_places("1.01", reached) | {c["flag"] for c in chests}
    story = flags(taken)
    with open(os.path.join(DUMP, "story_steps_1.01.json"), encoding="utf-8") as f:
        done = set(next(s for s in json.load(f) if s["name"] == STEP)["flags"])
    print(len(story), "flags; of the finished story left out:", len(done - set(story)))
    print("not in the developers' step:", *sorted(set(story) - done))
    print("left out:", *sorted(f for f in done - set(story) if not re.match(r"FTS_|LoreEntry|Area_Disc|MZ_", f)))
