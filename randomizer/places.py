"""The places outside of chests that give something once: bodies, walls, balls, monoliths, golden boars, animals, trees, statues,
golden crates, collectibles and gumball statues.   python places.py   lists them.

Needs research/dump/place_list_<build>.json (research/tools/place_list.py) and things_<build>.json. Runs on any Python 3.
A place is recognised in the game by what it would have given: "table:<reward table>" or "item:<item>", followed by "@x,y" when
several places give the same. The mod (mod/src/sos_ap_swap.cpp) then takes the nearest one.
"""
import collections, json, math, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
# (kind, object name or flag). First match counts. None: never a place.
KINDS = [(None, r"^(Reward|OrbEmitter|BossBattleConfig|.*\(old\)|.*_old)$"), ("Golden crate", r"GoldCrateObj"), ("Hanging container", r"DroppableContainer"), ("Monolith", r"RedMonolith"),
         ("Wall to break", r"Pork[Cc]hop"), ("Body", r"Corpse"), ("Ball to break", r"(Party|Beach|Wrecking) ?_?Ball|FlagCheck"), ("Golden boar", r"GoldenBoar"), ("Hamadryad tree", r"Hammadryad"),
         ("Statue", r"Stone Tear"), ("Animal", r"Dragonfly|Butterfly|Crab|Turtle|Snake|Spider"), ("Ailouros idol", r"Ail?or?ous|Ailorous"), ("Gumball statue", r"GBReward"), ("Hair of Lion", r"Hair|Fur"),
         ("Collectible", r"^Get")]
MODULES = {"EventModule_GrantReward": "table", "EventModule_InventoryAddItem": "item", "EventModule_WalletTransaction": "item"}
# Tools that the story gives by setting a flag. The mod keeps "the scene is over" (the flag) and "the player has it" apart, so the
# tool can be anywhere (research/randomizer.md). "message": the asset of the game's own "you got it" message, hidden at the scene. "card": its tutorial,
# shown when the tool is found.
# "steps": the upgrades of a progressive tool, as the flags the game has for them and how the names of the cards of its altar begin: the first copy found is the tool, the next ones its
# upgrades in this order. The altar that sells an upgrade is a place, paid when its flag is set.
# "table": what the flag gives besides the tool; that is also how the mod knows the place.
# The Lycurgus Bust itself, from the Sculptor in Sparta, opens the six altars and nothing else: the powers work without it. Its message is the window "Historeo"; "-": the game has no card for it.
TOOLS = {"bust": {"flag": "NPC_BustBase", "name": "The Lycurgus Bust", "message": "NotificationData_SculptorBust", "card": "-", "scene": "Sparta_Chunk_1",
                  "table": "GOAL_Bust_Data_MQ_OrbReward", "also": (("item", "loot_orb_red", 25, "Blood Orbs"),)},
         "xyele": {"flag": "Get_Knife", "name": "The Xyele", "message": "NotificationData_Knife", "card": "08_Knife", "scene": "Mountain_Chunk_1",
                   "table": "GOAL_Gear_Knife_MQ_OrbReward", "also": (("item", "loot_orb_red", 50, "Blood Orbs"),)},
         "ears": {"flag": "SculptorBust_Ears", "name": "Otos, the ears of the bust", "message": "NotificationData_BustEars", "card": "09_BustEars",
                  "scene": "Mountain_Chunk_1", "table": "GOAL_Bust_Ears_MQ_OrbReward", "also": (("item", "loot_orb_red", 25, "Blood Orbs"),)},
         # The orbs of the eyes are the same table as those of the bust itself; the mod tells them apart by the flag set just before.
         "eyes": {"flag": "Altar_BustEyes", "name": "Skopos, the eyes of the bust", "message": "NotificationData_BustEyes", "card": "03_BustEyes",
                  "scene": "River_Chunk_4", "table": "GOAL_Bust_Data_MQ_OrbReward", "also": (("item", "loot_orb_red", 25, "Blood Orbs"),)},
         "mouth": {"flag": "SculptorBust_Mouth", "name": "Anemos, the mouth of the bust", "message": "NotificationData_BustMouth", "card": "06_BustMouth",
                   "scene": "Port_Chunk_5", "table": "GOAL_Bust_Mouth_MQ_OrbReward", "also": (("item", "loot_orb_red", 25, "Blood Orbs"),)},
         "lantern": {"flag": "SculptorBust_Lantern", "name": "Phos, the lantern of the bust", "message": "NotificationData_BustLantern", "card": "13_GhostLantern",
                     "scene": "Citadel_Chunk_4", "table": "GOAL_Bust_Lantern_MQ_OrbReward", "also": (("item", "loot_orb_red", 25, "Blood Orbs"),)},
         "jug": {"flag": "Get_Jug", "name": "The Olpe of Wellness (the healing jug)", "message": "NotificationData_WellnessJug", "card": "07_Jug",
                 "scene": "Temple_Dionysus_Chunk_1", "table": "GOAL_Gear_Jug_MQ_OrbReward", "also": (("item", "loot_orb_red", 100, "Blood Orbs"),),
                 "steps": tuple((f"jug_upgrade_{n}", f"CardTakeOverInfoAssetCollection_Jug_TempleUpgrade_") for n in (1, 2, 3)), "short": "The Olpe of Wellness"}}


