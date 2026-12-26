"""The icons of the map and the tracker, cut from the game's own files."""
import base64, io, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from level_objects import GAME  # noqa: E402
from PIL import Image  # noqa: E402
from render_levels import Files  # noqa: E402

ICONS = {  # icon of the page -> start of the name of the game's own sprite
    "chest": "Icon_Chest", "tile": "Resource_EnchantedTile", "star": "Icon_Star", "search": "Icon_MagnifyingGlass", "pine": "Resource_DivinePinecone", "fire": "MapIcons_Spritesheet(2048,1024)_4",
    "temple": "Icon_Temple", "map": "Resources_MapofChrysus", "key": "Resource_MonumentKey", "swords": "Icon_Ephors", "skull": "Icon_Skull", "sling": "Sling_PowerUp_Sunshot_Lvl1", "blade": "SwordPowerUpIcon_SlashOfTheHuntLevel1",
    "fall": "SwordPowerUpIcon_CrushOfTheMoonLevel1", "glaive": "SicklePowerUpIcon_RicochetStormLevel1", "flame": "Branch_PowerUp_ExplosiveFig_Lvl1", "spirit": "Resource_SpiritOrb", "eye": "Eye_Icon", "gear": "Icon_General",
    "question": "Icon_QuestionMark", "orb": "Resource_BloodOrb", "bust": "Icon_Bust", "sandal": "SandalPowerUpIcon_SpiritNavigationLevel1", "jug": "HealingJug_PowerUp_HealingJug_Lvl1", "olive": "Map_OliveTree",
    "gumball": "Map_Gumbal", "door": "MapIcons_Spritesheet(2048,1024)_8"}


def search(files):
    names = {}
    for file in sorted(os.listdir(files.media)):
        if file.startswith("sharedassets") and file.endswith(".assets") or file == "resources.assets":
            for o in files.file(file).objects.values():
                if o.type.name == "Sprite" and (title := o.peek_name() or ""):
                    for key, start in ICONS.items():
                        if key not in names and title.startswith(start) and not (start[-1].isdigit() and title[len(start):len(start) + 1].isdigit()):
                            names[key] = file, o.path_id
    assert not (missing := set(ICONS) - set(names)), missing
    return names


def places(files):
    """{icon: (file, object id)}: from icon_places.json when it fits this copy of the game; looking through all files takes longer."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon_places.json"), encoding="utf-8") as f: known = json.load(f)
        if set(known) == set(ICONS) and all((files.file(file).objects[at].peek_name() or "").startswith(ICONS[key]) for key, (file, at) in known.items()): return known
    except (OSError, ValueError, KeyError, AttributeError): pass
    return search(files)


def icon_sheet(build, tell=lambda done, of: None):
    """All icons in a row as one PNG in text form: white shapes, 64 pixels each, and their order."""
    files, out = Files(GAME.format(build)), Image.new("RGBA", (64 * (len(ICONS) + 1), 64))
    names = places(files)
    for n, key in enumerate(ICONS):
        tell(n + 1, len(ICONS) + 1)
        art = files.sprite(names[key][0], {"m_FileID": 0, "m_PathID": names[key][1]})[0].convert("RGBA")
        if key in ("fire", "door"):  # these come on a dark disc: keep the light shape
            light = art.convert("L").point(lambda v: max(0, min(255, (v - 90) * 2))); art = Image.merge("RGBA", [Image.new("L", art.size, 255)] * 3 + [light])
        art = art.crop(art.getchannel("A").getbbox()); size = [max(1, round(v * 60 / max(art.size))) for v in art.size]
        art = art.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA"); out.paste(art, (64 * n + (64 - size[0]) // 2, (64 - size[1]) // 2))
    tell(1, 1); file = io.BytesIO(); out.save(file, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(file.getvalue()).decode(), list(ICONS)
