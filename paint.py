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
