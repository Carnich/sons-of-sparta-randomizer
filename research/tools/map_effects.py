"""Water, waterfalls and glows for render_levels.py: the shaders "AllIn1SpriteShader" and "2D Water" of the game, standing still at time 0.

The formulas come from the game's own compiled shaders, the settings from the materials. Left out: what only moves or blurs the picture
(waves, wind, scrolling, blur) and the mirror image of the room in the water, for which an even dark tone stands in.
"""
import numpy as np
from PIL import Image

LUMA = np.array([.299, .587, .114], np.float32)
MIRROR = .35  # brightness of what the water mirrors


def settings(files, name, material):
    """Numbers, colors, textures (Art, scale and offset) and switches of a material."""
    d = material.read_typetree(); s = d["m_SavedProperties"]; out = {k: v for k, v in s["m_Floats"]}; out |= {k: np.array([v[c] for c in "rgba"], np.float32) for k, v in s["m_Colors"]}
    out["textures"] = {k: (name, v["m_Texture"], v["m_Scale"]["x"], v["m_Scale"]["y"], v["m_Offset"]["x"], v["m_Offset"]["y"]) for k, v in s["m_TexEnvs"] if v["m_Texture"]["m_PathID"]}
    out["on"] = {k.removesuffix("_ON") for k in d["m_ValidKeywords"]}; return out


def sample(files, s, key, u, v):
    """A texture of the material at the points u x v (rows go up)."""
    if key not in s["textures"]:
        return np.ones((1, 1, 4), np.float32)
    name, ref, sx, sy, ox, oy = s["textures"][key]; art = files.texture(name, ref)
    if art is None:
        return np.ones((1, 1, 4), np.float32)
    if u.ndim == 1:
        return art.at(np.floor((v * sy + oy) * art.h).astype(int)[:, None], np.floor((u * sx + ox) * art.w).astype(int)[None, :]).astype(np.float32) / 255
    y, x = (v * sy + oy) * art.h - .5, (u * sx + ox) * art.w - .5; j, i = np.floor(y).astype(int), np.floor(x).astype(int); y, x = (y - j)[..., None].astype(np.float32), (x - i)[..., None].astype(np.float32)  # a point for each pixel: soft in between
    return ((art.at(j, i) * (1 - x) + art.at(j, i + 1) * x) * (1 - y) + (art.at(j + 1, i) * (1 - x) + art.at(j + 1, i + 1) * x) * y).astype(np.float32) / 255


def smooth(a, b, v):
    t = np.clip((v - a) / max(b - a, 1e-5), 0, 1); return t * t * (3 - 2 * t)


