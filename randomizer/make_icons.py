"""Cuts the icons of the tracker's pins from the player's own copy of the game, in a few seconds. The tracker starts it, in its own window, when they are not there yet.

    python make_icons.py --game GAME_FOLDER --out FILE        what went wrong: FILE.log
"""
import argparse, json, os, subprocess, sys

import window

HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.join(HERE, "..", "research", "tools"); BUILD = "1.01"


def start(game, out):
    """Called by the tracker. Returns the running program: it lives in the tracker's window and ends with it."""
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out + ".log", "wb") as log:
        return subprocess.Popen([sys.executable, "-E", os.path.abspath(__file__), "--game", game, "--out", out], stdin=subprocess.DEVNULL, stdout=log, stderr=log)


def find_media(game):
    for base in (("game", "prepared"), ("prepared",), ("..", "..", "..", "..", "game", "prepared")):  # a release; the app's own folder; our build folder
        path = os.path.abspath(os.path.join(game, *base, "CUSA57767-" + BUILD, "Media"))
        if os.path.isdir(path): return path
    raise SystemExit(f"The files of game version {BUILD} were not found in {game}")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--game", required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
    tell = lambda done, of: window.bar(done, of, "Cutting the map icons from your game")
    try:
        tell(0, 1); os.environ["SOS_MEDIA"] = find_media(a.game); sys.path.insert(0, TOOLS)
        from icons import icon_sheet
        sheet = icon_sheet(BUILD, tell)
        with open(a.out + ".part", "w", encoding="utf-8") as f: json.dump(sheet, f)
        os.replace(a.out + ".part", a.out)
    except (Exception, SystemExit) as e: window.say(f"\nThe icons could not be made: {e}. The tracker works without them."); raise


if __name__ == "__main__": main()
