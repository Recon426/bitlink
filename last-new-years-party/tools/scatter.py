"""Procedural scattering: density fields -> MultiMesh buffers (build/scatter/*.bin, row-major 3x4 transform + 4 custom floats)."""
import sys, os, json, math, random; H0 = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H0 + "/blender")
import bpy, numpy as np
from mathutils import Vector, Matrix; from mathutils.bvhtree import BVHTree
import ground_height as gh; from ground_height import height, fbm, ss
OUT = H0 + "/../build/scatter"; os.makedirs(OUT, exist_ok=True); [os.remove(OUT + "/" + f) for f in os.listdir(OUT)]
L = json.load(open(H0 + "/layout.json")); GR = json.load(open(H0 + "/../assets/generated/grounds.json")); r = random.Random(99); B = {}; CELL = 13.0
CONV = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))
def put(sp, p, s=1.0, yaw=None, n=None, tilt=.06, cu=None, sz=None):
    yaw = r.random() * 6.2832 if yaw is None else yaw; up = (Vector(n) if n else Vector((0, 0, 1))) + Vector((r.gauss(0, tilt), r.gauss(0, tilt), 0)); up.normalize(); R = (Vector((0, 0, 1)).rotation_difference(up)).to_matrix() @ Matrix.Rotation(yaw, 3, 'Z'); M = CONV @ R @ CONV.transposed(); q = CONV @ Vector(p); k = (s, s if sz is None else sz, s); cu = cu or (r.random(), r.random(), r.random(), r.random()); b = []
    for i in range(3): b += [M[i][0] * k[0], M[i][1] * k[1], M[i][2] * k[2], q[i]]
    C_ = 9.0 if sp[:5] == "grass" else CELL if sp[:5] in ("leaf_", "tuft_") else CELL * 2; B.setdefault((sp, int(p[0] // C_), int(p[1] // C_)), []).append(b + list(cu))
def rect(x, y, a, b, c, d, m=0): return a - m < x < c + m and b - m < y < d + m
def carhit(x, y, m=0):
    for n, (cx, cy, _, a, *_r) in L["cars"].items():
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); u, v = (x - cx) * c + (y - cy) * s, -(x - cx) * s + (y - cy) * c
        if abs(u) < 2.45 + m and abs(v) < .95 + m: return True
def path_d(x, y): return min(math.hypot(x - (-.85 + 8.0 * ss(.15, 1, i / 15)), y - (-10.0 - 4.2 * ss(0, .75, i / 15))) for i in range(16))
def hard(x, y, m=0): return rect(x, y, -9.15, -6.2, 13.55, 6.2, m) or rect(x, y, 7, -7.65, 13.6, -6, m) or rect(x, y, -4.3, -8.75, 2.5, -6, m) or rect(x, y, 1.5, 6, 7.8, 11.1, m) or rect(x, y, 7.55, -23.5, 12.9, -7, m) or rect(x, y, -72, -31.3, 72, -23.9, m) or rect(x, y, -29.1, -23.3, 30, -21.9, m) or rect(x, y, -1.85, -9.7, .15, -8.6, m) or math.hypot(x - gh.FOUNTAIN[0], y - gh.FOUNTAIN[1]) < 2.55 + m or (y > 12 and gh.rill_near(x, y)[0] < .40 + m) or math.hypot(x - gh.SPRING[0], y - gh.SPRING[1] - .5) < 1.5
def shade(x, y): return min(1, sum(math.exp(-((x - t[1]) ** 2 + (y - t[2]) ** 2) / 11) for t in L["trees"]))
def nm(x, y): e = .25; return (-(height(x + e, y) - height(x - e, y)) / (2 * e), -(height(x, y + e) - height(x, y - e)) / (2 * e), 1)
def cloud(n, x0, y0, x1, y1):
    for _ in range(n): yield r.uniform(x0, x1), r.uniform(y0, y1)
PT = {i: gh.FOUNTAIN for i in range(1)}
# --- lawn gone to meadow: three heights in drifting patches -------------------------------------------------
for x, y in cloud(78000, -22, -23, 25, 31):
    if hard(x, y, -.02) or carhit(x, y, -.1): continue
    a, b = fbm(x, y, .16), fbm(x + 50, y, .5); sh = shade(x, y); d = .78 + .70 * a + .30 * b - .62 * sh
    trod = min(path_d(x, y) if y < -8 else 9, 9); d -= .5 * math.exp(-(trod / .5) ** 2) + .30 * math.exp(-((math.hypot(x + 3.5, y - 15.5) - 3.1) / .5) ** 2)
    if r.random() > d: continue
    dry = min(1, max(0, .20 + .55 * fbm(x, y + 90, .12) + r.gauss(0, .14))); tall = .5 + .9 * fbm(x + 9, y + 9, .11) + r.gauss(0, .16); sp = "grass_b" if tall > .62 else "grass_a" if tall > .22 else "grass_c"; s = r.uniform(.8, 1.35); put(sp, (x, y, height(x, y)), s, n=nm(x, y), cu=(dry, 0, 0, 0), sz=s * r.uniform(.8, 1.35))
for x, y in cloud(26000, -62, -56, 62, 62):
    if hard(x, y, .05) or carhit(x, y): continue
    far = not rect(x, y, -20, -22, 22, 28); d = .35 + .7 * fbm(x, y, .13) - .5 * shade(x, y)
    if r.random() < d * (1 if far else .42): dry = r.random() < .12 + .5 * fbm(x, y + 90, .12); put("tuft_dry" if dry else "tuft_green", (x, y, height(x, y)), r.uniform(.8, 1.4), n=nm(x, y))
# --- shade plants gather under trees and along walls; flowers want sun ----------------------------------------
def group(sps, n, field, s0, s1, box=(-22, -22, 24, 30), m=.12, spread=0, k=1):
    c = 0; tries = 0
    while c < n and tries < n * 60:
        tries += 1; x, y = r.uniform(box[0], box[2]), r.uniform(box[1], box[3])
        if r.random() > field(x, y): continue
        for _ in range(k):
            u, v = x + r.gauss(0, spread), y + r.gauss(0, spread)
            if hard(u, v, m) or carhit(u, v, .1): continue
            put(r.choice(sps), (u, v, height(u, v) - .01), r.uniform(s0, s1), n=nm(u, v), tilt=.10); c += 1
wallp = lambda x, y: math.exp(-(max(max(-9.2 - x, x - 13.6), max(-9 - y, y - 6.3), 0) / 1.3) ** 2) * .5; fen = lambda x, y: math.exp(-(min(abs(x + 17), abs(x - 20), abs(y - 27)) / 1.2) ** 2) * .6; wet = lambda x, y: .9 * math.exp(-(gh.rill_near(x, y)[0] / 1.0) ** 2) if y > 10 else 0; fnt = lambda x, y: math.exp(-((math.hypot(x + 3.5, y - 15.5) - 3.1) / .7) ** 2); clump = lambda x, y, s=.3: max(0, .35 + fbm(x + 30, y + 7, s)) ** 2
group(["fern_a", "fern_b", "fern_c", "fern_d"], 420, lambda x, y: .85 * shade(x, y) * clump(x, y) * 2 + wallp(x, y) * .7 + wet(x, y) + fnt(x, y) * .3, .9, 1.9, spread=.35, k=3); group(["nettle_a", "nettle_b"], 380, lambda x, y: (fen(x, y) + wallp(x, y) + .15) * clump(x, y, .4) * 1.6, 2.6, 4.6, spread=.35, k=6)
group(["weed_a", "weed_b", "weed_c", "weed_d"], 520, lambda x, y: .3 + wallp(x, y), .9, 1.9, spread=.4, k=3); group(["dandelion_a", "dandelion_b", "dandelion_c", "dandelion_d"], 420, lambda x, y: (1 - shade(x, y)) * clump(x, y, .5), 1.0, 1.8, spread=.5, k=4)
group(["periwinkle_1", "periwinkle_2", "periwinkle_3"], 320, lambda x, y: (fnt(x, y) + shade(x, y) * .3 + wallp(x, y) * .3) * clump(x, y, .6) * 2, .8, 1.35, spread=.25, k=5); group(["empodium_a", "empodium_b", "empodium_c"], 260, lambda x, y: (1 - shade(x, y)) * clump(x + 70, y, .3) * 1.5 + fnt(x, y) * .4, 1.1, 2.0, spread=.35, k=5); group(["gazania_a", "gazania_b", "gazania_c"], 160, lambda x, y: ((1 - shade(x, y)) * clump(x + 170, y, .3) + fnt(x, y) * .5 + wallp(x, y) * .4) , 1.0, 1.5, spread=.3, k=5); group(["shrub3_a", "shrub3_b", "shrub3_c"], 240, lambda x, y: clump(x + 11, y, .4) + fen(x, y) * .5, 1.3, 2.4, spread=.3, k=4)
group(["shrub_a", "shrub_b", "shrub_c", "shrub_d"], 34, lambda x, y: fen(x, y) + wallp(x, y) * .25, .7, 1.25, m=.55); group(["bush_a", "bush_b", "bush_c"], 40, lambda x, y: fen(x, y) * .8 + wallp(x, y) * .3 + .02, .7, 1.2, m=.55)
W = lambda x, y: 0 if rect(x, y, -18, -21, 21.5, 28) else 1; big = (-60, -56, 60, 60); group(["bush_a", "bush_b", "bush_c"], 330, W, .8, 1.5, big, 1.0, .8, 2); group(["fern_a", "fern_b", "fern_c"], 560, lambda x, y: W(x, y) * clump(x, y, .2) * 2, 1.2, 2.3, big, .4, .8, 4)
group(["branch_a", "branch_b", "branch_c"], 130, lambda x, y: .1 + shade(x, y), .7, 1.7, m=-.3); group(["rock_a", "rock_b", "rock_c", "rock_d"], 34, lambda x, y: fen(x, y) * .5 + W(x, y) * .4 + .03, .18, .5, (-34, -44, 36, 40), .6)
for a, b in (((-2.0, 3.8), .5), ((-10.6, 22.0), .32), ((-14, 24.6), .45), ((-11.6, 25.3), .5), ((16.8, 23.5), .4), ((-15.6, 9), .35)): put("rock_" + r.choice("abcd"), (a[0], a[1] if a[1] > 6 else 24.8, height(a[0], a[1] if a[1] > 6 else 24.8) - .1), b)
# --- what grows through the concrete -------------------------------------------------------------------------
def crackplant(x, y, z):
    q = r.random(); put("grass_c" if q < .60 else "grass_a" if q < .82 else r.choice(("weed_a", "weed_c", "dandelion_a", "dandelion_c")), (x, y, z), r.uniform(.45, .95) if q > .60 else r.uniform(.6, 1.2), cu=(r.uniform(.1, .7), 0, 0, 0))
for _ in range(640):
    if r.random() < .5: x = r.choice((7.6, 10.2, 12.83)) + r.gauss(0, .025); y = r.uniform(-23.4, -7.6)
    else: x = r.uniform(7.6, 12.8); y = -23.35 + 2.63 * r.randint(0, 6) + r.gauss(0, .02)
    if fbm(x, y, .7) > -.12 and not carhit(x, y, -.25): crackplant(x, y, gh.drive_z(y) - .03)
for _ in range(420): x, y = r.uniform(-29, 29), r.choice((-23.95, -23.2, -21.95)) + r.gauss(0, .06); crackplant(x, y, height(x, y) if y > -23 else -.62 if y > -23.5 else -.72)
for _ in range(240): x, y = r.uniform(1.6, 7.7), r.uniform(6.3, 11.1); (fbm(x, y, .9) > .15 or y > 10.95) and crackplant(x, y, -.44)
for t in range(130): a = r.random() * 6.283; q = 2.52 + abs(r.gauss(0, .08)); x, y = gh.FOUNTAIN[0] + math.cos(a) * q, gh.FOUNTAIN[1] + math.sin(a) * q; crackplant(x, y, height(x, y))
for t in range(46): c = r.choice(list(L["cars"].values())); a = math.radians(c[3]); u, v = r.choice((-1.35, 1.4)) + r.gauss(0, .22), r.choice((-.85, .85)) + r.gauss(0, .12); x, y = c[0] + u * math.cos(a) - v * math.sin(a), c[1] + u * math.sin(a) + v * math.cos(a); put(r.choice(("grass_a", "grass_b", "grass_a", "weed_a", "fern_a")), (x, y, c[2] - .05), r.uniform(.6, 1.0), cu=(.4, 0, 0, 0))
# --- fallen leaves dropped by ray cast on whatever is below ----------------------------------------------------
def tree(paths):
    V, F = [], []
    for p, M in paths:
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f"{H0}/../assets/generated/{p}.glb")
        for o in bpy.data.objects:
            if o.type != 'MESH' or any(k in o.name for k in ("terrain", "fence", "poles", "attic", "water")): continue
            b = len(V); V += [M @ (o.matrix_world @ v.co) for v in o.data.vertices]; F += [[b + i for i in q.vertices] for q in o.data.polygons]
    return BVHTree.FromPolygons(V, F)
cars = [(f"car_{n}", Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(a), 4, 'Z')) for n, (x, y, z, a, *_r) in L["cars"].items()]
out = tree([("house", Matrix()), ("grounds", Matrix()), ("fountain", Matrix.Translation((*gh.FOUNTAIN, -.42)))] + cars)
def drop(x, y, top=30, ground=True):
    h = out.ray_cast(Vector((x, y, top)), Vector((0, 0, -1))); g = height(x, y) if ground and not rect(x, y, -9, -6, 13.4, 6) else -9
    if h[0] and h[0].z > g and h[1].z ** 2 > .2: n = h[1] if h[1].z > 0 else -h[1]; return h[0], n
    return (Vector((x, y, g)), Vector(nm(x, y))) if g > -5 else (None, None)