def weapon(key, name, card, scene, orbs, second):
    """One of the four subweapons of the temples. "with": flags of the game that come along with the tool or one of its upgrades:
    the magic attack it starts with, and the second attack of the first upgrade, which opens more of the world."""
    flag, low, altar = f"SubWeapon_{key}", key.lower(), f"CardTakeOverInfoAssetCollection_{key}_TempleUpgrade_"
    return {"flag": flag, "name": name, "message": altar + "0", "card": card, "scene": scene, "table": f"GOAL_Weapon_{key}_MQ_OrbReward", "also": (("item", "loot_orb_red", orbs, "Blood Orbs"),),
            "steps": tuple((f"{low}_upgrade_{n}", altar) for n in (1, 2, 3)), "short": name, "with": ((flag, flag + "_Super"), (f"{low}_upgrade_1", f"{flag}_{second}"))}


TOOLS |= {"sling": weapon("Sling", "The Solar Sling", "02_Sling", "Temple_Apollo_Chunk_1", 100, "RailGun"),
          "sword": weapon("Sword", "The Lunar Blade", "10_Sword", "Temple_Artemis_Chunk_1", 200, "Haymaker"),
          "branch": weapon("Branch", "The Evergreen Flame", "04_Branch", "Temple_Hestia_Chunk_1", 100, "StickyMine"),
          "sickle": weapon("Sickle", "The Harvest Glaive", "12_Sickle", "Temple_Demeter_Chunk_1", 200, "Buzzsaw")}
# The Victory Sandals: three things that work on their own, each with its place, and three altar levels. "chains" are the progressive items they make: a copy
# gives the first one of its list that the player does not have. Other lists are possible, such as I and III together (rush, then charge) and II alone.
# Fields as in TOOLS. The first altar levels have no effect of their own in the game, the moves ask for them.
# "card" can name several, with | between: all are hidden until the tool is found and shown then.
CHAINED = {"sandals": {
    "tools": ({"flag": "Get_Nike1", "name": "Victory Sandals I (rush)", "message": "NotificationData_NikeSandals", "card": "05_Sandals1|41_Sandals Skill Tree", "scene": "Temple_Nike_Chunk_1",
               "table": "GOAL_Gear_Sandals_01_MQ_OrbReward", "also": (("item", "loot_orb_red", 100, "Blood Orbs"),),
               "steps": tuple((f"temple_nike_offering_0{n}", "CardTakeOverInfoAssetCollection_Sandals_TempleUpgrade_") for n in (1, 2, 3)), "short": "Victory Sandals, altar"},
              {"flag": "Get_Nike2", "name": "Victory Sandals II (double jump)", "message": "NotificationData_NikeSandals2", "card": "11_Sandals2", "scene": "Forest_Chunk_11",
               "table": "GOAL_Gear_Sandals_02_MQ_OrbReward", "also": (("item", "loot_orb_red", 100, "Blood Orbs"),)},
              {"flag": "Get_Nike3", "name": "Victory Sandals III (Charge, Ascent, Descent)", "card": "15_Sandals3", "scene": "Quarry_Chunk_9",
               "message": "|".join(f"NotificationData_NikeSandals3_{part}" for part in ("VictoryCharge", "VictoryAscent", "Victory Descent")),
               "table": "GOAL_Gear_Sandals_03_MQ_OrbReward", "also": (("item", "loot_orb_red", 100, "Blood Orbs"),)}),
    "chains": (("sandals", "Victory Sandals", ("Get_Nike1", "Get_Nike2", "Get_Nike3")),
               ("sandals_altar", "Victory Sandals, altar level", tuple(f"temple_nike_offering_0{n}" for n in (1, 2, 3))))}}
# The upgrades that the small altars of the temples and Circe's pedestal sell: health, magic, spirit, the Dory, the Aspis, the belt and the Flint Rock. Each is a progressive item, and
# every level is a place. "flag" is a name of ours that the game never asks for: it only holds the levels together. No "table": it is no place.
GODS = {"apollo": "Apollo", "artemis": "Artemis", "hestia": "Hestia", "demeter": "Demeter", "dionysus": "Dionysus", "nike": "Nike"}


def levels(key, name, scene, flags, card):
    tool = {"flag": "sos_ap_level_" + key, "name": name, "message": "-", "card": "-", "scene": scene, "also": (), "steps": tuple((flag, "CardTakeOverInfoAssetCollection_" + card) for flag in flags), "short": name.removesuffix(" upgrade").removesuffix(", one more slot")}
    return {"tools": (tool,), "chains": ((key, name, tuple(flags)),)}


CHAINED |= {key: levels(key, name, f"Temple_{god}_Chunk_1", [f"{flag}_upgrade_{n}" for n in (1, 2, 3, 4)], card + "_TempleUpgrade_") for key, name, god, flag, card in (
    ("health", "Health upgrade", "Dionysus", "health_meter", "HealthMeter"), ("magic", "Magic upgrade", "Hestia", "magic_meter", "MagicMeter"),
    ("spirit", "Spirit upgrade", "Nike", "spirit_meter", "SpiritMeter"), ("spear", "Dory upgrade", "Apollo", "spear", "Spear"),
    ("shield", "Aspis upgrade", "Artemis", "shield", "Shield"), ("belt", "Belt of Tyche, one more slot", "Demeter", "belt_slot", "Belt"))}
