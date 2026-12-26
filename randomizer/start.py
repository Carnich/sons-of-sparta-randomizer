"""Gets a run ready before the game starts: its seed, its saves and the tracker. The mod runs this when it is turned on in the
launcher (mod/src/sos_ap_mod.cpp); play.cmd does the same for its own folder.

    python start.py --folder SAVE_FOLDER --game GAME_FOLDER        options by environment: SOS_AP_NAME, SOS_AP_ORBS, SOS_AP_TRACKER=0

SOS_AP_NAME is the name of the seed. Empty: the seed that is there, or a random one the first time. Another name: the saves and the seed of
the run so far go to runs/<name>/, and that seed's own run comes back from there or is made new. Nothing is ever deleted. The last line of the output says
what happened, starting with READY, or why it did not work; then everything is as it was. The mod runs this in a window of its own, and the tracker goes on in the same
one: nothing of ours runs where the player cannot see and close it.
"""
import argparse, glob, os, re, subprocess, sys, time

import window

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ("seed.txt", "seed_spoiler.txt")
SLOTS = os.path.join("savedata", "1", "CUSA57767")


def seed_name(folder):
    try:
        with open(os.path.join(folder, "seed.txt"), encoding="ascii") as f: head = f.readline().rstrip("\n").split("\t")
    except FileNotFoundError: return ""
    if head[0] != "sos-seed" or len(head) < 4: raise SystemExit("seed.txt is not a seed file")
    return head[3]


def parts(folder):
    """What belongs to one run: the seed and the save slots 0 to 9. Slot 999 holds the settings of the game."""
    slots = [os.path.relpath(p, folder) for p in glob.glob(os.path.join(glob.escape(folder), SLOTS, "GOWSOSSAVE[0-9]*")) if re.match(r"GOWSOSSAVE\d(\.|$)", os.path.basename(p))]
    return [f for f in FILES if os.path.exists(os.path.join(folder, f))] + slots


def move(moves):
    """All of [(from, to)], or none."""
    done = []
    try:
        for a, b in moves:
            os.makedirs(os.path.dirname(b), exist_ok=True)
            if os.path.exists(b): raise FileExistsError(f"{b} is there already")
            os.rename(a, b); done.append((a, b))
    except OSError as error:
        for a, b in reversed(done): os.rename(b, a)
        raise SystemExit(f"the saves could not be moved: {error}")


def make(folder, name, orbs):
    """A new seed in a folder of its own, so that a failure changes nothing."""
    new = os.path.join(folder, "new"); os.makedirs(new, exist_ok=True)
    for f in FILES:
        if os.path.exists(os.path.join(new, f)): os.remove(os.path.join(new, f))
    command = [sys.executable, "-E", os.path.join(HERE, "randomize.py"), "--spoiler", "--orbs", str(orbs), "--out", os.path.join(new, "seed.txt")]
    run = subprocess.Popen(command + (["--seed", name] if name else []), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)  # in the same window
    window.say("Making the seed ", ""); text = ""
    while True:
        try: text = run.communicate(timeout=.5)[0]; break
        except subprocess.TimeoutExpired: window.say(".", "")
    window.say(" done" if not run.returncode else " failed")
    print(text)
    if run.returncode or not os.path.exists(os.path.join(new, "seed.txt")):
        raise SystemExit("no seed could be made: " + (text.strip().splitlines() or ["unknown"])[-1])
    return new


def set_orbs(folder, orbs):
    path = os.path.join(folder, "seed.txt")
    with open(path, encoding="ascii") as f: text = f.read()
    new = re.sub(r"(?m)^(orbs\t\*\t-\t)\d+$", rf"\g<1>{round(orbs * 100)}", text)
    if new != text:
        with open(path + ".tmp", "w", encoding="ascii", newline="\n") as f: f.write(new)
        os.replace(path + ".tmp", path)


def prepare(folder, name, orbs):
    if name and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,39}", name):
        raise SystemExit("the seed name can only have letters, digits, spaces, - and _ (40 at most)")
    now = seed_name(folder)
    if now and name.lower() in ("", now.lower()):  # Windows folders do not tell capitals apart
        set_orbs(folder, orbs); return f"seed {now}, as before"
    runs = os.path.join(folder, "runs"); old = parts(folder)
    aside = os.path.join(runs, now or time.strftime("without-seed-%Y-%m-%d-%H%M%S"))
    back = os.path.join(runs, name) if name else ""
    known = bool(back) and os.path.exists(os.path.join(back, "seed.txt"))
    source = back if known else make(folder, name, orbs)
    move([(os.path.join(folder, p), os.path.join(aside, p)) for p in old] + [(os.path.join(source, p), os.path.join(folder, p)) for p in parts(source)])
    set_orbs(folder, orbs)
    return f"seed {seed_name(folder)}, " + ("its saves are back" if known else "new") + (f"; the saves so far are in {aside}" if old else "")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--folder", required=True); ap.add_argument("--game")
    a = ap.parse_args(); folder = os.path.abspath(a.folder)
    os.makedirs(folder, exist_ok=True); window.title("Sons of Sparta Randomizer")
    done = prepare(folder, os.environ.get("SOS_AP_NAME", "").strip(), float(os.environ.get("SOS_AP_ORBS") or 1))
    print("READY " + done, flush=True); window.say(done[0].upper() + done[1:])  # the game goes on now
    if os.environ.get("SOS_AP_TRACKER") != "0":
        sys.stdout = sys.stderr = open(os.devnull, "w")  # the log belongs to the next start
        if a.game: os.environ["SOS_BIN"] = os.path.abspath(a.game)
        import tracker
        tracker.main(["--once", "--user", folder])


if __name__ == "__main__": main()
