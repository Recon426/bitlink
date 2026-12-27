"""Recursive (fractal) trees, bushes and grass. Each tree: bark mesh + near leaf cards + thinned far leaf cards.
Leaf vertex colour: r flutter, g crown occlusion, b phase, a hue."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshlib import *
CELL = lambda i: ((i % 4) / 4, 1 - (i // 4 + 1) / 2, .25, .5)      # atlas cell in v-up space
def card(m, base, d, side, s, cell, col, mat="foliage", bow=.12, sub=None, center=None):
    u0, v0, w, h = CELL(cell)
    if sub: u0, v0, w, h = u0 + w * sub[0], v0 + h * sub[1], w * sub[2], h * sub[3]
    n = side.cross(d).normalized(); e = .004; V = []; U = []
    for j in range(3):
        t = j / 2
        for i in (-1, 1): V.append(base + d * s * t + side * i * s * .5 * (w / h * 2 if sub is None else w * 2 / h) + n * (bow * s * (math.sin(t * 3.14) - .3 * (1 if j == 2 else 0)))); U.append((u0 + e + (w - 2 * e) * (i * .5 + .5), v0 + e + (h - 2 * e) * t))
    m.add(mat, V, [[0, 1, 3, 2], [2, 3, 5, 4]], [[U[i] for i in f] for f in ([0, 1, 3, 2], [2, 3, 5, 4])], col)
class Tree:
    def __init__(s, name, seed, **p):
        s.p = dict(H=13, R=.36, lv=4, kids=(7, 6, 5), ang=(48, 46, 42), ratio=(.52, .50, .50), cell=0, leaf=.95, clear=.26, trop=.10, wob=.16, dens=1.0, bark="bark_oak", lean=0, spread=1.0); s.p.update(p)
        s.r = random.Random(seed); s.wood = Mesh(name + "_wood"); s.tw = []; s.seed = seed; q = s.p
        s.grow(Vector((0, 0, -.25)), Vector((q["lean"], .0, 1)).normalized(), q["H"], q["R"], 0); s.roots(); s.name = name
        s.near, s.far = Mesh(name + "_leaves"), Mesh(name + "_far"); s.leaves()
    def grow(s, pos, d, L, R, lv):
        q, r = s.p, s.r; n = (18, 10, 6, 4, 3)[lv]; pts, rad = [pos], [R]; axis = d.copy(); sides = (18, 10, 6, 4, 3)[lv]; tip = .10 if lv else .16
        for i in range(n):
            w = q["wob"] * (.55 if lv == 0 else 1.1); axis = (axis + Vector((r.gauss(0, w), r.gauss(0, w), r.gauss(0, w * .5) + q["trop"] * (1 if lv < 3 else .3))) * (1 / math.sqrt(n) * 2.2)).normalized(); pos = pos + axis * L / n; pts.append(pos.copy()); t = (i + 1) / n; rad.append(R * ((1 - t) ** (.8 if lv else .62) * (1 - tip) + tip))
        if lv == 0:                                                # buttressed, lumpy trunk
            V, F, U, C = [], [], [], []; dist = 0; up = Vector((1, 0, 0))
            fine = []; frad = []
            for i in range(n):
                k = 4 if i < 5 else 2
                for j in range(k): f = j / k; fine.append(pts[i].lerp(pts[i + 1], f)); frad.append(rad[i] * (1 - f) + rad[i + 1] * f)
            fine.append(pts[-1]); frad.append(rad[-1]); last = None; ph = r.random() * 6
            for i, (p, a) in enumerate(zip(fine, frad)):
                dist += (p - last).length if last else 0; last = p; fl = math.exp(-max(p.z, 0) / (R * 2.0))
                for j in range(sides):
                    th = j / sides * 6.2832; k = a * (1 + fl * (.55 + .55 * max(0, math.sin(th * 5 + ph)) ** 1.5) + .07 * fbm((math.cos(th) * 1.4 + s.seed, math.sin(th) * 1.4, p.z * .9), 3)); V.append(p + Vector((math.cos(th) * k, math.sin(th) * k, 0))); C.append((.3, max(0, min(1, .9 - p.z * .20 + .35 * math.sin(th - 2.2))), .3, .5)); 
            m = len(fine); D = [0]
            for i in range(1, m): D.append(D[-1] + (fine[i] - fine[i - 1]).length)
            for i in range(m - 1):
                for j in range(sides): k = (j + 1) % sides; F.append([i * sides + j, i * sides + k, (i + 1) * sides + k, (i + 1) * sides + j]); wd = 2 * math.pi * R / sides; U.append([(D[i], j * wd), (D[i], (j + 1) * wd), (D[i + 1], (j + 1) * wd), (D[i + 1], j * wd)])
            s.wood.add(q["bark"], V, F, U, C)
        elif lv <= 3 or q["dens"] == 0: s.wood.tube(q["bark"], pts, rad, sides, (.3, .25 if lv == 1 else .1, .2, .5), cap=False)
        if lv >= q["lv"] - 1: s.tw.append((pts, lv)); return
        k = q["kids"][lv]; k = max(2, int(k * r.uniform(.85, 1.2))); az = r.random() * 6.28
        for c in range(k):
            t = (q["clear"] + (1 - q["clear"]) * ((c + r.uniform(.1, .9)) / k) ** .85) if lv == 0 else .22 + .74 * (c + r.uniform(.2, .8)) / k; t = min(t, .97)
            i = min(int(t * n), n - 1); f = t * n - i; p = pts[i].lerp(pts[i + 1], f); a = rad[i] * (1 - f) + rad[i + 1] * f; ax = (pts[i + 1] - pts[i]).normalized(); az += 2.39996 + r.uniform(-.5, .5); o = ax.orthogonal().normalized(); o = (o * math.cos(az) + ax.cross(o) * math.sin(az))
            an = math.radians(q["ang"][lv] * r.uniform(.72, 1.3)); nd = (ax * math.cos(an) + o * math.sin(an)).normalized(); prof = (1 - .55 * t) * (.70 + .45 * math.sin(min(1, t * 1.15) * 3.14)) if lv == 0 else 1 - .45 * t
            if r.random() < .06 and lv > 0: continue               # storm losses
            l = L * q["ratio"][lv] * prof * r.uniform(.78, 1.2) * (q["spread"] if lv == 0 else 1); s.grow(p, nd, l, min(a * .72, R * .5 * (l / (L * q["ratio"][lv])) ** .7), lv + 1)
        s.tw.append((pts[-3:], lv))
    def roots(s):
        q, r = s.p, s.r
        if q["R"] < .15: return
        for k in range(6):
            a = k * 1.05 + r.uniform(-.3, .3); p = Vector((math.cos(a), math.sin(a), 0)) * q["R"] * 1.1 + Vector((0, 0, .16)); pts, rd = [p], [q["R"] * .34]; L = r.uniform(1.4, 3.0) * q["R"] / .36
            for i in range(9): a += r.gauss(0, .22); p = p + Vector((math.cos(a), math.sin(a), 0)) * L / 9; p.z = .16 * (1 - (i + 1) / 9) ** 1.3 + .035 * math.sin(i * 1.4 + k) - .10 * (i / 8) ** 3; pts.append(p.copy()); rd.append(q["R"] * .34 * (1 - (i + 1) / 10) ** .8 + .012)
            s.wood.tube(q["bark"], pts, rd, 8, (.4, .85, .5, .5), cap=False)
    def leaves(s):
        q, r = s.p, s.r
        if q["dens"] == 0: return
        P = [p for t, _ in s.tw for p in t]; c = sum(P, Vector()) / len(P); R = max((p - c).length for p in P) + .4; k = 0
        for t, lv in s.tw:
            m = len(t)
            for i in [e for e in range(1, m) for _ in range(5)]:
                if r.random() > q["dens"]: continue
                d = (t[i] - t[i - 1]).normalized(); p = t[i].lerp(t[i - 1], r.random() * 1.0); o = d.orthogonal().normalized(); a = r.random() * 6.28; o = o * math.cos(a) + d.cross(o) * math.sin(a); ld = (d * r.uniform(.3, 1) + o * r.uniform(.35, 1.0) + Vector((0, 0, r.uniform(-.30, .15)))).normalized(); sd = ld.cross(Vector((r.uniform(-.5, .5), r.uniform(-.5, .5), 1))).normalized(); sz = q["leaf"] * .66 * r.uniform(.72, 1.3); depth = (p - c).length / R; ao = max(.10, min(1, depth ** 1.4 * .85 + .12 + .22 * (p.z - c.z) / R)); C = (1, ao, r.random(), r.random()); cl = q["cell"] if r.random() > q.get("dead", .02) else 3
                card(s.near, p, ld, sd, sz, cl, C); k += 1
                if k % 3 == 0: card(s.far, p, ld, sd, sz * 1.45, cl, C, bow=.2)
        for m in (s.near, s.far): m.center = c
    def meshes(s): return [m for m in (s.wood, s.near, s.far) if m.F]
def puff(ob, c, amt=.72):
    """Bend leaf normals outward from the crown so the canopy shades as a volume."""
    me = ob.data; N = []
    for v in me.vertices: o = (v.co - Vector(c)); o.z = o.z * .8 + .5; N.append((v.normal * (1 - amt) * (1 if v.normal.dot(o) > 0 else -1) + o.normalized() * amt).normalized())
    me.normals_split_custom_set_from_vertices(N)
def tree(name, seed, **k): t = Tree(name, seed, **k); T.append(t); return t
T = []
if __name__ == "__main__": tree("oak_a", 3, H=12.5, R=.46, kids=(9, 6, 5), ang=(62, 48, 44), ratio=(.60, .50, .46), cell=1, leaf=1.05, clear=.24, spread=1.12, wob=.20); tree("oak_b", 11, H=11, R=.40, kids=(8, 6, 5), ang=(66, 50, 46), ratio=(.66, .50, .46), cell=1, leaf=1.05, clear=.20, spread=1.15, wob=.24, lean=.10)
if __name__ == "__main__": tree("maple_a", 5, H=15, R=.33, kids=(11, 5, 5), ang=(46, 44, 42), ratio=(.42, .52, .48), cell=0, leaf=1.0, clear=.26, bark="bark_maple"); tree("maple_b", 21, H=13, R=.27, kids=(10, 5, 5), ang=(44, 42, 42), ratio=(.40, .52, .48), cell=0, leaf=.95, clear=.30, bark="bark_maple", wob=.2, lean=-.08)
if __name__ == "__main__": tree("beech_a", 8, H=8, R=.12, lv=3, kids=(13, 6), ang=(50, 44), ratio=(.36, .5), cell=2, leaf=.62, clear=.16, bark="bark_maple", wob=.2); tree("beech_b", 9, H=5.2, R=.075, lv=3, kids=(12, 5), ang=(46, 44), ratio=(.40, .5), cell=2, leaf=.52, clear=.12, bark="bark_maple", wob=.25, lean=.15)
if __name__ == "__main__": tree("dead_a", 14, H=10, R=.32, kids=(7, 5, 4), ang=(56, 48, 44), ratio=(.45, .5, .5), dens=0, clear=.3, wob=.24)
def bush(name, seed, cell, h, n):
    r = random.Random(seed); w, l = Mesh(name + "_wood"), Mesh(name + "_leaves")
    for k in range(n):
        a = k / n * 6.28 + r.uniform(-.3, .3); d = Vector((math.cos(a) * r.uniform(.2, .8), math.sin(a) * r.uniform(.2, .8), 1)).normalized(); p = Vector((math.cos(a) * .12, math.sin(a) * .12, -.05)); pts = [p]; L = h * r.uniform(.6, 1.1)
        for i in range(7):
            d = (d + Vector((r.gauss(0, .16), r.gauss(0, .16), .02))).normalized(); p = p + d * L / 7; pts.append(p.copy())
            for _ in range(3):
                if i > 0: q = r.random() * 6.28; ld = (d * .6 + Vector((math.cos(q), math.sin(q), r.uniform(-.2, .5)))).normalized(); card(l, p, ld, ld.cross(Vector((r.uniform(-.6, .6), r.uniform(-.6, .6), 1))).normalized(), r.uniform(.34, .58) * h / 1.4, cell, (.8, min(1, .25 + p.z / h * .8), r.random(), r.random()))
        w.tube("bark_maple", pts, [.018 * (1 - i / 8) + .003 for i in range(8)], 5, cap=False)
    l.center = Vector((0, 0, h * .35)); return [w, l]
def grass(name, seed, n, rad, h0, h1, thick=1):
    """geometric blades: smooth silhouettes close up, no overdraw"""
    r = random.Random(seed); m = Mesh(name)
    for _ in range(n):
        a, q = r.random() * 6.28, rad * math.sqrt(r.random()); b = Vector((math.cos(a) * q, math.sin(a) * q, -.02)); h = r.uniform(h0, h1) * (1 - .35 * q / rad); az = a + r.gauss(0, .9); d = Vector((math.cos(az), math.sin(az), 0)); s = Vector((-d.y, d.x, 0)); ln = h * r.uniform(.12, .75); w = r.uniform(.0035, .0075) * thick; V = []; hue = r.random()
        for i in range(4): t = i / 3; c = b + d * ln * t * t + Vector((0, 0, h * t * (1 - .22 * (ln / h) * t))); V += [c - s * w * (1 - t ** 1.6), c + s * w * (1 - t ** 1.6)] if i < 3 else [c]
        m.add("grass_blade", V, [[0, 1, 3, 2], [2, 3, 5, 4], [4, 5, 6]], [[(0, 0), (1, 0), (1, .33), (0, .33)], [(0, .33), (1, .33), (1, .66), (0, .66)], [(0, .66), (1, .66), (.5, 1)]], ((math.atan2(s.y, s.x) / 6.28318) % 1, .5, r.random(), hue))   # r: blade side direction, used to widen far blades
    m.center = Vector((0, 0, -1.2)); return m
def tuft(name, seed, cell, h, k=3):
    r = random.Random(seed); m = Mesh(name)
    for i in range(k): a = i / k * 3.14 + r.uniform(-.2, .2); s = Vector((math.cos(a), math.sin(a), 0)); card(m, Vector((r.uniform(-.06, .06), r.uniform(-.06, .06), -.03)), (Vector((0, 0, 1)) + s.cross(Vector((0, 0, 1))) * r.uniform(-.2, .2)).normalized(), s, h * r.uniform(.85, 1.1), cell, (1, .75, r.random(), r.random()), bow=.10)
    m.center = Vector((0, 0, -1)); return m
def leafscrap(name, seed, kind):
    """single fallen leaf, cut to an oak or maple outline and curled"""
    m = Mesh(name); r = random.Random(seed); S = .092
    if kind == "oak":
        T = [i / 11 for i in range(12)]; W = [max(.012, (.10 + .15 * t) * math.sin(math.pi * min(1, .04 + t ** .85 * .96)) ** .6 * (1 + .38 * math.sin(t * 29 - 1.0))) for t in T]; f = lambda x, y: Vector((x, y - .5, .55 * abs(x) ** 1.3 + .18 * (y - .5) ** 2 + .05 * math.sin(y * 7))) * S * 1.15
        V = [f(-w, t) for w, t in zip(W, T)] + [f(0, t) for t in T] + [f(w, t) for w, t in zip(W, T)]; UVS = [(.5 - w, t) for w, t in zip(W, T)] + [(.5, t) for t in T] + [(.5 + w, t) for w, t in zip(W, T)]; F = [q for i in range(11) for q in ([i, 12 + i, 13 + i, 1 + i], [12 + i, 24 + i, 25 + i, 13 + i])]
    else:
        O = [(0, -.5), (.05, -.16)]
        for lobe, L in ((2.0, .40), (1.0, .56), (0, .64)): 
            for o, q in ((.42, .52), (.17, .72), (0, 1.0), (-.17, .72), (-.42, .50)): 
                if lobe == 0 and o < 0: continue
                O.append((math.sin(lobe + o) * L * q, math.cos(lobe + o) * L * q))
        O += [(-x, y) for x, y in O[::-1][1:-1]]; f = lambda x, y: Vector((x, y, .30 * (x * x + y * y) + .10 * math.sin(x * 9) * abs(y))) * S * 1.2; V = [f(x, y) for x, y in O] + [f(0, 0)]; UVS = [(x + .5, y + .5) for x, y in O] + [(.5, .5)]; n = len(O); F = [[n, (i + 1) % n, i] for i in range(n)]
    m.add("fallen_leaf", V, F, [[UVS[i] for i in q] for q in F], (1, 1, 0, 0)); m.center = Vector((0, 0, -1)); return m
def out(name, ms):
    reset(); n = 0
    for m in ms:
        ob = m.build(); n += sum(len(f) - 2 for f in m.F)
        if hasattr(m, "center"): puff(ob, m.center, .75 if "grass" not in m.name and "tuft" not in m.name else .85)
    export_scene(name); print(f"{name}.glb tris={n}", {m.name: sum(len(f) - 2 for f in m.F) for m in ms})
if __name__ == "__main__":
    if len(sys.argv) < 2: [out("tree_" + t.name, t.meshes()) for t in T]
    out("bushes", bush("bush_a", 1, 2, 1.5, 11) + bush("bush_b", 2, 0, 1.9, 12) + bush("bush_c", 3, 2, .9, 10))
    out("ground_plants", [grass("grass_a", 1, 44, .30, .22, .55), grass("grass_b", 2, 40, .30, .38, .92), grass("grass_c", 3, 34, .24, .08, .24), grass("grass_a_far", 1, 13, .30, .24, .55, 2.3), grass("grass_b_far", 2, 13, .30, .40, .92, 2.3), tuft("tuft_green", 4, 5, .62), tuft("tuft_dry", 5, 6, .85), leafscrap("leaf_a", 1, "oak"), leafscrap("leaf_b", 2, "maple")])
