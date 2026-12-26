"""Draw every area of the game as a picture:  python render_levels.py [--only River_Chunk_4 ...] [--out DIR]

Puts the baked tile meshes and the sprites of a level together the way the game does: draw order, the plane number of each pixel
(a stencil), lights, shadows, fogs, still effects and the color grading of the region (map_grading.py, map_effects.py). Particles
and what moves in front of the player are left out. Lights that add are drawn 4 times as strong as the formula says: measured in
8 game pictures, the reason is not known.
Backgrounds that follow the camera (parallax) stand as the camera sees them with Kratos on the ground of each opening (views_of).
Where the game never looks they go on mirrored or a little stretched. A piece that the game hides while the camera is in another
room is drawn only in its own rooms (Fence).
Spots that no rule covers are in the tables STAND, TOPS, WHOLE, BARE, GAPS and APART. The faults behind all this: map-faults.md.
Writes the pictures and <area>.json (their places in the world and the rooms) to research/dump/map/. The pictures are game art:
they stay on this PC.
Only rooms that exist for the player are drawn: those on the grid of the game's map (map_grid.py, run it first), and inner rooms
that a door or an exit leads to.
Run it with research/.venv/Scripts/python.exe. Needs numpy.
"""
import argparse, collections, json, math, os, re, struct, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import texture2ddecoder  # noqa: E402
from PIL import Image, ImageChops, ImageDraw, ImageFilter  # noqa: E402

import map_effects  # noqa: E402
import map_grading  # noqa: E402
from level_objects import GAME, ROOT, scenes, scripts  # noqa: E402

PPU = 100        # pixels of a world unit in the art
TABLES = os.path.join(ROOT, "dump", "atlas_tables.json")
CUT = 1024       # pixels, the size of the files the pictures are cut into
SHRINK = 2       # the pictures are this much smaller than the art
MIDDLE = 3       # and a second set is this much smaller again, for the map seen from further away
HIDDEN = ("Keystone/Particles", "Shader Graphs/FixedPixelDissolve",
          "Shader Graphs/2D Water Additive", "Shader Graphs/2D Water Multiply", "Shader Graphs/WaterCaustics", "Shader Graphs/ContainmentFields", "Shader Graphs/2D Foreground Waterfall", "Shader Graphs/MaskedWaterfall")  # starts of shader names
PLAIN = "Square", "WhiteSquare", "Circle"  # sprites of one color: a real color only with these shaders, otherwise a mask or a placeholder
COLORED = "Keystone/Sprites", "Keystone/Lights", "Keystone/Shadows", "Shader Graphs/2D Water ShaderGraph", "Shader Graphs/Fake 3D Water ShaderGraph", "AllIn1SpriteShader/AllIn1SpriteShader", "Shader Graphs/AreaFogs_SG"
VIEW = 12.4, 7.0  # width and height of the screen in world units (the camera has a size of 3.36 to 3.6)
LOW = 8           # pixels of a world unit in the masks of the views
PLANED = "Keystone/Sprites", "Shader Graphs/FoliageStencil_SG", "Keystone/Normal-Mapped Sprites", "Keystone/Foliage-Lit"  # shaders whose material names a plane
PLANES = {-6: 3, -5: 8, -4: 11, -3: 11, -2: 13, -1: 15}  # sorting layer -> plane, for what names none
NEAR = 11         # planes from here on are where Kratos walks; what moves with the camera lies behind them
BARRIER = re.compile("Contain|Barrier|Blocker|SurfaceField|TransitionLighting|LeverPrefab1_s030"); PASSING = re.compile("TempleTransitionArt|Mist_?Safe")  # the dark of a lever puzzle; light of a wall that only stands during a fight, and the red of the Vineyard that comes up on the way there; the harmless mist that comes after the poison
QUEUES = {"Keystone/Sprites": 2000, "Keystone/Lights": 1745, "Keystone/Shadows": 1745, "": 2000}  # shader -> render queue, for materials without one of their own
STAND = {"Mountain_Chunk_5": [(0, 86, None), (86, 96, 90.0), (96, 200, None)], "Citadel_Chunk_1": [(-300, -250, -254.7), (-250, 0, -228.9)], "Junkyard_Chunk_7": [(-60, -40, None), (-40, 0, -36.6)], "Citadel_Chunk_2": [(-300, -211, None), (-211, 0, -208.8)], "Forest_Chunk_8": [(0, 80.5, None), (80.5, 86, 84.5), (86, 200, 88.5)],
    "Forest_Chunk_11": [(0, 72.5, None), (72.5, 81, 77.4), (81, 200, 83.8)], "Mountain_Chunk_13": [(0, 165, None), (165, 172, 167.2), (172, 300, None)],
    # caves whose background is one screen, fixed to the camera: also from which x to which, and x of the camera
    "Sewer_Chunk_4": [(-200, -144, None), (-144, -134.4, -138.8, -300, -188.4, -193.5), (-144, -138, -140.5, -188.4, -180, -185.5), (-144, -138, -140.5, -180, 0, -176.5),
        (-138, -134.4, -134.8, -188.4, -184.5, -192), (-134.4, -131.5, -134.8, -300, -184.5, -192), (-131.5, 0, -128.4, -300, -184.5, -192),
        (-138, -131.5, -134.8, -184.5, 0, -176.5), (-131.5, 0, -128.4, -184.5, 0, -176.5)],
    "Sewer_Chunk_6": [(-300, -144, None)] + [(-144, 0, None, *x) for x in ((-400, -259, -265), (-259, 0, -253))],
    "Sewer_Chunk_8": [(-300, -144, None)] + [(-144, 0, None, *x) for x in ((-323, -311.5, -316.4), (-311.5, -302.5, -307), (-302.5, -291.8, -298), (-291.8, 0, None))] + [(-144, -139.1, -140.5, -400, -338, -346), (-139.1, -131.5, -134.8, -400, -338, -346), (-131.5, 0, -128.4, -400, -338, -346)]
    + [(*y, -338, -323, -330) for y in ((-144, -138, -140.5), (-138, -131.5, -134.8), (-131.5, 0, -128.4))]}  # areas where Kratos does not walk at the bottom of the open space (a lift, a ledge): from which height to which, height of the camera there
GAPS = {("River_Chunk_10", "BG_0.1"): (280, 764, 548, 820)}  # a hole in the art that the game never shows: layer -> its pixels, filled with what is above
TOPS = {("Forest_Chunk_8", "Vista 4", 104.2): "on", ("Forest_Chunk_8", "Vista 5", 104.6): "on", ("River_Chunk_4", "Circle", 20.4): "out", ("Forest_Chunk_11", "Trunk", 72.6): (196.1, 67.7, 198.7, 72.4), ("Winery_Chunk_7", "PRP_Winery_Vista(2048)_10", 47.1): "right"}  # (area, piece, where its top is): cut off straight just above what the game shows, so it goes on mirrored, upwards or to the right (or a part of it: left, low, right, top); or left out, a shadow on the bare sky
LINES = []
WIDER = []  # water made as wide as the view, for checking
HOLES = []  # narrow strips of a view beside a room border, for checking
HIGH = []  # skies stretched from the edge that the game shows, for checking
APART = {"Granary_Chunk_7"}  # two storeys of arches, one above the other, that are not one tall window
ONE = []  # windows put together, for checking
NARROW = []  # straight edges of columns, for checking
WHOLE = {("Granary_Chunk_2", "BG3")}  # sticks out a little into the next room, in the open: a silo that was cut in half
BARE = {"Temple_Apollo_Chunk_1": [(-123.4, 8.9, -108.0, 9.9)], "Port_Chunk_3": [(-399.48, -86.9, -399.34, -86.4), (-352.9, -96.85, -337.9, -95.9)], "Sparta_Chunk_1_Interiors": [(15.36, -30.24, 46.08, -28.8)], "Sparta_Chunk_2": [(89, -20.64, 92, -19.7)]}  # above the ceiling, where the game never looks: a strip of the sky outside
LIMIT = 150_000_000  # pixels of one tile layer in memory; a larger one is drawn in pieces
Image.MAX_IMAGE_PIXELS = None
BLOCK = {10: (8, "bc1"), 12: (16, "bc3"), 25: (16, "bc7")}  # Unity texture format -> bytes for each 4x4 block, decoder
CRUNCHED = {28: 10, 29: 12}
PIXEL = {1: 1, 3: 4, 4: 4, 5: 4}  # the PS4 keeps 24-bit color in 32 bits


