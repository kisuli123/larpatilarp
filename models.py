"""Specs for every cosmetic model. Units: K model units = 1 Minecraft pixel. +Y is DOWN, front is -Z."""
import math
from core import Model, Node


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