def leaf(x, y, top=30, s=1.0):
    p, n = drop(x, y, top)
    if p: put("leaf_" + r.choice("ab"), p + Vector((0, 0, .008 + r.random() * .012)), s * r.uniform(.7, 1.35), n=n, tilt=.22)
for x, y in cloud(34000, -21, -31, 24, 29):
    if math.hypot(x + 3.5, y - 15.5) < 2.05: continue
    d = .10 + .55 * shade(x, y) + .75 * max(0, fbm(x, y, .28)); d += .4 * math.exp(-((y + 24.1) / .25) ** 2)
    if rect(x, y, -9.3, -6.3, 13.6, 6.3): d *= .55
    if r.random() < d * .75: leaf(x, y)
for n, (cx, cy, _, a, *_r) in L["cars"].items():
    for _ in range(330): u, v = r.uniform(-2.3, 2.3), r.uniform(-.85, .85); leaf(cx + u * math.cos(math.radians(a)) - v * math.sin(math.radians(a)), cy + u * math.sin(math.radians(a)) + v * math.cos(math.radians(a)))
for (cx, cy, sx, sy, n) in ((-7.5, 4.2, 1.3, 1.2, 620), (-5, -2.3, 1.1, .9, 330), (4.9, 3, .7, .6, 170), (11.7, -3.6, 1.0, 1.4, 340), (-.7, -5.2, .45, .7, 240), (-5.8, -5.3, 1.4, .4, 260), (3.8, -5.4, 1.2, .35, 150), (-8.4, 3.7, .4, .8, 150), (5.7, 5.4, .8, .7, 160), (10.2, -6.9, 2.2, .5, 380), (-8.5, -3.4, .4, .9, 90), (-.8, 1.0, 1.0, .5, 60), (-1, -7.3, 2.6, .9, 420)):
    for _ in range(n): x, y = r.gauss(cx, sx * .7), r.gauss(cy, sy * .7); leaf(x, y, 2.0 if not rect(x, y, 7.1, -7.4, 13.3, 1.4) else 1.7)
