"""List the game's chests, and the exits between its areas, from the level files:  python level_objects.py [--build 1.01]

The level files carry no field layout, so the few components read here are decoded by hand from the class dump: a component
starts with its GameObject (12 bytes), enabled (4), script (12) and an empty name (4), then its own fields in order.
Writes research/dump/chests_<build>.json. Needs UnityPy: run it with research/.venv/Scripts/python.exe.
"""
import argparse, collections, json, os, struct, sys
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
GAME = os.environ.get("SOS_MEDIA", os.path.join(os.path.abspath(ROOT), "..", "port", "game", "prepared", "CUSA57767-{}", "Media"))  # SOS_MEDIA: another copy of the game (make_map.py)
FIELDS = 32  # where a component's own fields start


def scripts(media):
    import UnityPy
    env = UnityPy.load(os.path.join(media, "globalgamemanagers.assets"))
    out = {}
    for o in env.objects:
        if o.type.name == "MonoScript":
            d = o.read_typetree()
            out[o.path_id] = (d["m_Namespace"] + "." if d["m_Namespace"] else "") + d["m_ClassName"]
    return out


def scenes(media):
    import UnityPy
    env = UnityPy.load(os.path.join(media, "globalgamemanagers"))
    for o in env.objects:
        if o.type.name == "BuildSettings":
            return [s[:-6] for s in o.read_typetree()["scenes"]]  # with their folders


def local(t):
    """The place of a Transform in its parent. A RectTransform (texts, and some door handles) keeps it in the anchored position, and has 0, 0 in the other."""
    return t.get("m_AnchoredPosition") or t["m_LocalPosition"]


def pptr(raw, at):
    return struct.unpack_from("<iq", raw, at)


class Level:
    def __init__(self, media, index):
        import UnityPy
        self.load, self.media, self.cache = UnityPy.load, media, {}
        self.main = self.open(f"level{index}")

    def open(self, name):
        if name not in self.cache:
            path = os.path.join(self.media, name)
            self.cache[name] = list(self.load(path).files.values())[0] if os.path.exists(path) else None
        return self.cache[name]

    def target(self, ref):
        """(file, object) a reference of the level file points to."""
        file_id, path_id = ref
        if not path_id:
            return None, None
        name = "" if file_id == 0 else os.path.basename(self.main.externals[file_id - 1].path)
        asset = self.main if file_id == 0 else self.open(name)
        return name, asset.objects.get(path_id) if asset else None

    def asset_name(self, ref):
        """m_Name of a referenced ScriptableObject."""
        name, obj = self.target(ref)
        if obj is None:
            return None if not ref[1] else f"?{name}:{ref[1]}"
        raw = obj.get_raw_data()
        n = struct.unpack_from("<i", raw, 28)[0]
        return raw[32:32 + n].decode("utf-8", "replace")

    def object_name(self, ref):
        _, obj = self.target(ref)
        return obj.read_typetree()["m_Name"] if obj is not None else None

    def place(self, ref):
        """(world position ignoring rotation, whether it and its parents start active) of a GameObject.

        The root is left out: every level's root starts off and PropScripts.SceneActivator turns it on."""
        _, obj = self.target(ref)
        if obj is None:
            return None, None
        x = y = 0.0
        active = True
        while obj is not None:
            thing = obj.read_typetree()
            part = thing["m_Component"][0]
            t = self.main.objects[(part.get("component", part) if isinstance(part, dict) else part[1])["m_PathID"]].read_typetree()
            p = local(t); x = x * t["m_LocalScale"]["x"] + p["x"]; y = y * t["m_LocalScale"]["y"] + p["y"]
            father = t["m_Father"]["m_PathID"]
            active = active and (bool(thing["m_IsActive"]) or not father)
            obj = self.main.objects[self.main.objects[father].read_typetree()["m_GameObject"]["m_PathID"]] if father else None
        return [round(x, 2), round(y, 2)], active


def work(job):
    media, index, path, names = job
    scene = path.split("/")[-1]
    level, found, exits, counts = Level(media, index), [], [], collections.Counter()
    for o in level.main.objects.values():
        if o.type.name != "MonoBehaviour":
            continue
        raw = o.get_raw_data()
        name = names.get(struct.unpack_from("<q", raw, 20)[0], "?")
        counts[name] += 1
        kind = name.split(".")[-1]
        if kind == "WorldLoadTransition":
            n = struct.unpack_from("<i", raw, FIELDS)[0]
            at, active = level.place(pptr(raw, 0))
            exits.append({"from": scene, "to": raw[FIELDS + 4:FIELDS + 4 + n].decode(), "object": level.object_name(pptr(raw, 0)),
                          "at": at, "active": active})
        if kind not in ("ContainerBehaviour", "PitContainerBehaviour") or struct.unpack_from("<i", raw, 28)[0]:
            continue
        owner = pptr(raw, 0)
        reward, mechanism, _, flag = pptr(raw, FIELDS), struct.unpack_from("<i", raw, FIELDS + 12)[0], 0, pptr(raw, FIELDS + 24)
        at, active = level.place(owner)
        found.append({"scene": scene, "level": index, "path": path, "kind": kind, "object": level.object_name(owner), "flag": level.asset_name(flag),
                      "reward": level.asset_name(reward), "mechanism": mechanism, "at": at, "active": active})
    return scene, found, exits, dict(counts)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--build", default="1.01"); ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    media = GAME.format(a.build)
    names, order = scripts(media), scenes(media)
    jobs = [(media, i, s, names) for i, s in enumerate(order) if os.path.exists(os.path.join(media, f"level{i}"))]
    chests, exits, counts = [], [], {}
    with ProcessPoolExecutor(a.workers) as pool:
        for scene, found, out, count in pool.map(work, jobs):
            chests += found; exits += out; counts[scene] = count
    out = os.path.join(ROOT, "dump", f"chests_{a.build}.json")
    json.dump({"chests": chests, "exits": exits, "components": counts}, open(out, "w", encoding="utf-8"), indent=1)
    print(f"{len(jobs)} levels, {len(exits)} exits, {len(chests)} chests, {sum(1 for c in chests if c['flag'])} with a flag -> {out}")


if __name__ == "__main__":
    sys.exit(main())