CHAINED["flint"] = levels("flint", "Flint Rock upgrade", "CirceIsland_Chunk_1", [f"gear_flint_rock_0{n}" for n in (1, 2, 3)], "Flint_Upgrade")
# The 24 olive trees: each fight leaves one olive in a chest without a flag, so the reward table tells the place. The flag is set when the olive is taken, not when the fight is won; its own orbs stay as they are.
# {flag: (area, god, x, y, reward table)}. The one of Island Main is in two files, with different olives.
TREES = {"RV_CH9_Thunderdome": ("River_Chunk_9", "apollo", -325.68, -15.22, "River_Chest_Reward_Get18@-325.68,-15.22"),
         "RV_CH12_Thunderdome": ("River_Chunk_12", "demeter", -62.47, -51.17, "River_Chest_Reward_Get9"),
         "PR_CH3_Thunderdome": ("Port_Chunk_3", "hestia", -346.49, -102.67, "Port_Chest_Reward_Get9"),
         "PR_CH6_Thunderdome": ("Port_Chunk_6", "nike", -176.77, -81.08, "Port_Chest_Reward_Get1"),
         "CS_CH1_Thunderdome": ("Cistern_Chunk_1", "hestia", 22.15, -35.82, "Cistern_Chest_Reward_Get2"),
         "FR_CH3_Thunderdome_1": ("Forest_Chunk_3", "dionysus", -26.04, 60.17, "Forest_Chest_Reward_Get1"),
         "FR_CH3_Thunderdome_2": ("Forest_Chunk_3", "apollo", 38.45, 62.08, "Forest_Chest_Reward_Get6"),
         "AR_CH3_Thunderdome": ("Arsenal_Chunk_3", "artemis", 438.11, -131.89, "Arsenal_Chest_Reward_Get9"),
         "CT_CH4_Thunderdome": ("Citadel_Chunk_4", "apollo", 72.72, -181.31, "Citadel_Chest_Reward_Get3"),
         "GR_CH1_Thunderdome": ("Granary_Chunk_1", "artemis", 544.85, 1.56, "Granary_Chest_Reward_Get1"),
         "M_CH8_Thunderdome": ("Mountain_Chunk_8", "dionysus", -239.33, 156.18, "Mountain_Chest_Reward_Enc4"),
         "M_CH10_Thunderdome": ("Mountain_Chunk_10", "nike", -164.22, 107.74, "Mountain_Chest_Reward_Enc5"),
         "QR_CH5_Thunderdome": ("Quarry_Chunk_5", "nike", 344.42, -6.51, "Quarry_Chest_Reward_Get4"),
         "QR_CH10_Thunderdome": ("Quarry_Chunk_10", "demeter", 406.88, 39.92, "Quarry_Chest_Reward_Get16"),
         "SW_CH2_Thunderdome": ("Sewer_Chunk_2", "nike", -114.78, -141.05, "Sewer_Chest_Reward_Get1"),
         "SH_CH2_Thunderdome": ("Shipwreck_Chunk_2", "demeter", -330.02, 184.09, "Shipwreck_Chest_Reward_Get3"),
         "SHR_CH3_Thunderdome": ("Shrine_Chunk_3", "dionysus", -530.96, -56.28, "Shrine_Chest_Reward_Get1"),
         "SWM_CH4_Thunderdome": ("Swamp_Chunk_4", "demeter", 408.16, -35.76, "Swamp_Chest_Reward_Get4"),
         "WI_CH5_Thunderdome": ("Winery_Chunk_5", "artemis", -378.15, 60.19, "Winery_Chest_Reward_Get5"),
         "IS_CH1_Thunderdome": ("CirceIsland_Chunk_1", "dionysus", -512.81, -161.61, "Island_West_Chest_Reward_Get1"),
         "JY_CH2_Thunderdome": ("Junkyard_Chunk_2", "hestia", 790.96, -73.4, "Junkyard_Chest_Reward_Get1"),
         "IS3_CH3_Thunderdome": ("Island_East_Chunk_3", "hestia", 668.71, -112.77, "Island_East_Chest_Reward_Get1"),
         "PAL_CH5_Get_5_Thunderdome": ("Palace_Chunk_5", "apollo", -577.0, 222.93, "Palace_Chest_Reward_Get5"),
         "IS_CH4_Thunderdome": ("Island_Main_Chunk_1", "artemis", 399.5, -197.19, "Island_Main_Chest_Reward_Get10|River_Chest_Reward_Get18@398.32,-188.57")}


# The three gadfly nests in the Cistern: a fight in a closed room and a chest after it, like the olive trees. {flag: (area, x, y, the chest's table)} [level files]
NESTS = {"CS_CH2_Gadfly_Nest_EncounterComplete_0": ("Cistern_Chunk_2", 38.16, -113.76, "Cistern_Chest_Reward_Enc1"), "CS_CH3_Gadfly_Nest_EncounterComplete_1": ("Cistern_Chunk_3", -22.79, -63.4, "Cistern_Chest_Reward_Enc2"),
         "CS_CH6_Gadfly_Nest_EncounterComplete_2": ("Cistern_Chunk_6", 79.93, -74.6, "Cistern_Chest_Reward_Enc3")}