class Art:
    """A texture. A diced one is stored as a heap of small squares and a table that says which square goes where:
    red and green are the square, bits 2-3 of blue go above red and bits 0-1 above green, 0x20 means used, and bits 6-7
    are the size of the squares: 8, 16 or 32 pixels."""

    def __init__(self, pixels, table=None):
        self.pixels, self.table = pixels, table
        self.h, self.w = pixels.shape[:2]
        if table is not None:
            self.dice = 8 << (int(table[0, 0, 2]) >> 6)
            self.h, self.w = table.shape[0] * self.dice, table.shape[1] * self.dice

    def at(self, y, x):
        """Colors at rows y and columns x: arrays of one shape, or one that numpy can stretch to it."""
        y, x = y % self.h, x % self.w
        if self.table is None:
            return self.pixels[y, x]
        d = self.dice; cell = self.table[y // d, x // d]
        red, green, blue = (cell[..., i].astype(int) for i in range(3))
        row, column = (green | (blue & 3) << 8) * d + y % d, (red | (blue & 12) << 6) * d + x % d
        out = self.pixels[row % self.pixels.shape[0], column % self.pixels.shape[1]]
        out[(cell[..., 2] & 0x20) == 0] = 0
        return out


class Files:
    """The asset files of the game, with textures and sprites kept once decoded."""

    def __init__(self, media):
        import UnityPy
        self.scripts = scripts(media)
        self.load, self.media, self.files, self.textures, self.sprites = UnityPy.load, media, {}, collections.OrderedDict(), {}
        self.named, self.looks, self.shaders, self.atlases, self.ways = {}, {}, {}, {}, {}
        self.spans, self.effects = {}, {}  # sprite -> its place in its texture; material -> its settings

    def file(self, name):
        if name not in self.files:
            path = os.path.join(self.media, name)
            self.files[name] = list(self.load(path).files.values())[0] if os.path.exists(path) else None
        return self.files[name]

    def follow(self, name, ref):
        """(file name, object) of a reference made in a file."""
        if not ref["m_PathID"]:
            return None, None
        if ref["m_FileID"]:
            name = os.path.basename(self.file(name).externals[ref["m_FileID"] - 1].path)
        asset = self.file(name)
        return name, asset.objects.get(ref["m_PathID"]) if asset else None

    def texture(self, name, ref):
        """The Art a reference points to, with row 0 at v = 0, or None."""
        name, obj = self.follow(name, ref)
        if obj is None or obj.type.name != "Texture2D":
            return None
        key = (name, obj.path_id)
        if key not in self.textures:
            pixels, table, title = self.decode(obj), None, obj.peek_name() or ""
            if pixels is not None and "DicedAtlas" in title:
                where = self.tables()[title.rsplit(" ", 1)[0] + " reference"]  # the pages of an atlas share one table
                table = self.decode(self.file(where[0]).objects[where[1]])
            self.textures[key] = Art(pixels, table) if pixels is not None else None
            while len(self.textures) > 20:
                self.textures.popitem(last=False)
        self.textures.move_to_end(key)
        return self.textures[key]

    def sheet(self, name, ref):
        """The texture that a sprite is cut from: some tile layers name only one of their sprites."""
        name, obj = self.follow(name, ref)
        if obj is None or obj.type.name != "Sprite":
            return None
        d = obj.read_typetree(); where, atlas = self.follow(name, d["m_SpriteAtlas"]); packed = self.packed(where, atlas).get(str(d["m_RenderDataKey"])) if atlas is not None else None
        return self.texture(where, packed["texture"]) if packed else self.texture(name, d["m_RD"]["texture"])

    def tables(self):
        """Name of each table -> (file name, object id). Looking through all files is slow, so it is done once and kept."""
        if not self.named:
            if not os.path.exists(TABLES):
                found = {}
                for name in sorted(os.listdir(self.media)):
                    if name.startswith("sharedassets") and name.endswith(".assets"):
                        for o in list(self.load(os.path.join(self.media, name)).files.values())[0].objects.values():
                            if o.type.name == "Texture2D" and (title := o.peek_name() or "").endswith(" reference"):
                                found[title] = name, o.path_id
                json.dump(found, open(TABLES, "w"))
            self.named = json.load(open(TABLES))
        return self.named

    def decode(self, obj):
        t = obj.read(); w, h, fmt, stream = t.m_Width, t.m_Height, int(t.m_TextureFormat), t.m_StreamData
        if stream.size:
            with open(os.path.join(self.media, os.path.basename(stream.path)), "rb") as f:
                f.seek(stream.offset); raw = f.read(stream.size)
        else:
            raw = bytes(t.image_data)
        if fmt in CRUNCHED:
            raw, fmt, tiled = texture2ddecoder.unpack_unity_crunch(raw), CRUNCHED[fmt], False
        else:
            tiled = True
        if fmt in BLOCK:
            size, kind = BLOCK[fmt]; bw, bh = (w + 3) // 4, (h + 3) // 4
        elif fmt in PIXEL:
            size, kind, bw, bh = PIXEL[fmt], None, w, h
        else:
            return None
        # Data is stored in tiles of 8x8 blocks (or pixels), in Morton order inside a tile.
        y, x = np.mgrid[0:bh, 0:bw]
        index = ((y // 8) * ((bw + 7) // 8) + x // 8) * 64 + sum(((x >> i & 1) << 2 * i) | ((y >> i & 1) << 2 * i + 1) for i in range(3))
        data = np.frombuffer(raw, np.uint8); data = data[:len(data) // size * size].reshape(-1, size)
        if not tiled:
            index = y * bw + x
        if index.max() >= len(data):
            return None
        data = data[index]
        if kind:
            out = np.frombuffer(getattr(texture2ddecoder, "decode_" + kind)(data.tobytes(), w, h), np.uint8).reshape(h, w, 4)[..., [2, 1, 0, 3]]
            if kind == "bc1":  # index 3 is see-through in blocks whose first color is not the larger one; the decoder ignores that
                words = data.reshape(bh, bw, 8)
                c0, c1 = (words[..., i].astype(int) | words[..., i + 1].astype(int) << 8 for i in (0, 2))
                pick = (words[..., 4:, None] >> np.array([0, 2, 4, 6]) & 3) == 3
                clear = (pick & (c0 <= c1)[..., None, None]).transpose(0, 2, 1, 3).reshape(bh * 4, bw * 4)[:h, :w]
                out[clear] = 0
            return out
        if size == 4:
            return data if fmt != 5 else data[..., [1, 2, 3, 0]]
        return np.dstack([np.full((h, w, 3), 255, np.uint8), data])

    def sprite(self, name, ref):
        """(RGBA picture with the top row first, x and y of its left bottom corner in units, pixels of a unit), or None."""
        name, obj = self.follow(name, ref)
        if obj is None or obj.type.name != "Sprite":
            return None
        key = (name, obj.path_id)
        if key not in self.sprites:
            self.sprites[key] = self.build(name, obj.read_typetree(), key)
        return self.sprites[key]

    def look(self, level, ref):
        """Whether to draw a material: 1, 0, or 2 for the foreground, of which only what stands still is drawn: the front of a bridge, ropes, frames of
        doors. What moves with the camera hides the way."""
        name, material = self.follow(level, ref)
        if material is None:
            return 0
        key = (name, material.path_id)
        if key not in self.looks:
            d = material.read_typetree(); where, shader = self.follow(name, d["m_Shader"])
            title = shader.read_typetree()["m_ParsedForm"]["m_Name"] if shader else ""; own = dict(d["m_SavedProperties"]["m_Floats"]); queue = d["m_CustomRenderQueue"]
            if queue < 0:
                queue = QUEUES.get(title, 3000)
            kind = "light" if title == "Keystone/Lights" else "shadow" if title == "Keystone/Shadows" else "sprite" if title in PLANED else "effect" if title.startswith("AllIn1") else "water" if "Water ShaderGraph" in title else "fog" if "AreaFogs" in title else "plain"; test = int(own.get("_StencilComp", 0)) if kind not in ("plain", "effect", "water", "fog") else 0
            self.ways[key] = kind, int(own.get("_Stencil", 0)) if test else None, test, queue, int(own.get("_SrcBlend", 1)), \
                (own.get("_Alpha_Clipping_Threshold", .1) if title.endswith("FoliageStencil_SG") and own.get("_DstBlend") == 0 else 4 if kind == "light" and own.get("_AdditiveBlending", 0) > .5 else (int(own.get("_MySrcMode", 5)), int(own.get("_MyDstMode", 10))) if kind == "effect" else key if kind in ("water", "fog") else None)
            if kind in ("effect", "water", "fog"):
                self.effects[key] = map_effects.settings(self, name, material)
            self.shaders[key] = title
            self.looks[key] = 0 if title.startswith(HIDDEN) or "VFX" in title or BARRIER.search(d["m_Name"]) else 2 if "Foreground" in d["m_Name"] else 1
        return self.looks[key]

    def way(self, level, ref):
        """How the game puts a material on the screen: (kind, plane or None, stencil test, render queue, how a light is added, alpha from which
        leaves are solid or strength of a light)."""
        name, material = self.follow(level, ref); return self.ways[name, material.path_id]

    def placeholder(self, level, t):
        """Whether a sprite is a plain shape that only its shader, or the developers, gave a meaning."""
        _, sprite = self.follow(level, t["m_Sprite"])
        name, material = self.follow(level, t["m_Materials"][0])
        return sprite is not None and (sprite.peek_name() or "") in PLAIN and self.shaders[name, material.path_id] not in COLORED

    def tiles(self, level, asset, parts, materials, first_part, part_count, windows=()):
        """The pictures of a baked tile layer: a list of what sprite() gives, one unless it is too large; then the parts of it in the windows. Layers can share one mesh, then each has its own parts of it."""
        mesh, textures = None, []
        for part in parts:
            c = asset.objects[(part["component"] if isinstance(part, dict) else part[1])["m_PathID"]]
            if c.type.name == "MeshFilter":
                _, mesh = self.follow(level, c.read_typetree()["m_Mesh"])
            elif c.type.name == "MonoBehaviour":
                raw = c.get_raw_data()
                if self.scripts.get(struct.unpack_from("<q", raw, 20)[0], "").endswith("BakedTilemapMaterialBinder"):
                    for n in range(struct.unpack_from("<i", raw, 32)[0]):  # sprite, main texture, reference texture
                        f, p = struct.unpack_from("<iq", raw, 36 + 36 * n + 12); g, q = struct.unpack_from("<iq", raw, 36 + 36 * n)
                        textures.append(self.texture(level, {"m_FileID": f, "m_PathID": p}) if p else self.sheet(level, {"m_FileID": g, "m_PathID": q}))
        if mesh is None or mesh.type.name != "Mesh":
            return None
        if not textures:
            for ref in materials:
                where, material = self.follow(level, ref)
                refs = dict(material.read_typetree()["m_SavedProperties"]["m_TexEnvs"]) if material else {}
                textures.append(self.texture(where, refs["_MainTex"]["m_Texture"]) if "_MainTex" in refs else None)
        d = mesh.read_typetree(); stream = d["m_StreamData"]
        if stream["size"]:  # a big mesh keeps its vertices in another file
            with open(os.path.join(self.media, os.path.basename(stream["path"])), "rb") as f:
                f.seek(stream["offset"]); d["m_VertexData"]["m_DataSize"] = f.read(stream["size"])
        pos, uv, tints = vertices(d["m_VertexData"])
        if pos is None or uv is None or not len(pos):
            return None
        mine = d["m_SubMeshes"][first_part:first_part + part_count] if part_count else d["m_SubMeshes"]
        used = [np.arange(s["firstVertex"], s["firstVertex"] + s["vertexCount"]) for s in mine]
        if not used or not sum(map(len, used)):
            return None
        kind = np.uint32 if d["m_IndexFormat"] else np.uint16
        index = np.frombuffer(bytes(d["m_IndexBuffer"]), kind).astype(int)
        box = pos[np.concatenate(used)]; lo, hi = box.min(0), box.max(0)
        width, height = (max(1, int(round(v))) for v in (hi - lo) * PPU)
        if width * height > LIMIT:
            todo, out = [(max(lo[0], w[0]), max(lo[1], w[1]), min(hi[0], w[2]), min(hi[1], w[3])) for w in windows], []
            while todo:
                w = todo.pop(); wide, high = w[2] - w[0], w[3] - w[1]
                if wide <= 0 or high <= 0:
                    continue
                if wide * high * PPU ** 2 > LIMIT / 2:
                    half = w[0] + wide / 2, w[1] + high / 2
                    todo += [(w[0], w[1], half[0], w[3]), (half[0], w[1], w[2], w[3])] if wide > high else [(w[0], w[1], w[2], half[1]), (w[0], half[1], w[2], w[3])]
                else:
                    out.append(self.mesh(mine, index, kind, textures, pos, uv, tints, np.array(w[:2]), int(round(wide * PPU)), int(round(high * PPU))))
            return out
        return [self.mesh(mine, index, kind, textures, pos, uv, tints, lo, width, height)]

    @staticmethod
    def mesh(mine, index, kind, textures, pos, uv, tints, lo, width, height):
        canvas = np.zeros((height, width, 4), np.uint8)
        for n, s in enumerate(mine):
            first = s["firstByte"] // kind().itemsize
            faces = index[first:first + s["indexCount"]].reshape(-1, 3) + s["baseVertex"]
            tex = textures[n] if n < len(textures) else None
            if tex is not None and len(faces):
                a, b = s["firstVertex"], s["firstVertex"] + s["vertexCount"]
                shades = tints[faces[:, 0]] if tints is not None else np.full((1, 4), 255, np.uint8)
                for shade in np.unique(shades, axis=0):  # a tile layer has a color of its own, mostly one
                    fill(canvas, tex, pos[a:b], uv[a:b], (faces if len(shades) == 1 else faces[(shades == shade).all(1)]) - a, lo, PPU, False, shade)
        whole(canvas)
        return Image.fromarray(canvas[::-1].copy()), lo[0], lo[1], PPU

    def packed(self, name, atlas):
        key = (name, atlas.path_id)
        if key not in self.atlases:
            self.atlases[key] = {str(k): v for k, v in atlas.read_typetree()["m_RenderDataMap"]}
        return self.atlases[key]

    def build(self, name, d, key):
        rd = d["m_RD"]; ppu = d["m_PixelsToUnits"]; packed = None
        where, atlas = self.follow(name, d["m_SpriteAtlas"])
        if atlas is not None:  # packed with others: the atlas knows the texture and the place in it
            packed = self.packed(where, atlas).get(str(d["m_RenderDataKey"]))
        tex = self.texture(where, packed["texture"]) if packed else self.texture(name, rd["texture"])
        if tex is None:
            return None
        pos, uv, _ = vertices(rd["m_VertexData"])
        if pos is None or uv is None or not len(pos):
            return None
        if packed or not uv.any():  # the places in the texture are left to the engine
            k, h, w = (packed or rd)["uvTransform"], tex.h, tex.w
            uv = (pos * (k["x"], k["z"]) + (k["y"], k["w"])) / (w, h)
        faces = np.frombuffer(bytes(rd["m_IndexBuffer"]), np.uint16).reshape(-1, 3).astype(int)
        ends = np.c_[np.stack([pos.min(0), pos.max(0)]), [1, 1]] @ np.linalg.lstsq(np.c_[pos, np.ones(len(pos))], uv, rcond=None)[0]; self.spans[key] = (*ends[0], *ends[1])
        return paint(tex, pos, uv, faces, ppu)


def vertices(data):
    """(x, y), (u, v) and color of each vertex."""
    n, raw, channels = data["m_VertexCount"], bytes(data["m_DataSize"]), data["m_Channels"]
    size = {0: 4, 1: 2, 2: 1, 3: 1, 4: 2, 5: 2, 6: 1, 7: 1, 8: 2, 9: 2, 10: 4, 11: 4}
    strides = collections.Counter()
    for c in channels:
        if c["dimension"] & 15:
            strides[c["stream"]] = max(strides[c["stream"]], c["offset"] + size[c["format"]] * (c["dimension"] & 15))
    start, at = {}, 0
    for s in sorted(strides):
        strides[s] = strides[s] + 3 & ~3; start[s] = at; at = at + strides[s] * n + 15 & ~15

    def read(channel):
        c = channels[channel] if channel < len(channels) else None
        if not c or not c["dimension"] & 15 or c["format"] not in (0, 1):
            return None
        kind = np.dtype([("v", "<f4" if c["format"] == 0 else "<f2", (c["dimension"] & 15,))])
        rows = np.ndarray((n,), kind, raw, start[c["stream"]] + c["offset"], (strides[c["stream"]],))
        return rows["v"][:, :2].astype(float)
    c = channels[3] if len(channels) > 3 else None; tints = None  # the colors of the vertices, only when they change something
    if c and c["dimension"] & 15 == 4 and c["format"] == 2:
        rows = np.ndarray((n,), np.dtype([("v", "u1", (4,))]), raw, start[c["stream"]] + c["offset"], (strides[c["stream"]],))["v"]; tints = None if (rows == 255).all() else rows.copy()
    return read(0), read(4), tints


PATCHED = []  # holes filled in tiles of one color, for checking
TRIMMED = []  # layers with tiles that are not squares, for checking: how many triangles


def whole(canvas):
    """Fills holes of exactly 16 x 16 pixels in the middle of solid art: in some textures a tile of one color points to a square that is only partly filled. The game never shows such a tile."""
    there = np.pad((canvas[::4, ::4, 3] > 40).astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    if min(there.shape) < 8:
        return
    count = lambda k: there[k:, k:] - there[:-k, k:] - there[k:, :-k] + there[:-k, :-k]
    ring = count(6); inner = count(4)[1:1 + ring.shape[0], 1:1 + ring.shape[1]]
    for y, x in np.argwhere((ring == 20) & (inner == 0)) * 4:
        spot = canvas[y + 1:y + 21, x + 1:x + 21]; np.copyto(spot, canvas[y + 1:y + 21, x:x + 1], where=spot[..., 3:] <= 40); PATCHED.append(1)


def is_square(p):
    a, b = p.min(0), p.max(0); near = 1e-3 * max(*(b - a), 1e-6)
    return all(np.abs(p - c).sum(1).min() < near for c in (a, b, (a[0], b[1]), (b[0], a[1])))


def boxes_of(pos, uv, faces):
    """The corners of each square of two faces and their places in the texture. Tiles that are trimmed to the shape of what is on them come as single triangles."""
    if len(faces) % 2 == 0 and len(pos) == len(faces) * 2:
        ids = np.sort(np.stack([faces[::2], faces[1::2]], 1).reshape(len(faces) // 2, 6), 1)
        first = ids[:, :1]
        if (ids - first <= 3).all():
            p, m = pos[first + np.arange(4)], uv[first + np.arange(4)]
            for n, (q, v) in enumerate(zip(p, m)):
                if is_square(q):
                    yield q, v
                else:
                    for ids in faces[2 * n:2 * n + 2]:
                        yield pos[ids], uv[ids]
            return
    n = 0
    while n < len(faces):
        ids = faces[n]
        if n + 1 < len(faces) and len(set(ids) & set(faces[n + 1])) == 2 and is_square(pos[two := np.unique(np.concatenate([ids, faces[n + 1]]))]):
            ids = two; n += 1
        n += 1
        yield pos[ids], uv[ids]


def paint(tex, pos, uv, faces, ppu):
    h, w = tex.h, tex.w
    lo, hi = pos.min(0), pos.max(0)
    width, height = (max(1, int(round(v))) for v in (hi - lo) * ppu)
    if width * height > 90_000_000:
        return None
    canvas = np.zeros((height, width, 4), np.uint8)
    fill(canvas, tex, pos, uv, faces, lo, ppu, True)
    return Image.fromarray(canvas[::-1].copy()), lo[0], lo[1], ppu


def fill(canvas, tex, pos, uv, faces, lo, ppu, whole, shade=None):
    h, w = tex.h, tex.w; height, width = canvas.shape[:2]; low, high = pos.min(0), pos.max(0)
    # one mapping for the whole shape: cut the box out; the empty rest of it is transparent in the texture
    flat = np.c_[pos, np.ones(len(pos))]
    fit = np.linalg.lstsq(flat, uv, rcond=None)[0]
    straight = whole and len(pos) > 2 and np.abs(flat @ fit - uv).max() < 0.6 / max(w, h)
    three = 0
    for p, t in [(np.array([low, high, [low[0], high[1]], [high[0], low[1]]]), None)] if straight else boxes_of(pos, uv, faces):
        a, b = p.min(0), p.max(0)
        c0, r0 = np.round((a - lo) * ppu).astype(int); c1, r1 = np.round((b - lo) * ppu).astype(int)
        if c1 <= max(c0, 0) or r1 <= max(r0, 0) or c0 >= width or r0 >= height:
            continue
        if t is None:
            du, dv, o = fit
        elif len(p) == 3:
            sides = np.c_[p, np.ones(3)]
            if abs(np.linalg.det(sides)) < 1e-9:
                continue
            du, dv, o = np.linalg.solve(sides, t); three += 1
        else:  # u, v at the left bottom corner and how they change along x and along y
            near = lambda x, y: t[np.abs(p - (x, y)).sum(1).argmin()]
            base = near(a[0], a[1]); du = (near(b[0], a[1]) - base) / (b[0] - a[0]); dv = (near(a[0], b[1]) - base) / (b[1] - a[1])
            o = base - du * a[0] - dv * a[1]
        x = a[0] + (np.arange(c1 - c0) + .5) * (b[0] - a[0]) / (c1 - c0); y = a[1] + (np.arange(r1 - r0) + .5) * (b[1] - a[1]) / (r1 - r0)
        if abs(du[1]) < 1e-9 and abs(dv[0]) < 1e-9:
            part = tex.at(((y * dv[1] + o[1]) * h).astype(int)[:, None], ((x * du[0] + o[0]) * w).astype(int)[None, :])
        else:
            u = x[None, :] * du[0] + y[:, None] * dv[0] + o[0]; v = x[None, :] * du[1] + y[:, None] * dv[1] + o[1]
            part = tex.at((v * h).astype(int), (u * w).astype(int))
        part = np.broadcast_to(part, (r1 - r0, c1 - c0, 4))[max(0, -r0):height - r0, max(0, -c0):width - c0]
        if len(p) == 3 and t is not None:  # only what lies inside the triangle
            inside = np.linalg.inv(sides); share = x[None, :, None] * inside[0] + y[:, None, None] * inside[1] + inside[2]
            part = np.where((share > -1e-4).all(2)[max(0, -r0):height - r0, max(0, -c0):width - c0, None], part, 0)
        if shade is not None and shade.min() < 255:
            part = (part.astype(np.uint16) * shade // 255).astype(np.uint8)
        target = canvas[max(r0, 0):r1, max(c0, 0):c1]
        np.copyto(target, part, where=part[..., 3:] >= target[..., 3:])
    if three:
        TRIMMED.append(three)


class Places:
    """World matrix (2x3) and visibility of the objects of a level."""

    def __init__(self, asset):
        self.objects, self.done, self.of = asset.objects, {}, {}
        self.game = {}; self.groups = None; self.inside = {}

    def object(self, path_id):
        if path_id not in self.game:
            self.game[path_id] = self.objects[path_id].read_typetree()
        return self.game[path_id]

    def transform(self, game_object):
        part = self.object(game_object)["m_Component"][0]
        return (part["component"] if isinstance(part, dict) else part[1])["m_PathID"]

    def sorted(self, path_id):
        """The sorting groups above an object, the innermost first: (layer, order, -z). A group is drawn as one thing."""
        if self.groups is None:
            self.groups = {}
            for o in self.objects.values():
                if o.type.name == "SortingGroup":
                    t = o.read_typetree()
                    if t.get("m_Enabled", 1):
                        self.groups[t["m_GameObject"]["m_PathID"]] = t["m_SortingLayer"], t["m_SortingOrder"]
        if not path_id or not self.groups:
            return []
        if path_id not in self.inside:
            d = self.objects[path_id].read_typetree(); own = d["m_GameObject"]["m_PathID"]
            self.inside[path_id] = ([(*self.groups[own], -self.world(path_id)[1])] if own in self.groups else []) + self.sorted(d["m_Father"]["m_PathID"])
        return self.inside[path_id]

    def under(self, path_id, pattern):
        """Whether an object or something it hangs on has a name with a pattern."""
        while path_id:
            d = self.objects[path_id].read_typetree(); path_id = d["m_Father"]["m_PathID"]
            if pattern.search(self.object(d["m_GameObject"]["m_PathID"])["m_Name"]):
                return True
        return False

    def world(self, path_id):
        """(matrix, depth z, visible) of a transform. A level's root starts switched off and is left out."""
        if path_id not in self.done:
            t = self.objects[path_id].read_typetree()
            q, p, s = t["m_LocalRotation"], t["m_LocalPosition"], t["m_LocalScale"]
            if "m_AnchoredPosition" in t:  # a text-like object keeps its place in another field, counted from the parent's box, if it has one
                p = dict(t["m_AnchoredPosition"], z=p["z"]); above = self.objects[t["m_Father"]["m_PathID"]].read_typetree() if t["m_Father"]["m_PathID"] else {}
                if "m_AnchoredPosition" in above:
                    for k in "xy":
                        p[k] += above["m_SizeDelta"][k] * (t["m_AnchorMin"][k] + (t["m_AnchorMax"][k] - t["m_AnchorMin"][k]) * t["m_Pivot"][k] - above["m_Pivot"][k])
            # x and y axes of the rotation, seen from the front
            xx, xy = 1 - 2 * (q["y"] ** 2 + q["z"] ** 2), 2 * (q["x"] * q["y"] + q["z"] * q["w"])
            yx, yy = 2 * (q["x"] * q["y"] - q["z"] * q["w"]), 1 - 2 * (q["x"] ** 2 + q["z"] ** 2)
            m = np.array([[xx * s["x"], yx * s["y"], p["x"]], [xy * s["x"], yy * s["y"], p["y"]], [0, 0, 1]])
            z, father, seen = p["z"], t["m_Father"]["m_PathID"], True
            if father:
                up, uz, useen = self.world(father)
                m, z, seen = up @ m, z + uz, useen and bool(self.object(t["m_GameObject"]["m_PathID"])["m_IsActive"])
            self.done[path_id] = m, z, seen
        return self.done[path_id]


def tint(picture, color):
    c = [color[k] for k in "rgba"]
    if min(c) > .995:
        return picture
    a = np.asarray(picture).astype(np.float32) * np.clip(np.array(c, np.float32), 0, 1)
    return Image.fromarray(a.astype(np.uint8))


def sky(files, level, asset, places, pieces):
    """The color behind everything: the upper part of the area's sky art, or else its fog, mixed with slate."""
    total, size = np.zeros(3), 0
    for (art, _, _, ppu), color, m, t, key, _ in pieces:
        area = abs(m[0, 0] * m[1, 1]) * art.width * art.height / ppu ** 2
        if key[0] <= -6 and area > 60 and t["way"][0] == "sprite":
            a = np.asarray(art.crop((0, 0, art.width, max(1, art.height // 4))).convert("RGBa").resize((24, 8)).convert("RGBA")).reshape(-1, 4) / 255; a = a[a[:, 3] > .9]
            if len(a) > 60:
                total += a[:, :3].mean(0) * [color[k] for k in "rgb"] * area; size += area
    if size:
        return tuple(int(255 * v) for v in np.clip(total / size * .72 + np.array([.29, .33, .41]) * .14, 0, .8))
    total, size = np.zeros(3), 0
    for o in asset.objects.values():
        if o.type.name == "SpriteRenderer":
            t = o.read_typetree(); m, _, seen = places.world(places.transform(t["m_GameObject"]["m_PathID"]))
            if seen and t["m_Enabled"] and t["m_Materials"] and files.look(level, t["m_Materials"][0]) is not None:
                name, material = files.follow(level, t["m_Materials"][0])
                if material and "AreaFogs" in files.shaders.get((name, material.path_id), ""):
                    area = min(abs(m[0, 0] * m[1, 1]), 5000) * t["m_Color"]["a"]
                    total += np.array([t["m_Color"][k] for k in "rgb"]) * area; size += area
    slate = np.array([.29, .33, .41])
    return tuple(int(255 * v) for v in np.clip((total / size) * .35 + slate * .65 if size else slate, 0, .62))


def resized(made, sprite, t):
    """A sprite that the level repeats or stretches to a size of its own."""
    art, px, py, ppu = made; wide, high = (int(round(t["m_Size"][k] * ppu)) for k in "xy"); w, h = art.size
    if wide < 1 or high < 1 or wide * high > 60_000_000 or (wide, high) == (w, h):
        return made
    if t["m_DrawMode"] == 2:
        out = Image.new("RGBA", (wide, high))
        for x in range(0, wide, w):
            for y in range(high - h, -h, -h):
                out.paste(art, (x, y))
    else:  # the corners keep their size
        b = sprite.read_typetree()["m_Border"]; left, low, right, top = (int(b[k]) for k in "xyzw")
        if left + right >= min(w, wide) or low + top >= min(h, high):
            left = right = low = top = 0
        out = Image.new("RGBA", (wide, high)); xs, ys = ((0, left, w - right, w), (0, left, wide - right, wide)), ((0, top, h - low, h), (0, top, high - low, high))
        for i in range(3):
            for j in range(3):
                a, b, c, d = xs[0][i], ys[0][j], xs[0][i + 1], ys[0][j + 1]; to = xs[1][i], ys[1][j], xs[1][i + 1], ys[1][j + 1]
                if c > a and d > b and to[2] > to[0] and to[3] > to[1]:
                    out.paste(art.crop((a, b, c, d)).resize((to[2] - to[0], to[3] - to[1]), Image.BILINEAR), to[:2])
    return out, px * wide / w, py * high / h, ppu


class Layer:
    """A layer that follows the camera (Parallax.ParallaxLayer). As in the game: while the camera is near its bounds, the layer moves by
    factor * (camera - middle of the bounds), for x and for y; one that counts from the camera sits at the camera itself."""

    def __init__(self, factor, box, fixed, at, far, turn):
        self.factor, self.box, self.fixed, self.at = np.array(factor), box, fixed, at  # at: its own place
        self.far = far  # with the camera away from the bounds: 0 stays, 1 goes back to its place, 2 is not drawn
        self.turn = turn  # what its parents do to a move
        self.middle = np.array([(box[0] + box[2]) / 2, (box[1] + box[3]) / 2]) if box else at

    def offset(self, camera):
        away = np.array(camera) - self.middle
        if self.box:
            reach = np.array([VIEW[0] + (self.box[2] - self.box[0]) / 2, VIEW[1] + (self.box[3] - self.box[1]) / 2]); away = np.clip(away, -reach, reach)
        return away * self.factor

    def near(self, camera):
        """Whether the game draws it with this camera: the screen, one unit smaller on each side, touches the bounds."""
        b = self.box; return b is None or all(camera[i] + VIEW[i] / 2 - 1 > b[i] and camera[i] - VIEW[i] / 2 + 1 < b[i + 2] for i in (0, 1))


def scrolling(files, level, asset, places):
    """The layers that follow the camera: object -> Layer."""
    bounds, found = {}, []
    for o in asset.objects.values():
        if o.type.name == "MonoBehaviour":
            raw = o.get_raw_data(); kind = files.scripts.get(struct.unpack_from("<q", raw, 20)[0], ""); own = struct.unpack_from("<iq", raw, 0)[1]
            if kind == "Parallax.ParallaxBounds":
                x, y = places.world(places.transform(own))[0][:2, 2]; w, h = struct.unpack_from("<2f", raw, 72); bounds[o.path_id] = x, y, x + w, y + h  # its place is the left bottom corner
            elif kind == "Parallax.ParallaxLayer" and raw[12]:
                found.append((own, raw))
    out = {}
    for own, raw in found:  # OverridableValue: value, 0 = take it from the asset
        limits, asset_ref = struct.unpack_from("<iq", raw, 32)[1], struct.unpack_from("<iq", raw, 44); where, own_where = struct.unpack_from("<2i", raw, 56); *factor, own_factor = struct.unpack_from("<2fi", raw, 64)
        far, own_far = struct.unpack_from("<2i", raw, 92); data = files.follow(level, {"m_FileID": asset_ref[0], "m_PathID": asset_ref[1]})[1] if asset_ref[1] else None
        if data is not None:
            d = data.get_raw_data(); at = 32 + (struct.unpack_from("<i", d, 28)[0] + 3 & ~3)
            where = where if own_where else struct.unpack_from("<i", d, at)[0]; factor = factor if own_factor else struct.unpack_from("<2f", d, at + 4); far = far if own_far else struct.unpack_from("<i", d, at + 16)[0]
        spot = places.transform(own); father = asset.objects[spot].read_typetree()["m_Father"]["m_PathID"]
        out[own] = Layer(factor, bounds.get(limits), where == 1, places.world(spot)[0][:2, 2], far, places.world(father)[0][:2, :2] if father else np.eye(2))
    return out


FADES = []


class View:
    """An opening through which the background shows: a piece of sky, a window, the mouth of a cave. Each is drawn as seen from one place of the
    camera, so its layers fit together as in the game, and the seams between two views lie behind solid ground."""

    def __init__(self, box, mask, corner, rooms):
        self.box, self.mask, self.corner, self.rooms, self.sized, self.parts = box, mask, corner, rooms, {}, {}  # mask: picture with LOW pixels a unit whose left top is at corner

    def cut(self, size, scale, x0, y1, spot):
        """The mask for a part of a picture, spot = left, top, right, bottom in its pixels."""
        key = size, scale
        if key not in self.sized:
            left, top = round((self.corner[0] - x0) * scale), round((y1 - self.corner[1]) * scale); self.sized = {key: (left, top, self.mask.resize((max(1, round(self.mask.width * scale / LOW)), max(1, round(self.mask.height * scale / LOW))), Image.BILINEAR))}
        left, top, art = self.sized[key]; return art.crop((spot[0] - left, spot[1] - top, spot[2] - left, spot[3] - top))

    def reach(self, room):
        """The places the middle of the screen can have in a room."""
        return [(a, b) if b > a else ((a + b) / 2,) * 2 for a, b in ((room[i] + VIEW[i] / 2, room[i + 2] - VIEW[i] / 2) for i in (0, 1))]

    stand = None      # height of the camera, where Kratos is not at the bottom of the view
    side = None       # its x, where the view is too wide for one screen
    part = False      # one of several that fade into each other

    def seen_from(self, layer):
        """The part of the view in which the game shows a layer: the rooms from which the screen touches its bounds. Each room has its own mountains."""
        if not layer.box or len(self.rooms) < 2:
            return self
        b = layer.box; mine = tuple(r for r in self.rooms if all(e[1] + VIEW[i] / 2 - 1 > b[i] and e[0] - VIEW[i] / 2 + 1 < b[i + 2] for i, e in enumerate(self.reach(r))))
        return self.only(mine)

    def floors(self):
        """The view in pieces, one for each group of rooms at the same height."""
        out = []
        for r in sorted(self.rooms, key=lambda r: r[1]):
            for g in out:
                if any(min(r[3], q[3]) - max(r[1], q[1]) > .5 * max(r[3] - r[1], q[3] - q[1]) for q in g):
                    g.append(r); break
            else:
                out.append([r])
        return [self.only(tuple(r for r in self.rooms if r in g)) for g in out]

    def only(self, mine):
        """The part of the view that lies in some of its rooms."""
        if not mine or len(mine) == len(self.rooms):
            return self
        if mine not in self.parts:
            w, h = self.mask.size; x, y = self.corner; pad = 2 * LOW; sheets = []
            for group in (mine, [r for r in self.rooms if r not in mine]):
                sheets.append(Image.new("L", (w + 2 * pad, h + 2 * pad)))
                for r in group:
                    ImageDraw.Draw(sheets[-1]).rectangle([round((r[0] - x) * LOW) + pad, round((y - r[3]) * LOW) + pad, round((r[2] - x) * LOW) - 1 + pad, round((y - r[1]) * LOW) - 1 + pad], fill=255)
            sheets[1] = ImageChops.subtract(sheets[1], sheets[0]); open_ = Image.new("L", sheets[0].size); open_.paste(self.mask.point(lambda v: 255 * (v > 0)), (pad, pad)); wide = [ImageChops.multiply(q, open_).filter(ImageFilter.MinFilter(2 * (LOW - 2) + 1)).filter(ImageFilter.MaxFilter(2 * (LOW - 2) + 1)) for q in sheets]
            # where the rooms of others begin, one picture fades into the other over two units; not through the ground: a strip thinner than 1.8 units is only the soft edge behind it
            own, other = (np.asarray(q.filter(ImageFilter.BoxBlur(LOW)))[pad:-pad, pad:-pad].astype(np.float32) for q in wide); in_own, in_other = (np.asarray(q)[pad:-pad, pad:-pad] > 0 for q in sheets)
            share = np.where(own > 0, 255 * own / np.maximum(own + other, 1), 0); share = np.where(in_own & ((other == 0) | (own == 0)), 255, np.where(in_other & ((own == 0) | (other == 0)), 0, share)); HOLES.append(int((in_own & (own == 0) & (other > 0) & (np.asarray(self.mask) > 128)).sum()) // LOW ** 2)
            keep = ImageChops.multiply(self.mask, Image.fromarray(share.astype(np.uint8))); a, b, c, d = keep.getbbox() or (0, 0, 0, 0)
            self.parts[mine] = View((x + a / LOW, y - d / LOW, x + c / LOW, y - b / LOW), keep, self.corner, list(mine)) if c else None
            if c:
                self.parts[mine].stand = self.stand; self.parts[mine].side = self.side; self.parts[mine].part = True
        return self.parts[mine]

    def levels(self, parts):
        """The view in pieces, each with a camera of its own. parts: [(from, to, height of the camera)], and from, to, x of the camera sideways"""
        out = []; w, h = self.mask.size; ys = self.corner[1] - (np.arange(h) + .5) / LOW; xs = self.corner[0] + (np.arange(w) + .5) / LOW
        for low, high, stand, left, right, side in ((*q, -1e4, 1e4, None)[:6] for q in parts):
            share, over = (np.clip(np.minimum((v - e) / 2 + .5, (f - v) / 2 + .5), 0, 1) for v, e, f in ((ys, low, high), (xs, left, right))); mask = Image.fromarray((np.asarray(self.mask) * share[:, None] * over[None, :]).astype(np.uint8)); found = mask.getbbox()
            if found:
                a, b, c, d = found; x, y = self.corner; whole = min(share[b:d]) == 1 and min(over[a:c]) == 1
                v = View((x + a / LOW, y - d / LOW, x + c / LOW, y - b / LOW), mask, self.corner, self.rooms); v.stand, v.side, v.part = stand, side, not whole; out.append(v)
        return out

    def faded(self, ends, over=1.6):
        """The view for a picture that ends in a straight line at ends = left, right (None, or x and from where to where): it fades out before it, where that line stands in the open."""
        w, h = self.mask.size; x, y = self.corner; mask = None
        for k, e in enumerate(ends):
            if e is None:
                continue
            e, low, top = e; n = round((e - x) * LOW) + (1 if k == 0 else -2); rows = slice(max(0, round((y - top) * LOW)), max(0, round((y - low) * LOW)))
            if not 3 < n < w - 3:
                continue
            open_ = np.asarray(self.mask)[rows, n] > 128
            if open_.sum() > 1.5 * LOW:
                mask = np.asarray(self.mask).astype(np.float32) if mask is None else mask; far = (np.arange(w) + .5) / LOW + x - e; mask = mask * np.clip((far if k == 0 else -far) / over, 0, 1)[None, :]
                FADES.append((k, *(round(float(q), 1) for q in (e, low, top)), int(open_.sum()) // LOW))
        if mask is None:
            return self
        out = View(self.box, Image.fromarray(mask.astype(np.uint8)), self.corner, self.rooms); out.stand = self.stand; out.part = self.part; return out

    def camera(self, layer, low):
        """Where the camera looks from at a layer. In a high view, far layers (low) are seen as Kratos sees them from the ground: mountains below, the sky above."""
        a, b, c, d = self.box
        if layer.box and (part := (max(a, layer.box[0]), max(b, layer.box[1]), min(c, layer.box[2]), min(d, layer.box[3])))[0] < part[2] and part[1] < part[3]:
            a, b, c, d = part
        want = (a + c) / 2 if self.side is None or not low else self.side, self.stand if low and self.stand is not None else b + min((d - b) / 2, 3.6) if low else (b + d) / 2; best = []
        for r in self.rooms:
            (x0, x1), (y0, y1) = self.reach(r); spot = min(max(want[0], x0), x1), min(max(want[1], y0), y1); best.append((round(math.dist(spot, want), 1), -(r[2] - r[0]) * (r[3] - r[1]), spot))
        return np.array(min(best)[2])


class Fence:
    """The rooms in which the game draws a piece that does not move: it hides many walls, roofs and houses while the camera is elsewhere."""

    def __init__(self, rooms):
        self.rooms = rooms; self.box = min(r[0] for r in rooms), min(r[1] for r in rooms), max(r[2] for r in rooms), max(r[3] for r in rooms)

    def cut(self, size, scale, x0, y1, spot):
        art = Image.new("L", (int(spot[2] - spot[0]), int(spot[3] - spot[1])))
        for r in self.rooms:
            a, b, c, d = (round(q) for q in ((r[0] - x0) * scale - spot[0], (y1 - r[3]) * scale - spot[1], (r[2] - x0) * scale - spot[0], (y1 - r[1]) * scale - spot[1]))
            if c > a and d > b:
                ImageDraw.Draw(art).rectangle([a, b, c - 1, d - 1], fill=255)
        return art

    def soft(self, others):
        """The same for lights and shadows: each room has its own, and they fade into those of the next room over two units."""
        x0, y0, x1, y1 = self.box[0] - 1, self.box[1] - 1, self.box[2] + 1, self.box[3] + 1; size = math.ceil((x1 - x0) * LOW), math.ceil((y1 - y0) * LOW); pad = LOW; sheets = []
        for group in (self.rooms, others):
            sheets.append(Image.new("L", (size[0] + 2 * pad, size[1] + 2 * pad)))
            for r in group:
                a, b, c, d = (round(q * LOW) + pad for q in (r[0] - x0, y1 - r[3], r[2] - x0, y1 - r[1]))
                if c > a and d > b:
                    ImageDraw.Draw(sheets[-1]).rectangle([a, b, c - 1, d - 1], fill=255)
        sheets[1] = ImageChops.subtract(sheets[1], sheets[0]); own, other = (np.asarray(q.filter(ImageFilter.BoxBlur(LOW)))[pad:-pad, pad:-pad].astype(np.float32) for q in sheets)
        return View((x0, y0, x1, y1), Image.fromarray(np.where(own > 0, 255 * own / np.maximum(own + other, 1), 0).astype(np.uint8)), (x0, y1), self.rooms)


def runs(open_):
    """Numbers the connected parts of a mask: an array with 0 outside, and their count."""
    label = np.zeros(open_.shape, np.int32); up = [0]; before = []

    def root(n):
        while up[n] != n:
            up[n] = up[up[n]]; n = up[n]
        return n
    for y, row in enumerate(open_):
        edge = np.flatnonzero(np.diff(np.r_[0, row.astype(np.int8), 0])); now = []; k = 0
        for a, b in edge.reshape(-1, 2):
            mine = 0
            while k < len(before) and before[k][1] <= a:
                k += 1
            n = k
            while n < len(before) and before[n][0] < b:
                other = root(before[n][2]); mine = other if not mine else mine
                up[max(mine, other)] = mine = min(mine, other); n += 1
            if not mine:
                up.append(len(up)); mine = len(up) - 1
            now.append((a, b, mine)); label[y, a:b] = mine
        before = now
    names, order = np.unique([root(n) for n in range(len(up))], return_inverse=True)
    return order[label], len(names) - 1


def views_of(solid, box, rooms):
    """The views of a part of a level. solid: the pieces in front of all moving layers. Openings are split where they are narrow."""
    shade = picture(solid, box, None, None, LOW).getchannel("A") if solid else None; w, h = (max(1, int(round((box[i + 2] - box[i]) * LOW))) for i in (0, 1))
    inside = Image.new("L", (w, h))
    for r in rooms:
        ImageDraw.Draw(inside).rectangle([(r[0] - box[0]) * LOW, (box[3] - r[3]) * LOW, (r[2] - box[0]) * LOW, (box[3] - r[1]) * LOW], fill=255)
    free = np.asarray(inside) > 0
    if shade is not None:
        free &= np.asarray(shade) < 235
    most = int(LOW * .5); label = None
    for r in range(most, -1, -1):  # from the wide places into the narrow ones, so that two parts meet where the way between them is narrowest
        wide = np.asarray(Image.fromarray((free * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(2 * r + 1))) > 0 if r else free
        if label is None:
            label, count = runs(wide); continue
        for _ in range(400):
            grown = label.copy(); empty = wide & (label == 0)
            for a, b in ((np.s_[1:], np.s_[:-1]), (np.s_[:-1], np.s_[1:])):
                grown[a] = np.where(empty[a] & (grown[a] == 0), label[b], grown[a]); grown[:, a] = np.where(empty[:, a] & (grown[:, a] == 0), label[:, b], grown[:, a])
            if (grown == label).all():
                break
            label = grown
    small, more = runs(free & (label == 0)); label = np.where(small > 0, small + count, label); out = []; sizes = np.bincount(label.ravel(), minlength=count + more + 1)
    for _ in range(LOW // 2 + 1):  # and a little behind the edge of the ground, which is soft
        for a, b in ((np.s_[1:], np.s_[:-1]), (np.s_[:-1], np.s_[1:])):
            label[a] = np.where(label[a] == 0, label[b], label[a]); label[:, a] = np.where(label[:, a] == 0, label[:, b], label[:, a])
    for n in range(1, count + more + 1):
        if sizes[n] < 6:
            continue
        mine = label == n; ys, xs = np.flatnonzero(mine.any(1)), np.flatnonzero(mine.any(0)); a, b, c, d = xs[0], ys[0], xs[-1] + 1, ys[-1] + 1
        spot = box[0] + a / LOW, box[3] - d / LOW, box[0] + c / LOW, box[3] - b / LOW; near = []
        for r in rooms:
            wide, high = min(spot[2], r[2]) - max(spot[0], r[0]), min(spot[3], r[3]) - max(spot[1], r[1])
            if wide > 0 and high > 0:
                part = mine[max(0, int((box[3] - r[3]) * LOW)):max(0, int((box[3] - r[1]) * LOW)), max(0, int((r[0] - box[0]) * LOW)):max(0, int((r[2] - box[0]) * LOW))].sum(); near.append((part / mine.sum(), r))
        most = max((q for q, _ in near), default=0); apart = [r for q, r in near if q < min(.05, most) and q * mine.sum() > LOW * LOW]; near = [r for q, r in near if q >= min(.05, most)]
        for r in apart:  # the corner of another room, which has a camera of its own
            corner = np.zeros_like(mine); part = np.s_[max(0, int((box[3] - r[3]) * LOW)):max(0, int((box[3] - r[1]) * LOW)), max(0, int((r[0] - box[0]) * LOW)):max(0, int((r[2] - box[0]) * LOW))]; corner[part] = mine[part]; mine = mine & ~corner
            if corner.any():
                out.append((corner, [r]))
        if near and mine.any():
            out.append((mine, near))
    whole = np.any([q for q, _ in out], 0) if out else None; wide = LOW // 2; views = []
    for mine, near in out:  # where two of them touch, one fades into the other
        ys, xs = np.flatnonzero(mine.any(1)), np.flatnonzero(mine.any(0)); a, b, c, d = max(0, xs[0] - wide), max(0, ys[0] - wide), min(mine.shape[1], xs[-1] + 1 + wide), min(mine.shape[0], ys[-1] + 1 + wide)
        own, total = (np.asarray(Image.fromarray((np.pad(q[b:d, a:c], 2 * wide) * 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(wide))).astype(np.float32)[2 * wide:-2 * wide, 2 * wide:-2 * wide] for q in (mine, whole))
        keep = np.where(whole[b:d, a:c] & (own > 0), np.minimum(255 * own / np.maximum(total, 1), 255), 0); ys, xs = np.flatnonzero((keep > 0).any(1)), np.flatnonzero((keep > 0).any(0)); keep = keep[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]; a, b = a + xs[0], b + ys[0]
        views.append(View((box[0] + a / LOW, box[3] - (b + keep.shape[0]) / LOW, box[0] + (a + keep.shape[1]) / LOW, box[3] - b / LOW), Image.fromarray(keep.astype(np.uint8)), (box[0] + a / LOW, box[3] - b / LOW), near)); views[-1].part = bool(((keep > 0) & (keep < 250)).any())
    return views


def touch(v, w):
    """Whether only a thin bar lies between two views, one above the other, and not a floor that Kratos walks on."""
    v, w = (v, w) if v.box[1] > w.box[1] else (w, v); a, b = max(v.corner[0], w.corner[0]), min(v.corner[0] + v.mask.width / LOW, w.corner[0] + w.mask.width / LOW); gaps = []
    for x in np.arange(a, b, 1 / LOW) + .5 / LOW:
        up, low = (np.flatnonzero(np.asarray(k.mask)[:, min(int((x - k.corner[0]) * LOW), k.mask.width - 1)] > 128) for k in (v, w))
        if len(up) and len(low):
            gaps.append((v.corner[1] - (up[-1] + 1) / LOW) - (w.corner[1] - low[0] / LOW))
    return bool(gaps) and float(np.median(gaps)) < 1.3


def joined(views, apart=False):
    """Views that the game shows on one screen, together: a slit beside a pillar or a small window goes with the large opening next to it, or each would show the hills at its own height."""
    out = []; size = {id(v): int((np.asarray(v.mask) > 128).sum()) for v in views}
    for v in sorted(views, key=lambda v: -size[id(v)]):
        a, b, c, d = v.box; near = [(0, n) for n, (e, f, g, h) in enumerate(w.box for w in out) if abs(a - e) < 1 and abs(c - g) < 1 and max(b, f) < min(d, h) and max(d, h) - min(b, f) < 11 and v.part and out[n].part and v.rooms == out[n].rooms and not apart and touch(v, out[n])]  # two parts of one tall window
        ONE.extend((round(float(v.box[0]), 1), round(float(v.box[1]), 1), round(float(c), 1), round(float(d), 1)) for _ in near)
        for n, w in enumerate(out):
            e, f, g, h = w.box; gap = max(e - c, a - g, 0)
            if gap <= 3 and b > f - .3 and d < h + .3 and size[id(v)] < .35 * size[id(w)] and all(r in w.rooms for r in v.rooms):
                near.append((gap, n))
        if not near:
            out.append(v); continue
        n = min(near)[1]; w = out[n]; x, y = min(v.corner[0], w.corner[0]), max(v.corner[1], w.corner[1]); ends = [(round((q.corner[0] - x) * LOW), round((y - q.corner[1]) * LOW)) for q in (w, v)]
        mask = Image.new("L", (max(l + q.mask.width for (l, _), q in zip(ends, (w, v))), max(t + q.mask.height for (_, t), q in zip(ends, (w, v)))))
        for spot, q in zip(ends, (w, v)):
            mask.paste(ImageChops.add(mask.crop((*spot, spot[0] + q.mask.width, spot[1] + q.mask.height)), q.mask), spot)
        part = v.part or w.part; out[n] = View((min(a, w.box[0]), min(b, w.box[1]), max(c, w.box[2]), max(d, w.box[3])), mask, (x, y), w.rooms); out[n].part = part; size[id(out[n])] = size[id(w)] + size[id(v)]
    return out


def outline(group):
    """What can be seen of a group of pieces: its box, how solid its upper and its lower edge are, and, for one that is solid almost up to its top, where that ends."""
    ends = []; group = [p for p in group if p[3]["way"][0] in ("sprite", "plain")] or group
    for (art, px, py, ppu), _, m, t, _, _ in group:
        flip = np.diag([-1 if t.get("m_FlipX") else 1, -1 if t.get("m_FlipY") else 1, 1]); w, h = art.width / ppu, art.height / ppu
        p = m @ flip @ np.array([[px, px + w, px, px + w], [py, py, py + h, py + h], [1, 1, 1, 1]]); ends.append((p[0].min(), p[1].min(), p[0].max(), p[1].max()))
    ends = np.array(ends); box = *ends[:, :2].min(0), *ends[:, 2:].max(0); scale = min(LOW, 4000 / max(box[2] - box[0], box[3] - box[1], 1))
    a = np.asarray(picture(group, box, None, None, scale).getchannel("A")); ys, xs = np.flatnonzero((a > 40).any(1)), np.flatnonzero((a > 40).any(0))
    if not len(ys):
        return box, 0, 0, None, lambda *_: (box[0], box[2]), (None, None)
    a = a[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1] > 190; edge = lambda row: float(row.mean()); near = min(2, len(a) - 1)
    rough = [box[0] + xs[0] / scale, box[3] - (ys[-1] + 1) / scale, box[0] + (xs[-1] + 1) / scale, box[3] - ys[0] / scale]; out = list(rough); fine = PPU / SHRINK; cuts = [None, None]
    for i in range(4):  # each edge to the pixel, or a line shows where the picture is continued
        strip = list(rough); strip[i % 2] = rough[i] - (1.2 if i == 2 else 1.5 / scale); strip[i % 2 + 2] = rough[i] + (1.2 if i == 0 else 1.5 / scale); k = 1 - i % 2
        if rough[k + 2] - rough[k] > 60:  # a part of a very long edge is enough
            strip[k + 2] = strip[k] + 60
        shown = np.asarray(picture(group, strip, None, None, fine).getchannel("A")) > 128; seen = np.flatnonzero(shown.any(i % 2))
        if len(seen) and i % 2 == 0:  # a straight line over more than three units is a cut, not a tree: where it is, from where to where
            some = np.flatnonzero(shown.any(1)); first = shown[some].argmax(1) if i == 0 else shown.shape[1] - 1 - shown[some][:, ::-1].argmax(1); count = np.bincount(first, minlength=shown.shape[1]); count = count[:-1] + count[1:]
            n = int(count.argmax()); mine = some[(first == n) | (first == n + 1)]
            rows = a[max(0, int((rough[3] - strip[3] + mine[0] / fine) * scale)):math.ceil((rough[3] - strip[3] + (mine[-1] + 1) / fine) * scale)]; rows = rows if i == 0 else rows[:, ::-1]; ends_ = [int(np.argmin(np.append(r[k:], False))) for r in rows for k in [int(r.argmax())] if r.any()]
            wide = np.median(ends_) / scale if ends_ else 0  # a column or a tower has straight sides of its own
            if len(mine) > max(3 * fine, .7 * (mine[-1] - mine[0])) and (wide > 4 or NARROW.append((i // 2, round(float(strip[0] + n / fine), 1), round(float(strip[3] - mine[-1] / fine), 1), round(float(wide), 1)))):
                cuts[i // 2] = strip[0] + (n + .5) / fine, strip[3] - mine[-1] / fine, strip[3] - mine[0] / fine
        if len(seen):
            out[i] = strip[0] + (seen[0] if i == 0 else seen[-1] + 1) / fine if i % 2 == 0 else strip[3] - (seen[-1] + 1 if i == 1 else seen[0]) / fine
    def rims(low, top):
        """Where most of it ends on the left and on the right, looking only at what lies between two heights: there it is mirrored."""
        part = a[max(0, int((rough[3] - top) * scale)):max(0, math.ceil((rough[3] - low) * scale))]; part = part if part.any() else a; filled = part.sum(0); found = []
        for side, i in (filled, 0), (filled[::-1], 2):
            far = min(len(filled), 1 + int(2 * scale))
            if len(filled) > len(a) and side[:int(4 * scale)].max() > 3 * side[:far].max():  # only a twig stands out there
                far = int(4 * scale)
            n = int(np.flatnonzero(side[:far] >= .97 * side[:far].max())[0]); found.append(out[i] if n == 0 else rough[i] + (n + .5) / scale * (1 if i == 0 else -1))
        return found
    crown = None
    for much in (.97, .6):  # clouds can stand out above a sky, and a corner of it can be empty
        full = np.flatnonzero(a.mean(1) > much)
        if len(full) > (.55 if much > .9 else .7) * len(a):
            crown = full[0]; break
    return tuple(out), edge(a[near]), edge(a[-1 - near]), None if crown is None else out[3] if crown <= near else rough[3] - (crown + 1) / scale, rims, cuts


def extent(piece):
    """x0, y0, x1, y1 of a piece."""
    (art, px, py, ppu), _, m, t, _, _ = piece; flip = np.diag([-1 if t.get("m_FlipX") else 1, -1 if t.get("m_FlipY") else 1, 1]); w, h = art.width / ppu, art.height / ppu
    p = m @ flip @ np.array([[px, px + w, px, px + w], [py, py, py + h, py + h], [1, 1, 1, 1]]); return p[0].min(), p[1].min(), p[0].max(), p[1].max()


def uncut(group):
    """A sky whose clouds are cut off straight at their own upper edge: above what the game shows. They fade out there."""
    out = []; ends = [extent(p) for p in group]
    full = [e for p, e in zip(group, ends) if p[3]["way"][0] == "sprite" and np.asarray(p[0][0].getchannel("A").resize((32, 32))).mean() > 245]  # there has to be a sky behind it
    for piece, (x0, y0, x1, y1) in zip(group, ends):
        (art, *place), *rest = piece
        if rest[2]["way"][0] == "sprite" and art.height > 60 and rest[1][1, 1] > 0 and not rest[2].get("m_FlipY"):
            alpha = np.asarray(art.getchannel("A")).astype(np.float32); rows = (alpha > 120).mean(1); first = int((rows > .02).argmax()); row = float(rows[min(first + 2, len(rows) - 1)]); y1 -= (y1 - y0) * first / art.height
            if first < art.height / 3 and .08 < row < .97 and any(e[3] > y1 + .15 and e[1] < y1 - .3 and min(e[2], x1) - max(e[0], x0) > .9 * (x1 - x0) for e in full) and not any(abs(e[1] - y1) < .5 and min(e[2], x1) - max(e[0], x0) > .2 * (x1 - x0) for e in ends):
                n = (art.height - first) // 3; ramp = np.ones(art.height, np.float32); ramp[first:first + n] = (1 - np.cos(np.pi * np.arange(n) / n)) / 2
                art = art.copy(); art.putalpha(Image.fromarray((alpha * ramp[:, None]).astype(np.uint8))); FADES.append(("top", round(float(x0), 1), round(float(y1), 1), round(row, 2))); piece = ((art, *place), rest[0], rest[1], {**rest[2], "soft": True}, *rest[3:])
        out.append(piece)
    return out


def middle_of(group, x):
    """A sky up to the first place on both sides of x where two of its pictures do not fit together, or a cloud is cut off: the game only ever shows its middle."""
    ends = [extent(p) for p in group]; solid = [p[3]["way"][0] in ("sprite", "plain") for p in group]; large = [e for e, q in zip(ends, solid) if q and e[2] - e[0] > 3 and e[3] - e[1] > 1.5]
    if max((e[3] - e[1] for e in large), default=0) < 5:
        return group
    box = min(e[0] for e in large), min(e[1] for e in large), max(e[2] for e in large), max(e[3] for e in large); scale = min(10, 6000 / (box[2] - box[0]))
    a = np.asarray(picture([p for p, q in zip(group, solid) if q], box, None, None, scale).convert("RGBa").convert("RGB")).astype(np.float32); keep = [box[0], box[2]]
    if min(a.shape[:2]) < 30:
        return group
    usual = max(5, 3 * float(np.median(np.abs(a[:, 1:] - a[:, :-1]).mean((0, 2)))))
    for e in large:
        top, low = (int(np.clip((box[3] - y) * scale, 0, len(a))) for y in (e[3], e[1])); rim = (low - top) // 10
        for edge in (e[0], e[2]):
            n = round((edge - box[0]) * scale)
            if 4 < n < a.shape[1] - 4 and abs(edge - x) > 4 and np.abs(a[top + rim:low - rim, n + 2] - a[top + rim:low - rim, n - 3]).mean() > usual:
                keep = [max(keep[0], edge + .05), keep[1]] if edge < x else [keep[0], min(keep[1], edge - .05)]
    if keep == [box[0], box[2]]:
        return group
    out = []
    for piece, e in zip(group, ends):
        (art, px, py, ppu), color, m, t, key, clip = piece
        if e[0] < keep[0] or e[2] > keep[1]:
            if e[2] <= keep[0] or e[0] >= keep[1]:
                continue
            side = m[0, 0] * (-1 if t.get("m_FlipX") else 1)
            if abs(m[0, 1]) + abs(m[1, 0]) < 1e-3 and abs(side) > 1e-3 and piece[3]["way"][0] != "fog":
                fine = min(64, math.ceil(abs(side) / ppu / .02), 8000 // art.width or 1)  # the soft pictures of lights are only a few pixels wide
                if fine > 1:
                    art = art.resize((art.width * fine, art.height), Image.BILINEAR); m = m @ np.diag([1 / fine, 1, 1]); px *= fine; side /= fine
                near, far = sorted((k - m[0, 2]) / side for k in keep); left, right = max(0, round((near - px) * ppu)), min(art.width, round((far - px) * ppu))
                if right <= left:
                    continue
                art, px = art.crop((left, 0, right, art.height)), px + left / ppu
        out.append(((art, px, py, ppu), color, m, t, key, clip))
    return out


def mirrors(groups):
    """Where far layers of one room end in a straight cut, for each room: they have to be mirrored at the same place. groups: [(pieces, chain)]"""
    out = {}
    for group, chain in groups:
        main = next((q for q in chain if q.box), chain[0]); share = sum(q.factor for q in chain)
        if main.box and not any(q.fixed for q in chain) and share[0] >= .85 and any(p[3]["way"][0] == "sprite" for p in group):
            box, *_, cuts = outline(group)
            if box[2] - box[0] > 10:
                out.setdefault(tuple(main.box), []).append((float(share[0]), *(None if c is None else float(c[0]) for c in cuts)))
    return out


def lined(group, a, b, low, top):
    """Whether the upper part of a sky, which the game never shows, holds a straight line from side to side: a strip that is there twice, or the end of a shadow."""
    if top - low < .3:
        return False
    k = (a + b) / 2; box = max(a, k - 15), low - .5, min(b, k + 15), top; q = np.asarray(picture(group, box, None, None, 16).convert("RGB")).astype(np.float32).mean(2)
    if len(q) < 12:
        return False
    step = np.abs(q[4:-3] - q[2:-5]); calm = np.maximum(np.abs(q[2:-5] - q[1:-6]), np.abs(q[5:-2] - q[4:-3])); rate = float(((step > 4) & (step > 2 * calm)).mean(1).max()); LINES.append((round(float(low), 1), round(rate, 2), round(float(np.median(step[((step > 4) & (step > 2 * calm)).mean(1).argmax()])), 1))); return rate > .5 and LINES[-1][2] > 9


def spread(group, chain, views, peers=(), under=False):
    """The pieces of a layer that follows the camera, once for each view: moved as in the game, and continued up to the edge of the view where the game would show more of it.
    chain: the moving layers it hangs on, the innermost first. under: there is a whole sky behind it, so it is a range of hills and not the sky itself."""
    share = sum(q.factor for q in chain); fixed = any(q.fixed for q in chain); main = next((q for q in chain if q.box), chain[0]); out = []
    if fixed and abs(share[0]) < .1:
        group = middle_of(group, next(q for q in chain if q.fixed).at[0])
    if fixed:
        group = uncut(group)
    elif share[1] >= .95 and all(p[3]["way"][1] == 0 for p in group if p[3]["way"][0] == "sprite"):  # a plain strip above a painted sky, which the game never shows
        flat = [p[3]["way"][0] == "sprite" and all(q[0] == q[1] for q in p[0][0].getextrema()) for p in group]; art_ = [extent(p)[3] for p, q in zip(group, flat) if not q and p[3]["way"][0] == "sprite"]
        group = [p for p, q in zip(group, flat) if not (q and art_ and sum(extent(p)[1::2]) / 2 > max(art_) - .6)] if art_ else group
    (a, low, b, top), solid_top, solid_low, crown, rims, cuts = outline(group)
    views = [v.seen_from(main) for v in views]; crown = None if under and solid_top < .6 else crown
    if (fixed or share.min() >= .95 and solid_top > .6) and crown is not None:  # a sky that would have to be blown up for a tower and the street below it: one for each
        views = [w for v in views if v for w in (v.floors() if v.box[3] - v.box[1] > 2.4 * (crown - low) else [v])]
    for view in filter(None, views):
        x0, y0, x1, y1 = view.box; camera = view.camera(main, True); move = np.zeros(2)
        if not main.near(camera):
            if main.far == 2:
                continue
            camera = None
        for q in chain if camera is not None else ():
            if q.fixed:
                move += camera + q.offset(camera) - q.at; break  # it does not follow its parents
            move += q.turn @ q.offset(camera)
        base = np.array([[1, 0, move[0]], [0, 1, move[1]], [0, 0, 1.]]); rim = .06 if fixed else .03; left, right, down, up = a + move[0] + rim, b + move[0] - rim, low + move[1] + .03, top + move[1] - .03  # a little less than it is, so that no line shows where it goes on mirrored
        clip = view.box, view; ways = [base]; wide = fixed and (crown is not None or solid_low > .6); ends = rims(y0 - move[1], y1 - move[1]); turns = max(left, ends[0] + move[0] + rim), min(right, ends[1] + move[0] - rim)
        if not fixed and share[0] >= .85 and camera is not None:
            lefts, rights = ([q[i] + q[0] * main.offset(camera)[0] / max(main.factor[0], 1e-6) for q in peers if q[i] is not None] for i in (1, 2))
            turns = max([turns[0], *(v + rim for v in lefts if turns[0] < v < turns[0] + 4)]), min([turns[1], *(v - rim for v in rights if turns[1] - 4 < v < turns[1])])
        if camera is not None and right - left > 3 and up - down > 1:
            rooms = [view.reach(r) for r in view.rooms]; rate = np.array([1., 1.]) if fixed else share
            ends = [[min(q[i][0] for q in rooms), max(q[i][1] for q in rooms)] for i in (0, 1)]
            if main.box:
                ends = [[min(max(e[0], main.box[i] - VIEW[i] / 2), camera[i]), max(min(e[1], main.box[i + 2] + VIEW[i] / 2), camera[i])] for i, e in enumerate(ends)]
            # whether the game shows the layer up to the edge of the screen, with the camera at that end
            to_left = left + (ends[0][0] - camera[0]) * rate[0] <= ends[0][0] - VIEW[0] / 2 + (.5 if rate[0] > .7 else 1); to_right = right + (ends[0][1] - camera[0]) * rate[0] >= ends[0][1] + VIEW[0] / 2 - (.5 if rate[0] > .7 else 1)
            to_low = down + (ends[1][0] - camera[1]) * rate[1] <= ends[1][0] - VIEW[1] / 2 + .5; to_top = up + (ends[1][1] - camera[1]) * rate[1] >= ends[1][1] + VIEW[1] / 2 - .5
            whole = crown is not None and (fixed or solid_top > .6 and to_top and rate[1] >= .6); crown_ = crown + move[1] - .03 if whole else 0; seen_ = ends[1][1] - (ends[1][1] - camera[1]) * rate[1] + VIEW[1] / 2 + .1
            if whole and min(crown_, y1) > seen_ and lined(group, a, b, seen_ - move[1], min(crown_, y1) - move[1]):
                HIGH.append((round(float(x0), 1), round(float(y1), 1), round(float(crown_ - seen_), 1))); crown_ = seen_
            if whole and crown_ < y1 - .05:  # a sky: larger, from its lower edge up
                up = crown_; s = min(8, (y1 - down) / (up - down)); base = np.array([[s, 0, camera[0] * (1 - s)], [0, s, down * (1 - s)], [0, 0, 1]]) @ base; left, right, up, *turns = camera[0] + (left - camera[0]) * s, camera[0] + (right - camera[0]) * s, y1, *(camera[0] + (k - camera[0]) * s for k in turns); ways = [base]
            elif up < y1 - .02 and to_top and rate[1] >= .2 and y1 - down < (3 if not fixed and rate[1] >= .95 and solid_top > .9 and all(p[3]["way"][1] == 0 for p in group if p[3]["way"][0] == "sprite") else 1.35) * (up - down):  # reaches the top of the screen in the game: a little larger, so that it does here too
                s = (y1 - down) / (up - down); base = np.array([[s, 0, camera[0] * (1 - s)], [0, s, down * (1 - s)], [0, 0, 1]]) @ base; left, right, up, *turns = camera[0] + (left - camera[0]) * s, camera[0] + (right - camera[0]) * s, y1, *(camera[0] + (k - camera[0]) * s for k in turns); ways = [base]
            if not fixed and 0 < rate[0] <= .5 and right - left > .8 * (x1 - x0):
                ends_ = [min(left, max(x0, left + (ends[0][0] - camera[0]) * rate[0])), max(right, min(x1, right + (ends[0][1] - camera[0]) * rate[0]))]; s = (ends_[1] - ends_[0]) / (right - left)
                if (left > x0 + .02 or right < x1 - .02) and 1.001 < s < 1.2:  # the edges stand where they are with the camera at that end
                    fit = lambda k: ends_[0] + (k - left) * s; base = np.array([[s, 0, ends_[0] - left * s], [0, 1, 0], [0, 0, 1]]) @ base; turns = [fit(k) for k in turns]; left, right = ends_; ways = [base]
            if not fixed and right - left > 8 and any(c is not None for c in cuts):  # half a unit is missing at a straight end: a little wider, or the sky would show there
                wish = [x0 if cuts[0] is not None and 0 < left - x0 < .07 * (right - left) else left, x1 if cuts[1] is not None and 0 < x1 - right < .07 * (right - left) else right]
                if wish != [left, right]:
                    s = (wish[1] - wish[0]) / (right - left); base = np.array([[s, 0, wish[0] - left * s], [0, 1, 0], [0, 0, 1]]) @ base; turns = [wish[0] + (k - left) * s for k in turns]; left, right = wish; ways = [base]
            high = up - down; tall = [(-math.inf, math.inf)]  # each picture: from where to where it goes, for its lights
            if up < y1 - .02 and to_top and solid_top > .6:
                ways.append(np.array([[1, 0, 0], [0, -1, 2 * up], [0, 0, 1]]) @ base); tall = [(-math.inf, up), (up, math.inf)]
            if down > y0 + .02 and (wide or to_low and solid_low > .6):
                tall[0] = down, tall[0][1]
                for n in range(min(6, math.ceil((down - y0) / high))):
                    tall.append((down - high * (n + 1), down - high * n))
                    ways.append(np.array([[1, 0, 0], [0, 1, -high * (n + 1)], [0, 0, 1]]) @ base if n % 2 else np.array([[1, 0, 0], [0, -1, 2 * down - high * n], [0, 0, 1]]) @ base)
            long = turns[1] - turns[0]; more = []; cells = [(-math.inf, a_, math.inf, b_) for a_, b_ in tall]
            for edge, sign, need, shows in (turns[0], -1, turns[0] - x0, to_left), (turns[1], 1, x1 - turns[1], to_right):
                for n in range(min(40, math.ceil(need / long)) if (shows or wide) and rate[0] > 0 and need > .02 and long > 2 else 0):
                    more += [(np.array([[1, 0, sign * long * (n + 1)], [0, 1, 0], [0, 0, 1]]) if n % 2 else np.array([[-1, 0, 2 * edge + sign * long * n], [0, 1, 0], [0, 0, 1]])) @ w for w in ways]
                    cells = [(max(c[0], edge), *c[1:]) if sign < 0 and k < len(ways) else (*c[:2], min(c[2], edge), c[3]) if sign > 0 and k < len(ways) else c for k, c in enumerate(cells)]
                    cells += [(min(edge + sign * long * n, edge + sign * long * (n + 1)), c0, max(edge + sign * long * n, edge + sign * long * (n + 1)), c1) for c0, c1 in tall]
            ways += more
            if not fixed:  # a straight end in the open, where the game never looks, fades out
                at_ = lambda x, y: (base @ np.array([x, y, 1]))[:2]; soft = [None if cuts[k] is None or any(c[0] < e - 1 if k == 0 else c[2] > e + 1 for c in cells[len(tall):]) else (*at_(*cuts[k][:2]), at_(*cuts[k][::2])[1]) for k, e in enumerate((left, right))]
                clip = view.box, view.faded(soft)
        else:
            cells = [(-math.inf, -math.inf, math.inf, math.inf)]
        drawn = group
        if camera is not None and share[0] >= .95 and any(p[3]["way"][0] in ("water", "effect") for p in group):  # water over the whole screen, wherever the camera is: so it goes over the whole view
            drawn = []
            for piece in group:
                e = extent((piece[0], piece[1], base @ piece[2], *piece[3:])); to = (min(e[0], x0), max(e[2], x1)) if len(ways) == 1 else (min(e[0], left), max(e[2], right)); s = (to[1] - to[0]) / max(e[2] - e[0], 1e-6)
                if piece[3]["way"][0] in ("water", "effect") and e[0] < camera[0] - VIEW[0] / 2 and e[2] > camera[0] + VIEW[0] / 2 and 1.02 < s < 4:
                    WIDER.append((round(float(e[0]), 1), round(float(e[2]), 1), round(float(s), 2))); piece = (*piece[:2], np.linalg.inv(base) @ np.array([[s, 0, to[0] - e[0] * s], [0, 1, 0], [0, 0, 1]]) @ base @ piece[2], *piece[3:])
                drawn.append(piece)
        for way, cell in zip(ways, cells):
            box = max(view.box[0], cell[0]), max(view.box[1], cell[1]), min(view.box[2], cell[2]), min(view.box[3], cell[3])  # a light that reaches into the next picture would be there twice
            own = clip[1]; art_ = max(view.box[0], cell[0] - .06), max(view.box[1], cell[1] - .06), min(view.box[2], cell[2] + .06), min(view.box[3], cell[3] + .06)
            out += [(made, color, way @ m, t, key, clip if len(ways) == 1 else (art_ if t["way"][0] == "sprite" else box, own)) for made, color, m, t, key, _ in drawn if box[0] < box[2] and box[1] < box[3]]
    return out


def ahead(piece, chain, rooms):
    """A moving piece in front of the ground: as it stands when it is in the middle of the screen."""
    (art, px, py, ppu), color, m, t, key, clip = piece; flip = np.diag([-1 if t.get("m_FlipX") else 1, -1 if t.get("m_FlipY") else 1, 1]); share = sum(q.factor for q in chain)
    spot = (m @ flip @ np.array([px + art.width / ppu / 2, py + art.height / ppu / 2, 1]))[:2]; middle = next((q for q in chain if q.box), chain[0]).middle; want = (spot - middle * share) / np.where(np.abs(1 - share) < .05, 1, 1 - share)
    view = View((*want, *want), None, None, rooms); camera = view.camera(Layer((0, 0), None, False, want, 0, np.eye(2)), False); move = sum(q.turn @ q.offset(camera) for q in chain)
    return art and ((art, px, py, ppu), color, np.array([[1, 0, move[0]], [0, 1, move[1]], [0, 0, 1.]]) @ m, t, key, clip)


def borrowed(files, level, scene, views, layers, skies, regions, skipped):
    """Skies for the rooms that no sky of their own level covers: a region has one, often in the file of a neighbor."""
    share = lambda r, b: max(0, min(r[2], b[2]) - max(r[0], b[0])) * max(0, min(r[3], b[3]) - max(r[1], b[1])) / ((r[2] - r[0]) * (r[3] - r[1])); out = []
    region = scene.split("_")[0]; far = [q for q in layers.values() if q.box and not q.fixed and q.factor[0] >= .85]
    for view in views:
        r = view.box
        if any(q.fixed and q.box and share(r, q.box) >= .5 for q in layers.values()):
            continue
        near = [s for s in skies if s["scene"].split("_")[0] == region and share(r, s["box"]) >= .5]
        if not near and any(share(r, q.box) > .3 for q in far):  # a view of the distance, but its sky ends before: still the same sky
            near = [s for s in skies if s["scene"] == scene]
        if near:
            pick = max(near, key=lambda s: (s["scene"] == scene, share(r, s["box"])))["scene"]; where = next(s["level"] for s in near if s["scene"] == pick); asset = files.file(where); places = PLACES.setdefault((files.media, where), Places(asset)); jobs = []
            chosen = {s["object"]: s for s in near if s["scene"] == pick and share(r, s["box"]) >= max(share(r, q["box"]) for q in near if q["scene"] == pick) - .01}
            for o in asset.objects.values():
                if o.type.name in ("SpriteRenderer", "MeshRenderer"):
                    t = o.read_typetree(); at = places.transform(t["m_GameObject"]["m_PathID"]); own = None
                    while at and own is None:
                        d = asset.objects[at].read_typetree(); own = d["m_GameObject"]["m_PathID"] if d["m_GameObject"]["m_PathID"] in chosen else None; at = d["m_Father"]["m_PathID"]
                    if own and (job := job_of(files, where, places, o, t)) and job[-1] == 1:
                        jobs.append((*job, own))
            found = []
            for own in chosen:
                group = []
                for job in sorted((j for j in jobs if j[-1] == own), key=lambda j: j[0]):
                    made, color, m = art_of(files, where, asset, places, job[:-1], regions, skipped); group += [(one, color, m, {**job[2], "way": (job[2]["way"][0], job[2]["way"][1] and 0, *job[2]["way"][2:])}, job[0], None) for one in made]  # at the very back: its own planes would cover the background of the room
                if group:
                    found.append((own, group, outline(group)[1]))
            for own, group, top in found:
                out += spread(group, [Layer((0, 0), None, True, np.array(chosen[own]["at"]), 0, np.eye(2))], [view], under=any(q > .9 for o, _, q in found if o != own))
    return sorted(out, key=lambda p: p[4])


def job_of(files, level, places, o, t):
    """(order, kind, data, object, matrix, look) of something to draw, or None."""
    owner = t["m_GameObject"]["m_PathID"]
    if not t["m_Enabled"]:
        return None
    m, z, seen = places.world(places.transform(owner))
    if not seen or not t["m_Materials"] or not (look := files.look(level, t["m_Materials"][0])):
        return None
    if o.type.name == "SpriteRenderer" and files.placeholder(level, t):
        return None
    t["way"] = way = files.way(level, t["m_Materials"][0])
    late = 100 if way[3] > 2500 else 0  # see-through materials come after all others
    key = t["m_SortingLayer"] + late, t["m_SortingOrder"], way[3], -z
    for layer, order, far in places.sorted(places.transform(owner)):
        key = (layer + late, order, way[3], far, *key)
    return key, o.type.name, t, owner, m, look


def plane(piece):
    """The plane of a piece: 0 to 6 far away, 7 to 10 background, 11 and 12 where Kratos walks, 13 and 14 ground, 15 and more in front."""
    way = piece[3]["way"]; return way[1] if way[1] is not None else PLANES.get(piece[4][0] % 100 if piece[4][0] > 50 else piece[4][0], 16)


def art_of(files, level, asset, places, job, regions, skipped):
    """(pictures, color, matrix) of something to draw."""
    key, kind, t, owner, m, look = job
    if kind == "SpriteRenderer":
        made = files.sprite(level, t["m_Sprite"]); color = t["m_Color"]
        if t["m_DrawMode"] and made:
            made = resized(made, files.follow(level, t["m_Sprite"])[1], t)
        made = [made] if made else None
    else:
        batch = t["m_StaticBatchInfo"]
        if batch["subMeshCount"]:  # the shared mesh is already in world places
            root = t["m_StaticBatchRoot"]["m_PathID"]
            m = places.world(root)[0] if root else np.eye(3)
        back = np.linalg.inv(m); windows = []
        for r in regions:
            p = back @ np.array([[r[0], r[2], r[0], r[2]], [r[1], r[1], r[3], r[3]], [1, 1, 1, 1]]); windows.append((p[0].min(), p[1].min(), p[0].max(), p[1].max()))
        color, made = dict(r=1, g=1, b=1, a=1), files.tiles(
            level, asset, places.object(owner)["m_Component"], t["m_Materials"], batch["firstSubMesh"], batch["subMeshCount"], windows)
    if t["way"][0] == "effect" and made:
        name, material = files.follow(level, t["m_Materials"][0]); span = None
        if kind == "SpriteRenderer":
            where, sprite = files.follow(level, t["m_Sprite"]); span = files.spans.get((where, sprite.path_id))
        wide = max(np.hypot(*m[:2, 0]), np.hypot(*m[:2, 1])); fine = lambda one: max(1, min(PPU * wide / one[3], 1600 / max(one[0].size)))  # worked out at the pixels of the map, not at those of a small picture that is blown up
        made = [(one[0].resize((round(one[0].width * k), round(one[0].height * k)), Image.BILINEAR), *one[1:3], one[3] * k) if one[0].width and (k := fine(one)) > 1.3 else one for one in made]
        made = [(map_effects.effect(files, files.effects[name, material.path_id], one[0], color, span), *one[1:]) if one[0].width * one[0].height < 40_000_000 else one for one in made]; color = dict(r=1, g=1, b=1, a=1)
    if not made:
        skipped[kind] += 1
    return made or [], color, m


def draw(files, level, scene, parts, skies=()):
    """(pieces in drawing order, what was left out, color of the back). parts: [(box, boxes of its rooms)]."""
    asset = files.file(level); places = Places(asset); jobs, skipped = [], collections.Counter(); rooms = [r for _, mine in parts for r in mine]
    for o in asset.objects.values():
        if o.type.name not in ("SpriteRenderer", "MeshRenderer"):
            continue
        if (job := job_of(files, level, places, o, o.read_typetree())) and not places.under(places.transform(job[3]), BARRIER if job[2]["way"][0] in ("light", "shadow") else PASSING):
            jobs.append(job)
    if not jobs:
        return None
    jobs.sort(key=lambda j: j[0]); pieces, groups, layers = [], {}, scrolling(files, level, asset, places)
    regions = [(q[0] - 1, q[1] - 1, q[2] + 1, q[3] + 1) for q in rooms]; fences = {}; whole = View((0, 0, 0, 0), None, None, rooms)
    for job in jobs:
        key, kind, t, owner = job[:4]; chain, at, fence = [], places.transform(owner), None
        while at:
            own = asset.objects[at].read_typetree(); game = own["m_GameObject"]["m_PathID"]; at = own["m_Father"]["m_PathID"]
            if game in layers and (layers[game].factor.any() or layers[game].fixed):
                chain.append(game)
            elif game in layers and layers[game].box and layers[game].far == 2 and not fence:
                fence = game
        if chain and job[-1] == 2:
            continue
        clip = None; front = next((g for g in chain if layers[g].box and layers[g].far == 2), None) if chain else None
        if fence and not chain and (scene, places.object(owner)["m_Name"]) not in WHOLE or front:
            fence = fence if not chain else front
            if fence not in fences:
                b = layers[fence].box; mine = [q for q in rooms if all(e[1] + VIEW[i] / 2 - 1 > b[i] and e[0] - VIEW[i] / 2 + 1 < b[i + 2] for i, e in enumerate(whole.reach(q)))]; hard = None if len(mine) == len(rooms) else Fence(mine) if mine else 0; fences[fence] = hard, hard and hard.soft([q for q in rooms if q not in mine])
            clip = fences[fence][t["way"][0] in ("light", "shadow")]
            if clip == 0 and not chain:
                continue
            clip = clip and (clip.box, clip)  # for moving pieces only used when they are in front of the ground
        made, color, m = art_of(files, level, asset, places, job, regions, skipped)
        if (hole := GAPS.get((scene, places.object(owner)["m_Name"]))) and kind == "MeshRenderer":
            for art, *_ in made:
                a, b, c, d = hole; art.paste(art.crop((a, b - (d - b), c, b)).transpose(Image.FLIP_TOP_BOTTOM), (a, b))
        for one in made:
            piece = one, color, m, t, key, clip; what = (scene, places.object(owner)["m_Name"]) in {q[:2] for q in TOPS} and TOPS.get((scene, places.object(owner)["m_Name"], round(float(extent(piece)[3]), 1)))
            if what == "out":
                continue
            if type(what) is tuple:
                (art, px, py, ppu), (a, b, c, d) = one, what; e = extent(piece); a, c = (round((v - e[0]) * ppu) for v in (a, c)); d, b = (round((e[3] - v) * ppu) for v in (d, b)); under = art.crop((a, b, c, b + b - d)).transpose(Image.FLIP_TOP_BOTTOM)
                under.alpha_composite(art.crop((a, d, c, b))); art = art.copy(); art.paste(under, (a, d)); piece = ((art, px, py, ppu), *piece[1:]); what = None
            groups.setdefault(tuple(chain), []).append(len(pieces)); pieces.append(piece)
            if what:
                groups[tuple(chain)].append(len(pieces)); turn = [[-1, 0, 2 * extent(piece)[2] - .28], [0, 1, 0], [0, 0, 1]] if what == "right" else [[1, 0, 0], [0, -1, 2 * extent(piece)[3] - .06], [0, 0, 1]]; pieces.append((one, color, np.array(turn) @ m, t, key, clip))
    back = sky(files, level, asset, places, pieces); out = {}
    solid_ = lambda p: p[3]["way"][0] == "sprite"; depth = [plane(p) for p in pieces]
    last = max(((depth[n], pieces[n][4]) for chain, mine in groups.items() if chain for n in mine if depth[n] < NEAR and solid_(pieces[n])), default=(-99, ())); views = []
    for box, mine in parts:
        solid = [pieces[n] for n in groups.get((), ()) if (depth[n], pieces[n][4]) > last and depth[n] < 15 and solid_(pieces[n])]; views += joined(views_of(solid, box, mine), scene in APART)
    if scene in STAND:
        views = [w for v in views for w in v.levels(STAND[scene])]
    peers = mirrors([([pieces[n] for n in mine if depth[n] < NEAR], [layers[g] for g in chain]) for chain, mine in groups.items() if chain and any(depth[n] < NEAR for n in mine)])
    whole = [(chain, next((layers[g].box for g in chain if layers[g].box), None)) for chain, mine in groups.items() if any(layers[g].fixed for g in chain) and (far := [pieces[n] for n in mine if depth[n] < NEAR]) and outline(far)[1] > .9]  # skies
    for chain, mine in groups.items():
        moving = [layers[g] for g in chain]; front = [n for n in mine if depth[n] >= NEAR or not chain] if chain else mine
        if not moving:
            out.update({n: [pieces[n]] for n in mine}); continue
        for n in front:
            clip = pieces[n][5]; out[n] = [] if clip == 0 else [ahead(pieces[n], moving, clip[1].rooms if clip else rooms)]
        if rest := [(*pieces[n][:4], (n,), None) for n in mine if depth[n] < NEAR]:
            around = next((q.box for q in moving if q.box), None); under = any(q.fixed for q in moving) and any(c != chain and (b is None or around is None or all(abs(v - w) < 3 for v, w in zip(b, around))) for c, b in whole)
            for piece in spread(rest, moving, views, peers.get(tuple(around or ()), ()), under):
                n = piece[4][0]; out.setdefault(n, []).append((*piece[:4], pieces[n][4], piece[5]))
    return borrowed(files, level, scene, views, layers, skies, regions, skipped) + [p for n in sorted(out) for p in out[n]], skipped, back


def rooms_of(files, level):
    """The rooms of a level, as [name, active, corners]: what the camera can show, so all of the level that can be seen."""
    asset = files.file(level); places = Places(asset); owners, out = set(), []
    for o in asset.objects.values():
        if o.type.name == "MonoBehaviour":
            raw = o.get_raw_data()
            if files.scripts.get(struct.unpack_from("<q", raw, 20)[0]) in ("SceneScripts.RoomVolume", "SceneScripts.CameraBoundVolume"):
                owners.add(struct.unpack_from("<iq", raw, 0)[1])
    for o in asset.objects.values():
        if o.type.name != "PolygonCollider2D":
            continue
        t = o.read_typetree(); own = t["m_GameObject"]["m_PathID"]; place = places.transform(own)
        father = asset.objects[place].read_typetree()["m_Father"]["m_PathID"]
        up = asset.objects[father].read_typetree()["m_GameObject"]["m_PathID"] if father else 0
        holder = own if own in owners else up if up in owners else 0
        if not holder:
            continue
        m, _, seen = places.world(place); d = t["m_Offset"]
        for path in t["m_Points"]["m_Paths"]:
            p = m @ np.array([[v["x"] + d["x"] for v in path], [v["y"] + d["y"] for v in path], [1] * len(path)])
            out.append([places.object(holder)["m_Name"], seen, p[:2].T.round(2).tolist()])
    return out


def box_of(room):
    p = np.array(room[2]); return *p.min(0), *p.max(0)


def on_grid(box, grid):
    """How much of a box lies on the cells of the game's map, 0 to 1."""
    (w, h), cells, hit = grid["cell"], grid["cells"], 0
    for i in range(math.floor(box[0] / w), math.floor(box[2] / w) + 1):
        for j in range(math.floor(box[1] / h), math.floor(box[3] / h) + 1):
            if (i, j) in cells:
                hit += max(0, min(box[2], (i + 1) * w) - max(box[0], i * w)) * max(0, min(box[3], (j + 1) * h) - max(box[1], j * h))
    return hit / max(1e-6, (box[2] - box[0]) * (box[3] - box[1]))


def real_rooms(scene, rooms, grid):
    """([(box, rooms, whether they are inner rooms)], rooms that no player sees)."""
    main, inner, gone = [], [], []
    for r in rooms:
        box = box_of(r); wide, high = np.meshgrid(np.linspace(box[0] + .5, box[2] - .5, 24), np.linspace(box[1] + .5, box[3] - .5, 24)); taken = np.zeros(wide.shape, bool)
        for _, a, b, c, d in grid["rooms"] if not r[1] else ():
            taken |= (a <= wide) & (wide <= c) & (b <= high) & (high <= d)
        if taken.mean() > .3:  # another view of rooms that are there from the start
            gone.append(r); continue
        (main if on_grid(box_of(r), grid) >= .5 else inner if r[1] else gone).append(r)
    out = [(box, mine, False) for box, mine in groups(main)]
    ways = [tuple(p) for d in grid["doors"] for p in ((d["at"], d["to"]) if d["scene"] == scene else (d["to"],)) if p] + grid["exits"].get(scene, [])
    for box, mine in groups(inner):
        if any(box[0] - 2.5 <= x <= box[2] + 2.5 and box[1] - 2.5 <= y <= box[3] + 2.5 for x, y in ways):
            out.append((box, mine, True))
        else:
            gone += mine
    return out, gone


def read_grid(build):
    grid = json.load(open(os.path.join(ROOT, "dump", f"map_grid_{build}.json"))); grid["cells"] = {tuple(c) for c in grid["BackgroundTilemap"]}; grid["exits"] = {}
    for e in json.load(open(os.path.join(ROOT, "dump", f"chests_{build}.json"), encoding="utf-8"))["exits"]:
        grid["exits"].setdefault(e["from"], []).append(tuple(e["at"]))
    return grid


def tone(drawn, back):
    """The color for the empty part of a room: dark in caves and houses, the area's sky outside."""
    a = np.asarray(drawn.convert("RGBa").reduce(8).convert("RGBA")).reshape(-1, 4).astype(float); light = a[:, :3] @ (.3, .6, .1)
    a = a[(a[:, 3] > 200) & (light > 14)]
    if len(a) < 30:
        return (*back, 255)
    mean = a[:, :3].mean(0); share = min(1, max(0, (mean @ (.3, .6, .1) - 48) / 35))
    return tuple(int(v) for v in mean * .75 * (1 - share) + np.array(back) * share) + (255,)


def groups(rooms):
    """Rooms that touch each other, together."""
    out = []
    for room in rooms:
        p = np.array(room[2]); box = [*p.min(0) - .1, *p.max(0) + .1]; mine = [room]; rest = []
        for other_box, others in out:
            if box[0] < other_box[2] and other_box[0] < box[2] and box[1] < other_box[3] and other_box[1] < box[3]:
                box = [min(box[0], other_box[0]), min(box[1], other_box[1]), max(box[2], other_box[2]), max(box[3], other_box[3])]; mine += others
            else:
                rest.append((other_box, others))
        out = rest + [(box, mine)]
    return out


def picture(pieces, box, rooms, back, scale=PPU / SHRINK, files=None):
    """The part of a level inside a box, see-through outside the rooms."""
    x0, y0, x1, y1 = box
    w, h = int(round((x1 - x0) * scale)), int(round((y1 - y0) * scale))
    canvas = Image.new("RGBA", (w, h)); owner = np.zeros((h, w), np.uint8); hold = np.ones((h, w), np.float32); cover = np.ones((h, w), np.float32); full, last = np.zeros((h, w), np.float32), np.full((h, w), -1, np.int16)  # the plane that owns each pixel, as in the game's stencil buffer; whether the next view may still paint over it (hold), and how much of the pixel is of that plane (cover), and how much of the rest is already filled behind it (full), from which plane (last)
    for (art, px, py, ppu), color, m, t, _, clip in pieces:
        kind, level, test, _, blend, extra = t["way"]
        if rooms is None and kind in ("light", "shadow", "effect", "water", "fog"):
            continue
        # picture pixel -> world -> canvas pixel
        flip = np.diag([-1 if t.get("m_FlipX") else 1, -1 if t.get("m_FlipY") else 1, 1])
        a = np.array([[scale, 0, -x0 * scale], [0, -scale, y1 * scale], [0, 0, 1]]) @ m @ flip @ np.array([[1 / ppu, 0, px], [0, -1 / ppu, py + art.height / ppu], [0, 0, 1]])
        p = a @ np.array([[0, art.width, 0, art.width], [0, 0, art.height, art.height], [1, 1, 1, 1]])
        cx0, cy0 = np.floor(p[:2].min(1)).astype(int); cx1, cy1 = np.ceil(p[:2].max(1)).astype(int)
        cx0, cy0, cx1, cy1 = max(cx0, 0), max(cy0, 0), min(cx1, w), min(cy1, h)
        if clip:
            clip, view = clip; cx0, cy0, cx1, cy1 = max(cx0, round((clip[0] - x0) * scale)), max(cy0, round((y1 - clip[3]) * scale)), min(cx1, round((clip[2] - x0) * scale)), min(cy1, round((y1 - clip[1]) * scale))
        if cx1 <= cx0 or cy1 <= cy0 or abs(np.linalg.det(a)) < 1e-9:
            continue
        # Shrunk on its own first, or fine lines would flicker. Only the part in the box: some pieces are far larger.
        i = np.linalg.inv(a); q = i @ np.array([[cx0, cx1, cx0, cx1], [cy0, cy0, cy1, cy1], [1, 1, 1, 1]])
        if kind == "fog":  # it is soft: worked out at a lower resolution
            step = max(1, round(scale / 10)); x, y = (np.arange(a_, b_ + step, step) + .5 for a_, b_ in ((cx0, cx1), (cy0, cy1))); u, v = (i[0, 0] * x + i[0, 2]) / art.width, 1 - (i[1, 1] * y + i[1, 2]) / art.height
            own = np.asarray(art.getchannel("A").resize((64, 64))).astype(np.float32) / 255; own = own[np.clip((1 - v) * 64, 0, 63).astype(int)[:, None], np.clip(u * 64, 0, 63).astype(int)[None, :]]
            mist = map_effects.fog(files, files.effects[extra], u, v, np.hypot(*m[:2, 1]) / np.hypot(*m[:2, 0]), color); mist[..., 3] *= own; mist = Image.fromarray((mist * 255 + .5).astype(np.uint8))
            mist = mist.resize((mist.width * step, mist.height * step), Image.BILINEAR).crop((0, 0, int(cx1 - cx0), int(cy1 - cy0))); thick = ImageChops.multiply(mist.getchannel("A"), canvas.getchannel("A").crop((cx0, cy0, cx1, cy1)))
            if clip:
                thick = ImageChops.multiply(thick, view.cut((w, h), scale, x0, y1, (cx0, cy0, cx1, cy1)))
            mist.putalpha(thick); canvas.alpha_composite(mist, (int(cx0), int(cy0))); continue
        small = max(1, int(1 / math.sqrt(abs(np.linalg.det(a[:2, :2])))))
        ax, ay = (max(0, int(v) // small * small - small) for v in q[:2].min(1)); bx, by = (int(v) + 2 * small for v in q[:2].max(1))
        if min(bx, art.width) <= ax or min(by, art.height) <= ay:
            continue
        source = art.crop((ax, ay, min(bx, art.width), min(by, art.height)))
        if kind == "sprite" and extra is not None:
            source.putalpha(source.getchannel("A").point([255 if (v / 255) ** 2 * color["a"] >= extra else 0 for v in range(256)]))
        elif kind == "sprite" and not t.get("soft"):  # the game multiplies the color with alpha itself, and then blends with alpha again
            *bands, alpha = source.split(); soft = alpha.histogram()
            if sum(soft[8:248]):
                source = Image.merge("RGBA", [*(ImageChops.multiply(b, alpha) for b in bands), alpha])
        source = source.convert("RGBa")
        if small > 1:
            source = source.reduce(small)
        i = np.array([[1 / small, 0, -ax / small], [0, 1 / small, -ay / small], [0, 0, 1]]) @ i @ np.array([[1, 0, cx0], [0, 1, cy0], [0, 0, 1]])
        moved = source.transform((cx1 - cx0, cy1 - cy0), Image.AFFINE, i[:2].flatten().tolist(), Image.BILINEAR).convert("RGBA")
        moved = tint(moved, color if kind != "sprite" else {**color, "a": 1} if extra is not None else {**{k: color[k] * min(1, color["a"]) for k in "rgb"}, "a": color["a"]})
        firm = there_ = 1; fade = None
        if clip:
            seen = view.cut((w, h), scale, x0, y1, (cx0, cy0, cx1, cy1)); firm = np.clip(np.asarray(seen).astype(np.float32) / 127.5 - 1, 0, 1)
            if kind == "sprite" and getattr(view, "part", False):  # two that fade into each other: one of them is always there in full, or the sky would shine through
                seen = seen.point([min(255, 2 * v) for v in range(256)])
            if kind in ("light", "shadow"):
                fade = np.asarray(seen).astype(np.float32)[:, :, None] / 255; moved.putalpha(ImageChops.multiply(moved.getchannel("A"), seen.point([255 * (v > 0) for v in range(256)])))
            else:
                there_ = np.asarray(seen).astype(np.float32) / 255; moved.putalpha(ImageChops.multiply(moved.getchannel("A"), seen))
        if kind in ("effect", "water"):
            a = np.asarray(moved).astype(np.float32) / 255; here = np.asarray(canvas.crop((cx0, cy0, cx1, cy1))).astype(np.float32) / 255
            if kind == "water":
                bottom, high = p[1].max(), max(p[1].max() - p[1].min(), 1); rows = np.arange(cy0, cy1) + .5
                a = np.dstack([(color_ := map_effects.water(files, files.effects[extra], x0 + (np.arange(cx0, cx1) + .5) / scale, y1 - rows / scale, (bottom - rows) / high))[..., :3], color_[..., 3] * a[..., 3]])
            now = map_effects.blend(a, here[..., :3], extra if kind == "effect" else (5, 10)); wet = a[..., 3] + here[..., 3] * (1 - a[..., 3]) if kind == "water" or extra[1] == 10 else here[..., 3]
            canvas.paste(Image.fromarray((np.dstack([np.where(here[..., 3:] > 0, now, a[..., :3]), wet]) * 255 + .5).astype(np.uint8)), (int(cx0), int(cy0))); continue
        mine = owner[cy0:cy1, cx0:cx1]
        if kind in ("light", "shadow"):
            a = np.asarray(moved).astype(np.float32); share = a[:, :, 3:] / 255
            if test:
                share = share * ((mine == level) * cover[cy0:cy1, cx0:cx1])[:, :, None]
            if not share.any():
                continue
            here = np.asarray(canvas.crop((cx0, cy0, cx1, cy1))).astype(np.float32); under_ = here[:, :, :3]
            if kind == "shadow":
                new = under_ + (a[:, :, :3] * share - under_) * share
            else:  # a light makes what is there brighter (2), or is added to it
                new = under_ + a[:, :, :3] * share * (under_ / 255 if blend == 2 else 1) * (extra or 1)
            if fade is not None and kind == "light" and blend != 2:
                new = under_ + (new - under_) * fade
            elif fade is not None:  # half of it from one view and half from the next is a whole one
                new = under_ * (np.maximum(new, 0) / np.maximum(under_, 1)) ** fade
            here[:, :, :3] = np.minimum(new, 255); canvas.paste(Image.fromarray(here.astype(np.uint8)), (int(cx0), int(cy0))); continue
        if test:
            free = mine <= level if test == 7 else mine < level; behind = None
            if clip and getattr(view, "part", False):  # the next room's picture of the same plane, over the one that fades out
                free = free | (mine == level) & (hold[cy0:cy1, cx0:cx1] < .99); behind = np.where(mine > level, np.clip(2 - 2 * cover[cy0:cy1, cx0:cx1], 0, 1) * np.where(level > last[cy0:cy1, cx0:cx1], 1, 1 - full[cy0:cy1, cx0:cx1]), 0)  # what lies behind one that is only half there goes away softly
            a = np.asarray(moved.getchannel("A")); solid = a > max(2, 127 * min(1, color["a"]))
            if not free.all():
                moved.putalpha(Image.fromarray(np.where(free, a, 0 if behind is None else a * behind).astype(np.uint8)))
            if behind is not None:
                put = np.where(behind > 0, a / 255, 0); was = full[cy0:cy1, cx0:cx1]; full[cy0:cy1, cx0:cx1] = np.where(level > last[cy0:cy1, cx0:cx1], np.maximum(was, put), 1 - (1 - was) * (1 - put)); last[cy0:cy1, cx0:cx1][put > .1] = np.maximum(last[cy0:cy1, cx0:cx1], level)[put > .1]
            full[cy0:cy1, cx0:cx1][free & solid] = 0; last[cy0:cy1, cx0:cx1][free & solid] = -1; now_, part_ = there_ if type(there_) is int else there_[free & solid], cover[cy0:cy1, cx0:cx1]; part_[free & solid] = np.where(mine[free & solid] == level, 1 - (1 - part_[free & solid]) * (1 - now_), now_)
            mine[free & solid] = level; there = hold[cy0:cy1, cx0:cx1]; there[free & solid] = firm if clip is None or type(firm) is int else firm[free & solid]
        canvas.alpha_composite(moved, (int(cx0), int(cy0)))
    if rooms:
        mask, under, drawn = Image.new("L", canvas.size), Image.new("RGBA", canvas.size), canvas.getchannel("A")
        for _, _, corner in rooms:
            shape = [((x - x0) * scale, (y1 - y) * scale) for x, y in corner]; ImageDraw.Draw(mask).polygon(shape, fill=255)
            left, top = (int(min(p[i] for p in shape)) for i in (0, 1)); right, low = (int(max(p[i] for p in shape)) for i in (0, 1))
            if np.asarray(drawn.crop((left, top, right, low)).reduce(4)).mean() > 60:  # a nearly empty room stays see-through
                ImageDraw.Draw(under).polygon(shape, fill=tone(canvas.crop((left, top, right, low)), back))
        under.alpha_composite(canvas); canvas = under
        canvas.putalpha(ImageChops.multiply(canvas.getchannel("A"), mask))
    return canvas


def work(job):
    media, index, path, out, build = job
    start, scene = time.time(), path.split("/")[-1]
    FADES.clear(); NARROW.clear(); ONE.clear(); TRIMMED.clear(); PATCHED.clear(); HOLES.clear(); LINES.clear(); WIDER.clear(); HIGH.clear()
    files = FILES.setdefault(media, Files(media)); level = f"level{index}"
    grid = GRID.get(build) or GRID.setdefault(build, read_grid(build)); parted, gone = real_rooms(scene, rooms_of(files, level), grid); rooms = []
    made = draw(files, level, scene, [(tuple(map(float, box)), [tuple(map(float, box_of(r))) for r in mine]) for box, mine, _ in parted], grid["skies"])
    if not made or not made[0] or not parted:
        return scene, f"nothing to draw, {len(gone)} rooms that no player sees", 0
    pieces, skipped, back = made; parts = []; colors = map_grading.volumes(files, level, Places(files.file(level)))
    os.makedirs(out, exist_ok=True)
    for n, (box, mine, inner) in enumerate(parted):
        rooms += [[*room, n] for room in mine]
        p = np.array([c for room in mine for c in room[2]]); x0, y0 = p.min(0); x1, y1 = p.max(0)
        whole = picture(pieces, (x0, y0, x1, y1), mine, back, files=files); scale = PPU / SHRINK
        for a, b, c, d in BARE.get(scene, ()):
            if x0 < c and a < x1 and y0 < d and b < y1:
                a, b, c, d = (round(q) for q in ((max(a, x0) - x0) * scale, (y1 - min(d, y1)) * scale, (min(c, x1) - x0) * scale, (y1 - b) * scale)); whole.paste(whole.getpixel((a + 9, d + 9)), (a, b, c, d + 3))
        whole = map_grading.colored(whole, colors, (x0, y0, x1, y1), [tuple(map(float, box_of(r))) for r in mine], VIEW)
        small = whole.convert("RGBa").reduce(8).convert("RGBA"); name = f"{scene}.{n}"
        small.save(os.path.join(out, name + ".webp"), quality=75, method=4)
        part = {"small": name, "inner": inner, "x": round(x0, 2), "y": round(y1, 2), "w": whole.width / scale, "h": whole.height / scale, "mid": [], "cuts": []}
        middle = whole.convert("RGBa").reduce(MIDDLE).convert("RGBA")
        for key, art, sign, unit in ("mid", middle, "m", scale / MIDDLE), ("cuts", whole, "", scale):
            for top in range(0, art.height, CUT):
                for left in range(0, art.width, CUT):
                    cut = art.crop((left, top, min(left + CUT, art.width), min(top + CUT, art.height)))
                    if cut.getchannel("A").getbbox():
                        title = f"{name}.{sign}{left // CUT}.{top // CUT}"; cut.save(os.path.join(out, title + ".webp"), quality=80, method=2)
                        part[key].append([title, round(x0 + left / unit, 3), round(y1 - top / unit, 3), round(cut.width / unit, 3), round(cut.height / unit, 3)])
        parts.append(part)
    json.dump({"area": scene, "rooms": rooms, "gone": gone, "parts": parts}, open(os.path.join(out, scene + ".json"), "w"))
    return scene, f"{len(pieces)} pieces, {len(rooms)} rooms in {len(parts)} parts, {len(gone)} rooms that no player sees, left out {dict(skipped)}{', faded ' + str(FADES) if FADES else ''}{', columns ' + str(NARROW) if NARROW else ''}{', one window ' + str(ONE) if ONE else ''}{', filled squares ' + str(len(PATCHED)) if PATCHED else ''}{', trimmed tiles ' + str(len(TRIMMED)) + ' layers, ' + str(sum(TRIMMED)) if TRIMMED else ''}{', high ' + str(HIGH) + str(LINES) if LINES else ''}{', water ' + str(WIDER) if WIDER else ''}{', holes ' + str(HOLES) if any(HOLES) else ''}", time.time() - start


FILES, GRID, PLACES = {}, {}, {}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--build", default="1.01"); ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--only", nargs="*"); ap.add_argument("--out", default=os.path.join(ROOT, "dump", "map"))
    a = ap.parse_args(); media = GAME.format(a.build)
    Files(media).tables()
    jobs = [(media, i, s, a.out, a.build) for i, s in enumerate(scenes(media)) if not a.only or s.split("/")[-1] in a.only]
    with ProcessPoolExecutor(min(a.workers, len(jobs))) as pool:
        started = {pool.submit(work, j): j[2] for j in jobs}
        for done in as_completed(started):
            try:
                print("{}: {}, {:.0f} s".format(*done.result()), flush=True)
            except Exception as error:
                print("FAILED", started[done], repr(error), flush=True)


if __name__ == "__main__":
    sys.exit(main())
