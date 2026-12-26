"""The tracker of a seed: which places are left, which of them can be reached now, and on the map where they are.

    py -3.13 randomizer/tracker.py [--user user-rando] [--no-browser] [--once]        play.cmd starts it with the randomizer, tracker.cmd by hand; --once: not if its page is still open. --user: a folder next to the game, or a full path

Opens a page in the browser (http://127.0.0.1:47823, only this PC can see it) that follows the game by itself. It only reads: the seed file, the save, and the log of the running game
for what happened since the last save. What the player has comes from the places already paid, what can be reached from the logic (fill.py). It never says what a place holds before it is paid.
Needs research/dump/tracker_data.json (research/tools/tracker_data.py). Ends by itself half a minute after its last page was closed, or ten minutes after the last sign of one.
"""
import collections, ctypes, glob, http.server, json, os, random, re, sys, threading, time, urllib.parse, urllib.request, webbrowser
from ctypes import wintypes as wt

import fill, make_icons, report, window

HERE = os.path.dirname(os.path.abspath(__file__)); DUMP = os.path.join(HERE, "..", "research", "dump"); PORT = 47823
BIN = os.environ.get("SOS_BIN", os.path.join(HERE, "..", "port", "build", "cmake", "clang64", "bin"))
ICONS = os.path.join(BIN, "user", "randomizer-icons.json")  # cut from the player's own game (make_icons.py)
DONE, READY, INSIDE, SHUT = 0, 1, 2, 3  # grey, green, yellow, red
GIVEN = "sos_ap_given"
WORDS = {"seed", "with", "tool", "step", "chain", "start", "name", "lock", "stay", "open", "story", "begin", "ignore", "show", "hide", "pretend", "pull", "leave", "block", "shop", "price", "orbs", "skip", "calm", "altar",
         "seen", "keep", "place", "limit", "combine", "sos-seed"}  # the first word of the lines that are not a reward


def read_seed(path):
    """(name, {place: [(kind, id, count)]}, Counter of what he starts with, orbs)"""
    name, gives, start, orbs = "", collections.defaultdict(list), collections.Counter(), 1
    with open(path, encoding="ascii") as f:
        for line in f:
            row = line.rstrip("\n").split("\t")
            if row[0] == "sos-seed": name = row[3]
            elif row[0] == "start": start[row[2]] += 1
            elif row[0] == "orbs": orbs = int(row[3]) / 100
            elif row[0] not in WORDS and len(row) == 4: gives[row[0]].append((row[1], row[2], int(row[3])))
    return name, dict(gives), start, orbs


def read_save(path):
    """The places that the save says are paid. The file is a 12-byte header over UTF-32LE JSON; the header covers the first three characters (research/tools/save_diff.py)."""
    with open(path, "rb") as f: text = f.read()[12:].decode("utf-32-le", "ignore").rstrip("\0")
    for begin in ('{"v', '{"V'):
        try: flags = json.loads(json.JSONDecoder().raw_decode(begin + text)[0]["gameSaveDataV2ref"]["progressionFlagsJson"])["microFlags"]; break
        except json.JSONDecodeError: pass
    else: raise ValueError("not a readable save")
    return {name for key, row in zip(flags["keyData"], flags["valueData"]) if key == GIVEN for name in row["data"]}


class Entry(ctypes.Structure):  # PROCESSENTRY32W of Windows
    _fields_ = [("size", wt.DWORD), ("_1", wt.DWORD), ("pid", wt.DWORD), ("_2", ctypes.c_void_p), ("_3", wt.DWORD * 5), ("name", wt.WCHAR * 260)]


kernel = ctypes.WinDLL("kernel32"); kernel.CreateToolhelp32Snapshot.restype = wt.HANDLE
for f in (kernel.Process32FirstW, kernel.Process32NextW): f.argtypes = [wt.HANDLE, ctypes.POINTER(Entry)]
kernel.CloseHandle.argtypes = [wt.HANDLE]