def effect(files, s, picture, color, span):
    """A sprite as AllIn1SpriteShader shows it. span: its place in its texture, (u0, v0, u1, v1)."""
    on, get = s["on"], lambda k, other=0.: s.get(k, other); a = np.asarray(picture.convert("RGBA")).astype(np.float32) / 255; h, w = a.shape[:2]
    own_u, own_v = (np.arange(w) + .5) / w, 1 - (np.arange(h) + .5) / h; u, v = (own_u, own_v) if "ATLAS" in on or span is None else (span[0] + own_u * (span[2] - span[0]), span[1] + own_v * (span[3] - span[1]))
    if "DISTORT" in on and min(w, h) > 8:  # bent by a noise, as it stands at time 0
        u, v = np.broadcast_to(u, (h, w)).astype(np.float32), np.broadcast_to(v[:, None], (h, w)).astype(np.float32); du, dv = (1, 1) if "ATLAS" in on or span is None else (span[2] - span[0], span[3] - span[1])
        bend = (sample(files, s, "_DistortTex", u, v)[..., 0] - .5) * .2 * get("_DistortAmount"); u, v = u + bend, v + bend
        x, y = np.clip((own_u[None, :] + bend / du) * w, 0, w - 1).astype(int), np.clip((1 - own_v[:, None] - bend / dv) * h, 0, h - 1).astype(int); a = a[y, x]
    c = a * np.array([color[k] for k in "rgba"], np.float32); first = c[..., 3].copy()
    if "GHOST" in on:
        light = c[..., :3] @ LUMA; ghost = np.dstack([c[..., :3] * (light + get("_GhostColorBoost"))[..., None], np.clip(light - get("_GhostTransparency"), 0, 1) * c[..., 3]]); c += (ghost - c) * get("_GhostBlend")
    if on & {"GRADIENT", "RADIALGRADIENT"}:
        low, low2, top, top2 = (s[f"_Grad{k}Col"] for k in ("BotLeft", "BotRight", "TopLeft", "TopRight"))
        if "GRADIENT2COL" in on:
            low2, top2 = low, top
        if "RADIALGRADIENT" in on:
            far = np.clip(np.hypot(own_u[None, :] - .5, own_v[:, None] - .5) * 2, 0, 1)[..., None]; g = top + (low - top) * far ** max(get("_GradBoostX", 1), .01)
        else:
            x, y = np.clip(own_u, 0, 1)[None, :, None] ** max(get("_GradBoostX", 1), .01), own_v[:, None, None] ** max(get("_GradBoostY", 1), .01); left, right = low + (top - low) * y, low2 + (top2 - low2) * y; g = left + (right - left) * x
        c = (c + (g - c) * get("_GradBlend")) * c[..., 3:]
    ramp = next((k for k in ("_ColorRampTexGradient", "_ColorRampTex") if k in s["textures"]), None)
    if "COLORRAMP" in on and ramp:
        name, ref = s["textures"][ramp][:2]; art = files.texture(name, ref)
        if art is not None:
            light = np.clip(c[..., :3] @ LUMA + get("_ColorRampLuminosity"), 0, 1); c[..., :3] += (art.at(np.zeros(light.shape, int), (light * (art.w - 1)).astype(int))[..., :3] / 255 - c[..., :3]) * get("_ColorRampBlend", 1)
    if "FADE" in on:
        n = sample(files, s, "_FadeTex", u, v)[..., 0]; much = get("_FadeAmount"); c[..., 3] *= smooth(much, much + get("_FadeBurnTransition", .01), n)
        edge = np.clip(smooth(much - get("_FadeBurnWidth"), much - get("_FadeBurnWidth") + .1, n) * much, 0, 1)[..., None]; burn = s.get("_FadeBurnColor", np.ones(4, np.float32)).copy(); burn[:3] *= get("_FadeBurnGlow")
        c = c + edge * sample(files, s, "_FadeBurnTex", u, v) * burn * (first * (1 - c[..., 3]))[..., None]
    if "OVERLAY" in on:
        o = sample(files, s, "_OverlayTex", u, v).copy(); tone = s.get("_OverlayColor", np.ones(4, np.float32)); o[..., :3] *= tone[:3] * get("_OverlayGlow", 1); much = get("_OverlayBlend", 1)
        if "OVERLAYMULT" in on:
            o[..., 3] *= tone[3]; c = c + (c * o - c) * much
        else:
            c[..., :3] += o[..., :3] * o[..., 3:] * tone[:3] * tone[3] * much
    if "GLOW" in on:
        shine = sample(files, s, "_GlowTex", u, v) if "GLOWTEX" in on else c; c[..., :3] = c[..., :3] * get("_GlowGlobal", 1) + shine[..., :3] * shine[..., 3:] * c[..., 3:] * get("_Glow") * s.get("_GlowColor", np.ones(4, np.float32))[:3]
    if "POSTERIZE" in on:
        steps, gamma = max(get("_PosterizeNumColors", 8), 1), max(get("_PosterizeGamma", 1), .01); c[..., :3] = (np.floor(np.abs(c[..., :3]) ** gamma * steps) / steps) ** (1 / gamma)
    c = c * s.get("_Color", np.ones(4, np.float32)); c[..., 3] *= get("_Alpha", 1)
    if "CLIPPING" in on:
        c[(own_v < get("_ClipUvDown")) | (own_v > 1 - get("_ClipUvUp"))] = 0; c[:, (own_u < get("_ClipUvLeft")) | (own_u > 1 - get("_ClipUvRight"))] = 0
    if "PREMULTIPLYALPHA" in on:
        c[..., :3] *= c[..., 3:]
    return Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype(np.uint8), "RGBA")


def factor(mode, source, under):
    """Unity's BlendMode, for colors from 0 to 1."""
    return {0: 0., 1: 1., 2: under, 3: source[..., :3], 4: 1 - under, 5: source[..., 3:], 6: 1 - source[..., :3], 7: 1., 8: 0., 10: 1 - source[..., 3:]}[mode]


def blend(source, under, modes):
    """RGB after a see-through piece was put on it. source: RGBA, both from 0 to 1."""
    return np.clip(source[..., :3] * factor(modes[0], source, under) + under * factor(modes[1], source, under), 0, 1)