# The optional fights and the hunting spots, which give Circe's materials. Shuffled by default. {flag: (set of options, area, x, y, what it gives, keys in the seed file)} [level files]
_LADONS = (("RV_CH8_Ladon", "River_Chunk_8", -349, 8.8, "River_Chest_Reward_Enc2"), ("CS_CH7_Ladon", "Cistern_Chunk_7", 145.72, -80.93, "Cistern_Chest_Reward_Enc4"), ("M_CH5_Ladon", "Mountain_Chunk_5", -269.69, 51.07, "Mountain_Chest_Reward_Enc1"),
           ("QR_CH9_Ladon", "Quarry_Chunk_9", 345.6, 75.38, "Quarry_Chest_Reward_Enc3"), ("SW_CH2_Ladon", "Sewer_Chunk_2", -54.38, -167.85, "Sewer_Chest_Reward_Enc2"), ("SWM_CH2_Ladon", "Swamp_Chunk_2", 313.95, -89.55, "Swamp_Chest_Reward_Enc2"))
# the five escaped cyclopes, inside their caves, with their number (the first one is the one of the prologue, in BOSSES)
_CYCLOPES = (("M_CH5_Cyclops", "Mountain_Chunk_5", -336.48, 97.8, 2), ("SW_CH7_Cyclops", "Swamp_Chunk_7", 508.32, -17.76, 3), ("PR_CH6_Cyclops", "Port_Chunk_6", -198.72, -114.24, 4), ("GR_CH3_Cyclops", "Granary_Chunk_3", 645.84, .84, 5),
             ("FR_CH4_Cyclops", "Forest_Chunk_4", 91.68, 61.92, 6))
_SIRENS = (("IS_CH1_Siren_1", "CirceIsland_Chunk_1", -623.09, -171.39), ("IS_CH1_Siren_2", "CirceIsland_Chunk_1", -515.57, -142.59), ("IS2_Siren_3", "Island_Main_Chunk_2", 455.47, -199.71),
           ("IS2_Siren_4", "Island_Main_Chunk_3", 388.12, -160.9), ("IS3_Siren_5", "Island_East_Chunk_1", 529.39, -123.39), ("IS3_Siren_6", "Island_East_Chunk_2", 621.67, -102.87))
# each hunting spot has one bird, one rat or lizard and one rabbit or squirrel, once
_HUNTS = (("River", "River_Chunk_12", -151.8, -46.56), ("Forest", "Forest_Chunk_11", 234.98, 52.79), ("Mountain", "Mountain_Chunk_4", -318.3, 90.64), ("Shrine", "Shrine_Chunk_3", -501.31, -46.44), ("Swamp", "Swamp_Chunk_5", 448.74, -74.9),
          ("Granary", "Granary_Chunk_12", 879.65, -17.78))
_PREY = (("bird", "loot_rare_feather", "Feather of Fowl", ("Duck", "Quail")), ("tail", "loot_rare_tail", "Tip of Tail", ("Lizard", "Rat")), ("fur", "loot_rare_fur", "Fluff of Fur", ("Rabbit", "Squirrel")))
SOURCES = {**{flag: ("fights", area, x, y, (("item", "loot_mythic_ladon", 1, "Scale of Serpent"), ("item", "loot_orb_red", 935, "Blood Orbs")), "table:" + table) for flag, area, x, y, table in _LADONS},
           **{flag: ("fights", area, x, y, (("item", "loot_boss_cyclops", 1, "Eye of Cyclops"),), f"table:Cyclops{n}_SubBoss_RewardTable") for flag, area, x, y, n in _CYCLOPES},
           **{flag: ("fights", area, x, y, (("item", "loot_epic_siren", 1, "Mane of Flaxen"),), f"table:SirenSisters_SubBoss_RewardTable@{x},{y}") for flag, area, x, y in _SIRENS},
           "SubQuest_Data_GorgonWatcher_Encounter_Objective_0003_HasCompleted": ("fights", "Sewer_Chunk_8", -273.12, -133.2, (("item", "loot_epic_gorgon", 1, "Tear of Stone"),), "table:GorgonWatcher_SubBoss_RewardTable"),
           **{f"Hunting_{spot}_{prey}": ("hunting", area, x, y, (("item", item, 1, name),), "|".join(f"table:HuntingGroundReward_{animal}@{x},{y}" for animal in animals)) for spot, area, x, y in _HUNTS for prey, item, name, animals in _PREY}}


def olive(god):
    return ("item", "loot_epic_" + god, 1, "Olive of " + GODS[god])