def game_open():
    """Whether the game runs, from the list of programs of Windows (a few ms)."""
    e = Entry(size=ctypes.sizeof(Entry)); all_of_them = kernel.CreateToolhelp32Snapshot(2, 0)
    try:
        more = kernel.Process32FirstW(all_of_them, ctypes.byref(e))
        while more and e.name.lower() != "sons_of_sparta.exe": more = kernel.Process32NextW(all_of_them, ctypes.byref(e))
        return bool(more)
    finally: kernel.CloseHandle(all_of_them)


class Run:
    """The seed and what has been done in it so far."""
    def __init__(self, user):
        self.user, self.lock = user, threading.RLock(); self.logic = fill.Logic()
        with open(os.path.join(DUMP, "tracker_data.json"), encoding="utf-8") as f: self.data = json.load(f)
        self.seed_time = self.save_time = None; self.log, self.at, self.mine = None, 0, False
        self.saved, self.new, self.fresh, self.live = set(), set(), False, False  # paid according to the save, and since then; fresh: a new game, the save on disk is of an older one
        self.version, self.answer, self.paths = 0, None, {}
        self.home = {g: a for a, r in self.logic.areas.items() for way in r["ways"].values() for g in way if g in self.logic.needs}
        for boss, more in self.logic.also.items():
            for p in more: self.home.setdefault(p, self.home.get(boss))

    def look(self):
        """Reads what changed on disk."""
        changed = False; folder = os.path.join(BIN, self.user); path = os.path.join(folder, "seed.txt")
        stamp = os.path.getmtime(path) if os.path.exists(path) else None
        if stamp != self.seed_time:
            self.seed_time, changed = stamp, True
            self.name, self.gives, self.start, self.orbs = read_seed(path) if stamp else ("", {}, collections.Counter(), 1)
        saves = glob.glob(os.path.join(folder, "savedata", "1", "CUSA57767", "GOWSOSSAVE[0-9]", "GoW_SoS[0-9].dat"))
        last = max(saves, key=os.path.getmtime, default=None); stamp = last and (last, os.path.getmtime(last))
        if stamp != self.save_time:
            try: self.saved = read_save(last) if last else set(); self.save_time, changed = stamp, True
            except (OSError, ValueError, KeyError): pass  # being written: next time
        logs = glob.glob(os.path.join(BIN, "logs", "sons_of_sparta_*.log")); newest = max(logs, key=os.path.getctime, default=None) if logs else None
        if newest != self.log: self.log, self.at, self.mine, self.new, self.fresh, changed = newest, 0, False, set(), False, True
        if newest and os.path.getsize(newest) != self.at:
            with open(newest, "rb") as f: f.seek(self.at); new = f.read()
            new = new[:new.rfind(b"\n") + 1]; self.at += len(new)
            for line in new.decode("utf-8", "replace").splitlines(): changed |= self.hear(line)
        if game_open() != self.live: self.live, changed = not self.live, True
        return changed

    def hear(self, line):
        """One line of the game's log. Only of a game that plays this save."""
        if line.startswith("Save: profile "): self.mine = line.startswith(f"Save: profile {os.path.basename(self.user)},")
        if not self.mine: return False
        if line.startswith("Save: 'GOWSOSSAVE") and line.endswith("written") and "999" not in line: self.fresh = False; return True
        if "AP log: t=" not in line: return False
        if 'REMOVE_FLAG id="DDE_Rewarded"' in line: self.new, self.fresh = set(), False; return True  # a save was loaded: what was not saved is gone
        if " NEW_WORLD id=" in line: self.fresh = True; return True
        found = re.search(r'(?:MICRO_FLAG|SWAPPED|PAID_LATE) id="([^"]*)" more="([^"]*)"', line)
        if found and (found[2] == GIVEN or "MICRO_FLAG" not in line) and found[1] in self.gives: self.new.add(found[1]); return True
        return False

    def paid(self):
        """The save, and what came after it in the game that is open now. A game that was closed or crashed leaves only its save."""
        live = self.live and self.mine
        return ((set() if live and self.fresh else self.saved) | (self.new if live else set())) & set(self.gives)

    def has(self, paid):
        """What he has that opens something. Things that the seed leaves in the story count once their place is within reach."""
        have = collections.Counter({k: n for k, n in self.start.items() if k in fill.WORDS})
        for p in paid:
            for _, item, n in self.gives[p]:
                if item in fill.WORDS: have[item] += n
        return have

    def think(self):
        """Works out the whole answer for the page."""
        paid, logic = self.paid(), self.logic; have = self.has(paid); places_in, ways, *_ = logic.walk(fill.words(have)); rooms = {a for a, _ in ways}
        bars = have["loot_currency"] - sum(n for p, n in logic.bars.items() if p in paid)
        status = {}
        for p in self.gives:
            if p in paid: status[p] = DONE
            elif p.startswith("New_"): continue
            elif p in places_in and logic.bars.get(p, 0) <= bars: status[p] = READY
            else: status[p] = INSIDE if self.home.get(p) in rooms else SHUT
        name = lambda kind, item: self.data["things"].get(item, item)
        total, got = collections.Counter(), collections.Counter(); kinds = {}
        for p, gives in self.gives.items():
            for kind, item, n in gives:
                n = round(n * self.orbs) if item == "loot_orb_red" else n
                total[item] += n; got[item] += n if p in paid else 0; kinds[item] = "way" if item in fill.WORDS else "tool" if kind == "tool" else "gear" if item.startswith("unlock_") or kind == "flag" else "stuff"
        self.answer = {"seed": self.name, "status": status, "bars": bars, "playing": self.live and self.mine, "holds": {p: " + ".join(name(k, i) + (f" x{round(n * self.orbs) if i == 'loot_orb_red' else n}" if n > 1 else "") for k, i, n in self.gives[p]) for p in paid},
                       "things": sorted(([name("", i), got[i], n, kinds[i]] for i, n in total.items()), key=lambda r: r[0])}
        self.have, self.paths = have, {}; self.version = time.time_ns() // 1000

    def way_to(self, place):
        """Up to three smallest sets of things that would open this place, on top of what he has: [[name, ..], ..]."""
        with self.lock:
            if place in self.paths: return self.paths[place]
            most = collections.Counter(self.start)
            for gives in self.gives.values():
                for _, item, n in gives: most[item] += n
            most = collections.Counter({k: n for k, n in most.items() if k in fill.WORDS}); have, out, luck = self.have, [], random.Random(place)
            opens = lambda h: place in self.logic.walk(fill.words(h))[0]
            for _ in range(4 if opens(most) else 0):
                h, items = collections.Counter(most), [k for k in most if most[k] > have[k]]; luck.shuffle(items)
                for half in (items[:len(items) // 2], items[len(items) // 2:]):  # half of them at once first: fewer walks
                    less = h.copy(); less.update({k: have[k] - h[k] for k in half})
                    if opens(less): h = less
                for k in items:
                    top = h[k]
                    for n in range(have[k], top + 1):
                        h[k] = n
                        if n == top or opens(h): break
                need = sorted(f"{self.data['things'].get(k, k)}" + (f" ({h[k]} in all)" if h[k] > 1 else "") for k in items if h[k] > have[k])
                if need not in out: out.append(need)
            short = place in self.logic.bars and self.logic.bars[place] > self.answer["bars"]
            self.paths[place] = {"sets": sorted(out, key=len)[:3], "bars": self.logic.bars.get(place) if short else 0}
            return self.paths[place]


class Page(http.server.BaseHTTPRequestHandler):
    run, seen, left, maker = None, time.time(), False, None

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path); ask = urllib.parse.parse_qs(url.query); path = urllib.parse.unquote(url.path); run = Page.run
        if self.headers.get("Host", "").split(":")[0] not in ("127.0.0.1", "localhost"): return self.send_error(403)
        if path == "/follow":  # another run was started: only one of this copy of the game
            user = ask.get("user", [""])[0]; folder = os.path.realpath(os.path.join(BIN, user))
            if not folder.lower().startswith(os.path.realpath(BIN).lower() + os.sep) or not os.path.exists(os.path.join(folder, "seed.txt")): return self.send_error(404)
            if user != run.user: Page.run = Run(user); Page.run.version = run.version + 1
            return self.say(b"", "text/plain")
        if path == "/seen": return self.say(str(int(time.time() - Page.seen)).encode(), "text/plain")
        if path == "/bye": Page.seen, Page.left = time.time() - 90, True; return self.say(b"", "text/plain")  # the page was closed; one that is still open asks again within seconds
        Page.seen, Page.left = time.time(), False
        if path == "/":
            with open(os.path.join(HERE, "tracker.html"), "rb") as f: return self.say(f.read(), "text/html; charset=utf-8")
        if path == "/data": 
            icons = run.data.get("icons") or ["", []]
            try:
                if "icons" not in run.data:
                    with open(ICONS, encoding="utf-8") as f: icons = json.load(f)
            except (OSError, ValueError): pass  # still being cut: pins without a drawing
            return self.say(json.dumps(run.data | {"icons": icons}, separators=(",", ":")).encode(), "application/json")
        if path == "/icons": return self.say(json.dumps({"ready": os.path.exists(ICONS), "busy": bool(Page.maker and Page.maker.poll() is None)}).encode(), "application/json")
        if path == "/state":
            with run.lock:
                if run.look() or run.answer is None: run.think()
                same = ask.get("v") == [str(run.version)]; body = {"v": run.version} | ({} if same else run.answer)
            return self.say(json.dumps(body, separators=(",", ":")).encode(), "application/json")
        if path == "/way" and ask.get("place", [""])[0] in run.gives: return self.say(json.dumps(run.way_to(ask["place"][0])).encode(), "application/json")
        if re.fullmatch(r"/map/[\w.-]+\.webp", path):
            try:
                with open(os.path.join(DUMP, "map", path[5:]), "rb") as f: return self.say(f.read(), "image/webp", True)
            except OSError: pass
        self.send_error(404)

    def do_POST(self):
        # The extra header keeps other web pages out: a browser does not let them send it here.
        if self.headers.get("Host", "").split(":")[0] not in ("127.0.0.1", "localhost") or self.headers.get("X-Tracker") != "1": return self.send_error(403)
        note = self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 20000)).decode("utf-8", "replace"); Page.seen = time.time()
        try:
            if self.path == "/report": answer = {"file": report.make(BIN, os.path.join(BIN, Page.run.user), note)}
            else: return self.send_error(404)
        except Exception as e: answer = {"error": f"{type(e).__name__}: {e}"}
        self.say(json.dumps(answer).encode(), "application/json")

    def say(self, body, kind, keep=False):
        self.send_response(200); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "max-age=86400" if keep else "no-store"); self.end_headers()
        try: self.wfile.write(body)
        except OSError: pass

    def log_message(self, *_): pass


