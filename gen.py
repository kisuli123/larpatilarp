"""LarpCosmetics generator (single file).
Builds all cosmetic models (CosmeticModels.java) and every PNG texture.
Run from the repository root:   python gen.py        (needs: pip install numpy pillow)
"""

# ======== core ========
"""Tiny model DSL: nodes with boxes -> UV atlas -> Java ModelPart code + PNG textures + matplotlib preview."""
import math


class Box:
    def __init__(self, pos, size, mat, kw):
        self.pos, self.size, self.mat, self.kw = pos, size, mat, kw
        self.u = self.v = 0


class Node:
    def __init__(self, name, origin=(0, 0, 0), rot=(0, 0, 0)):
        self.name, self.origin, self.rot = name, origin, rot
        self.boxes, self.children = [], []

    def box(self, x, y, z, w, h, d, mat, **kw):
        self.boxes.append(Box((x, y, z), (w, h, d), mat, kw))
        return self

    def child(self, name, origin=(0, 0, 0), rot=(0, 0, 0)):
        n = Node(name, origin, rot)
        self.children.append(n)
        return n


class Model:
    """K = how many model units make one Minecraft pixel (the renderer scales by 1/K)."""

    def __init__(self, mid, K, size=(256, 256)):
        self.id, self.K, self.W, self.H = mid, K, size[0], size[1]
        self.tops = []      # root-level nodes (exported parts)
        self.exports = []   # java field names, same order as tops

    def top(self, field, origin=(0, 0, 0), rot=(0, 0, 0)):
        n = Node(field.lower(), origin, rot)
        self.tops.append(n)
        self.exports.append(field)
        return n

    def all_boxes(self):
        out = []

        def walk(n):
            out.extend(n.boxes)
            for c in n.children:
                walk(c)

        for t in self.tops:
            walk(t)
        return out

    def pack(self):
        """Shelf-pack every box's unfolded UV cross into the atlas; the atlas doubles until everything fits."""
        boxes = self.all_boxes()
        items = []
        for b in boxes:
            w, h, d = (math.ceil(v) for v in b.size)
            items.append((b, 2 * (w + d) + 1, d + h + 1))
        items.sort(key=lambda t: -t[2])
        while True:
            x = y = shelf = 0
            ok = True
            for b, bw, bh in items:
                if x + bw > self.W:
                    x, y, shelf = 0, y + shelf, 0
                if y + bh > self.H or bw > self.W:
                    ok = False
                    break
                b.u, b.v = x, y
                x += bw
                shelf = max(shelf, bh)
            if ok:
                return boxes
            if self.W >= 1024:
                raise RuntimeError(f"atlas {self.id} does not fit in 1024")
            self.W, self.H = self.W * 2, self.H * 2


# ---------------- Java emission ----------------
def f(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return (s if s not in ("", "-0") else "0") + "F"


def emit_node(node, parent_var, lines, counter, top=False):
    var = f"n{counter[0]}"
    counter[0] += 1
    b = ["ModelPartBuilder.create()"]
    for bx in node.boxes:
        x, y, z = bx.pos
        w, h, d = bx.size
        b.append(f".uv({bx.u}, {bx.v}).cuboid({f(x)}, {f(y)}, {f(z)}, {f(w)}, {f(h)}, {f(d)})")
    ox, oy, oz = node.origin
    rx, ry, rz = node.rot
    name = node.name if top else f"{node.name}{counter[0]}"
    lines.append(f'\t\tModelPartData {var} = {parent_var}.addChild("{name}", '
                 f'{"".join(b)}, ModelTransform.of({f(ox)}, {f(oy)}, {f(oz)}, {f(rx)}, {f(ry)}, {f(rz)}));')
    for c in node.children:
        emit_node(c, var, lines, counter)


def java_method(model):
    """Static Java method build_<id>() returning the exported ModelParts in export order."""
    lines = [f"\tprivate static ModelPart[] build_{model.id}() {{",
             "\t\tModelData data = new ModelData();",
             "\t\tModelPartData root = data.getRoot();"]
    counter = [0]
    for t in model.tops:
        emit_node(t, "root", lines, counter, top=True)
    lines.append(f"\t\tModelPart built = TexturedModelData.of(data, {model.W}, {model.H}).createModel();")
    names = ", ".join(f'built.getChild("{t.name}")' for t in model.tops)
    lines.append(f"\t\treturn new ModelPart[]{{{names}}};")
    lines.append("\t}")
    return "\n".join(lines)


# ---------------- transforms for the preview ----------------
def rot_matrix(rx, ry, rz):
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    Rx = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    Ry = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    Rz = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]
    return matmul(Rz, matmul(Ry, Rx))   # Z * Y * X, like ModelPart


def matmul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def apply(m, p):
    return tuple(sum(m[i][k] * p[k] for k in range(3)) for i in range(3))