def cells(x, y):
    """The game's value noise (Shader Graph "Simple Noise", one layer) at the points x by y: a number from 0 to 1 for each corner of a grid, blended in between."""
    def corner(i, j):
        i, j = (np.uint32(np.int64(np.floor(k)) & 0xffffffff) for k in (i, j)); j = np.uint32(1103515245) ^ j; t = j[:, None] * (i[None, :] + j[:, None])
        return ((((t >> np.uint32(5)) ^ t) * np.uint32(668265261)) >> np.uint32(8)).astype(np.float32) * np.float32(5.9604652e-08)
    with np.errstate(over="ignore"):
        a, b = x - np.floor(x), y - np.floor(y); a, b = (a * a * (3 - 2 * a)).astype(np.float32)[None, :], (b * b * (3 - 2 * b)).astype(np.float32)[:, None]
        low = corner(x, y) * (1 - a) + corner(x + 1, y) * a; return low * (1 - b) + (corner(x, y + 1) * (1 - a) + corner(x + 1, y + 1) * a) * b


def noise(x, y):
    return .125 * cells(x, y) + .25 * cells(x / 2, y / 2) + .5 * cells(x / 4, y / 4)


def fog(files, s, u, v, ratio, color):
    """A fog ("AreaFogs_SG") at the points u by v of its picture: RGBA from 0 to 1, before the picture's own alpha. ratio: height by width of the object."""
    tile, soft = s["_NoiseTilling"], s["_NoiseSmoothstep"]; x, y = 1000 * tile[0] * s["_NoiseScale"] * u, 1000 * tile[1] * s["_NoiseScale"] * v * ratio
    whole = noise(x, y); t = np.clip((whole - soft[0]) / ((soft[1] - soft[0]) or 1e-5), 0, 1); dense = .33 * (whole + noise(x / 2, y / 2) + noise(x / 4, y / 4))
    main = np.asarray(s.get("_MainColor", np.ones(4)))[:3]; main = np.where(main <= .0031308, main * 12.92, 1.055 * np.maximum(main, 1e-6) ** (1 / 2.4) - .055)
    c = dense[..., None] * main * np.array([color[k] for k in "rgb"]); light = c @ np.array([.299, .587, .144])
    if s.get("_SetHighContrast"):
        c = np.repeat(np.maximum(light, 0)[..., None], 3, 2) if s.get("_GrayScale") else np.asarray(s["_HighContrastColor"])[:3] * np.clip(light + .1, 0, 1)[..., None]
    mask = next((k for k in s["textures"] if k.startswith("_SampleTexture2D")), "")  # it is thick in the middle and ends softly
    return np.dstack([np.clip(c, 0, 1), np.clip(s["_Alpha"] * dense * t * t * (3 - 2 * t) * sample(files, s, mask, u, v)[..., 3], 0, 1)])


def water(files, s, x, y, up):
    """The color of water, RGBA from 0 to 1. x, y: world places of the columns and rows; up: how high each row lies in the water, 0 to 1."""
    size, get = s.get("_Wave_Size", .5), lambda k, other=0.: s.get(k, other); maps = {"textures": {f"n{i}": (*s["textures"][k][:2], 1, 1, 0, 0) for i in (1, 2, 3) if (k := f"_Wave_Heightmap_{i}") in s["textures"]}}
    n = lambda k: sample(files, maps, k, x * size, y * size)[..., 0]; mean = (n("n1") + n("n2")) / 2 if maps["textures"] else np.full((len(y), len(x)), .5, np.float32); third = n("n3") if "n3" in maps["textures"] else mean
    wave = np.clip(np.where(third <= .5, 2 * third * mean, 1 - 2 * (1 - third) * (1 - mean)), 0, 1); up = np.clip(up, 0, 1)[:, None]; edge = smooth(.95, 1, up); wave = np.floor(wave * 100) / 100
    foam = np.clip((wave + np.clip(np.where(edge <= .5, 2 * wave * edge, 1 - 2 * (1 - edge) * (1 - wave)), 0, 1)) / 2, 0, 1)[..., None]; deep, top, white = (s.get(k, np.zeros(4, np.float32)) for k in ("_Deep_Water_Color", "_Horizon_Water_Color", "_Foam_Color"))
    base = deep + (top - deep) * up[..., None]; c = base[..., :3] + (white[:3] - base[..., :3]) * foam; limit = get("_Sparkle_Threshold"); spark = np.clip(2 * smooth(limit, max(1, limit + .001), wave), 0, 1)[..., None]
    soft = 2 * c * MIRROR + c * c * (1 - 2 * MIRROR); c = c + white[:3] * spark + get("_Reflectivity") * (soft - c)
    return np.dstack([np.clip(c, 0, 1), np.broadcast_to(base[..., 3], c.shape[:2])])
