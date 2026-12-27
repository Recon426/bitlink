"""Built-in and custom household fixtures modelled in room positions (Blender coordinates, floor z=0)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshlib import *
O = {}; r = random.Random(42)
def P(n): O[n] = Mesh(n); return O[n]
def cabinet(m, x, y, w, d, h, a, z=0, doors=2, drawer=True, open_=None, kick=True, mat="cabinet"):
    """x,y = centre of the back edge; a = facing (degrees, 0 faces -y)."""
    s = Mesh("c"); zk = .09 if kick else 0
    for sx in (-1, 1): s.box(mat, (sx * (w / 2 - .009), -d / 2, zk + (h - zk) / 2), (.018, d, h - zk), None, .002)
    s.box(mat, (0, -d / 2, zk + .009), (w, d, .018), None, .002); s.box(mat, (0, -.006, h / 2), (w, .008, h - zk), None, .002); s.box(mat, (0, -d / 2, h * .55), (w - .04, d - .03, .016), None, .002); s.box(mat, (0, -d / 2, h - .009), (w, d, .018), None, .002)
    if kick: s.box("car_inner", (0, -d + .06, zk / 2), (w, .016, zk), None, .002)
    dh = .15 if drawer else 0; pw = w / doors
    for i in range(doors):
        cx = -w / 2 + (i + .5) * pw; hh = h - zk - dh - .012; op = (open_ or {}).get(i, r.choice((0, 0, r.uniform(3, 14)))); hs = -1 if i % 2 == 0 else 1
        if op == "gone": continue
        T = Matrix.Translation((cx + hs * pw / 2, -d - .001, zk + .004)) @ rot(r.gauss(0, .6), r.gauss(0, .8), hs * op).to_4x4(); q = Mesh("d"); c = -hs * pw / 2
        q.box(mat, (c, -.010, hh / 2), (pw - .006, .018, hh), None, .003); [q.box(mat, (c + e * (pw / 2 - .034), -.020, hh / 2), (.058, .008, hh - .008), None, .002) for e in (-1, 1)]; [q.box(mat, (c, -.020, z_), (pw - .12, .008, .058), None, .002) for z_ in (.034, hh - .034)]; q.box(mat, (c, -.019, hh / 2), (pw - .19, .010, hh - .20), None, .004); q.lathe("brass", [(.006, 0), (.006, .012), (.015, .018), (.012, .026), (0, .028)], (c - hs * (pw / 2 - .035), -.024, hh * (.86 if z == 0 else .12)), 12, r=rot(90, 0, 0)); s.join(q, T)
        if drawer: o = r.choice((0, 0, .10, .22)); s.box(mat, (cx, -d - .010 - o, h - dh / 2 - .006), (pw - .006, .018, dh - .012), rot(r.gauss(0, 1), 0, r.gauss(0, 1)), .004); s.lathe("brass", [(.006, 0), (.006, .012), (.015, .018), (.012, .026), (0, .028)], (cx, -d - .019 - o, h - dh / 2), 12, r=rot(90, 0, 0)); o and s.box(mat, (cx, -d - o / 2, h - dh / 2 - .04), (pw - .05, o, .05), None, .002)
    m.join(s, Matrix.Translation((x, y, z)) @ rot(0, 0, a).to_4x4())
def top(m, x0, x1, y0, y1, z=.90): m.box("laminate", ((x0 + x1) / 2, (y0 + y1) / 2, z), (x1 - x0, y1 - y0, .038), None, .010, (.4, .1, .5, .4), segs=5, warp=.003)
YN, XW, XE = 5.92, 1.87, 6.93
m = P("kitchen_north"); cabinet(m, 2.42, YN, 1.1, .58, .88, 0, open_={0: 35, 1: 0}); cabinet(m, 3.62, YN, 1.3, .58, .88, 0, open_={1: 62}); m.box("cabinet", (4.29, YN - .29, .44), (.02, .58, .88), None, .003)
for (x0, x1, y0, y1) in ((1.87, 2.72, 5.28, 5.92), (3.48, 4.32, 5.28, 5.92), (2.72, 3.48, 5.28, 5.42), (2.72, 3.48, 5.82, 5.92)): top(m, x0, x1, y0, y1)
bx = [(2.72, 5.42), (3.48, 5.42), (3.48, 5.82), (2.72, 5.82)]                                     # steel sink with corroded bowl
V = [Vector((x, y, .922)) for x, y in bx] + [Vector((x + (.04 if x < 3 else -.04), y + (.04 if y < 5.6 else -.04), .915)) for x, y in bx] + [Vector((x + (.06 if x < 3 else -.06), y + (.06 if y < 5.6 else -.06), .74)) for x, y in bx]; m.add("steel_sink", V, [[a * 4 + i, a * 4 + (i + 1) % 4, a * 4 + 4 + (i + 1) % 4, a * 4 + 4 + i] for a in range(2) for i in range(4)] + [[8, 9, 10, 11]], None, (.6, .2, .6, .5)); m.tube("chrome_rust", [(3.1, 5.86, .92), (3.1, 5.86, 1.10), (3.1, 5.82, 1.17), (3.1, 5.70, 1.18), (3.1, 5.64, 1.12)], .013, 10); [m.lathe("chrome_rust", [(.02, 0), (.022, .03), (.012, .04), (.03, .05), (.028, .062), (0, .066)], (3.1 + s * .10, 5.86, .92), 14) for s in (-1, 1)]
cabinet(m, 2.08, YN, .42, .31, .72, 0, 1.45, 1, False, {0: 100}, False); cabinet(m, 4.16, YN, .42, .31, .72, 0, 1.45, 1, False, {0: 12}, False)
m = P("kitchen_west"); cabinet(m, XW, 4.90, .72, .58, .88, 90, open_={0: 8, 1: "gone"}); top(m, 1.87, 2.51, 4.22, 5.30); cabinet(m, XW, 3.05, .50, .58, .88, 90, doors=1); top(m, 1.87, 2.51, 2.80, 3.34)
cabinet(m, XW, 4.80, .92, .31, .72, 90, 1.45, 2, False, {0: 80, 1: 0}, False); cabinet(m, XW, 3.05, .50, .31, .72, 90, 1.45, 1, False, None, False); cabinet(m, XW, 2.32, .84, .31, .40, 90, 1.77, 2, False, {0: 0, 1: 25}, False)
m = P("fridge"); T = Matrix.Translation((2.24, 2.32, 0)) @ rot(0, 1.5, 90 - 3).to_4x4(); q = Mesh("f"); w, d, h = .76, .64, 1.68       # white top-freezer fridge, door ajar
[q.box("enamel", (s * (w / 2 - .02), 0, h / 2), (.04, d, h), None, .012) for s in (-1, 1)]; q.box("enamel", (0, d / 2 - .02, h / 2), (w - .02, .04, h - .02), None, .004); [q.box("enamel", (0, 0, z), (w - .01, d, .05), None, .010) for z in (.05, 1.13, h - .025)]; [q.box("silver", (0, 0, z), (w - .09, d - .1, .008), None, .001) for z in (.42, .72)]
q.box("enamel", (0, -d / 2 - .035, 1.41), (w, .06, .52), None, .022); q.tube("chrome_rust", [(-.32, -d / 2 - .07, 1.20), (-.32, -d / 2 - .10, 1.22), (-.32, -d / 2 - .10, 1.36), (-.32, -d / 2 - .07, 1.38)], .010, 8)
D = Mesh("fd"); D.box("enamel", (-w / 2, -.035, .53), (w, .06, 1.06), None, .022); D.tube("chrome_rust", [(-w + .06, -.07, .72), (-w + .06, -.10, .74), (-w + .06, -.10, 1.0), (-w + .06, -.07, 1.02)], .010, 8); D.box("plastic_cream", (-w / 2, .03, .35), (w - .1, .07, .06), None, .01); D.box("plastic_cream", (-w / 2, .03, .7), (w - .1, .07, .06), None, .01); q.join(D, Matrix.Translation((w / 2, -d / 2, .07)) @ rot(0, 0, 38).to_4x4()); q.lathe("mould", [(.03, .43), (.032, .50), (.02, .55), (0, .56)], (.1, 0, 0), 12); q.box("mould", (-.15, .05, .75), (.2, .14, .06), rot(0, 0, 12), .02); m.join(q, T)
m = P("hood"); m.box("enamel", (2.12, 3.72, 1.62), (.48, .60, .12), None, .015); m.box("cabinet", (2.03, 3.72, 1.93), (.31, .60, .46), None, .004)
# bathroom: x -.8..1.8, y 1.6..6
m = P("bath_tub"); X0, X1, Y0, Y1 = .12, 1.72, 5.18, 5.92; V, F = [], []; n = 48; cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
sq = lambda a, w, h, p=.32: (cx + math.copysign(abs(math.cos(a)) ** p, math.cos(a)) * w, cy + math.copysign(abs(math.sin(a)) ** p, math.sin(a)) * h)
for (w, h, z, p) in ((.80, .37, 0, .05), (.80, .37, .50, .05), (.795, .365, .52, .06), (.70, .28, .52, .4), (.68, .26, .49, .5), (.62, .22, .16, .6), (.55, .17, .11, .7)): V += [Vector((*sq(i / n * 6.2832, w, h, p), z)) for i in range(n)]
F = [[a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i] for a in range(6) for i in range(n)] + [[6 * n + i for i in range(n)]]; m.add("enamel", V, F, None, (.45, .1, .7, .5)); m.add("bath_scum", [Vector((*sq(i / n * 6.2832, .64, .235, .55), .24 + .004 * math.sin(i))) for i in range(n)], [list(range(n))], None, (.3, .8, .6, .5))
m.tube("chrome_rust", [(1.76, 5.55, .66), (1.66, 5.55, .66), (1.62, 5.55, .62)], .022, 10); [m.lathe("chrome_rust", [(.02, 0), (.03, .02), (.03, .04), (0, .05)], (1.77, 5.55 + s, .82), 14, r=rot(0, -90, 0)) for s in (-.1, .1)]; m.tube("chrome_rust", [(.02, 5.16, 1.95), (.9, 5.16, 1.90), (1.79, 5.16, 1.95)], .012, 8); m.tube("chrome_rust", [(1.78, 5.55, 1.85), (1.66, 5.55, 1.90), (1.58, 5.55, 1.84)], .010, 8)
def cur(u, v): x = .15 + .85 * u; return Vector((x, 5.16 + .035 * math.sin(u * 42) * (1.1 - .4 * v) + .05 * (1 - v) * math.sin(u * 9), 1.92 - 1.72 * (1 - v) + .02 * math.sin(u * 21)))
m.grid("curtain_plastic", cur, 60, 24, lambda u, v: (u * 1.3, v * 1.7), lambda u, v: (.22 + .55 * max(0, .4 - v) + .15 * u, .3, .5, .3))
m = P("toilet"); c = Vector((-.72, 4.35, 0)); R = rot(0, 0, 90); el = lambda pr, off=0: [Vector((0, 0, 0))]
def oval(m, mat, pr, c, R, col=(.4, .1, .6, .5)):
    V = []; n = 36
    for (w, l, y, z) in pr: V += [c + R @ Vector((math.cos(i / n * 6.2832) * w, y + math.sin(i / n * 6.2832) * l, z)) for i in range(n)]
    k = len(pr); m.add(mat, V, [[a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i] for a in range(k - 1) for i in range(n)] + [[(k - 1) * n + i for i in range(n)]], None, col)
oval(m, "enamel", [(.11, .22, -.34, 0), (.115, .225, -.34, .03), (.095, .19, -.33, .12), (.12, .21, -.38, .26), (.18, .24, -.42, .37), (.185, .245, -.42, .40), (.15, .205, -.42, .40), (.13, .18, -.42, .33), (.06, .09, -.38, .20)], c, R); m.box("enamel", c + R @ Vector((0, -.10, .57)), (.19, .44, .36), None, .03); m.box("enamel", c + R @ Vector((0, -.10, .77)) + Vector((.02, .05, 0)), (.21, .47, .035), rot(0, 2, 7), .012); m.tube("chrome_rust", [c + Vector((.21, .15, .68)), c + Vector((.23, .10, .67))], .007, 6)
oval(m, "plastic_cream", [(.185, .24, 0, 0), (.19, .245, 0, .012), (.18, .235, 0, .022), (0.01, .01, 0, .024)], c + R @ Vector((0, -.42, .42)), R)
m = P("vanity"); cabinet(m, -.72, 2.75, .80, .48, .80, 90, open_={0: 0, 1: 40}, drawer=False); m.box("laminate", (-.47, 2.75, .815), (.52, .84, .03), None, .010); oval(m, "enamel", [(.17, .22, 0, .006), (.165, .215, 0, .018), (.15, .20, 0, .008), (.10, .13, 0, -.07)], Vector((-.44, 2.75, .825)), rot(), (.5, .1, .7, .5)); m.tube("chrome_rust", [(-.66, 2.75, .83), (-.66, 2.75, .93), (-.60, 2.75, .97), (-.53, 2.75, .94)], .011, 8); m.box("trim", (-.70, 2.75, 1.55), (.07, .56, .70), None, .008)
V = [Vector((-.663, y, z)) for y, z in ((2.50, 1.22), (3.0, 1.22), (3.0, 1.88), (2.50, 1.88), (2.72, 1.60))]; m.add("mirror", V, [[0, 1, 4], [1, 2, 4], [3, 0, 4]], None, (.4, 0, .4, .5)); m.add("cardboard", [v - Vector((.002, 0, 0)) for v in V], [[2, 3, 4]])
# living room media stand; kid's desk, mattresses; garage bench, shelves, washer and dryer
m = P("tv_stand"); c = (-6.4, -.05); m.box("wood_dark", (c[0], c[1] - .25, .52), (1.35, .50, .03), None, .008); [m.box("wood_dark", (c[0] + s, c[1] - .25, .26), (.03, .48, .50), None, .004) for s in (-.66, 0, .66)]; [m.box("wood_dark", (c[0], c[1] - .25, z), (1.32, .46, .02), None, .003) for z in (.04, .28)]; m.box("wood_dark", (c[0], c[1] - .012, .27), (1.33, .008, .48), None, .001)
m = P("desk"); m.box("wood_dark", (-1.28, 5.05, .73), (.78, 1.25, .03), None, .008); [m.box("wood_dark", (-1.28, 5.05 + s, .36), (.72, .03, .72), None, .004) for s in (-.60, .60)]; m.box("wood_dark", (-.92, 5.05, .45), (.02, 1.18, .5), None, .003); [m.box("wood_dark", (-1.62, 5.42, z), (.02, .36, .20), rot(0, 0, 4), .004) for z in (.18, .40, .61)]
def mattress(n, c, size, a, mat):
    m = P(n); w, l, h = size; T = Matrix.Translation(c) @ rot(0, 0, a).to_4x4(); q = Mesh("q")
    def f(u, v, s): x, y = 2 * u - 1, 2 * v - 1; e = (1 - abs(x) ** 9) * (1 - abs(y) ** 9); return Vector((x * w / 2, y * l / 2, h / 2 + s * h / 2 * e ** .4 - (.05 * max(0, fbm((x * 1.3, y * 1.6, w * 9), 3)) + .012 * abs(math.sin(x * 9) * math.sin(y * 14))) * e * (s > 0)))
    q.grid(mat, lambda u, v: f(u, v, 1), 20, 30, lambda u, v: (u * w, v * l), lambda u, v: (.35 + .5 * max(0, fbm((u * 4, v * 5, 1), 3)), .5, .6, .5)); q.grid(mat, lambda u, v: f(1 - u, v, -1), 20, 30, lambda u, v: (u * w, v * l), lambda u, v: (.4, .5, .6, .5)); m.join(q, T)
mattress("mattress_kid", (-3.95, 4.75, .42), (.86, 1.86, .20), 0, "seat_cloth")
def quilt(u, v): x, y = -4.42 + 1.05 * u, 3.8 + 1.25 * v; d = max(0, x + 3.52); return Vector((x - d * .8, y + .03 * math.sin(u * 9), .635 + .025 * fbm((u * 4, v * 4, 2)) - (d * 3.6 if d > 0 else 0) + .02 * math.sin(v * 17) * (d > 0)))
m = P("quilt_kid"); m.grid("quilt", quilt, 40, 30, lambda u, v: (u * 1.1, v * 1.2), lambda u, v: (.22 + .25 * (abs(u - .5) > .46 or abs(v - .5) > .46), .3, .5, .6))
m = P("garage_bench"); m.box("deckboard", (9.4, 1.12, .60), (2.2, .60, .05), None, .008, segs=3, warp=.006); [m.box("wood_raw", (x, y, .14), (.08, .08, .88), None, .006) for x in (8.4, 10.4) for y in (.88, 1.36)]; m.box("deckboard", (9.4, 1.12, -.02), (2.1, .5, .03), None, .005); m.box("plywood", (9.2, 1.415, 1.0), (1.6, .012, .62), None, .003)
for (x, z, L, a) in ((8.6, 1.15, .24, 0), (8.8, 1.12, .30, 5), (9.0, 1.16, .20, -4), (9.3, 1.1, .34, 0), (9.6, 1.14, .22, 8)): m.box("metal_rust", (x, 1.39, z), (.025, .012, L), rot(0, a, 0), .003); m.box("wood_dark", (x, 1.385, z - L / 2 - .05), (.032, .025, .12), rot(0, a, 0), .008)
m = P("garage_shelf"); [m.box("wood_raw", (x, y, .62), (.045, .09, 1.85), rot(0, 1.5, 0), .004) for y in (-5.6, -3.9) for x in (7.16, 7.54)]; [m.box("plywood", (7.35, -4.75, z), (.46, 1.85, .02), rot(1.5 if z > 1 else 0, 0, 0), .003, segs=3, warp=.008) for z in (0.0, .5, 1.0, 1.45)]
for k in range(17): z = (.02, .52, 1.02)[k % 3]; y = -5.5 + 1.5 * r.random(); h = r.uniform(.10, .19); q = r.uniform(.045, .085); m.lathe(r.choice(("metal_rust", "wheel_rust", "garage_metal")), [(q, 0), (q * 1.02, .004), (q, .01), (q, h - .01), (q * 1.03, h), (q * .9, h - .004), (0, h - .006)], (7.35 + r.uniform(-.12, .12), y, z), 18)
m = P("laundry")
for i, x in enumerate((11.6, 12.32)): m.box("enamel", (x, 1.08, .15), (.68, .64, .90), rot(0, 0, r.gauss(0, 2)), .018); m.box("enamel", (x, 1.36, .67), (.68, .10, .18), rot(-8, 0, 0), .015); [m.lathe("plastic_grey", [(.03, 0), (.028, .02), (0, .022)], (x + o, 1.30, .67), 14, r=rot(82, 0, 0)) for o in (-.2, .0, .2)]; m.box("enamel", (x, 1.02 if i else 1.18, .615 if i else .80), (.5, .42, .02), rot(0 if i else 62, 0, 0), .008); m.lathe("enamel", [(.22, 0), (.22, .012), (.20, .02), (0, .022)], (x, .758, .22), 28, r=rot(90, 0, 0)) if i else None
# rugs, curtains
def rug(n, cx, cy, w, l, a, mat):
    m = P(n); T = Matrix.Translation((cx, cy, 0)) @ rot(0, 0, a).to_4x4(); q = Mesh("r"); q.grid(mat, lambda u, v: Vector(((u - .5) * w, (v - .5) * l, .008 + .012 * max(0, fbm((u * 5, v * 6, w), 3)) + .10 * max(0, u + v - 1.82) ** 1.2)), 40, 40, lambda u, v: (u * w, v * l), lambda u, v: (.12 + .30 * max(0, (max(abs(u - .5), abs(v - .5)) - .46) / .04) + .25 * max(0, fbm((u * 3, v * 3, 5), 3)), .4, .5, .4)); m.join(q, T)
rug("rug_living", -6.0, -2.2, 3.0, 2.1, 4, "rug"); rug("rug_entry", -.8, -3.4, 1.0, 2.2, -5, "rug"); rug("rug_kid", -2.6, 3.3, 1.5, 1.5, 12, "quilt")
def drape(n, axis, k, u0, u1, z1, z0, bunch, mat, side):
    m = P(n); w = u1 - u0
    def f(u, v): p = u0 + w * (u * (1 - .35 * (1 - v)) if bunch < 0 else 1 - (1 - u) * (1 - .35 * (1 - v))); q = k + side * (.09 + .045 * math.sin(u * w * 34) * (1.15 - .4 * v) + .03 * fbm((u * 3, v * 3, k), 2)); z = z0 + (z1 - z0) * v - .05 * abs(math.sin(u * w * 12)) * (v > .97) + .06 * fbm((u * 5, 1, k)) * (1 - v); return Vector((p, q, z)) if axis == 0 else Vector((q, p, z))
    m.grid(mat, f, max(16, int(w * 60)), 26, lambda u, v: (u * w * 1.6, v * (z1 - z0)), lambda u, v: (.16 + .45 * max(0, .22 - v) + .30 * max(0, fbm((u * 3 + k, v * 2, 7), 3)), .3, .4, .45))
def rod(n, axis, k, u0, u1, z, side, tilt=0): m = O[n]; a = Vector((u0, k + side * .09, z)) if axis == 0 else Vector((k + side * .09, u0, z)); b = Vector((u1, k + side * .09, z - tilt)) if axis == 0 else Vector((k + side * .09, u1, z - tilt)); m.tube("brass", [a, b], .011, 8); [m.lathe("brass", [(.011, -.03), (.025, -.01), (.026, .01), (0, .035)], p, 12) for p in (a, b)]
drape("curtain_l1", 0, -5.92, -7.75, -6.95, 2.36, .06, -1, "curtain_red", 1); rod("curtain_l1", 0, -5.92, -7.85, -3.4, 2.38, 1, .10); drape("curtain_l2", 0, -5.92, -4.3, -3.45, 2.26, .10, 1, "curtain_red", 1); drape("curtain_w", 1, -8.92, -4.75, -4.2, 2.36, .20, -1, "curtain_red", 1); rod("curtain_w", 1, -8.92, -4.8, -2.0, 2.38, 1)
drape("curtain_d", 0, -5.92, 1.95, 2.75, 2.36, .10, -1, "curtain_cream", 1); rod("curtain_d", 0, -5.92, 1.85, 5.5, 2.38, 1, -.0); drape("curtain_d2", 0, -5.92, 4.8, 5.45, 2.36, .55, 1, "curtain_cream", 1); drape("curtain_kid", 0, 5.92, -3.75, -3.25, 2.3, .75, -1, "quilt", -1); rod("curtain_kid", 0, 5.92, -3.85, -1.7, 2.32, -1)
# unlit ceiling lights
def pendant(n, c, drop): m = P(n); c = Vector(c); m.tube("brass", [c, c - Vector((.02, .01, drop))], .006, 6); m.lathe("glass_clear", [(.03, 0), (.12, -.05), (.17, -.13), (.172, -.14), (.115, -.055), (.028, -.006)], c - Vector((.02, .01, drop)), 28); m.lathe("brass", [(.05, 0), (.05, -.02), (0, -.03)][::-1], c, 16)
pendant("lamp_dining", (3.8, -2.9, 2.68), .75); pendant("lamp_kitchen", (4.2, 2.0, 2.66), .28)
for (n, x, y) in (("light_entry", -.8, -3), ("light_corr", -4.5, .9)): m = P(n); m.lathe("china", [(0, -.10), (.08, -.095), (.14, -.06), (.155, -.015), (.15, 0)], (x, y, 2.685), 28); m.lathe("brass", [(.165, -.02), (.17, 0)], (x, y, 2.69), 28)
export("fixtures", list(O.values()))