# What the shops sell: {shop: (area, x, y, {flag of the gear: (name, what it costs)})}. Every slot is a place with a flag of ours, "Shop_" + the flag of what it sells in the game, and
# keeps its price, which is also what the logic asks for. The bars are spent, so the slots of the Armorer that hold something that opens a way count when there are bars
# for all of those together: whoever buys them first cannot get stuck, and spending bars on something else first has its risk (fill.py, collect).
# All there is in the game: 20 Iron Bars, exactly what the 11 slots cost; 6 of each of Circe's materials, one for the slot and five for the levels of that charm [recipes, unlock tiers].
SHOPS = {"armorer": ("Sparta_Chunk_2", 83.54, -27.55, {
             "unlock_speargrip_groundPound": ("Steel Brace (Anvil Breaker)", "loot_currency*1"), "unlock_speargrip_leapLunge": ("Hand of Agis (Hoplite Lunge)", "loot_currency*1"),
             "unlock_speartip_speed": ("Soldier's Point (Aion's Breath)", "loot_currency*2"), "unlock_speartip_stun": ("Iron Lance (Ancestral Echoes)", "loot_currency*2"), "unlock_speartip_phantom": ("Crown of Agis (Astral Touch)", "loot_currency*2"),
             "unlock_speartail_airCutter": ("Hunter's Base (Tactical Divide)", "loot_currency*2"), "unlock_speartail_geyserCage": ("Steel Hind (Walls of Sparta)", "loot_currency*2"),
             "unlock_shieldrim_evade": ("Rim of Elusion (Destructive Evasion)", "loot_currency*2"), "unlock_shieldrim_parry": ("Rim of Deflection (Opportunistic Guard)", "loot_currency*2"),
             "unlock_charm_01": ("The Ebony Ribbon", "loot_currency*2"), "unlock_charm_02": ("The Brass Medallion", "loot_currency*2")}),
         "circe": ("CirceIsland_Chunk_1", -576.28, -138.43, {
             "unlock_charm_07": ("The Sterling Brand", "loot_common_wing*1"), "unlock_charm_08": ("Mark of the Slayer", "loot_common_fang*1"), "unlock_charm_09": ("Mark of the Redeemer", "loot_common_shell*1"), "unlock_charm_10": ("Emblem of Life", "loot_rare_feather*1"),
             "unlock_charm_11": ("Emblem of Mana", "loot_rare_tail*1"), "unlock_charm_12": ("Emblem of Vigor", "loot_rare_fur*1"), "unlock_charm_13": ("Lucky Amber", "loot_epic_siren*1"), "unlock_charm_14": ("The Arcane Seal", "loot_epic_gorgon*1"),
             "unlock_charm_15": ("The Noble Braid", "loot_mythic_lost_boy*1"), "unlock_charm_16": ("Emblem of Fortune", "loot_mythic_boar_jr*1"), "unlock_charm_17": ("The Scabrous Fleece", "loot_mythic_ladon*1"), "unlock_charm_18": ("The Oculus Armament", "loot_boss_cyclops*1")}),
         "kerkopes": ("Forest_Chunk_8", -7.35, 98.64, {
             "unlock_speartip_marked": ("Hunter's Blade (Crimson Exile)", "loot_boss_ichor"), "unlock_speargrip_uppercutRush": ("Soldier's Wrap (Strategic Break)", "loot_boss_ancient_evil"),
             "unlock_speartail_whirlwindWalk": ("Iron Anchor (Infantry Advance)", "loot_boss_skolopendra"), "unlock_shieldrim_fortify": ("Rim of Fortification (Unflinching Defense)", "loot_boss_tyrant"),
             "unlock_charm_25_monkey": ("Vigorous Honey", "loot_boss_satyr_twins")})}
# With 11 pieces of his gear, found anywhere, the Armorer's quest is over and he only improves gear from then on: what was not bought would be gone.
# The trade of the map hands over its charm a second time, next to the trade itself.
SHOP_BLOCK = {"armorer": ("SubQuest_Data_Armorer_Objective_HasCompleted", "SubQuest_Data_Armorer_HasCompleted"), "kerkopes": ("unlock_charm_25_monkey",)}
# Tools and upgrades have no icon of their own in the shops: the one of an item that goes with them. "*": all others, a scroll.
ICONS = {**{thing: "loot_mythic_" + god for thing, god in {"SubWeapon_Sling": "apollo", "SubWeapon_Sword": "artemis", "SubWeapon_Branch": "hestia", "SubWeapon_Sickle": "demeter", "Get_Jug": "dionysus",
                                                            "sandals": "nike", "sandals_altar": "nike"}.items()},
         **{thing: "loot_epic_" + god for thing, god in {"health": "dionysus", "magic": "hestia", "spirit": "nike", "spear": "apollo", "shield": "artemis", "belt": "demeter"}.items()}, "*": "collect_scroll_01"}
# Circe's pedestal: what the three levels of the Flint Rock cost. In the game 2125, 4250 and 8500 (cheaper).
FLINT_PRICES = {"gear_flint_rock_01": 500, "gear_flint_rock_02": 1000, "gear_flint_rock_03": 1500}
# The temples of the subweapons: the scene that gives the weapon closes the room until a puzzle for that weapon is solved, and the door outside stays shut
# too. No check needs these puzzles, so they are always skipped: scene's flag, flag of the solved puzzle [seen in the game]. The
# blue growth in Demeter's room is part of its puzzle, with a flag of its own.
ROOMS = (("SubWeapon_Sling", "FR_CH1_SlingChallenge_Complete"), ("SubWeapon_Sword", "FR_CH12_ArtemisTempleChallenge_Complete"),
         ("SubWeapon_Branch", "AR_CH8_HestiaTempleChallenge_Complete"), ("SubWeapon_Sickle", "GR_CH1_DemeterTempleChallenge_Complete"), ("SubWeapon_Sickle", "GR_CH1_Gordian"))
# Powers of the bust whose flag only means "the player has it": the flag is the thing (its 25 orbs, card and effect come with it)
# and the mod keeps the story from setting it. "place" is the flag of the scene or altar that gives it, which can be a chest.
POWERS = {"camera": {"flag": "SculptorBust_Camera", "name": "Eikon, the camera of the bust", "card": "37_Camera", "place": "Act1_Ruins2_s010", "scene": "Ruins_Chunk_3"},
          "magnet": {"flag": "SculptorBust_Magnet", "name": "Helko, the magnet of the bust", "card": "51_Bust Magnet", "place": "IS_Get2_BustAltar_Base_Magnet", "scene": "CirceIsland_Chunk_1"}}