class Server(http.server.ThreadingHTTPServer):
    allow_reuse_address = False; daemon_threads = True  # on Windows a second one would take the port away from the first


def main(args=None):
    args = sys.argv[1:] if args is None else args; window.title("Sons of Sparta tracker"); user = args[args.index("--user") + 1] if "--user" in args else "user-rando"; port = int(args[args.index("--port") + 1]) if "--port" in args else PORT
    try: server = Server(("127.0.0.1", port), Page)
    except OSError: server = None  # it runs already: only show the page
    if server:
        Page.run = Run(user)
        if "icons" not in Page.run.data and not os.path.exists(ICONS):
            try: Page.maker = make_icons.start(BIN, ICONS)
            except OSError: pass  # the tracker works without them
        threading.Thread(target=server.serve_forever, daemon=True).start()
    else:
        try: urllib.request.urlopen(f"http://127.0.0.1:{port}/follow?user={urllib.parse.quote(user)}", timeout=5).read()
        except OSError: pass
    shown = False
    if not server and "--once" in args:
        try: shown = int(urllib.request.urlopen(f"http://127.0.0.1:{port}/seen", timeout=5).read()) < 70  # a page in the background asks only once a minute
        except (OSError, ValueError): pass
    if "--no-browser" not in args and not shown: webbrowser.open(f"http://127.0.0.1:{port}")
    if server: window.say(f"\nThe tracker is at http://127.0.0.1:{port}\nClose this window to stop it at any time. The game goes on without it.\nIt also stops by itself a little after you close its page.\n")
    while server and time.time() - Page.seen < (120 if Page.left else 600): time.sleep(5)


if __name__ == "__main__": main()
