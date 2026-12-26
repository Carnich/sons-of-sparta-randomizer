"""The colors of an area as the game shows them: the settings of Unity's color grading (URP), read from the level, as a color table.

Every level has a Volume with a profile. Used here: exposure, contrast, color filter, saturation, white balance, split toning,
shadows/midtones/highlights and lift/gamma/gain, with the formulas of URP 14 (LutBuilderLdr, ColorUtils). Vignette, bloom and
chromatic aberration belong to the screen, not to the place, and are left out. As in the game, the result goes through a table of
32 steps in linear light with 8 bits a color: that makes dark parts lighter than the formulas alone. Its black corner is not 0 but
1/255 in red and green (measured in 22 pictures of the game, also in levels without settings): black ground looks olive, not red.
"""
import re
import struct

import numpy as np
from PIL import Image, ImageFilter

LMS = np.array([[.390405, .549941, .00892632], [.0708416, .963172, .00135775], [.0231082, .128021, .936245]])
LUMA = np.array([.2126729, .7151522, .0721750])
FLOOR = np.array([1, 1, 0]) / 255  # the least that the table of the game holds
SCENES = re.compile("Cinematic|CineEvents")  # settings that only count during a cutscene
FIELDS = {  # component -> its fields after "active", each with a switch in front: (name, size)
    "ColorAdjustments": (("exposure", 1), ("contrast", 1), ("filter", 4), ("hue", 1), ("saturation", 1)), "WhiteBalance": (("temperature", 1), ("tint", 1)),
    "SplitToning": (("split_low", 4), ("split_high", 4), ("balance", 1)), "LiftGammaGain": (("lift", 4), ("gamma", 4), ("gain", 4)),
    "ShadowsMidtonesHighlights": (("shadows", 4), ("midtones", 4), ("highlights", 4), ("low0", 1), ("low1", 1), ("high0", 1), ("high1", 1))}


def text(raw, at=28):
    size = struct.unpack_from("<i", raw, at)[0]; return raw[at + 4:at + 4 + size].decode("latin1"), at + 4 + (size + 3) // 4 * 4


def volumes(files, level, places):
    """The volumes of a level that are switched on: (priority, settings by name, boxes or None for the whole level, width of the soft edge), the strongest last.
    A box counts while the camera is inside it."""
    asset = files.file(level); out = []; kind = lambda raw: files.scripts.get(struct.unpack_from("<q", raw, 20)[0], "")
    for o in asset.objects.values():
        if o.type.name != "MonoBehaviour":
            continue
        raw = o.get_raw_data()
        if not kind(raw).endswith("Rendering.Volume"):
            continue
        whole, order, soft = struct.unpack_from("<iff", raw, 32); file, path = struct.unpack_from("<iq", raw, 48); own = struct.unpack_from("<iq", raw, 0)[1]
        if not path or not raw[12] or not struct.unpack_from("<f", raw, 44)[0] or not places.world(places.transform(own))[2] or places.under(places.transform(own), SCENES):
            continue
        boxes = None
        if not whole:
            m = places.world(places.transform(own))[0]; boxes = []
            for part in places.object(own)["m_Component"]:
                c = asset.objects[(part["component"] if isinstance(part, dict) else part[1])["m_PathID"]]
                if c.type.name == "BoxCollider":
                    t = c.read_typetree(); x, y, w, h = t["m_Center"]["x"], t["m_Center"]["y"], t["m_Size"]["x"] / 2, t["m_Size"]["y"] / 2
                    p = m @ np.array([[x - w, x + w], [y - h, y + h], [1, 1]]); boxes.append((*p[:2].min(1), *p[:2].max(1)))
            if not boxes:
                continue
        values = profile(files, level, file, path, kind)
        if values:
            out.append((order, len(out), values, boxes, soft))
    return [q[2:] for q in sorted(out, key=lambda q: (q[0], q[1]))]


def profile(files, level, file, path, kind):
    name, profile = files.follow(level, {"m_FileID": file, "m_PathID": path}); out = {}
    if profile is None:
        return {}
    raw = profile.get_raw_data(); _, at = text(raw)
    for i in range(struct.unpack_from("<i", raw, at)[0]):
        file, path = struct.unpack_from("<iq", raw, at + 4 + 12 * i); _, part = files.follow(name, {"m_FileID": file, "m_PathID": path})
        if part is None:
            continue
        own = part.get_raw_data(); fields = FIELDS.get(kind(own).split(".")[-1]); _, p = text(own)
        if not fields or not struct.unpack_from("<i", own, p)[0]:
            continue
        p += 4
        for title, size in fields:
            if struct.unpack_from("<i", own, p)[0]:
                v = struct.unpack_from(f"<{size}f", own, p + 4); out[title] = v[0] if size == 1 else np.array(v)
            p += 4 + 4 * size
    return out


def linear(v):
    v = np.asarray(v, float); return np.where(v <= .04045, v / 12.92, ((np.maximum(v, 0) + .055) / 1.055) ** 2.4)


def screen(v):
    v = np.clip(v, 0, 1); return np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055)


def balance(temperature, tint):
    x = .31271 - temperature / 65 * (.1 if temperature < 0 else .05); y = 2.87 * x - 3 * x * x - .27509507 + tint / 65 * .05
    X, Z = x / y, (1 - x - y) / y
    return np.array([.949237, 1.03542, 1.08728]) / np.array([.7328 * X + .4296 - .1624 * Z, -.7036 * X + 1.6975 + .0061 * Z, .0030 * X + .0136 + .9834 * Z])


def smooth(a, b, v):
    t = np.clip((v - a) / max(b - a, 1e-6), 0, 1); return t * t * (3 - 2 * t)