# The two cogs for Daedalus' door in Arsenal 3 lie where the bronze bulls fall. {flag: (area, key, the cog)} The Bronze Cog is only caught when it is handed out ("add:"): putting it
# into the door uses the same item.
COGS = {"Act3_Arsenal_BullGear1": ("Arsenal_Chunk_5", "add:loot_boss_little_bull", ("item", "loot_boss_little_bull", 1, "Bronze Cog")),
        "Act3_Arsenal_BullGear2": ("Arsenal_Chunk_4", "table:MechBull1_Boss_Big_RewardTable", ("item", "loot_boss_big_bull", 1, "Obsidian Cog"))}
# "The Sculptor's Inspiration": all records handed in at the altar of his Gallery. Needs nearly every kind of enemy, so it is no part of the logic and only a place when asked for.
SCULPTOR = {"place": "SubQuest_Data_Lore_Sculptor_HasCompleted", "scene": "Ruins_Chunk_3", "flag": "unlock_charm_24_sculptor", "name": "Token of Butades"}
# The first time a dog is petted. The game only notes it for the archives, so its share of the pool is a few orbs of ours (seen that petting
# sets the mark, not coming near). The one dog of the level files is in the Sculptor's office. (category/name of the mark)
# The two sisters at the frozen ship are still alive after the story; the scene after their fight hands the map over, also when it is skipped.
SISTERS = {"flag": "Act3_Shipwreck1_s050", "scene": "Shipwreck_Chunk_4", "gives": (("item", "loot_boss_satyr_twins", 1, "Map of Chrysus"),)}
# The bosses are alive in a new game: their Kill flag is not set, and the levels do the rest. Beating one is a place. Those with
# a trophy pay when the game hands it over; the others when it sets their flag, and get a share of the pool like the dog.
# {flag: (area, name, key or None, trophy or None)}
BOSSES = {"Kill_Cyclops1": ("River_Chunk_1", "Cyclops of the prologue", "table:Cyclops1_Boss_RewardTable", ("item", "loot_boss_cyclops", 1, "Eye of Cyclops")),
          "Kill_SBird1": ("Forest_Chunk_5", "First Stymphalian bird", None, None), "Kill_SBird2": ("Mountain_Chunk_12", "Second Stymphalian bird", None, None),
          "Kill_Sbird3": ("Quarry_Chunk_13", "Third Stymphalian bird", None, None),
          "Kill_Ichor": ("Winery_Chunk_5", "Alastor", "item:loot_boss_ichor", ("item", "loot_boss_ichor", 1, "Platinum Laurel")),
          "Kill_AncientEvil": ("Citadel_Chunk_1", "Fylaki", "table:AncientEvil_Boss_RewardTable", ("item", "loot_boss_ancient_evil", 1, "Desecrated Slab")),
          "Kill_Skolopendra": ("Port_Chunk_9", "Skolopendra", "table:Skolopendra_Boss_RewardTable", ("item", "loot_boss_skolopendra", 1, "Gory Dregs")),
          "Kill_Bull": ("Arsenal_Chunk_5", "Khalkotauroi (the bronze bulls)", None, None),
          "Kill_Ipotane": ("Granary_Chunk_6", "Ipotane", "table:Tyrant_Boss_RewardTable", ("item", "loot_boss_tyrant", 1, "Skull Fragment")),
          "Kill_Koteros": ("Junkyard_Chunk_6", "Koteros", None, None)}
# The three plumes, which the doors of the Muses' chambers take: the birds' trophies (shuffle them). A bird pays when its plume is picked up, at the moment the game would hand it over: by
# hand after the first bird, by a table after the others. Whoever leaves the plume lying gets the thing when an area loads. {bird: (the plume, what pays, what the game must not give besides)} [level files; the first seen in the game]
PLUMES = {"Kill_SBird1": (("item", "quest_feather_key_01", 1, "Razor Plume"), "add:quest_feather_key_01", "Stymphalian1_Boss_RewardTable"),
          "Kill_SBird2": (("item", "quest_feather_key_02", 1, "Frozen Plume"), "table:Stymphalian2_Boss_RewardTable", "quest_feather_key_02"),
          "Kill_Sbird3": (("item", "quest_feather_key_03", 1, "Deadly Plume"), "table:Stymphalian3_Boss_RewardTable", "quest_feather_key_03")}
# "The Cost of Devotion": a Shattered Tablet for each of three cultist camps (shuffle them). In the game the talks after the camps hand them over in the order he does them, and the third makes the
# Ritual Tablet for the barrier of Granary 13. Here a camp pays when it is beaten, and the three tablets make the Ritual Tablet wherever they come from.
# {the camp's flag: (area, x, y, the tablet, its table)} [level files]
CAMPS = {"FR_CH10_CultCamp": ("Forest_Chunk_10", 161.64, 68.74, ("item", "quest_granary_key_01", 1, "Shattered Tablet I"), "Forest_Chest_Reward_Enc1"),
         "WI_CH9_CultCamp": ("Winery_Chunk_9", -425.09, 88.6, ("item", "quest_granary_key_02", 1, "Shattered Tablet II"), "Winery_Chest_Reward_Enc1"),
         "QR_CH13_CultCamp": ("Quarry_Chunk_13", 420.6, 69.8, ("item", "quest_granary_key_03", 1, "Shattered Tablet III"), "Quarry_Chest_Reward_Enc2")}