# seedlings under the roof holes, by the open door and the broken windows
def inside(sp, cx, cy, sx, sy, n, s0, s1):
    for _ in range(n):
        x, y = r.gauss(cx, sx), r.gauss(cy, sy); p, nn = drop(x, y, 2.0, False)
        if p and p.z < .5 and rect(x, y, -8.8, -5.8, 13.2, 5.8): put(r.choice(sp), p - Vector((0, 0, .01)), r.uniform(s0, s1), tilt=.12, cu=(r.uniform(.05, .45), 0, 0, 0))
inside(["grass_c", "grass_a", "grass_c"], -7.5, 4.2, .8, .7, 150, .6, 1.1); inside(["fern_a", "fern_b", "fern_d"], -7.4, 4.0, .8, .75, 16, .7, 1.25); inside(["weed_a", "weed_b", "dandelion_b", "periwinkle_2"], -7.4, 4.1, .9, .8, 34, .8, 1.4); inside(["grass_c", "grass_a"], -5.0, -2.2, .5, .4, 34, .5, .8); inside(["fern_a", "fern_d", "weed_b"], -5.0, -2.2, .5, .4, 9, .6, .95); inside(["grass_c", "fern_d", "weed_a"], 4.9, 3.0, .4, .35, 22, .5, .8); inside(["grass_c", "grass_a", "fern_a", "weed_a"], 11.7, -3.6, .7, .9, 60, .6, 1.1); inside(["grass_c", "weed_c"], -5.7, -5.5, 1.1, .2, 20, .5, .8); inside(["grass_c", "weed_a"], -.6, -5.6, .25, .2, 12, .5, .8); inside(["grass_c", "grass_a", "weed_a"], 10.2, -7.0, 1.8, .25, 60, .6, 1.0)
# confetti: thrown in the living room, trodden through the hall and dining room
for (cx, cy, sx, sy, n) in ((-5.9, -2.1, 1.3, 1.1, 1500), (-1.0, -2.9, .6, 1.1, 260), (3.8, -2.9, 1.4, 1.1, 900)):
    for _ in range(n):
        x, y = r.gauss(cx, sx), r.gauss(cy, sy)
        if rect(x, y, -8.8, -5.85, 6.85, .05): p, nn = drop(x, y, 2.0, False); p and put("confetti", p + Vector((0, 0, .004)), r.uniform(.6, 1.2), n=nn, tilt=.12)
tot = {}
for (sp, i, j), b in B.items(): r.shuffle(b); np.array(b, np.float32).tofile(f"{OUT}/{sp}@{i}_{j}.bin"); tot[sp] = tot.get(sp, 0) + len(b)
print("TOT", len(B), sum(tot.values()), tot)
