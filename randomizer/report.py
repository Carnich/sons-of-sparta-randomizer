"""One file for reporting a problem: the note, the game's newest logs, the seed and the saves. Without the player's Windows name. Nothing is sent."""
import glob, json, os, platform, re, subprocess, time, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
MOST = 12_000_000  # of a log: its beginning and its end


def clean(data):
    """A text file without the name of the Windows user and of the PC."""
    text = data.decode("utf-8", "replace"); home = os.path.expanduser("~")
    for path in {home, home.replace("\\", "/"), home.replace("\\", "\\\\")}: text = re.sub(re.escape(path), "<home>", text, flags=re.I)
    for name in {os.path.basename(home), os.environ.get("USERNAME", ""), os.environ.get("COMPUTERNAME", "")}:
        if len(name) > 2: text = re.sub(r"(?<![A-Za-z0-9])" + re.escape(name) + r"(?![A-Za-z0-9])", "<name>", text, flags=re.I)
    return text.encode()


def read(path):
    with open(path, "rb") as f:
        size = os.path.getsize(path)
        if size <= MOST: return f.read()
        start = f.read(MOST // 4); f.seek(size - MOST * 3 // 4)
        return start + b"\n\n... left out ...\n\n" + f.read()


def make(game, folder, note):
    """Writes the file into the folder `reports` of the run, shows it in the Explorer and returns its path."""
    out = os.path.join(folder, "reports"); os.makedirs(out, exist_ok=True); path = os.path.join(out, time.strftime("report-%Y%m%d-%H%M%S.zip"))
    try:
        with open(os.path.join(HERE, "..", "version.txt"), encoding="utf-8") as f: version = f.read().strip()
    except OSError: version = "not a package"
    logs = sorted(glob.glob(os.path.join(glob.escape(game), "logs", "*.log")), key=os.path.getmtime)[-3:]
    texts = [p for name in ("seed.txt", "seed_spoiler.txt", "ap_errors.txt", "start_log.txt") if os.path.exists(p := os.path.join(folder, name))]
    texts += [p for p in (os.path.join(game, "user", "randomizer-icons.json.log"),) if os.path.exists(p)]
    saves = glob.glob(os.path.join(glob.escape(folder), "savedata", "1", "CUSA57767", "GOWSOSSAVE[0-9]", "GoW_SoS*.dat"))
    with zipfile.ZipFile(path + ".part", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("note.txt", clean(f"{note}\n\nRandomizer: {version}\nWindows: {platform.version()}\nTime: {time.strftime('%Y-%m-%d %H:%M')}\n".encode()))
        for p in logs: z.writestr("logs/" + os.path.basename(p), clean(read(p)))
        for p in texts: z.writestr(os.path.basename(p), clean(read(p)))
        for p in saves: z.write(p, "saves/" + os.path.basename(os.path.dirname(p)) + "/" + os.path.basename(p))
    os.replace(path + ".part", path)
    subprocess.Popen(f'explorer /select,"{os.path.abspath(path)}"')
    return os.path.abspath(path)
