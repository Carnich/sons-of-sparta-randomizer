"""Puts our data into a package for others, checks it and zips it. mod/package.ps1 runs this:  py -3.13 bundle.py PACKAGE_FOLDER

What goes in is our own: the places with what they give, and the tracker's pins. The drawn map comes from package.ps1. No icons and no files of the game.
"""
import hashlib, json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
top = os.path.abspath(sys.argv[1]); mod = os.path.join(top, "mods", "randomizer"); scripts = os.path.join(mod, "randomizer"); python = os.path.join(mod, "python", "python.exe")


def run(*command): subprocess.run(command, check=True, cwd=work, stdout=subprocess.DEVNULL)


with tempfile.TemporaryDirectory() as work:
    run(sys.executable, "-E", os.path.join(HERE, "randomize.py"), "--seed", "pack", "--out", "pack.txt", "--pack", os.path.join(scripts, "seed_data.pickle"))
    with open(os.path.join(HERE, "..", "research", "dump", "tracker_data.json"), encoding="utf-8") as f: data = json.load(f)
    data.pop("icons")
    with open(os.path.join(mod, "research", "dump", "tracker_data.json"), "w", encoding="utf-8") as f: json.dump(data, f, separators=(",", ":"))
    print("Checking: the package makes the same seed as this PC")
    for name, program, folder in (("ours", sys.executable, HERE), ("theirs", python, scripts)):
        run(program, "-E", "-B", os.path.join(folder, "randomize.py"), "--seed", "check", "--orbs", "2", "--spoiler", "--out", name + ".txt")
    for end in (".txt", "_spoiler.txt"):
        with open(os.path.join(work, "ours" + end), "rb") as a, open(os.path.join(work, "theirs" + end), "rb") as b:
            if a.read() != b.read(): sys.exit(f"The package makes another seed than this PC ({end}). Nothing was zipped.")
    print("Checking: every script of the package starts")
    run(python, "-E", "-B", "-c", "import UnityPy, start, tracker, report, make_icons, icons")

print("Checking: no path with the Windows user name")
home = os.path.expanduser("~").lower(); words = [w.encode(e) for w in (home, home.replace("\\", "/")) for e in ("utf-8", "utf-16-le")]
found = []
for folder, _, files in os.walk(top):
    for name in files:
        with open(os.path.join(folder, name), "rb") as f: text = f.read().lower()
        if any(w in text for w in words): found.append(os.path.relpath(os.path.join(folder, name), top))
if found: sys.exit("These files hold the path of your Windows user: " + ", ".join(found) + ". Nothing was zipped.")

path = shutil.make_archive(top, "zip", os.path.dirname(top), os.path.basename(top))
with open(path, "rb") as f: print(f"\nReady: {path}\n{os.path.getsize(path) / 1e6:.0f} MB, SHA-256 {hashlib.file_digest(f, 'sha256').hexdigest()}")
