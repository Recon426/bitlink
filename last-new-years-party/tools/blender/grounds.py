"""Terrain, road, cracked slabs lifted by roots, fences, spring channel, yard fixtures."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshlib import *
import ground_height as gh
from ground_height import height as H, ss, FOUNTAIN, SPRING, OAK
out = {}
def M(n): out.setdefault(n, Mesh(n)); return out[n]
# --- terrain -----------------------------------------------------------------------------------
def axis(lo, hi, a, b, fine, coarse):
    v = []; x = lo
    while x < hi: v.append(x); x += fine if a <= x < b else coarse
    return v + [hi]
X = axis(-74, 74, -24, 26, .5, 2.0); Y = axis(-66, 74, -36, 32, .5, 2.0); V, C = [], []
for y in Y:
    for x in X:
        z = H(x, y) + 5 * ss(34, 74, max(abs(x), abs(y))) * (.6 + .5 * gh.fbm(x, y, .05)); V.append(Vector((x, y, z)))
        wood = ss(15, 26, max(abs(x - 1), abs(y - 1))); n = gh.fbm(x, y, .22); d, _ = gh.rill_near(x, y) if y > 10 else (9, 0)
        litter = min(1, max(0, .30 + .5 * wood + .75 * n)); oak = math.exp(-((x - OAK[0]) ** 2 + (y - OAK[1]) ** 2) / 40); fd = math.hypot(x - FOUNTAIN[0], y - FOUNTAIN[1])
        C.append((min(1, litter + oak * .5), min(1, max(0, .35 + .8 * gh.fbm(x + 20, y, .3) + .8 * math.exp(-(d / 1.3) ** 2) + .6 * math.exp(-((fd - 2.5) / 1.2) ** 2))), max(0, math.exp(-(d / .9) ** 2), 1 - ss(0, 1.2, max(max(-9.2 - x, x - 13.6), max(-9 - y, y - 6.2)))), .5))
nx = len(X); cuts = {}
for j in range(len(Y) - 1):
    for i in range(nx - 1):
        x, y = (X[i] + X[i + 1]) / 2, (Y[j] + Y[j + 1]) / 2
        if (-8.7 < x < 6.7 and -5.7 < y < 5.7) or (7.3 < x < 13.1 and -7.0 < y < 1.2): continue
        if math.hypot(x - FOUNTAIN[0], y - FOUNTAIN[1]) < 1.6: continue
        k = ("terrain_%d_%d" % (min(3, max(0, int((x + 74) // 37))), min(3, max(0, int((y + 66) // 35))))); cuts.setdefault(k, []).append((i, j))
for k, L in cuts.items():
    ids = sorted({a for i, j in L for a in (j * nx + i, j * nx + i + 1, (j + 1) * nx + i, (j + 1) * nx + i + 1)}); ix = {a: n for n, a in enumerate(ids)}
    F = [[ix[j * nx + i], ix[j * nx + i + 1], ix[(j + 1) * nx + i + 1], ix[(j + 1) * nx + i]] for i, j in L]; vv = [V[a] for a in ids]; M(k).add("terrain", vv, F, [[(vv[q].x, vv[q].y) for q in f] for f in F], [C[a] for a in ids])
# --- cracked slabs: every slab is a Voronoi shatter, tilted and lifted along root lines -------------
ROOTS = []
def rootline(p, a, L, seed, wob=.16):
    r = random.Random(seed); P = [p]
    for i in range(int(L / .3)): a += r.gauss(0, wob); p = (p[0] + math.cos(a) * .3, p[1] + math.sin(a) * .3); P.append(p)
    ROOTS.append(P); return P
R1 = rootline((OAK[0] - .5, OAK[1] + .1), math.pi + .05, 8.2, 4); R2 = rootline((OAK[0] - .4, OAK[1] - .4), math.pi + .62, 8.6, 7); R3 = rootline((OAK[0] - .3, OAK[1] + .4), math.pi - .5, 6.8, 9)
def lift(x, y): d = min(math.hypot(x - q[0], y - q[1]) + .10 * max(0, i - 14) * .3 for P in ROOTS for i, q in enumerate(P)); return .20 * math.exp(-(d / .55) ** 2)
def clip(P, n, c):
    o = []
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]; da, db = a[0] * n[0] + a[1] * n[1] - c, b[0] * n[0] + b[1] * n[1] - c
        if da <= 0: o.append(a)
        if (da < 0) != (db < 0) and da != db: t = da / (da - db); o.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return o
def slab(m, mat, rect, zf, n, r, th=.12, gap=.012, tilt=.012, drop=0.0):
    x0, y0, x1, y1 = rect; S = [(r.uniform(x0, x1), r.uniform(y0, y1)) for _ in range(n)]
    for i, s in enumerate(S):
        P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for j, q in enumerate(S):
            if i == j: continue
            nrm = (q[0] - s[0], q[1] - s[1]); l = math.hypot(*nrm) or 1; nrm = (nrm[0] / l, nrm[1] / l); P = clip(P, nrm, (s[0] + q[0]) / 2 * nrm[0] + (s[1] + q[1]) / 2 * nrm[1] - gap * r.uniform(.3, 1.6))
            if len(P) < 3: break
        if len(P) < 3 or r.random() < drop: continue
        cx, cy = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P); e = .3; gx, gy = (lift(cx + e, cy) - lift(cx - e, cy)) / (2 * e), (lift(cx, cy + e) - lift(cx, cy - e)) / (2 * e); z = lift(cx, cy) + r.uniform(-.012, .012); tx, ty = gx * .8 + r.gauss(0, tilt), gy * .8 + r.gauss(0, tilt)
        rag = []                                                  # subdivide edges for a ragged fracture line
        for a, b in zip(P, P[1:] + P[:1]):
            k = max(1, int(math.hypot(a[0] - b[0], a[1] - b[1]) / .16)); rag += [(a[0] + (b[0] - a[0]) * t / k + (r.uniform(-.012, .012) if t else 0), a[1] + (b[1] - a[1]) * t / k + (r.uniform(-.012, .012) if t else 0)) for t in range(k)]
        Z = lambda p: zf(p[0], p[1]) + z + (p[0] - cx) * tx + (p[1] - cy) * ty; ins = lambda p, q: (cx + (p[0] - cx) * (1 - q / max(.1, math.hypot(p[0] - cx, p[1] - cy))), cy + (p[1] - cy) * (1 - q / max(.1, math.hypot(p[0] - cx, p[1] - cy)))); k = len(rag); g = max(0, gh.fbm(cx, cy, .5))
        rings = [[Vector((*p, Z(p) - th)) for p in rag], [Vector((*p, Z(p) - .014)) for p in rag], [Vector((*ins(p, .014), Z(p))) for p in rag], [Vector((*ins(p, .14), Z(ins(p, .14)))) for p in rag], [Vector((cx, cy, Z((cx, cy))))]]
        VV = [v for g_ in rings for v in g_]; F = [[a * k + i, a * k + (i + 1) % k, (a + 1) * k + (i + 1) % k, (a + 1) * k + i] for a in range(3) for i in range(k)] + [[3 * k + i, 3 * k + (i + 1) % k, 4 * k] for i in range(k)]
        CC = [(.4, min(1, .75 + g), .7, .5)] * k + [(.45, min(1, .72 + g), .6, .5)] * k + [(.4, min(1, .62 + g), .45, .5)] * k + [(.25, min(1, .15 + g), .3, .5)] * k + [(.25, min(1, .1 + g), .3, .5)]; m.add(mat, VV, F, None, CC)
r = random.Random(77)
dz = lambda x, y: gh.drive_z(y) + .012 * gh.fbm(x, y, .8)
for i in range(2):
    for j in range(6): x0 = 7.62 + i * 2.60; y0 = -23.35 + j * 2.63; near = min(abs(y0 + 1.3 - OAK[1]), 9); slab(M("driveway"), "concrete", (x0, y0, x0 + 2.57, y0 + 2.60), dz, 9 if near < 4 else r.randint(3, 6), r, tilt=.02 if near < 4 else .010, drop=.03)
for i in range(38):                                                # pavement along the street
    x0 = -29 + i * 1.55
    if 7 < x0 + .75 < 13.2: continue
    slab(M("sidewalk"), "concrete", (x0, -23.2, x0 + 1.52, -21.95), lambda x, y: H(x, y) * .3 - .53 + .02 * gh.fbm(x, y, .6), r.randint(1, 4), r, tilt=.025, drop=.05)
for i in range(16):                                                # front path from the steps round to the drive
    t = i / 15; x = -.85 + 8.0 * ss(.15, 1, t); y = -10.0 - 4.2 * ss(0, .75, t); slab(M("path"), "concrete", (x - .48, y - .30, x + .48, y + .30) if t < .35 else (x - .32, y - .5, x + .32, y + .5), lambda x, y: H(x, y) + .035, r.randint(1, 3), r, tilt=.03, drop=.04)
for i in range(8):                                                 # stepping stones, patio to fountain
    t = i / 7; x, y = 3.0 - 4.2 * t + .2 * math.sin(i * 2.1), 11.6 + 2.2 * t; L = [(math.cos(a) * r.uniform(.24, .36), math.sin(a) * r.uniform(.22, .32)) for a in np.linspace(0, 6.283, 10)[:-1]]; z = H(x, y) + .035; R = rot(r.uniform(-5, 5), r.uniform(-5, 5), 0); top = [Vector((x, y, z)) + R @ Vector((a * .9, b * .9, 0)) for a, b in L]; mid = [Vector((x, y, z)) + R @ Vector((a, b, -.02)) for a, b in L]; bot = [v - Vector((0, 0, .08)) for v in mid]; k = len(L); M("path").add("stone", bot + mid + top + [Vector((x, y, z + .004))], [[a * k + i, a * k + (i + 1) % k, (a + 1) * k + (i + 1) % k, (a + 1) * k + i] for a in range(2) for i in range(k)] + [[2 * k + i, 2 * k + (i + 1) % k, 3 * k] for i in range(k)], None, (.3, .6, .4, .5))
# surface roots that did the lifting
for P, R0 in zip(ROOTS, (.13, .12, .10)):
    pts = [Vector((x, y, (H(x, y) if not 7.6 < x < 12.9 else gh.drive_z(y) - .02) + .05 * (1 - i / len(P)) + lift(x, y) * .30 - .02)) for i, (x, y) in enumerate(P)]; M("roots").tube("bark_oak", pts, [R0 * (1 - .75 * i / len(pts)) for i in range(len(pts))], 10, (.4, .7, .4, .5), squash=.8)
# road with potholes, curb and flaking centre line
m = M("road"); nx_, ny_ = 150, 16
def road(u, v): x, y = -72 + 144 * u, -31.2 + 7.0 * v; p = max(0, gh.fbm(x + 9, y, .45, 3) - .30); return Vector((x, y, -.72 + .05 * math.sin(v * 3.14) - .30 * p + .012 * gh.fbm(x, y, 1.5)))
def rcol(u, v): x, y = -72 + 144 * u, -31.2 + 7.0 * v; p = max(0, gh.fbm(x + 9, y, .45, 3) - .30); e = max(0, abs(v - .5) * 2 - .8) * 4; return (min(1, .25 + p * 3.2 + e * .35), min(1, .15 + e * .7 + max(0, gh.fbm(x, y, .3))), .4, .5)
m.grid("asphalt", road, nx_, ny_, col=rcol)
for i in range(92):
    x = -29.5 + i * .64
    if not 7.0 < x < 13.4 and r.random() > .05: M("curb").box("concrete", (x, -24.0, -.68 + r.uniform(-.015, .015)), (.62, .16, .28), rot(r.uniform(-2, 2), 0, r.uniform(-1.5, 1.5)), .02, (.4, .6, .5, .5))
for s in (-.09, .09):
    pts = [road((x + 72) / 144, .5) + Vector((0, s, .006)) for x in np.arange(-60, 60, .5)]; m.add("road_paint", [p + Vector((0, w, 0)) for p in pts for w in (-.05, .05)], [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(len(pts) - 1)], [[(i * .5, 0), (i * .5 + .5, 0), (i * .5 + .5, .1), (i * .5, .1)] for i in range(len(pts) - 1)], (.12, 0, 0, .4))
# --- fence: grey cedar pickets, leaning bays, a few flat on the ground -------------------------------
def fence(p, q, seed):
    r = random.Random(seed); p, q = Vector((*p, 0)), Vector((*q, 0)); L = (q - p).length; d = (q - p) / L; n = Vector((-d.y, d.x, 0)); bays = round(L / 2.4); a = math.degrees(math.atan2(d.y, d.x)); m = M("fence_%d" % seed)
    for b in range(bays + 1):
        c = p + d * (L * b / bays); z = H(c.x, c.y); lean = rot(r.gauss(0, 3), r.gauss(0, 3), a); m.box("deckboard", Vector((c.x, c.y, z + .85)), (.10, .10, 2.1), lean, .008, (.3, .5, .4, r.random()), segs=3, warp=.006)
        if b == bays: break
        st = r.random(); fall = 78 * r.choice((-1, 1)) if st < .10 else r.gauss(0, 7); 
        if st > .96: continue
        o = c + d * L / bays / 2; z = H(o.x, o.y); T = Matrix.Translation(Vector((o.x, o.y, z + (.04 if abs(fall) > 30 else 0)))) @ (rot(0, 0, a) @ rot(fall, 0, 0)).to_4x4(); w = L / bays; sub = Mesh("b")
        for hz in (.42, 1.45): sub.box("deckboard", (0, .035, hz), (w, .04, .09), rot(0, r.gauss(0, .8), 0), .005, segs=3, warp=.01)
        k = int(w / .148)
        for i in range(k):
            if r.random() < .09: continue
            h = 1.78 + r.gauss(0, .015); h = h * r.uniform(.35, .8) if r.random() < .06 else h; sub.box("deckboard", (-w / 2 + (i + .5) * w / k, 0, h / 2 + .06), (.138, .019, h), rot(r.gauss(0, 1.2), r.gauss(0, 1.3), 0), .004, (.3, .35 + .3 * r.random(), .5, r.random()), segs=4, warp=.012)
        m.join(sub, T)
fence((-17, -1), (-17, 27), 1); fence((-17, 27), (20, 27), 2); fence((20, 27), (20, -1), 3); fence((20, -1), (14.2, -1), 4); fence((-10, -1), (-17, -1), 5)
FENCES = [((-17, -1), (-17, 27)), ((-17, 27), (20, 27)), ((20, 27), (20, -1)), ((20, -1), (14.2, -1))]
# --- the spring: rock basin and hand-laid stone channel ----------------------------------------------
m = M("rill"); w = M("rill_water"); r = random.Random(5); N = 60; Wv, Wf, Wu = [], [], []; 
for i in range(N + 1):
    t = i / N; x, y = gh.rill(t); a, b = gh.rill(min(1, t + .01)), gh.rill(max(0, t - .01)); d = Vector((a[0] - b[0], a[1] - b[1], 0)).normalized(); s = Vector((-d.y, d.x, 0)); z = gh.rill_z(t); ang = math.degrees(math.atan2(d.y, d.x))
    for k in (-1, -.33, .33, 1): Wv.append(Vector((x, y, z - .004 * k * k)) + s * .175 * k)
    if i < N:
        for k in range(3): q = i * 4 + k; Wf.append([q, q + 4, q + 5, q + 1]); Wu.append([(k / 3, t * 12), (k / 3, (t + 1 / N) * 12), ((k + 1) / 3, (t + 1 / N) * 12), ((k + 1) / 3, t * 12)])
        for sg in (-1, 1): h = r.uniform(.16, .24); m.box("stone", Vector((x, y, z + .05 - .02 + r.uniform(-.02, .02))) + s * sg * (.255 + r.uniform(-.015, .015)), (r.uniform(.17, .235), .15 + r.uniform(0, .05), h), rot(r.gauss(0, 4), r.gauss(0, 4), ang + r.gauss(0, 6)), .025, (.4, .85, .5, r.random()), segs=2, warp=.006)
        m.box("stone_wet", Vector((x, y, z - .10)), (.24, .42, .06), rot(0, r.gauss(0, 2), ang), .015, (.4, .3, .5, r.random()))
w.add("water_rill", Wv, Wf, Wu)
ex, ey = gh.rill(1.0); a = math.atan2(FOUNTAIN[1] - ey, FOUNTAIN[0] - ex); R = rot(0, 0, math.degrees(a))
m.box("stone", Vector((ex, ey, .10)) + R @ Vector((.05, 0, 0)), (.55, .62, .16), R, .03, (.4, .8, .5, .4), segs=3, warp=.01)
def rock(m, c, s, seed, mat="stone", g=.7):
    r = random.Random(seed); n1, n2 = 22, 14; V, F, CC = [], [], []
    for j in range(n2 + 1):
        for i in range(n1): th, ph = i / n1 * 6.2832, j / n2 * 3.1416; q = Vector((math.sin(ph) * math.cos(th), math.sin(ph) * math.sin(th), math.cos(ph))); k = 1 + .42 * fbm((q.x * 1.3 + seed, q.y * 1.3, q.z * 1.3), 3) + .10 * fbm((q.x * 4, q.y * 4 + seed, q.z * 4), 3); k = min(k, 1.12); V.append(Vector(c) + Vector((q.x * s[0] * k, q.y * s[1] * k, q.z * s[2] * k))); CC.append((.35 + .3 * fbm((q.x * 2, q.y * 2, seed)), g + .3 * q.z, .4, .5))
    for j in range(n2):
        for i in range(n1): a, b = j * n1 + i, j * n1 + (i + 1) % n1; F.append([a, a + n1, b + n1, b])
    m.add(mat, V, F, None, CC)
sx, sy = SPRING; sz = gh.RZ0
for k, (dx, dy, dz_, s) in enumerate(((-.9, .9, .25, (.9, .7, .8)), (.35, 1.15, .15, (.8, .6, .62)), (-1.3, -.3, -.02, (.6, .7, .5)), (1.1, .5, -.05, (.5, .55, .42)), (-.4, 1.7, .75, (1.0, .7, .6)), (-.55, -.85, -.12, (.42, .4, .3)), (.8, -.65, -.16, (.35, .3, .26)))): rock(M("spring_rocks"), (sx + dx, sy + dy, sz + dz_), s, k + 3)
pool = [(math.cos(a) * (.62 + .10 * math.sin(a * 3)), math.sin(a) * (.55 + .08 * math.cos(a * 2))) for a in np.linspace(0, 6.283, 25)[:-1]]; V = [Vector((sx, sy + .1, sz + .012))] + [Vector((sx + a, sy + .1 + b, sz + .010)) for a, b in pool]; w.add("water_rill", V, [[0, 1 + i, 1 + (i + 1) % 24] for i in range(24)], [[(v.x * .8, v.y * .8) for v in (V[0], V[1 + i], V[1 + (i + 1) % 24])] for i in range(24)])
# --- yard objects -----------------------------------------------------------------------------------
m = M("mailbox"); R = rot(3, -5, 0); b = Vector((6.6, -21.2, H(6.6, -21.2))); m.box("deckboard", b + R @ Vector((0, 0, .5)), (.09, .09, 1.15), R, .006); m.box("deckboard", b + R @ Vector((0, -.14, .98)), (.08, .5, .06), R, .005)
prof = [(math.cos(a) * .085, .10 + math.sin(a) * .085) for a in np.linspace(0, math.pi, 13)]; prof = [(.085, 0)] + prof + [(-.085, 0)]; V = [b + R @ Vector((x, y, 1.02 + z)) for y in (-.40, .08) for x, z in prof]; k = len(prof); m.add("garage_metal", V, [[i, (i + 1) % k, k + (i + 1) % k, k + i] for i in range(k)] + [[k + i for i in range(k)]], None, (.55, .2, .4, .5)); m.add("garage_metal", V, [[i, k + i, k + (i + 1) % k, (i + 1) % k] for i in range(k)], None, (.7, .2, .4, .5))
D = R @ rot(100, 0, 0); V = [b + R @ Vector((0, -.40, 1.02)) + D @ Vector((x, 0, z)) for x, z in prof]; m.add("garage_metal", V, [list(range(k)), list(range(k))[::-1]], None, (.6, .2, .4, .5)); m.box("lens_red", b + R @ Vector((.092, -.08, 1.20)), (.004, .035, .16), R, .001)
m = M("hoop"); c = Vector((10.2, -8.2, 2.95)); m.box("trim", c + Vector((0, .10, .20)), (1.15, .03, .78), rot(4, 3, 0), .006, (.5, .3, .5, .5)); m.tube("metal_rust", [c + Vector((math.cos(a) * .23, -.26 + math.sin(a) * .23, .02 + .02 * math.cos(a))) for a in np.linspace(0, 6.283, 29)], .009, 6); [m.tube("metal_rust", [c + Vector((s * .1, -.05, .02)), c + Vector((s * .1, .09, .03))], .012, 6) for s in (-1, 1)]; [m.tube("metal_rust", [c + Vector((s * .4, .10, .2)), c + Vector((s * .4, .52, .02))], .014, 6) for s in (-1, 1)]
for i in range(9): a = i / 9 * 6.283; m.tube("string", [c + Vector((math.cos(a) * .23, -.26 + math.sin(a) * .23, .02)), c + Vector((math.cos(a + .3) * .18, -.26 + math.sin(a + .3) * .18, -.14 - .1 * (i % 3))), c + Vector((math.cos(a + .1) * .15, -.26 + math.sin(a + .1) * .15, -.22 - .1 * (i % 3)))], .003, 4)
m = M("swing"); sx_, sy_ = 13.6, 17.0; z = H(sx_, sy_); T = lambda x, y, zz: Vector((sx_ + x, sy_ + y, z + zz))
m.tube("metal_rust", [T(-1.7, 0, 2.15), T(0, 0, 2.12), T(1.7, 0, 2.17)], .032, 10)
for sg in (-1, 1): [m.tube("metal_rust", [T(sg * 1.7, 0, 2.16), T(sg * 1.95, e * .85, -.1)], .028, 9) for e in (-1, 1)]; m.tube("metal_rust", [T(sg * 1.84, -.48, .9), T(sg * 1.84, .48, .9)], .018, 7)
SW = Mesh("swing_seat"); [SW.tube("metal_rust", [Vector((s * .23, 0, 0)), Vector((s * .23, .004, -.8)), Vector((s * .22, 0, -1.58))], .006, 5) for s in (-1, 1)]; SW.grid("plastic_black", lambda u, v: Vector(((u - .5) * .46, (v - .5) * .16, -1.58 - .07 * math.sin(u * 3.14))), 10, 2); SW.grid("plastic_black", lambda u, v: Vector(((.5 - u) * .46, (v - .5) * .16, -1.585 - .07 * math.sin(u * 3.14))), 10, 2)
m.tube("metal_rust", [T(.5, 0, 2.12), T(.52, .02, 1.2), T(.56, .10, .30), T(.62, .25, .05), T(.9, .35, .03)], .006, 5)
for (x, y, L_) in ((-26, -21.2, 8.4), (24, -21.2, 8.6)):              # utility poles and a snapped line
    m = M("poles"); z = H(x, y); m.tube("deckboard", [(x, y, z - .4), (x + .06, y, z + 4), (x + .16, y - .05, z + L_)], [.15, .13, .10], 12); m.box("deckboard", (x + .15, y, z + L_ - .6), (.10, 2.1, .11), rot(3, 0, 0), .008); [m.lathe("china", [(.02, 0), (.045, .02), (.03, .05), (.045, .07), (.02, .11), (0, .12)], (x + .15, y + o, z + L_ - .55), 10) for o in (-.9, -.35, .35, .9)]
for o in (-.9, .35): m.tube("rubber", [(-25.85 + 49.85 * t, -21.2 + o, 7.3 - 2.4 * 4 * t * (1 - t)) for t in np.linspace(0, 1, 40)], .011, 5)
m.tube("rubber", [(-25.85, -20.85, 7.3), (-25.5, -20.6, 5.5), (-24.9, -20.2, 2.5), (-24.0, -19.8, .2), (-22, -19.6, -.35), (-19, -20.4, -.40), (-16.8, -19.7, -.40)], .011, 5)
export("grounds", list(out.values())); export("swing_seat", [SW]); json.dump(dict(fences=FENCES, roots=ROOTS), open(OUT + "/grounds.json", "w"))
