"""Small mesh toolkit on top of bpy: bevelled, area-weighted-normal parts merged per material."""
import bpy, math, random, json, os
import numpy as np
from mathutils import Matrix, Vector, Euler, noise

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets/generated"))
rnd = random.Random(1999)

def rot(x=0, y=0, z=0):
    return Euler((math.radians(x), math.radians(y), math.radians(z))).to_matrix()

def fbm(p, o=4):
    return noise.fractal(Vector(p), 1.0, 2.0, o)  # roughly -1..1

class Mesh:
    """One exported object. Each material keeps its own vertex soup of welded parts."""
    def __init__(s, name):
        s.name = name; s.V = []; s.F = []; s.UV = []; s.C = []; s.M = []; s.mats = []; s.smooth = []

    def mi(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)

    def add(s, mat, verts, faces, uvs=None, cols=None, smooth=True):
        """uvs: one per face-corner list-of-lists, or callable(vert, normal)->uv; cols: single rgba or per-vert."""
        b = len(s.V); mi = s.mi(mat)
        verts = [Vector(v) for v in verts]
        s.V.extend(verts)
        if cols is None: cols = (0, 0, 0, rnd.random())
        if not isinstance(cols, list): cols = [cols] * len(verts)
        s.C.extend(cols)
        for k, f in enumerate(faces):
            s.F.append([b + i for i in f]); s.M.append(mi); s.smooth.append(smooth)
            if uvs is None:
                p = [verts[i] for i in f]
                n = (p[1] - p[0]).cross(p[2] - p[0]) if len(p) > 2 else Vector((0, 0, 1))
                a = max(range(3), key=lambda i: abs(n[i]))
                s.UV.append([(q.y, q.z) if a == 0 else (q.x, q.z) if a == 1 else (q.x, q.y) for q in p])
            else: s.UV.append(uvs[k])

    def box(s, mat, c, size, r=None, bevel=0.006, col=None, segs=1, warp=0.0, taper=1.0, grain=True):
        """Chamfered box. The longest axis is U (grain); segs+warp bend it; UVs get a random offset per piece."""
        c = Vector(c); hx, hy, hz = [max(q, 1e-4) / 2 for q in size]
        L = max(range(3), key=lambda i: size[i])
        ax = [L, (L + 1) % 3, (L + 2) % 3]
        h = [(hx, hy, hz)[i] for i in ax]
        b = min(bevel, min(h) * .49)
        ring = [(-h[1] + b, -h[2]), (h[1] - b, -h[2]), (h[1], -h[2] + b), (h[1], h[2] - b),
                (h[1] - b, h[2]), (-h[1] + b, h[2]), (-h[1], h[2] - b), (-h[1], -h[2] + b)]
        st = [(-h[0], b)] + [(-h[0] + b + (2 * h[0] - 2 * b) * i / segs, 0) for i in range(segs + 1)] + [(h[0], b)]
        per = [0]
        for i in range(8):
            q, w = ring[i], ring[(i + 1) % 8]; per.append(per[-1] + math.hypot(q[0] - w[0], q[1] - w[1]))
        ou, ov = rnd.random() * 7, rnd.random() * 7
        w1, w2, ph = [rnd.uniform(-1, 1) * warp for _ in range(2)] + [rnd.random() * 6.28]
        V, F, U = [], [], []
        for (l, ins) in st:
            t = l / h[0] if h[0] else 0
            for (p, q) in ring:
                p2 = p - math.copysign(min(ins, abs(p)), p); q2 = q - math.copysign(min(ins, abs(q)), q)
                k = 1 - (1 - taper) * (t * .5 + .5)
                e = [0, 0, 0]
                e[ax[0]] = l
                e[ax[1]] = p2 * k + w1 * (1 - t * t) + .4 * w2 * math.sin(t * 5 + ph)
                e[ax[2]] = q2 * k + w2 * (1 - t * t)
                v = Vector(e)
                if r is not None: v = r @ v
                V.append(v + c)
        n = len(st)
        for i in range(n - 1):
            for j in range(8):
                a, d = i * 8 + j, i * 8 + (j + 1) % 8
                F.append([a, d, d + 8, a + 8])
                u0, u1 = st[i][0] + ou, st[i + 1][0] + ou
                U.append([(u0, per[j] + ov), (u0, per[j + 1] + ov), (u1, per[j + 1] + ov), (u1, per[j] + ov)])
        for base, rev in ((0, True), ((n - 1) * 8, False)):
            f = list(range(8)); uv = [(ring[i][0] + ou, ring[i][1] + ov) for i in f]
            if rev: f = f[::-1]; uv = uv[::-1]
            F.append([base + i for i in f]); U.append(uv)
        # flip if axis permutation is odd is unnecessary (cyclic), ring runs CCW about +axis
        s.add(mat, V, F, U, col if col is not None else (0, 0, 0, rnd.random()))

    def tube(s, mat, pts, rad, sides=8, col=None, cap=True, squash=1.0):
        pts = [Vector(p) for p in pts]; n = len(pts)
        rads = rad if isinstance(rad, (list, tuple)) else [rad] * n
        V, F, U = [], [], []; up = None; dist = 0; D = []
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
            t = t.normalized() if t.length > 1e-9 else Vector((0, 0, 1))
            if up is None: up = t.orthogonal().normalized()
            up = (up - t * up.dot(t)); up = up.normalized() if up.length > 1e-6 else t.orthogonal().normalized()
            sd = t.cross(up)
            if i: dist += (p - pts[i - 1]).length
            D.append(dist)
            for j in range(sides):
                a = 2 * math.pi * j / sides
                V.append(p + (up * math.cos(a) + sd * math.sin(a) * squash) * rads[i])
        for i in range(n - 1):
            for j in range(sides):
                k = (j + 1) % sides
                F.append([i * sides + j, i * sides + k, (i + 1) * sides + k, (i + 1) * sides + j])
                w = 2 * math.pi * max(rads[0], .01) / sides
                U.append([(D[i], j * w), (D[i], (j + 1) * w), (D[i + 1], (j + 1) * w), (D[i + 1], j * w)])
        if cap:
            F.append(list(range(sides))[::-1]); U.append([(0, 0)] * sides)
            F.append([(n - 1) * sides + j for j in range(sides)]); U.append([(0, 0)] * sides)
        s.add(mat, V, F, U, col)

    def lathe(s, mat, prof, c=(0, 0, 0), sides=32, col=None, r=None, mod=None, uvs=None):
        """prof: (radius, z) bottom->top on the outside. mod(angle, i, radius)->radius for flutes and scallops."""
        V, F, U = [], [], []; c = Vector(c); d = 0; D = [0]
        for i in range(1, len(prof)):
            d += math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1]); D.append(d)
        R = max(p[0] for p in prof)
        for i, (rr, z) in enumerate(prof):
            for j in range(sides):
                a = 2 * math.pi * j / sides; q = mod(a, i, rr) if mod else rr
                v = Vector((q * math.cos(a), q * math.sin(a), z))
                V.append((r @ v if r is not None else v) + c)
        for i in range(len(prof) - 1):
            for j in range(sides):
                k = (j + 1) % sides
                F.append([i * sides + j, i * sides + k, (i + 1) * sides + k, (i + 1) * sides + j])
                if uvs == 'unit':
                    U.append([(j / sides, 1 - D[i] / d), ((j + 1) / sides, 1 - D[i] / d), ((j + 1) / sides, 1 - D[i + 1] / d), (j / sides, 1 - D[i + 1] / d)])
                else:
                    w = 2 * math.pi * R / sides
                    U.append([(j * w, D[i]), ((j + 1) * w, D[i]), ((j + 1) * w, D[i + 1]), (j * w, D[i + 1])])
        s.add(mat, V, F, U, col)

    def grid(s, mat, fn, nu, nv, uv=lambda u, v: (u, v), col=None, thick=0):
        """fn(u,v)->pos with u,v in 0..1; col(u,v)->rgba."""
        V = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
        C = [col(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)] if col else None
        F, U = [], []
        for j in range(nv):
            for i in range(nu):
                a = j * (nu + 1) + i; F.append([a, a + 1, a + nu + 2, a + nu + 1])
                U.append([uv(i / nu, j / nv), uv((i + 1) / nu, j / nv), uv((i + 1) / nu, (j + 1) / nv), uv(i / nu, (j + 1) / nv)])
        s.add(mat, V, F, U, C)

    def join(s, o, m=None):
        """Merge another Mesh, transformed by a 4x4 matrix."""
        b = len(s.V); s.V.extend([(m @ v) if m else v.copy() for v in o.V]); s.C.extend(o.C); s.UV.extend(o.UV)
        s.F.extend([[i + b for i in f] for f in o.F]); s.M.extend([s.mi(o.mats[i]) for i in o.M]); s.smooth.extend(o.smooth)

    def build(s):
        me = bpy.data.meshes.new(s.name)
        me.from_pydata([tuple(v) for v in s.V], [], s.F)
        for m in s.mats: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        me.polygons.foreach_set("material_index", s.M)
        me.polygons.foreach_set("use_smooth", s.smooth)
        uv = me.uv_layers.new(name="UVMap")
        # glTF flips V on export, so author V-up here
        uv.data.foreach_set("uv", [c for f in s.UV for p in f for c in p])
        ca = me.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT')
        ca.data.foreach_set("color", [min(max(c, 0), 1) for q in s.C for c in q])
        me.color_attributes.active_color = ca; me.color_attributes.render_color_index = 0
        # face-area weighted normals: large flats stay flat, bevels carry the highlight
        n = np.zeros((len(s.V), 3))
        P = np.array([tuple(v) for v in s.V])
        for f in s.F:
            q = P[f]; a = np.zeros(3)
            for i in range(1, len(f) - 1): a += np.cross(q[i] - q[0], q[i + 1] - q[0])
            l = np.linalg.norm(a)
            if l > 0: n[f] += a * l ** .5
        l = np.linalg.norm(n, axis=1); l[l == 0] = 1; n /= l[:, None]
        if all(s.smooth): me.normals_split_custom_set_from_vertices(n.tolist())
        ob = bpy.data.objects.new(s.name, me); bpy.context.collection.objects.link(ob)
        return ob

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def export(name, meshes):
    reset()
    tri = 0
    for m in meshes:
        if m.F: m.build(); tri += sum(len(f) - 2 for f in m.F)
    export_scene(name); print(f"{name}.glb objects={len(meshes)} tris={tri}")

def export_scene(name):
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=f"{OUT}/{name}.glb", export_format='GLB', export_apply=True, export_yup=True,
        export_materials='EXPORT', export_vertex_color='ACTIVE', export_normals=True, export_tangents=False, export_animations=False)
