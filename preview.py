"""Quick matplotlib preview of the cosmetic models (geometry sanity check, not the real in-game look)."""
import sys, math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from core import world_boxes, apply

COL = {"gold": (230, 185, 60), "steel": (175, 180, 192), "dark": (45, 45, 55), "pearl": (245, 240, 230),
       "grip": (50, 48, 56), "wrap": (40, 40, 70), "blade": (205, 210, 222), "feather": (235, 235, 248),
       "bone": (215, 205, 185), "horn": (150, 120, 100), "halo": (255, 240, 170), "glow": (90, 225, 255),
       "cape": (140, 60, 190), "fx": (120, 220, 255), "rune": (40, 30, 70), "velvet": (84, 36, 150), "solid": (128, 128, 128), "gem": (200, 30, 60)}


def corners(b, m, o):
    x, y, z = b.pos
    w, h, d = b.size
    pts = [(x + dx * w, y + dy * h, z + dz * d) for dx in (0, 1) for dy in (0, 1) for dz in (0, 1)]
    out = []
    for p in pts:
        r = apply(m, p)
        out.append((r[0] + o[0], r[1] + o[1], r[2] + o[2]))
    return out


FACES = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]


def draw(models, path, title, views=((-90, 10), (0, 10), (-50, 25)), offsets=None):
    fig = plt.figure(figsize=(5 * len(views), 5.2))
    for vi, (az, el) in enumerate(views):
        ax = fig.add_subplot(1, len(views), vi + 1, projection="3d")
        allp = []
        for mi, model in enumerate(models):
            off = (offsets[mi] if offsets else (0, 0, 0))
            for top in model.tops:
                for b, m, o in world_boxes(top):
                    c = corners(b, m, (o[0] + off[0], o[1] + off[1], o[2] + off[2]))
                    pts = [(p[0], p[2], -p[1]) for p in c]          # x, z(depth), up
                    allp += pts
                    col = b.kw.get("color") if isinstance(b.kw.get("color"), tuple) else COL.get(b.mat, (150, 150, 150))
                    polys = [[pts[i] for i in f] for f in FACES]
                    pc = Poly3DCollection(polys, facecolor=[v / 255 for v in col], edgecolor=(0, 0, 0, 0.35), linewidth=0.3)
                    ax.add_collection3d(pc)
        xs, ys, zs = zip(*allp)
        r = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)) / 2 + 1
        cx, cy, cz = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, (max(zs) + min(zs)) / 2
        ax.set_xlim(cx - r, cx + r); ax.set_ylim(cy - r, cy + r); ax.set_zlim(cz - r, cz + r)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=el, azim=az)
        ax.set_axis_off()
    fig.suptitle(title)
    fig.savefig(path, dpi=70, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    import models
    sys.path.insert(0, ".")
    only = sys.argv[1:]
    items = {**{f"hat_{k}": v for k, v in models.HATS.items()}, **{f"knife_{k}": v for k, v in models.KNIVES.items()},
             "cape": models.cape, "wings": models.wings,
             "fx_ring": models.fx_ring, "fx_runes": models.fx_runes, "fx_slash": models.fx_slash}
    for name, fn in items.items():
        if only and name not in only:
            continue
        m = fn(); m.pack()
        draw([m], f"/tmp/prev_{name}.png", name)
        print("wrote", name)