def grade(c, s):
    """Colors (n, 3) from 0 to 1 in linear light, before and after."""
    c = np.asarray(c, float) * 2 ** s.get("exposure", 0)
    if "temperature" in s or "tint" in s:
        c = (c @ LMS.T * balance(s.get("temperature", 0), s.get("tint", 0))) @ np.linalg.inv(LMS).T
    if "contrast" in s:
        log = .244161 * np.log10(np.maximum(5.555556 * c + .047996, 1e-9)) + .386036; log = (log - .4135884) * (s["contrast"] / 100 + 1) + .4135884
        c = (10 ** ((log - .386036) / .244161) - .047996) / 5.555556
    c = np.maximum(c * s.get("filter", np.ones(4))[:3], 0)
    if "split_low" in s or "split_high" in s:
        g = c ** (1 / 2.2); half = np.full(3, .5); light = np.clip(np.clip(g, 0, 1) @ LUMA + s.get("balance", 0) / 100, 0, 1)[:, None]
        for v in (half + (s.get("split_low", half)[:3] - half) * (1 - light), half + (s.get("split_high", half)[:3] - half) * light):
            g = np.where(v < .5, 2 * g * v + g * g * (1 - 2 * v), np.sqrt(np.maximum(g, 0)) * (2 * v - 1) + 2 * g * (1 - v))
        c = np.maximum(g, 0) ** 2.2
    if any(k in s for k in ("shadows", "midtones", "highlights")):
        one = np.array([1, 1, 1, 0.]); parts = [np.maximum(linear(v[:3]) + v[3] * (1 if v[3] < 0 else 4), 0) for v in (s.get(k, one) for k in ("shadows", "midtones", "highlights"))]
        light = c @ LUMA; low = 1 - smooth(s.get("low0", 0), s.get("low1", .3), light); high = smooth(s.get("high0", .55), s.get("high1", 1), light)
        c = c * (parts[0] * low[:, None] + parts[1] * (1 - low - high)[:, None] + parts[2] * high[:, None])
    if any(k in s for k in ("lift", "gamma", "gain")):
        one = np.array([1, 1, 1, 0.]); lift, gamma, gain = (s.get(k, one) for k in ("lift", "gamma", "gain")); lift, w = linear(lift[:3]) * .15, lift[3]; lift = lift - lift @ LUMA + w
        g = linear(gamma[:3]) * .8; g = 1 / np.maximum(g - g @ LUMA + gamma[3] + 1, 1e-3); k = linear(gain[:3]) * .8; k = k - k @ LUMA + gain[3] + 1
        c = c * k + lift; c = np.sign(c) * np.abs(c) ** g
    if s.get("saturation"):
        light = (c @ LUMA)[:, None]; c = light + (c - light) * (s["saturation"] / 100 + 1)
    return np.clip(c, 0, 1)


def table(s, size=65, steps=32):
    """A filter for Image.filter."""
    grid = lambda v: np.stack(np.meshgrid(v, v, v, indexing="ij")[::-1], -1).reshape(-1, 3)  # red changes fastest
    game = np.round(grade(grid(np.linspace(0, 1, steps)), s) * 255).reshape(steps, steps, steps, 3) / 255
    game[:, 0, :, 1] += FLOOR[1]; game = np.maximum(game, FLOOR)
    at = linear(np.linspace(0, 1, size)) * (steps - 1); low = np.minimum(at.astype(int), steps - 2); share = at - low
    for axis in range(3):  # what lies between the steps
        k = share.reshape([-1 if n == axis else 1 for n in range(4)]); game = np.take(game, low, axis) * (1 - k) + np.take(game, low + 1, axis) * k
    return ImageFilter.Color3DLUT(size, screen(game).astype(np.float32).ravel().tolist(), target_mode="RGB", _copy_table=False)


def zone(boxes, soft, box, rooms, view, size):
    """Where a volume with boxes counts in a picture of the area inside box, as a picture of the given size: for each spot the camera stands as near to it as its room allows."""
    low = 4; w, h = (max(1, round((box[i + 2] - box[i]) * low)) for i in (0, 1)); xs, ys = box[0] + (np.arange(w) + .5) / low, box[3] - (np.arange(h) + .5) / low; share = np.zeros((h, w))
    for r in rooms:
        ends = [(a, b) if b > a else ((a + b) / 2,) * 2 for a, b in ((r[i] + view[i] / 2, r[i + 2] - view[i] / 2) for i in (0, 1))]; x, y = np.clip(xs, *ends[0]), np.clip(ys, *ends[1])
        for b in boxes:
            far = np.hypot(np.maximum(np.maximum(b[0] - x, x - b[2]), 0)[None, :], np.maximum(np.maximum(b[1] - y, y - b[3]), 0)[:, None]); now = np.clip(1 - far / soft, 0, 1) if soft > .01 else (far <= 0) * 1.
            share = np.where((xs[None, :] >= r[0]) & (xs[None, :] <= r[2]) & (ys[:, None] >= r[1]) & (ys[:, None] <= r[3]), np.maximum(share, now), share)
    return Image.fromarray((share * 255).astype(np.uint8)).resize(size, Image.BILINEAR)


def colored(picture, found, box, rooms, view):
    """A picture of an area, RGBA, in the colors of the game."""
    seen = picture.getchannel("A"); plain = picture.convert("RGB"); now, out = {}, plain.filter(table({}))
    for values, boxes, soft in found:
        if boxes is None:
            now = {**now, **values}; out = plain.filter(table(now)); continue
        where = zone(boxes, soft, box, rooms, view, picture.size)
        if where.getbbox():
            out = Image.composite(plain.filter(table({**now, **values})), out, where)
    out.putalpha(seen); return out