RITUAL = "quest_granary_key_final", "SubQuest_Data_CultistCamp_Encounter_Objective1_HasCompleted"  # what the tablets make, and the flag that takes them away and goes on with the conquest
# The vermilion globes: for orbs, what there is to find in a region shows on the map (shuffle them). The globe's flag sets the region's, which is the thing. {the globe's flag: (area, x, y, region's flag, name)}
GLOBES = {flag: (area, x, y, "MZ_" + zone, "Map of " + name) for flag, area, x, y, zone, name in (
    ("SP_CH2_MapAltar", "Sparta_Chunk_1", 74.4, 1.4, "Sparta", "Sparta"), ("RU_CH1_Get5_MapAltar", "Ruins_Chunk_1", 127.68, 10.51, "Ruins", "the Ruins"), ("RV_CH7_Altar", "River_Chunk_7", -215.24, -3.41, "River", "the River"),
    ("PR_CH6_MapAltar", "Port_Chunk_6", -207.35, -72.97, "Port", "the Port"), ("CS_CH1_MapAltar", "Cistern_Chunk_1", 95.27, -32.23, "Cistern", "the Cistern"), ("FR_CH3_Get_24_MapAltar", "Forest_Chunk_3", 9.27, 71.97, "Forest", "the Forest"),
    ("AR_CH2_MapAltar", "Arsenal_Chunk_4", 330, -121.96, "Arsenal", "the Arsenal"), ("CT_CH6_MapAltar", "Citadel_Chunk_6", 238.7, -208.83, "Citadel", "the Citadel"), ("GR_CH5_MapAltar", "Granary_Chunk_5", 756.61, 50.83, "Granary", "the Granary"),
    ("M_CH7_Get_30_MapAltar", "Mountain_Chunk_7", -350.88, 132.45, "Mountain", "the Mountain"), ("QR_CH2_Get_26_MapAltar", "Quarry_Chunk_6", 385.68, 35.48, "Quarry", "the Quarry"), ("SW_CH1_Get_21_MapAltar", "Sewer_Chunk_1", -67.68, -131.98, "Sewer", "the Sewer"),
    ("SH_CH3_MapAltar", "Shipwreck_Chunk_3", -256.08, 203.06, "Shipwreck", "the Shipwreck"), ("SHR_CH2_MapAltar", "Shrine_Chunk_2", -449.16, -37, "Shrine", "the Shrine"), ("SWM_CH4_MapAltar", "Swamp_Chunk_4", 394.45, -39.38, "Swamp", "the Swamp"),
    ("WI_CH2_MapAltar", "Winery_Chunk_2", -405.39, 63.31, "Winery", "the Winery"), ("JY_CH3_MapAltar", "Junkyard_Chunk_1", 831.36, -54.28, "Junkyard", "the Junkyard"), ("PAL_CH3_MapAltar", "Palace_Chunk_3", -516.48, 155.96, "Palace", "the Palace"),
    ("IS_CH1_MapAltar_2", "CirceIsland_Chunk_1", -553.44, -141.64, "IslandW", "the western island"), ("IS_CH6_Get_MapAltar", "Island_Main_Chunk_3", 398.88, -166.6, "IslandM", "the main island"), ("IS3_CH3_MapAltar", "Island_East_Chunk_2", 637.44, -103.72, "IslandE", "the eastern island"))}
QUEST = ("plumes", "tablets", "globes")  # the names of these sets
# No pedestal asks for more Blood Orbs than this: the gates of Ruins 1 (7500 in the game) and of Circe (2000), and five globes (1000). Not the Flint Rock, see FLINT_PRICES.
ORB_LIMIT = 500
# The hidden chamber in Fylaki's room. In the game its door appears after the fourth graveyard fight; here after the four Enchanted Tiles, wherever they come from, and not before Fylaki is
# dead, because the same switch also turns off the camera of that fight. The charm in it is a place. [level files: PostAEZDoor, CharmReward]
TILES = tuple(f"quest_citadel_key_0{n}" for n in range(1, 5))
CHAMBER = {"flag": "SubQuest_Data_Graveyard_Encounter_Objective3_HasCompleted", "scene": "Citadel_Chunk_1", "at": (115.2, -257.5), "gives": (("flag", "unlock_charm_27_ghost", 1, "Mystical Elixir"),),
           "opens": "SubQuest_Data_Graveyard_Encounter_Objective2_HasStarted", "after": "Kill_AncientEvil"}
DOG = {"flag": "Wildlife_Dog", "mark": "EnemyTypesKilled/Wildlife_Dog", "scene": "Sparta_Chunk_1_Interiors", "gives": (("item", "loot_orb_red", 25, "Blood Orbs"),)}
# The altars of the bust, which the mod locks until the player has the bust [level files: the only thing to use within 9 units].
ALTARS = {"eyes": (-69.1, -8.38), "ears": (-191.04, 58.32), "mouth": (-275.32, -82.11), "lantern": (99.85, -190.52), "magnet": (-653.28, -152.4), "camera": (172.13, 9.97)}
# No flying away between the scene that opens the altar of the Eyes and using it: the altar stays shut when the area loads again.
# The story closes the way on foot itself. (flag that ends it, flag that starts it, the altar) [level files, seen in the game]
STAY = (("Altar_BustEyes", "Act1_River3_s020", (-69.1, -8.38)),)
STAY_TEXT = "Use the altar first: it would stay shut after flying away."
LOCKED = "This altar needs the Lycurgus Bust."
# These open something or belong to the story. They stay where they are until the logic knows them.
KEEP = re.compile(r"^(quest_|loot_boss_|MonumentKey|FoundryKey|BrokenShackle|SculptorTools|loot_currency)")