def world_boxes(node, parent_m=None, parent_o=(0, 0, 0)):
    """Yield (Box, rotation matrix, origin) in the top node's parent space."""
    pm = parent_m or [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    o = tuple(parent_o[i] + apply(pm, node.origin)[i] for i in range(3))
    m = matmul(pm, rot_matrix(*node.rot))
    for b in node.boxes:
        yield b, m, o
    for c in node.children:
        yield from world_boxes(c, m, o)


# ======== paint ========
"""Procedural, vectorised material painters. Every material gets a Ctx and returns an (h, w, 3) float RGB array."""
import math
import numpy as np


# ---------------- noise helpers ----------------
def h2(x, y, seed=0):
    x = np.asarray(x).astype(np.int64)
    y = np.asarray(y).astype(np.int64)
    n = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return (n & 0xFFFF) / 65535.0


def vn(x, y, seed=0):
    x, y = np.asarray(x, float), np.asarray(y, float)
    x0, y0 = np.floor(x), np.floor(y)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = h2(x0, y0, seed), h2(x0 + 1, y0, seed)
    c, d = h2(x0, y0 + 1, seed), h2(x0 + 1, y0 + 1, seed)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(x, y, seed=0, octaves=4):
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        total = total + amp * vn(x * (2 ** o), y * (2 ** o), seed + o * 11)
        norm += amp
        amp *= 0.5
    return total / norm


def smooth(a, b, t):
    t = np.clip((t - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(c0, c1, t):
    c0, c1 = np.asarray(c0, float), np.asarray(c1, float)
    t = np.asarray(t, float)[..., None]
    return c0 * (1 - t) + c1 * t


def ramp(stops, t):
    """stops = [(pos, (r,g,b)), ...] sorted; t array -> rgb array."""
    t = np.clip(np.asarray(t, float), 0, 1)
    out = np.zeros(t.shape + (3,))
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (t >= p0) & (t <= p1)
        k = np.where(m, (t - p0) / max(p1 - p0, 1e-6), 0)
        seg = mix(c0, c1, k)
        out = np.where(m[..., None], seg, out)
    return out


class Ctx:
    def __init__(self, face, fw, fh, box, pal):
        self.face, self.fw, self.fh, self.box, self.pal = face, fw, fh, box, pal
        self.kw = box.kw
        self.Y, self.X = np.mgrid[0:fh, 0:fw]
        self.U = (self.X + 0.5) / fw
        self.V = (self.Y + 0.5) / fh
        # global (continuous across boxes) coordinates for the big faces
        gx = self.kw.get("gx", (0, 1))
        gy = self.kw.get("gy", (0, 1))
        self.GX = gx[0] + (gx[1] - gx[0]) * self.U
        self.GY = gy[0] + (gy[1] - gy[0]) * self.V
        self.big = face in ("left", "right")

    def bevel(self, rgb, amt=16):
        e = (self.X == 0) * 1.0 + (self.Y == 0) * 1.0 - (self.X == self.fw - 1) * 1.0 - (self.Y == self.fh - 1) * 1.0
        return rgb + e[..., None] * amt


# ---------------- materials ----------------
def m_gold(c):
    sheen = 0.5 + 0.5 * np.sin((c.U * 3 + c.V * 2) * 6.283)
    t = np.clip(0.25 + 0.55 * c.V + 0.25 * sheen, 0, 1)
    rgb = mix(c.pal.get("gold_dark", (150, 100, 20)), c.pal.get("gold_light", (255, 228, 120)), t)
    rgb = rgb + (vn(c.X * 0.35, c.Y * 2.5, 5) - 0.5)[..., None] * 26
    rgb = rgb - ((c.X + c.Y) % 7 == 0)[..., None] * 12            # fine engraving lines
    return c.bevel(rgb, 20)


def m_steel(c):
    tone = c.kw.get("tone", 1.0)
    t = np.clip(0.3 + 0.5 * (1 - c.V) + 0.2 * np.sin(c.U * 5), 0, 1)
    rgb = mix((70, 74, 84), (214, 220, 232), t) * tone
    rgb = rgb + (vn(c.X * 0.4, c.Y * 3, 9) - 0.5)[..., None] * 22
    return c.bevel(rgb, 18)


def m_dark(c):
    rgb = mix((24, 24, 30), (62, 62, 72), np.clip(1 - c.V + 0.2 * vn(c.X * .5, c.Y * .5, 3), 0, 1))
    return c.bevel(rgb, 10)


def m_solid(c):
    col = c.kw.get("color", (128, 128, 128))
    if isinstance(col, str):
        col = c.pal[col]
    noise = c.kw.get("noise", 12)
    rgb = np.ones((c.fh, c.fw, 3)) * np.asarray(col, float)
    rgb = rgb + (h2(c.X, c.Y, 17) - 0.5)[..., None] * noise
    rgb = rgb * (0.9 + 0.2 * (1 - c.V))[..., None]
    return c.bevel(rgb, c.kw.get("bevel", 8))


def m_velvet(c):
    col = c.kw.get("color", c.pal.get("velvet", (90, 40, 150)))
    if isinstance(col, str):
        col = c.pal[col]
    weave = 0.92 + 0.08 * np.sin(c.X * 2.2) * np.sin(c.Y * 2.2)
    rgb = np.asarray(col, float) * weave[..., None] * (0.8 + 0.3 * (1 - c.V))[..., None]
    rgb = rgb + (vn(c.X * 0.7, c.Y * 0.7, 21) - 0.5)[..., None] * 18
    if c.kw.get("stars"):
        s = h2(c.X, c.Y, 33) > 0.965
        rgb = np.where(s[..., None], (255, 240, 150), rgb)
    return c.bevel(rgb, 8)


def m_gem(c):
    col = np.asarray(c.kw.get("color", (200, 20, 40)), float)
    dx, dy = c.U - 0.5, c.V - 0.5
    ang = np.arctan2(dy, dx)
    facet = 0.65 + 0.35 * np.cos(np.round(ang / (math.pi / 4)) * (math.pi / 4) * 2 + 0.7)
    rad = np.clip(1 - 1.5 * np.sqrt(dx * dx + dy * dy), 0, 1)
    rgb = col * (facet * (0.55 + 0.6 * rad))[..., None] + 90 * (rad ** 4)[..., None]
    return rgb


def m_pearl(c):
    dx, dy = c.U - 0.4, c.V - 0.35
    r = np.sqrt(dx * dx + dy * dy)
    return mix((250, 248, 240), (150, 150, 165), np.clip(r * 1.4, 0, 1)) + 12 * h2(c.X, c.Y, 4)[..., None]


def m_grip(c):
    base = np.asarray(c.pal.get("grip", (36, 34, 40)), float)
    d1 = ((c.X + c.Y) % 6)
    d2 = ((c.X - c.Y) % 6)
    line = ((d1 == 0) | (d2 == 0)).astype(float)
    cell = 0.8 + 0.35 * (vn(c.X * 0.8, c.Y * 0.8, 6))
    rgb = base * cell[..., None] * (1 - 0.55 * line)[..., None] + 18 * (1 - line)[..., None]
    return c.bevel(rgb, 8)


def m_wrap(c):
    """Tsuka-ito: braided diamond wrap, colour from palette."""
    base = np.asarray(c.pal.get("wrap", (24, 24, 40)), float)
    d1 = ((c.X + c.Y) % 8)
    d2 = ((c.X - c.Y) % 8)
    lat = np.minimum(d1, d2)
    rgb = base * (0.6 + 0.12 * lat)[..., None]
    rgb = np.where(((d1 == 0) | (d2 == 0))[..., None], base * 0.4, rgb)
    return c.bevel(rgb + (h2(c.X, c.Y, 2) - 0.5)[..., None] * 10, 6)


def _lum_blade(c, GX, GY):
    """Bevelled, fullered blade shading in 0.3..1.25."""
    spine = smooth(0.0, 0.18, GY) * 0.25
    bevel = smooth(0.74, 0.92, GY) * 0.45
    fuller = -0.30 * (smooth(0.20, 0.27, GY) - smooth(0.36, 0.43, GY)) * c.kw.get("fuller", 1.0)
    brush = (vn(GX * 70, GY * 5, 8) - 0.5) * 0.12
    return np.clip(0.55 + spine + bevel + fuller + brush, 0.25, 1.3)


def m_blade(c):
    fin = c.pal.get("finish", "steel")
    if not c.big:   # spine / edge / tip faces
        return c.bevel(mix((110, 114, 124), (235, 238, 245), np.full((c.fh, c.fw), 0.5 if c.face != "bottom" else 0.9)), 8)
    GX, GY = c.GX, c.GY
    lum = _lum_blade(c, GX, GY)
    if fin == "fade":
        base = ramp([(0, (255, 170, 40)), (0.5, (255, 70, 125)), (1, (130, 60, 235))], GX)
        rgb = base * (0.45 + 0.75 * lum)[..., None]
    elif fin == "crimson":
        n = fbm(GX * 9, GY * 5, 3, 4)
        web = (1 - np.abs(2 * n - 1)) ** 7
        base = mix((18, 18, 22), (215, 28, 34), np.clip(web * 1.6, 0, 1))
        rgb = base * (0.55 + 0.7 * lum)[..., None]
    elif fin == "gold":
        base = ramp([(0, (160, 105, 20)), (0.5, (255, 215, 90)), (1, (200, 150, 40))], 0.5 * GX + 0.5 * (1 - GY))
        rgb = base * (0.5 + 0.7 * lum)[..., None]
    elif fin == "astral":
        n = fbm(GX * 6, GY * 4, 5, 4)
        base = ramp([(0, (14, 8, 52)), (0.5, (70, 30, 150)), (1, (50, 150, 255))], n)
        star = h2(np.floor(GX * c.fw * 1.0), np.floor(GY * c.fh * 1.0), 77) > 0.975
        rgb = base * (0.5 + 0.7 * lum)[..., None]
        rgb = np.where(star[..., None], (240, 240, 255), rgb)
    elif fin == "frost":
        n = fbm(GX * 12, GY * 6, 8, 4)
        crack = (1 - np.abs(2 * n - 1)) ** 9
        base = mix((120, 190, 240), (235, 250, 255), np.clip(crack * 2 + 0.3 * n, 0, 1))
        rgb = base * (0.55 + 0.6 * lum)[..., None]
    else:  # steel
        rgb = mix((92, 96, 106), (232, 236, 246), np.clip(lum - 0.2, 0, 1))
        hamon = kw_hamon = c.kw.get("hamon")
        if hamon:
            w = 0.5 + 0.5 * np.sin(GX * 40 + 3 * vn(GX * 9, 0, 1))
            line = smooth(0.62, 0.7, GY + 0.05 * w) * (1 - smooth(0.74, 0.82, GY + 0.05 * w))
            rgb = rgb + line[..., None] * 38
    return rgb


def m_feather(c):
    f0 = c.pal.get("f0", (245, 245, 250))
    f1 = c.pal.get("f1", (200, 210, 235))
    f2 = c.pal.get("f2", None)
    t = c.V ** 1.2
    base = mix(f0, f1, t) if f2 is None else ramp([(0, f0), (0.65, f1), (1, f2)], t)
    centre = abs(c.U - 0.5) < (0.5 / c.fw) + 0.001
    barb = ((c.Y + (np.abs(c.X - c.fw / 2.0) * 2).astype(int)) % 3 == 0)
    rgb = base * (0.95 - 0.1 * barb)[..., None] + (h2(c.X, c.Y, 3) - 0.5)[..., None] * 12
    rgb = np.where(centre[..., None], np.asarray(base) * 1.12 + 10, rgb)
    return c.bevel(rgb, 6)


def m_bone(c):
    rgb = mix(c.pal.get("bone0", (225, 215, 195)), c.pal.get("bone1", (170, 160, 140)), c.V)
    return c.bevel(rgb + (vn(c.X, c.Y * 0.4, 12) - 0.5)[..., None] * 24, 10)


def m_horn(c):
    t = np.clip(c.kw.get("seg", 0.0) + 0.12 * c.V, 0, 1)
    base = mix(c.pal.get("horn0", (50, 28, 28)), c.pal.get("horn1", (232, 222, 196)), t ** 1.1)
    ridge = 0.82 + 0.18 * np.sin(c.V * math.pi * 2)
    return c.bevel(base * ridge[..., None] + (vn(c.X * 2, c.Y * 0.6, 4) - 0.5)[..., None] * 18, 10)


def m_halo(c):
    t = 0.5 + 0.5 * np.sin(c.X * 0.9 + c.Y * 0.5)
    return mix((255, 236, 150), (255, 255, 235), t) + (h2(c.X, c.Y, 8) - 0.5)[..., None] * 10


def m_glow(c):
    col = np.asarray(c.pal.get("glow", (60, 220, 255)), float)
    if c.pal.get("finish") == "fade":
        col = ramp([(0, (255, 170, 40)), (0.5, (255, 70, 125)), (1, (130, 60, 235))], c.GX)
    elif c.pal.get("finish") == "astral":
        col = ramp([(0, (120, 60, 240)), (1, (60, 170, 255))], c.GX)
    if c.face in ("front", "back"):
        t = np.maximum(np.abs(c.U - 0.5), np.abs(c.V - 0.5)) * 2
    elif c.face in ("left", "right"):
        t = np.abs(c.V - 0.5) * 2
    else:
        t = np.abs(c.U - 0.5) * 2
    t = np.clip(t, 0, 1)
    core = np.array([255, 255, 255], float)
    rgb = mix(core, col, t ** 0.6) if col.ndim == 1 else mix(core, col, t ** 0.6)
    return rgb + (h2(c.X, c.Y, 14) - 0.5)[..., None] * 8


def m_cape(c):
    i, n = c.kw["slice"]
    GV = (i + c.V) / n                         # continuous 0..1 down the whole cape
    U = c.U
    style = c.pal.get("style", "galaxy")
    pleat = 0.86 + 0.14 * np.sin(U * 6.283 * 3.5 + 0.8 * vn(U * 3, GV * 4, 5))
    if style == "galaxy":
        base = ramp([(0, (110, 40, 200)), (0.55, (200, 60, 190)), (1, (70, 20, 120))], GV)
        base = base + (h2(c.X, c.Y + i * 7, 5) > 0.985)[..., None] * 140
    elif style == "astral":
        nb = fbm(U * 4, GV * 6, 12, 4)
        base = ramp([(0, (10, 8, 44)), (0.5, (64, 28, 150)), (1, (50, 140, 255))], nb * (0.5 + 0.7 * (1 - GV)))
        base = np.where((h2(c.X, c.Y + i * 16, 41) > 0.975)[..., None], (245, 245, 255), base)
    elif style == "flame":
        base = ramp([(0, (60, 8, 6)), (0.45, (190, 30, 10)), (0.8, (255, 130, 20)), (1, (255, 225, 80))], GV)
        tongue = 0.82 + 0.1 * np.sin(U * 40 + 4 * vn(U * 8, GV * 3, 2)) + 0.05 * vn(U * 20, GV * 10, 7)
        base = np.where((GV > tongue)[..., None], (255, 220, 70), base)
    elif style == "ocean":
        base = ramp([(0, (60, 210, 210)), (0.5, (20, 110, 190)), (1, (8, 30, 100))], GV)
        wave = np.sin(U * 24 + GV * 30 + 3 * vn(U * 5, GV * 5, 9))
        base = base + (wave > 0.82)[..., None] * 60
    else:  # mono: heraldic black/white
        base = np.where((np.abs(U - 0.5) < 0.12)[..., None], (235, 235, 238), (22, 22, 26))
        base = np.where(((np.abs(U - 0.5) < 0.03) | (np.abs(np.abs(U - 0.5) - 0.18) < 0.015))[..., None], (190, 160, 70), base)
    rgb = np.asarray(base, float) * pleat[..., None]
    rgb = np.where((GV > 0.955)[..., None], np.asarray(c.pal.get("trim", (230, 190, 80)), float) * (0.85 + 0.2 * pleat[..., None]), rgb)
    rgb = rgb * np.where((U < 0.04) | (U > 0.96), 0.7, 1.0)[..., None]
    return rgb + (h2(c.X, c.Y + i * 5, 6) - 0.5)[..., None] * 10


def m_fx(c):
    """Glowing effect material: bright core in the middle of each face, theme colour at the edges."""
    fx0 = np.asarray(c.pal.get("fx0", (255, 255, 255)), float)
    fx1 = np.asarray(c.pal.get("fx1", (255, 255, 255)), float)
    t = np.clip(np.maximum(np.abs(c.U - 0.5), np.abs(c.V - 0.5)) * 2, 0, 1)
    rgb = mix(fx1, fx0, t ** 0.7)
    return rgb + (h2(c.X, c.Y, 31) - 0.5)[..., None] * 14


GLYPHS = [  # simple runic strokes in 0..1 coordinates
    [[(0.5, 0.1), (0.5, 0.9)], [(0.5, 0.35), (0.8, 0.15)], [(0.5, 0.6), (0.8, 0.4)]],
    [[(0.3, 0.1), (0.3, 0.9)], [(0.3, 0.1), (0.7, 0.3), (0.7, 0.9)]],
    [[(0.35, 0.1), (0.35, 0.9)], [(0.35, 0.3), (0.7, 0.5), (0.35, 0.7)]],
    [[(0.35, 0.1), (0.35, 0.9)], [(0.35, 0.15), (0.7, 0.35)], [(0.35, 0.4), (0.7, 0.6)]],
    [[(0.35, 0.1), (0.35, 0.9)], [(0.35, 0.1), (0.7, 0.3), (0.35, 0.5), (0.7, 0.9)]],
    [[(0.7, 0.2), (0.35, 0.5), (0.7, 0.8)]],
]


def m_rune(c):
    from PIL import Image, ImageDraw
    fx0 = tuple(int(v) for v in c.pal.get("fx0", (255, 255, 255)))
    fx1 = tuple(int(v) for v in c.pal.get("fx1", (255, 255, 255)))
    if c.face not in ("front", "back"):
        return np.ones((c.fh, c.fw, 3)) * np.asarray(fx0, float) * 0.7
    im = Image.new("RGB", (c.fw, c.fh), (14, 12, 26))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, c.fw - 1, c.fh - 1], outline=tuple(int(v * 0.85) for v in fx0))
    d.rectangle([1, 1, c.fw - 2, c.fh - 2], outline=tuple(int(v * 0.3) for v in fx0))
    mx, my = c.fw * 0.12, c.fh * 0.1
    for stroke in GLYPHS[c.kw.get("glyph", 0) % len(GLYPHS)]:
        pts = [(mx + x * (c.fw - 2 * mx), my + y * (c.fh - 2 * my)) for x, y in stroke]
        d.line(pts, fill=fx0, width=3)
        d.line(pts, fill=fx1, width=1)
    return np.asarray(im, float)


MATERIALS = {
    "gold": m_gold, "steel": m_steel, "dark": m_dark, "solid": m_solid, "velvet": m_velvet, "gem": m_gem,
    "pearl": m_pearl, "grip": m_grip, "wrap": m_wrap, "blade": m_blade, "feather": m_feather, "bone": m_bone,
    "horn": m_horn, "halo": m_halo, "glow": m_glow, "cape": m_cape, "fx": m_fx, "rune": m_rune,
}


def paint_model(model, pal):
    """Return an (H, W, 4) uint8 atlas for this model with the given palette."""
    from PIL import Image
    atlas = np.zeros((model.H, model.W, 4), dtype=np.uint8)
    for b in model.all_boxes():
        w, h, d = (math.ceil(v) for v in b.size)
        faces = {
            "top": (b.u + d, b.v, w, d), "bottom": (b.u + d + w, b.v, w, d),
            "right": (b.u, b.v + d, d, h), "front": (b.u + d, b.v + d, w, h),
            "left": (b.u + d + w, b.v + d, d, h), "back": (b.u + 2 * d + w, b.v + d, w, h),
        }
        mat = MATERIALS[b.mat]
        for name, (x0, y0, fw, fh) in faces.items():
            if fw <= 0 or fh <= 0:
                continue
            ctx = Ctx(name, fw, fh, b, pal)
            rgb = np.clip(mat(ctx), 0, 255)
            atlas[y0:y0 + fh, x0:x0 + fw, :3] = rgb.astype(np.uint8)
            atlas[y0:y0 + fh, x0:x0 + fw, 3] = 255
    return Image.fromarray(atlas, "RGBA")


# ======== models ========
"""Specs for every cosmetic model. Units: K model units = 1 Minecraft pixel. +Y is DOWN, front is -Z."""
import math


# ---------- helpers ----------
def ring_xz(node, n, R, y, L, thick, height, mat, **kw):
    """Horizontal ring of n boxes around the Y axis."""
    for i in range(n):
        th = 2 * math.pi * i / n
        seg = node.child(f"r{i}", (R * math.cos(th), y, R * math.sin(th)), (0, -(th + math.pi / 2), 0))
        seg.box(-L / 2, -height / 2, -thick / 2, L, height, thick, mat, **kw)


def ring_yz(node, n, R, cy, cz, L, thick, height, mat, **kw):
    """Ring in the YZ plane (axis = X) of n boxes; box length runs along the tangent."""
    for i in range(n):
        th = 2 * math.pi * i / n
        p = math.atan2(-math.cos(th), -math.sin(th))
        seg = node.child(f"q{i}", (0, cy + R * math.sin(th), cz + R * math.cos(th)), (p, 0, 0))
        seg.box(-thick / 2, -height / 2, -L / 2, thick, height, L, mat, **kw)


# ======================= HATS (K=2, origin = head pivot, head top is y=-16) =======================
def hat_crown():
    m = Model("hat_crown", 2, (128, 128))
    n = m.top("HAT")
    y0, h = -19, 4
    n.box(-9, y0, -9, 18, h, 2, "gold")
    n.box(-9, y0, 7, 18, h, 2, "gold")
    n.box(-9, y0, -7, 2, h, 14, "gold")
    n.box(7, y0, -7, 2, h, 14, "gold")
    for bx in ((-9.4, -9.4, 18.8, 2.4), (-9.4, 7.0, 18.8, 2.4)):     # raised trim along the top edge
        n.box(bx[0], y0 - 0.8, bx[1], bx[2], 1, bx[3], "gold")
    n.box(-9.4, y0 - 0.8, -7.0, 2.4, 1, 14, "gold")
    n.box(7.0, y0 - 0.8, -7.0, 2.4, 1, 14, "gold")
    # spikes: three stacked boxes each, taller on the side midpoints
    def spike(x, z, extra):
        n.box(x - 1.5, y0 - 2.6, z - 1.5, 3, 2.6, 3, "gold")
        n.box(x - 1, y0 - 5, z - 1, 2, 2.4, 2, "gold")
        top = y0 - 5
        for k in range(extra):
            n.box(x - 0.75, top - 2.4, z - 0.75, 1.5, 2.4, 1.5, "gold")
            top -= 2.4
        n.box(x - 1.1, top - 2.2, z - 1.1, 2.2, 2.2, 2.2, "pearl")
    for x, z in ((-7.5, -7.5), (7.5, -7.5), (-7.5, 7.5), (7.5, 7.5)):
        spike(x, z, 0)
    for x, z in ((0, -8), (0, 8), (-8, 0), (8, 0)):
        spike(x, z, 1)
    # gems on the band
    n.box(-2, y0 + 0.5, -10.1, 4, 3, 1.2, "gem", color=(205, 20, 45))
    n.box(-2, y0 + 0.5, 8.9, 4, 3, 1.2, "gem", color=(40, 90, 230))
    n.box(-10.1, y0 + 0.5, -2, 1.2, 3, 4, "gem", color=(30, 190, 90))
    n.box(8.9, y0 + 0.5, -2, 1.2, 3, 4, "gem", color=(150, 40, 220))
    for gx in (-6, 6):
        n.box(gx - 1, y0 + 1, -9.8, 2, 2, 0.8, "gem", color=(240, 230, 255))
    return m


def hat_tophat():
    m = Model("hat_tophat", 2, (128, 128))
    n = m.top("HAT")
    sat = dict(color=(24, 24, 30), noise=7)
    n.box(-12, -18, -8, 24, 2, 16, "solid", **sat)
    n.box(-8, -18, -12, 16, 2, 24, "solid", **sat)
    n.box(-10, -18, -10, 20, 2, 20, "solid", **sat)
    n.box(-8, -34, -8, 16, 16, 16, "solid", **sat)
    n.box(-8.6, -34.8, -8.6, 17.2, 1.6, 17.2, "solid", **sat)       # top rim
    n.box(-9.2, -24, -9.2, 18.4, 4, 18.4, "solid", color=(150, 18, 28), noise=10)   # ribbon
    # gold buckle (frame) on the front
    n.box(-3.5, -24.4, -9.6, 7, 1, 1, "gold")
    n.box(-3.5, -20.6, -9.6, 7, 1, 1, "gold")
    n.box(-3.5, -23.6, -9.6, 1, 3, 1, "gold")
    n.box(2.5, -23.6, -9.6, 1, 3, 1, "gold")
    n.box(-0.5, -23.6, -9.6, 1, 3, 1, "gold")
    return m


def hat_wizard():
    m = Model("hat_wizard", 2, (128, 128))
    n = m.top("HAT")
    vel = dict(color=(84, 36, 150), stars=True)
    n.box(-13, -18, -8, 26, 2, 16, "velvet", **vel)
    n.box(-8, -18, -13, 16, 2, 26, "velvet", **vel)
    n.box(-11, -18, -11, 22, 2, 22, "velvet", **vel)
    n.box(-9.4, -22, -9.4, 18.8, 2.4, 18.8, "gold")                 # belt
    n.box(-2.5, -22.4, -10.4, 5, 3.2, 1.2, "gold")                  # buckle
    n.box(-1.2, -21.6, -10.8, 2.4, 1.6, 0.8, "gem", color=(250, 220, 90))
    widths = [16, 14, 12, 10, 8, 6, 4.5, 3]
    node = n.child("cone0", (0, -20, 0), (0, 0, 0))
    node.box(-widths[0] / 2, -5, -widths[0] / 2, widths[0], 5, widths[0], "velvet", **vel)
    for i in range(1, len(widths)):
        node = node.child(f"cone{i}", (0, -5, 0), (-0.11, 0, 0.02))
        node.box(-widths[i] / 2, -5, -widths[i] / 2, widths[i], 5, widths[i], "velvet", **vel)
    node.box(-1.3, -7.2, -1.3, 2.6, 2.6, 2.6, "gold")               # little bell on the tip
    return m


def hat_halo():
    m = Model("hat_halo", 2, (128, 64))
    n = m.top("HAT")
    ring_xz(n, 24, 9.0, -26, 3.3, 2.2, 2.2, "halo")
    ring_xz(n, 20, 7.0, -26, 3.0, 1.2, 1.2, "halo")
    for i in range(8):                                               # small light points on the ring
        th = 2 * math.pi * i / 8
        n.box(9.0 * math.cos(th) - 0.6, -29.2, 9.0 * math.sin(th) - 0.6, 1.2, 1.2, 1.2, "halo")
    return m


def hat_horns():
    m = Model("hat_horns", 2, (128, 128))
    n = m.top("HAT")
    sizes = [5.6, 5.2, 4.6, 4.0, 3.4, 2.8, 2.2, 1.5]
    for side in (1, -1):
        node = n.child("horn" + ("R" if side > 0 else "L"), (side * 6.5, -15, -2.5), (-0.25, 0, side * 1.0))
        for i, s in enumerate(sizes):
            if i > 0:
                node = node.child(f"h{i}", (0, -5, 0), (-0.05, 0, -side * 0.17))
            node.box(-s / 2, -5, -s / 2, s, 5, s, "horn", seg=i / (len(sizes) - 1))
    return m


def hat_elf():
    """Tonttulakki: red floppy cone with a white fur band and a pom-pom."""
    m = Model("hat_elf", 2, (256, 256))
    n = m.top("HAT")
    fur = dict(color=(244, 242, 236), noise=34, bevel=3)
    n.box(-9, -20, -9, 18, 5, 3, "solid", **fur)
    n.box(-9, -20, 6, 18, 5, 3, "solid", **fur)
    n.box(-9, -20, -6, 3, 5, 12, "solid", **fur)
    n.box(6, -20, -6, 3, 5, 12, "solid", **fur)
    red = dict(color=(204, 26, 38))
    widths = [16, 14.5, 13, 11.5, 10, 8.5, 7, 5.5, 4]
    node = n.child("cone0", (0, -20, 0), (0, 0, 0))
    node.box(-widths[0] / 2, -5, -widths[0] / 2, widths[0], 5, widths[0], "velvet", **red)
    for i in range(1, len(widths)):
        node = node.child(f"cone{i}", (0, -5, 0), (-0.15, 0, 0.04))
        node.box(-widths[i] / 2, -5, -widths[i] / 2, widths[i], 5, widths[i], "velvet", **red)
    node.box(-3.2, -8.2, -3.2, 6.4, 6.4, 6.4, "solid", **fur)          # pom-pom
    return m


def hat_catears():
    """Cat ears on a headband: dark fur with pink inner ears."""
    m = Model("hat_catears", 2, (128, 128))
    n = m.top("HAT")
    fur = dict(color=(40, 38, 48), noise=22, bevel=4)
    pink = dict(color=(255, 160, 185), noise=10, bevel=3)
    n.box(-8.6, -17.2, -1.5, 17.2, 1.4, 3, "solid", **fur)            # band over the crown
    n.box(-8.9, -17.2, -1.5, 1.4, 7, 3, "solid", **fur)               # arms down the sides
    n.box(7.5, -17.2, -1.5, 1.4, 7, 3, "solid", **fur)
    widths = [7.2, 6.4, 5.6, 4.8, 4.0, 3.2, 2.4, 1.6]
    for side in (1, -1):
        ear = n.child("ear" + ("R" if side > 0 else "L"), (side * 5.2, -16.5, -1.0), (0.1, 0, side * 0.18))
        y = 0.0
        for i, w in enumerate(widths):
            ear.box(-w / 2, y - 1.8, -1.3, w, 1.8, 2.6, "solid", **fur)
            if i < len(widths) - 1:
                ear.box(-(w - 2.2) / 2, y - 1.8, -1.9, w - 2.2, 1.8, 0.7, "solid", **pink)
            y -= 1.8
    return m


# ======================= 3D EFFECT MODELS (rings, runes, slash) =======================
RUNE_COUNT = 6


def fx_ring():
    m = Model("fx_ring", 2, (128, 128))
    n = m.top("RING")
    ring_xz(n, 28, 22, 0, 5.6, 2.4, 1.2, "fx")
    ring_xz(n, 28, 18.5, 0, 5.2, 1.0, 0.8, "fx")
    for i in range(14):                                                # tick marks around the outside
        th = 2 * math.pi * i / 14 + math.pi / 28
        c = n.child(f"t{i}", (25.2 * math.cos(th), 0, 25.2 * math.sin(th)), (0, -(th + math.pi / 2), 0))
        c.box(-1, -1.6, -0.6, 2, 3.2, 1.2, "fx")
    return m


def fx_runes():
    m = Model("fx_runes", 4, (128, 128))
    for i in range(RUNE_COUNT):
        t = m.top(f"RUNE{i}")
        t.box(-6, -8, -1, 12, 16, 2, "rune", glyph=i)
        t.box(-2, -10, -0.8, 4, 2, 1.6, "fx")
        t.box(-2, 8, -0.8, 4, 2, 1.6, "fx")
    return m


def fx_slash():
    """Crescent slash arc, centred on the front (-Z), spanning about 110 degrees."""
    m = Model("fx_slash", 2, (128, 128))
    n = m.top("SLASH")
    N, span = 16, math.radians(110)
    for layer, (R, tmax, tsz) in enumerate(((28, 7.0, 1.4), (31, 3.6, 1.0))):
        for i in range(N):
            th = -span / 2 + span * (i + 0.5) / N
            h = 0.8 + tmax * math.sin(math.pi * (i + 0.5) / N) ** 0.9
            chord = R * span / N
            seg = n.child(f"s{layer}_{i}", (R * math.sin(th), 0, -R * math.cos(th)), (0, -th, 0))
            seg.box(-chord / 2 - 0.4, -h / 2, -tsz / 2, chord + 0.8, h, tsz, "fx")
    return m


# ======================= CAPE (K=2). 8 slices that bend independently =======================
def cape():
    m = Model("cape", 2, (128, 128))
    for i in range(8):
        s = m.top(f"CAPE_S{i}")
        s.box(-10, 0, -1, 20, 4, 2, "cape", slice=(i, 8))
    t = m.top("CAPE_TOP")
    t.box(-11, -1.5, -2.5, 22, 3.5, 5, "solid", color=(238, 232, 222), noise=38, bevel=4)   # fur collar
    t.box(-9.5, -0.5, -3.1, 3, 3, 1, "gold")
    t.box(6.5, -0.5, -3.1, 3, 3, 1, "gold")
    t.box(-8.8, 0.2, -3.4, 1.6, 1.6, 0.6, "gem", color=(205, 20, 45))
    t.box(7.2, 0.2, -3.4, 1.6, 1.6, 0.6, "gem", color=(205, 20, 45))
    t.box(-6.5, 0.6, -3.1, 13, 0.8, 0.6, "gold")                      # chain
    return m


# ======================= WINGS (K=2). inner (arm + secondaries) and outer (hand + primaries) =======================
def wings():
    m = Model("wings", 2, (256, 256))
    for side, tag in ((1, "L"), (-1, "R")):
        inner = m.top(f"WING_IN_{tag}")
        # arm bone along the leading edge
        inner.box(0 if side > 0 else -16, -1, -1, 16, 2, 2, "bone")
        # secondaries (long feathers hanging off the arm)
        for i in range(6):
            L = 14 + 1.6 * i
            f = inner.child(f"sec{i}", (side * (2 + 2.6 * i), 0.8, 0.2 + 0.25 * (i % 2)), (0, 0, -side * (0.03 + 0.055 * i)))
            _feather(f, L, 3.2, v=(0.0, L / (L + 3)))
            _feather_tip(f, L, 3.2)
        # two rows of coverts, on the outside surface
        for i in range(6):
            f = inner.child(f"covA{i}", (side * (1.5 + 2.8 * i), 0.8, 1.3), (0, 0, -side * (0.03 + 0.05 * i)))
            _feather(f, 9 + i, 3.0)
        for i in range(5):
            f = inner.child(f"covB{i}", (side * (2.2 + 3.2 * i), 0.6, 2.2), (0, 0, -side * (0.03 + 0.05 * i)))
            _feather(f, 6 + i, 2.6)
        outer = m.top(f"WING_OUT_{tag}")
        outer.box(0 if side > 0 else -7, -1, -1, 7, 2, 2, "bone")
        lens = [22, 26, 28, 28, 27, 25, 22, 19]
        for j, L in enumerate(lens):
            f = outer.child(f"pri{j}", (side * 2.0, 0.8, 0.1 + 0.2 * (j % 2)), (0, 0, -side * (1.25 - 0.16 * j)))
            _feather(f, L, 3.4, v=(0.0, L / (L + 3)))
            _feather_tip(f, L, 3.4)
        f = outer.child("alula", (side * 0.5, -0.8, -0.5), (0, 0, -side * 1.5))
        _feather(f, 8, 2.4)
    return m


def _feather(node, L, w, v=(0.0, 1.0)):
    node.box(-w / 2, 0, -0.5, w, L, 1, "feather", v0=v[0], v1=v[1])


def _feather_tip(node, L, w):
    node.box(-w * 0.32, L, -0.5, w * 0.64, 3, 1, "feather", v0=L / (L + 3), v1=1.0)


# ======================= WEAPONS (K=3). origin = fist, blade points to -Z =======================
def _blade_slices(n, parent, widths, y0s, z0, sl=3, thick=2, curve=0.0, along=(0.0, 1.0), top=-4, total=None, **kw):
    """A blade made of slices. If curve != 0 they are chained with a pitch each (curved blades)."""
    total = total or (max(w + y for w, y in zip(widths, y0s)) - top)
    node = parent
    N = len(widths)
    for i, (w, y0) in enumerate(zip(widths, y0s)):
        if curve:
            node = node.child(f"b{i}", (0, 0, z0 if i == 0 else -sl), (curve if i else 0, 0, 0))
            zz = -sl
        else:
            zz = z0 - sl * (i + 1)
            node = parent
        gx = (along[0] + (along[1] - along[0]) * i / N, along[0] + (along[1] - along[0]) * (i + 1) / N)
        gy = ((y0 - top) / total, (y0 + w - top) / total)
        node.box(-thick / 2, y0, zz, thick, w, sl, "blade", gx=gx, gy=gy, **kw)
    return node


def knife_bayonet():
    m = Model("knife_bayonet", 3, (256, 256))
    k = m.top("KNIFE")
    k.box(-3, -4, -4, 6, 8, 22, "grip")
    k.box(-3.6, -4.6, 18, 7.2, 9.2, 3, "steel")
    k.box(-1.5, -1.5, 21, 3, 3, 2, "dark")                           # lanyard hole
    k.box(-5.5, -6.5, -7, 11, 13, 3, "steel")                        # cross guard
    k.box(-6.2, -2.2, -7.2, 1.6, 4.4, 3.4, "steel", tone=0.8)
    for z in (2, 12):
        k.box(3.1, -1, z, 0.8, 2, 2, "gold")
        k.box(-3.9, -1, z, 0.8, 2, 2, "gold")
    widths = [9, 9, 9, 9, 9, 9, 9, 8, 8, 7, 6, 5, 3, 1]
    y0s = [-4] * 9 + [-3, -3, -2, -2, -1]
    _blade_slices(k, k, widths, y0s, -7)
    return m


def knife_karambit():
    m = Model("knife_karambit", 3, (256, 256))
    k = m.top("KNIFE")
    k.box(-3, -5, -4, 6, 9, 22, "grip")
    k.box(-3.6, -5.6, 18, 7.2, 10.2, 2.4, "steel")
    k.box(-3.6, -5.6, -6.4, 7.2, 10.2, 2.4, "steel")
    ring_yz(k, 12, 6.2, 7.5, 15, 3.8, 3.0, 2.2, "steel", tone=1.05)
    for z in (1, 9, 14):
        k.box(3.1, -2, z, 0.8, 2, 2, "gold")
        k.box(-3.9, -2, z, 0.8, 2, 2, "gold")
    widths = [9, 9, 9, 8, 8, 7, 6, 6, 5, 4, 3, 3, 2, 1]
    _blade_slices(k, k, widths, [-4] * 14, -6, curve=0.115, top=-4, total=9)
    return m


def knife_butterfly():
    m = Model("knife_butterfly", 3, (256, 256))
    k = m.top("KNIFE")
    k.box(-6, -4, -2, 5, 8, 24, "steel", tone=0.9)
    k.box(1, -4, -2, 5, 8, 24, "steel", tone=0.9)
    for sx in (-6.35, 6.0):
        k.box(sx, -3, 2, 0.4, 6, 14, "solid", color=(36, 70, 170), noise=14)     # anodised inlays
    k.box(-7, -1.2, -1.4, 14, 2.4, 2.4, "steel", tone=1.2)           # pivot pins
    k.box(-7, -1.2, 19, 14, 2.4, 2.4, "steel", tone=1.2)
    k.box(-1.5, -5.4, 6, 3, 1.4, 12, "steel", tone=1.1)              # latch
    k.box(-1, -6.4, 4, 2, 1.2, 2.4, "steel")
    k.box(-1, -3, -2, 2, 7, 8, "steel", tone=0.9)                     # tang
    widths = [8, 9, 10, 10, 10, 10, 9, 9, 8, 7, 6, 4, 3, 1]
    y0s = [-4] * 10 + [-3, -3, -2, -1]
    _blade_slices(k, k, widths, y0s, -2, top=-4, total=10)
    return m


def knife_katana():
    m = Model("knife_katana", 3, (256, 256))
    k = m.top("KNIFE")
    k.box(-3, -4, 0, 6, 8, 24, "wrap")
    k.box(-3.6, -4.6, -1, 7.2, 9.2, 2.4, "gold")                     # fuchi
    k.box(-3.6, -4.6, 24, 7.2, 9.2, 2.4, "gold")                     # kashira
    for sx in (-3.5, 2.9):
        k.box(sx, -1, 9, 0.6, 2, 4, "gold")                          # menuki
    for box in ((-8, -5, -3, 16, 10, 1.4), (-5, -8, -3, 10, 16, 1.4), (-7, -7, -3, 14, 14, 1.4)):
        k.box(*box, "dark")
    k.box(-6.5, -6.5, -1.7, 13, 13, 0.6, "gold")                     # seppa
    k.box(-2.2, -4.6, -6.2, 4.4, 9.2, 3, "gold")                     # habaki
    widths = [8] * 14 + [7, 7, 6, 6, 5, 3]
    _blade_slices(k, k, widths, [-4] * 20, -6, curve=-0.014, top=-4, total=8, hamon=True)
    return m


def knife_plasma():
    m = Model("knife_plasma", 3, (256, 256))
    k = m.top("KNIFE")
    k.box(-2.8, -3.8, 0, 5.6, 7.6, 20, "dark")
    for i in range(5):
        k.box(-3.3, -4.3, 1.5 + 3.6 * i, 6.6, 8.6, 1.8, "steel", tone=0.9)
    k.box(-3.4, -4.4, 20, 6.8, 8.8, 3, "steel")
    k.box(-1.6, -1.6, 23, 3.2, 3.2, 1.2, "glow")
    k.box(-1, -5.2, 8, 2, 1, 2.4, "solid", color=(210, 30, 30), noise=6)
    k.box(-4.2, -3.4, -9, 8.4, 6.8, 7, "steel")                       # emitter housing
    k.box(-3.6, -4.6, -10, 7.2, 9.2, 1.6, "steel", tone=1.2)
    k.box(-3, -3, -66, 6, 6, 56, "glow", gx=(0, 1))
    k.box(-2.2, -2.2, -68.5, 4.4, 4.4, 2.5, "glow", gx=(0.98, 1))
    k.box(-1.2, -1.2, -70.2, 2.4, 2.4, 1.7, "glow", gx=(0.99, 1))
    return m


# ---------- registry ----------
HATS = {"crown": hat_crown, "tophat": hat_tophat, "wizard": hat_wizard, "halo": hat_halo, "horns": hat_horns,
        "elf": hat_elf, "catears": hat_catears}
KNIVES = {"karambit": knife_karambit, "butterfly": knife_butterfly, "bayonet": knife_bayonet,
          "katana": knife_katana, "plasma": knife_plasma}


# ======== run ========
import os, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(ROOT, "src/main/resources/assets/larpcosmetics/textures/cosmetic")
JAVA = os.path.join(ROOT, "src/main/java/fi/larp/cosmetics/render/CosmeticModels.java")
os.makedirs(TEX, exist_ok=True)
for fname in os.listdir(TEX):
    if fname.endswith(".png"):
        os.remove(os.path.join(TEX, fname))

WING_PAL = {
    "angel": dict(f0=(250, 250, 255), f1=(214, 222, 242), f2=(170, 188, 228), bone0=(235, 222, 205), bone1=(190, 175, 155)),
    "astral": dict(f0=(190, 140, 255), f1=(92, 66, 214), f2=(70, 225, 255), bone0=(150, 130, 220), bone1=(90, 70, 160)),
    "phoenix": dict(f0=(255, 238, 130), f1=(255, 145, 32), f2=(195, 32, 10), bone0=(240, 190, 90), bone1=(170, 100, 30)),
    "demon": dict(f0=(92, 22, 32), f1=(52, 8, 14), f2=(22, 0, 6), bone0=(110, 90, 85), bone1=(60, 48, 46)),
}
FINISH = {  # finish -> (glow, wrap, grip)
    "steel": ((60, 220, 255), (22, 24, 38), (36, 34, 40)),
    "fade": ((255, 110, 120), (120, 30, 90), (40, 28, 44)),
    "crimson": ((255, 40, 50), (110, 12, 16), (34, 20, 22)),
    "gold": ((255, 190, 50), (34, 28, 20), (44, 36, 22)),
    "astral": ((150, 80, 255), (40, 24, 90), (26, 20, 50)),
    "frost": ((150, 230, 255), (40, 70, 110), (30, 40, 58)),
}
CAPE_STYLES = ["galaxy", "astral", "flame", "ocean", "mono"]
THEMES = {  # effect colour themes: fx0 = edge colour, fx1 = bright core
    "flame": dict(fx0=(255, 110, 20), fx1=(255, 240, 150)),
    "soul": dict(fx0=(30, 170, 200), fx1=(190, 255, 255)),
    "star": dict(fx0=(255, 215, 110), fx1=(255, 255, 240)),
    "void": dict(fx0=(150, 40, 230), fx1=(255, 160, 255)),
    "enchant": dict(fx0=(90, 90, 255), fx1=(190, 230, 255)),
    "frost": dict(fx0=(110, 190, 255), fx1=(240, 252, 255)),
    "electric": dict(fx0=(250, 220, 60), fx1=(255, 255, 220)),
    "astral": dict(fx0=(120, 70, 240), fx1=(110, 230, 255)),
}


def save(model, pal, name):
    paint_model(model, pal).save(os.path.join(TEX, name + ".png"))


methods, fields = [], []
# hats
hat_entries = []
for hid, fn in HATS.items():
    m = fn(); m.pack()
    save(m, {}, f"hat_{hid}")
    methods.append(java_method(m))
    hat_entries.append(f'"{hid}", build_{m.id}()[0]')
# cape
m = cape(); m.pack()
for style in CAPE_STYLES:
    save(m, {"style": style}, f"cape_{style}")
methods.append(java_method(m))
# wings
m = wings(); m.pack()
for wid, pal in WING_PAL.items():
    save(m, pal, f"wings_{wid}")
methods.append(java_method(m))
# knives
knife_entries = []
for kid, fn in KNIVES.items():
    m = fn(); m.pack()
    for fin, (glow, wrap, grip) in FINISH.items():
        save(m, {"finish": fin, "glow": glow, "wrap": wrap, "grip": grip}, f"knife_{kid}_{fin}")
    methods.append(java_method(m))
    knife_entries.append(f'"{kid}", build_{m.id}()[0]')

# 3D effects (rings, runes, slash arcs), one texture per colour theme
for fn, kind in ((fx_ring, "fx_ring"), (fx_runes, "fx_rune"), (fx_slash, "fx_slash")):
    m = fn(); m.pack()
    for theme, pal in THEMES.items():
        save(m, pal, f"{kind}_{theme}")
    methods.append(java_method(m))

src = f'''package fi.larp.cosmetics.render;

import net.minecraft.client.model.ModelData;
import net.minecraft.client.model.ModelPart;
import net.minecraft.client.model.ModelPartBuilder;
import net.minecraft.client.model.ModelPartData;
import net.minecraft.client.model.ModelTransform;
import net.minecraft.client.model.TexturedModelData;

import java.util.Map;

/**
 * GENERATED by gen.py - do not edit by hand, change the models in gen.py and run it again.
 * Models are authored at K model units per Minecraft pixel, so the renderer scales them by 1/K.
 */
public final class CosmeticModels {{
	public static final float HAT_K = 2.0F;
	public static final float CAPE_K = 2.0F;
	public static final float WING_K = 2.0F;
	public static final float KNIFE_K = 3.0F;
	public static final float FX_RING_K = 2.0F;
	public static final float FX_RUNE_K = 4.0F;
	public static final float FX_SLASH_K = 2.0F;
	/** Height of one cape slice and the length of the inner wing, in model units. */
	public static final float CAPE_SLICE_H = 4.0F;
	public static final float WING_ARM = 16.0F;

	/** CAPE[0..7] = slices from top to bottom, CAPE[8] = fur collar with clasps. */
	public static final ModelPart[] CAPE = build_cape();
	/** WINGS = inner left, outer left, inner right, outer right. Left is +X. */
	public static final ModelPart[] WINGS = build_wings();
	public static final Map<String, ModelPart> HATS = Map.of({", ".join(hat_entries)});
	public static final Map<String, ModelPart> KNIVES = Map.of({", ".join(knife_entries)});
	public static final ModelPart FX_RING = build_fx_ring()[0];
	/** One plate per rune glyph. */
	public static final ModelPart[] FX_RUNES = build_fx_runes();
	public static final ModelPart FX_SLASH = build_fx_slash()[0];

	private CosmeticModels() {{
	}}

{chr(10).join(methods)}
}}
'''
# join methods with blank lines
src = src.replace("\n\tprivate static ModelPart[] build_", "\n\n\tprivate static ModelPart[] build_").replace("\n\n\n\tprivate", "\n\n\tprivate")
open(JAVA, "w").write(src)
print("textures:", len(os.listdir(TEX)), "java lines:", src.count("\n"))
