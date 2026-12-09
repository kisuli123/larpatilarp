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