def load(build, reached):
    """{flag: {"scene", "at", "kind", "keys", "gives", "fixed"}}. "fixed": why it is not shuffled, or ""."""
    dump = os.path.join(HERE, "..", "research", "dump")
    rows, things = (json.load(open(os.path.join(dump, f"{name}_{build}.json"), encoding="utf-8")) for name in ("place_list", "things"))
    near = collections.defaultdict(list)  # flags of the objects that hide a thing once it is taken
    for t in things:
        for p in t["parts"]:
            if p["kind"] == "ToggleByUnlockCheck":
                near[t["scene"]].append(((t["under"] + "/" + t["object"]).strip("/"), [n for n, k in p["refs"] if k == "FlagData"]))
    use, found = collections.defaultdict(set), {}
    for r in rows:
        kind = next((k for k, pattern in KINDS if re.search(pattern, r["object"])), None)
        for g in r["gives"]:
            if r["part"] == "ContainerBehaviour" and g["kind"] == "RewardTable":  # a chest can share its table with a place
                use["table:" + g["id"]].add((r["scene"], *r["at"]))
            if r["part"] == "ContainerBehaviour" or g["by"] not in MODULES or not kind:
                continue
            key = MODULES[g["by"]] + ":" + g["id"]
            gives = [dict(h) for h in g["holds"] or ()] if "holds" in g else [{"kind": "item", "id": g["id"], "count": 1, "name": g["name"]}]
            flags = [f for f in r["flags"] if not re.match(r"XPL_|LoreEntry|Quest_|act\d", f, re.I) or kind == "Hair of Lion"]
            if not flags:  # a crate or container: the flag sits on the object around it
                path = (r["under"] + "/" + r["object"]).strip("/")
                while not flags and "/" in path:
                    flags = [f for own, names in near[r["scene"]] if own == path for f in names]; path = path.rsplit("/", 1)[0]
            use[key].add((r["scene"], *r["at"]))
            if not flags or not gives or r["scene"] not in reached:
                continue
            flag = next((f for f in flags if re.search(r"_Loot|_Get|Get_?\d|Acquired", f)), flags[0])
            place = found.setdefault(flag, {"scene": r["scene"], "at": r["at"], "kind": kind, "keys": [], "gives": gives, "active": r["active"], "fixed": ""})
            if place["gives"] != gives:
                place["fixed"] = "copies with different rewards"
            place["keys"].append((key, *r["at"]))
            place["active"] |= r["active"] or kind == "Gumball statue"  # its reward object is switched on when the statue opens
    for place in found.values():
        if any(KEEP.match(g["id"]) for g in place["gives"]):
            place["fixed"] = "key or story item"
        elif not place["active"]:
            place["fixed"] = "never switched on, as far as we know"
        place["keys"] = [a for n, a in enumerate(place["keys"]) if not any(a[0] == b[0] and math.dist(a[1:], b[1:]) < 1 for b in place["keys"][:n])]  # copies on one spot
        place["keys"] = sorted({key if len(use[key]) == 1 and not key.startswith("item:loot_") else f"{key}@{x},{y}" for key, x, y in place["keys"]})
    return found


def twins(build, reached, keys):
    """Keys of the other things in the levels that give the same reward as one of `keys`, which have a position."""
    spots = collections.defaultdict(list)
    for key in keys:
        name, _, at = key.partition("@"); spots[name].append([float(v) for v in at.split(",")] if at and at != "flag" else None)
    out = set()
    for r in json.load(open(os.path.join(HERE, "..", "research", "dump", f"place_list_{build}.json"), encoding="utf-8")):
        for g in r["gives"]:
            name = MODULES.get(g["by"], "") + ":" + g["id"]
            if r["part"] != "ContainerBehaviour" and name in spots and None not in spots[name] and min(math.dist(r["at"], s) for s in spots[name]) >= 1:
                out.add(f"{name}@{r['at'][0]},{r['at'][1]}")
    return sorted(out)


def main():
    import randomize
    found = load("1.01", randomize.areas(randomize.load("1.01")[1])); count = collections.Counter((p["kind"], p["fixed"]) for p in found.values())
    for flag, p in sorted(found.items(), key=lambda i: (i[1]["kind"], i[1]["scene"])):
        print(f"{p['kind']:<18} {p['scene']:<24} {flag:<46} {p['fixed'] and '(' + p['fixed'] + ') '}{', '.join(str(g['count']) + ' x ' + (g['name'] or g['id']) for g in p['gives'])}   {' '.join(p['keys'])}")
    for (kind, fixed), n in sorted(count.items()):
        print(n, kind, fixed)
    spots = collections.defaultdict(list)
    for flag, p in found.items():
        for key in p["keys"]:
            if "@" in key:
                name, at = key.split("@"); spots[name].append((*map(float, at.split(",")), flag))
    close = sorted((round(math.dist(a[:2], b[:2]), 1), a[2], b[2]) for v in spots.values() for i, a in enumerate(v) for b in v[:i] if a[2] != b[2])
    print(len(found), "places,", sum(not p["fixed"] for p in found.values()), "to shuffle. Closest with the same reward:", close[:8])


if __name__ == "__main__":
    main()
