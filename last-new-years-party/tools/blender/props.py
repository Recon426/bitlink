"""Story props: party leftovers, paper ephemera and 1990s electronics. Every prop sits on z=0 unless it hangs."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshlib import *
O = {}
def P(n): O[n] = Mesh(n); return O[n]
def card(m, rect, c, size, R=None, bend=lambda u, v: 0, nu=2, nv=2, tear=.2, mat="print", sway=0, edge=.35):
    """Atlas-mapped sheet in its local xz plane facing -y (or flat when R tips it over)."""
    x, y, w, h = rect; R = R or rot(); c = Vector(c)
    m.grid(mat, lambda u, v: c + R @ Vector(((u - .5) * size[0], bend(u, v), (v - .5) * size[1])), nu, nv, lambda u, v: ((x + u * w) / 2048, 1 - (y + (1 - v) * h) / 2048),
           lambda u, v: (tear + edge * max(0, (max(abs(u - .5), abs(v - .5)) * 2 - .8) / .2), 0, sway * (1 - v) if sway else 0, rnd.random() * .02 + .5))
FLAT = rot(-90, 0, 0)
# --- decorations
def banner_part(n, u0, u1, L, sag, drop=None):
    m = P(n); N = int((u1 - u0) * 64)
    def f(u, v):
        t = u0 + (u1 - u0) * u; x = (t - (u0 + u1) / 2) * L; z = -sag * (1 - (2 * u - 1) ** 2)
        if drop: z -= drop * u ** 2.0; x *= 1 - .20 * u
        curl = .06 * math.sin(t * 40) * (1 - v) + .03 * math.sin(t * 90 + 2) * (1 - v) ** 2
        return Vector((x, curl, z - .30 * (1 - v)))
    m.grid("banner", f, N, 6, lambda u, v: ((u0 + (u1 - u0) * u), 1 - (1 - v) * 256 / 2048), lambda u, v: (.18 + .25 * max(0, fbm((u * 7 + u0 * 9, v * 2, 1))) + .25 * (1 - v) ** 3, 0, (1 - v) * .8, .37))
    m.tube("string", [f(k / N, 1) + Vector((0, .003, -.004)) for k in range(N + 1)], .0025, 5)
banner_part("banner_left", 0, .665, 3.9, .16); banner_part("banner_right", .665, 1.0, 3.9, .02, drop=1.05)
def balloon(n, col, s=.07):                                        # shrivelled latex: elongated, wrinkled, with neck and string
    m = P(n); prof = [(.0, -1.25), (.10, -1.22), (.45, -1.0), (.72, -.6), (.70, -.1), (.52, .35), (.30, .75), (.14, 1.05), (.07, 1.22), (.10, 1.30), (.16, 1.38)]
    m.lathe(col, [(r * s, z * s) for r, z in prof], (0, 0, -1.38 * s), 28, mod=lambda a, i, r: r * (1 + (.16 * math.sin(a * 5 + i * .8) + .10 * math.sin(a * 11 - i)) * (1 if 1 < i < 8 else .3)), col=(0, 0, 0, rnd.random()))
    for i, v in enumerate(m.V): m.V[i] = v + Vector((.35 * s * fbm((v.z * 9, 1, s * 50)), .3 * s * fbm((v.z * 9, 5, s * 40)), 0))
    m.tube("string", [(0, 0, 0), (.003, .002, .04), (-.004, .0, .10)], .0012, 4)
for i, c in enumerate(("balloon_red", "balloon_gold", "balloon_blue")): balloon(f"balloon_{i}", c, .062 + .012 * i)
def streamer(n, L, drop, twist, seed, mat="streamer_red"):
    m = P(n); N = 90; pts = []
    for i in range(N + 1):
        t = i / N; x = L * t; z = -drop * 4 * t * (1 - t) + (.05 * math.sin(t * 9 + seed)); pts.append((Vector((x, .05 * math.sin(t * 6 + seed), z)), twist * 6.283 * t + .6 * math.sin(t * 13 + seed)))
    V, F, U, C = [], [], [], []
    for i, (p, a) in enumerate(pts):
        d = Vector((0, math.cos(a), math.sin(a))) * .021
        for q in (-1, 0, 1): V.append(p + d * q + Vector((0, math.sin(a), -math.cos(a))) * .004 * (q == 0)); C.append((.22 + .2 * abs(q), 0, .5 * math.sin(math.pi * i / N), seed % 1))
    for i in range(N):
        for q in (0, 1): k = i * 3 + q; F.append([k, k + 1, k + 4, k + 3]); U.append([(i * L / N, q / 2), (i * L / N, q / 2 + .5), ((i + 1) * L / N, q / 2 + .5), ((i + 1) * L / N, q / 2)])
    m.add(mat, V, F, U, C)
streamer("streamer_a", 3.4, .32, 5, .3); streamer("streamer_b", 2.6, .45, 4, .7, "streamer_gold"); streamer("streamer_c", 1.5, -.02, 3, .1, "streamer_blue")
m = P("streamer_heap")                                            # fallen coils of paper
for k in range(5):
    r = rnd.uniform(.03, .07); a0 = rnd.random() * 6; cx, cy = rnd.uniform(-.2, .2), rnd.uniform(-.2, .2); V, F = [], []; N = 60; C = []
    for i in range(N + 1):
        a = a0 + i * .33; q = r * (1 + i * .03); x, y = cx + math.cos(a) * q + i * .003, cy + math.sin(a) * q
        for h in (0, 1): V.append(Vector((x, y, .002 + h * .020 * (.4 + .6 * abs(math.sin(i * .21 + k)))))); C.append((.25, 0, 0, k / 5))
    m.add(("streamer_red", "streamer_gold", "streamer_blue")[k % 3], V, [[2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1] for i in range(N)], None, C)
def hat(n, rect, crush=0.):
    m = P(n); nseg, h, R = 36, .165, .062; x, y, w, hh = rect
    def f(u, v): a = u * 6.283; r = R * (1 - v) + .003; k = 1 - crush * max(0, math.cos(a)) * math.sin(v * 3.14); return Vector((math.cos(a) * r * k, math.sin(a) * r * (1 + crush * .3 * math.sin(v * 3.14)), h * v * (1 - .3 * crush)))
    m.grid("print", f, nseg, 8, lambda u, v: ((x + u * w) / 2048, 1 - (y + (1 - v) * hh) / 2048), lambda u, v: (.18 + .2 * (v < .05), 0, 0, .3))
    for k in range(26): a = rnd.random() * 6.28; e = rnd.uniform(-.2, 1.2); m.box("streamer_gold", Vector((math.cos(a) * math.cos(e) * .012, math.sin(a) * math.cos(e) * .012, h * (1 - .3 * crush) + math.sin(e) * .012)), (.034, .003, .001), rot(0, -math.degrees(e), 0) if False else rot(0, 0, math.degrees(a)) @ rot(0, -math.degrees(e), 0), .0002)
    m.tube("string", [(R, 0, .004), (.075, .02, .003), (.05, .09, .002), (-.03, .08, .002), (-.06, 0, .004)], .0011, 4)
hat("hat_stripe", (0, 1152, 512, 256)); hat("hat_star", (512, 1152, 512, 256)); hat("hat_crushed", (0, 1152, 512, 256), .75)
m = P("horn"); m.lathe("streamer_gold", [(.004, 0), (.006, .06), (.011, .12), (.022, .16), (.030, .17)], (0, 0, .03), 20, r=rot(90, 0, 0) @ rot(0, 0, 0)); m.lathe("streamer_red", [(.006, 0), (.0065, .02), (.0062, .035)], (0, .0, .03), 14, r=rot(90, 0, 0))
# --- glass & tableware
def bottle(n, broken=False):
    m = P(n); prof = [(0, .012), (.030, .002), (.041, 0), (.0445, .008), (.0445, .165), (.041, .195), (.029, .230), (.0185, .258), (.0148, .285), (.0145, .305), (.0165, .307), (.0165, .314), (.014, .318)]
    m.lathe("glass_bottle", prof[:7] if broken else prof, sides=30, mod=(lambda a, i, r: r * (1 if i < 6 else 1 + .3 * math.sin(a * 7))) if broken else None)
    if broken:
        for i, v in enumerate(m.V):
            if v.z > .22: m.V[i] = v + Vector((0, 0, -.06 + .05 * math.sin(math.atan2(v.y, v.x) * 5) + .02 * math.sin(math.atan2(v.y, v.x) * 13)))
    x, y, w, h = 1024, 1152, 256, 190; m.grid("print", lambda u, v: Vector((math.sin((u - .5) * 2.4) * .0449, -math.cos((u - .5) * 2.4) * .0449, .05 + v * .085)), 14, 4, lambda u, v: ((x + u * w) / 2048, 1 - (y + (1 - v) * h) / 2048), lambda u, v: (.25 + .25 * (abs(u - .5) > .42), 0, 0, .7))
    if not broken: m.lathe("foil_gold", [(.0156, .262), (.0162, .30), (.0175, .306), (.0175, .312)], sides=24, mod=lambda a, i, r: r * (1 + .05 * math.sin(a * 9 + i)))
bottle("bottle"); bottle("bottle_broken", True)
m = P("cork"); m.lathe("cork", [(0, 0), (.010, 0), (.0105, .018), (.015, .024), (.0155, .034), (.010, .042), (0, .043)], sides=16)
def flute(n, broken=False):
    m = P(n); prof = [(0, .0), (.031, .0), (.032, .002), (.010, .006), (.0038, .014), (.0033, .085), (.007, .096), (.020, .125), (.0265, .165), (.0262, .205), (.0245, .226)]; inner = [(.0235, .226), (.0250, .205), (.0252, .165), (.0185, .128), (.004, .104), (0, .103)]
    m.lathe("glass_clear", (prof[:8] if broken else prof + inner), sides=24, mod=(lambda a, i, r: r * (1 + .15 * math.sin(a * 3)) if i > 6 else r) if broken else None)
    if not broken: m.lathe("wine_residue", [(0, .107), (.010, .1115), (.0125, .114)], sides=16)
flute("flute"); flute("flute_broken", True)
m = P("tumbler"); m.lathe("glass_clear", [(0, 0), (.030, 0), (.034, .004), (.038, .10), (.0365, .10), (.0325, .010), (0, .009)], sides=24)
m = P("glass_shards")
for k in range(16):
    a, d, s = rnd.random() * 6.28, rnd.random() * .16, rnd.uniform(.008, .028); c = Vector((math.cos(a) * d, math.sin(a) * d, .002)); V = [c + rot(rnd.uniform(-12, 12), rnd.uniform(-12, 12), 0) @ Vector((math.cos(t) * s * rnd.uniform(.4, 1), math.sin(t) * s * rnd.uniform(.4, 1), 0)) for t in (0, 1.8, 3.1, 4.6)]; m.add("glass_clear", V + [v + Vector((0, 0, .0018)) for v in V], [[3, 2, 1, 0], [4, 5, 6, 7]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)])
def plate(n, food):
    m = P(n); m.lathe("china", [(0, .003), (.062, .0), (.068, .003), (.090, .008), (.128, .020), (.130, .022), (.127, .0225), (.090, .0125), (.070, .0075), (0, .007)], sides=48); m.lathe("china_rim", [(.119, .0186), (.1245, .0212)], sides=48); m.F[-48:] = [f for f in m.F[-48:]]
    if food == 1:                                                  # cake reduced to a dry husk, and crumbs
        m.box("rot", (.01, .01, .030), (.085, .055, .045), rot(0, 0, 25), .008, segs=5, warp=.004); m.box("mould", (.01, .01, .054), (.083, .053, .006), rot(0, 0, 25), .002, segs=5, warp=.004)
    if food == 2:
        for k in range(22): a, d = rnd.random() * 6.28, rnd.random() ** .6 * .055; s = rnd.uniform(.006, .017); m.lathe("mould" if k % 3 == 0 else "rot", [(0, 0), (s, .001), (s * .9, s * .5), (s * .3, s * .8), (0, s * .82)], (math.cos(a) * d, math.sin(a) * d, .008), 9, mod=lambda a, i, r: r * (1 + .2 * math.sin(a * 3 + k)))
        for k in range(3): m.tube("bone", [(-.03 + k * .018, -.02, .016), (.02 + k * .01, .03, .018 + k * .004)], [.004, .003], 7)
    for k in range(30): a, d = rnd.random() * 6.28, rnd.random() * .085; m.box("rot", (math.cos(a) * d, math.sin(a) * d, .0095), (.004, .003, .003), rot(0, 0, rnd.random() * 90), .001)
plate("plate_a", 1); plate("plate_b", 2); plate("plate_empty", 0)
m = P("cutlery")
def fork(m, x):
    m.tube("silver", [(x, -.095, .003), (x, -.05, .0035), (x, .02, .0045), (x, .045, .003)], [.0052, .0042, .0026, .006], 8, squash=.4)
    for t in range(4): m.tube("silver", [(x + (t - 1.5) * .0042, .044, .003), (x + (t - 1.5) * .0050, .07, .0055), (x + (t - 1.5) * .0050, .092, .004)], .0012, 5)
fork(m, -.012); m.box("silver", (.018, .045, .003), (.017, .105, .0016), None, .0007, segs=4); m.tube("silver", [(.018, -.095, .004), (.018, -.008, .004)], [.0062, .0045], 8, squash=.55)
m = P("cake"); m.lathe("china", [(0, 0), (.07, 0), (.03, .012), (.018, .05), (.02, .07), (.16, .082), (.165, .088), (0, .086)], sides=48)
m.lathe("rot", [(.0, .088), (.122, .088), (.125, .10), (.122, .135), (.112, .148), (.05, .140), (0, .132)], sides=48, mod=lambda a, i, r: r * (.25 if .4 < a < 1.5 and i in (1, 2, 3, 4) else 1) * (1 + .035 * math.sin(a * 7 + i))); m.lathe("mould", [(.110, .1495), (.07, .147), (.02, .139), (0, .136)][::-1], sides=48, mod=lambda a, i, r: r * (.2 if .4 < a < 1.5 else .98) * (1 + .05 * math.sin(a * 5 + 1)))
for k, dg in enumerate("2000"):                                    # wax number candles, slumped
    x = -.045 + k * .030; c = Vector((x, .01, .172)); m.tube("wax", [(x, .01, .128), (x + .001, .01, .152)], .0016, 6)
    pts = [(math.sin(t) * .0095, 0, math.cos(t) * .016) for t in np.linspace(0, 6.283, 20)] if dg == "0" else [(-.009, 0, .008), (-.004, 0, .015), (.006, 0, .014), (.008, 0, .006), (-.002, 0, -.006), (-.010, 0, -.015), (.010, 0, -.015)]
    R = rot(rnd.uniform(-12, 12), rnd.uniform(-9, 9), 0); m.tube("wax", [c + R @ Vector(p) for p in pts], .0032, 7, cap=dg != "0")
m = P("candle"); m.lathe("silver", [(0, 0), (.05, 0), (.048, .006), (.018, .012), (.010, .03), (.014, .05), (.009, .07), (.016, .095), (.022, .10), (.014, .102)], sides=28); m.tube("wax", [(0, 0, .10), (0, 0, .15), (.004, 0, .185), (.018, .003, .205)], [.011, .0108, .010, .007], 12); m.tube("rot", [(.018, .003, .205), (.022, .003, .214)], .001, 4)
# --- wall things
m = P("calendar"); card(m, (0, 256, 512, 280), (0, 0, -.12), (.30, .165), nu=4, nv=4, bend=lambda u, v: -.004 * math.sin(u * 3)); card(m, (0, 536, 512, 360), (0, 0, -.31), (.30, .212), nu=6, nv=8, bend=lambda u, v: -.035 * max(0, 1 - v) ** 2 * u); m.tube("metal_rust", [(-.12, -.002, -.035), (.12, -.002, -.035)], .004, 6); m.lathe("metal_rust", [(.004, -.01), (.004, 0), (0, .001)], (0, .002, -.012), 8, r=rot(90, 0, 0))
m = P("clock"); R = rot(90, 0, 0)
m.lathe("wood_dark", [(.135, -.0), (.165, .0), (.172, .012), (.166, .030), (.152, .040), (.142, .034), (.140, .012)], sides=64, r=R); x, y, w = 512, 256, 384
V = [Vector((0, -.013, 0))] + [Vector((math.cos(a) * .142, -.013, math.sin(a) * .142)) for a in np.linspace(0, 6.2832, 49)[:-1]]; F = [[0, 1 + i, 1 + (i + 1) % 48] for i in range(48)]; uvc = lambda v: ((x + w * (.5 + v.x / .29)) / 2048, 1 - (y + w * (.5 - v.z / .29)) / 2048); m.add("print", V, F, [[uvc(V[i]) for i in f] for f in F], (.1, 0, 0, .2))
m.box("car_inner", (0, -.018, .038), (.009, .0015, .080), None, .0005); m.box("car_inner", (0, -.020, .054), (.006, .0015, .112), None, .0005); m.box("balloon_red", (.004, -.022, -.028), (.0022, .001, .085), rot(0, 8, 0), .0003); m.lathe("brass", [(.007, 0), (.007, .010), (0, .012)], (0, -.013, 0), 12, r=R)   # both hands on XII
V = []; F = []
for k in range(9):
    if k in (2, 5, 6): continue
    a, b = k / 9 * 6.283 + rnd.uniform(-.1, .1), (k + 1) / 9 * 6.283; o = len(V); q = .1 if k % 2 else .5; V += [Vector((math.cos(a) * .141, -.030, math.sin(a) * .141)), Vector((math.cos(b) * .141, -.030, math.sin(b) * .141)), Vector((math.cos(b) * .141 * q + .01, -.030, math.sin(b) * .141 * q)), Vector((math.cos(a) * .141 * q + .01, -.030, math.sin(a) * .141 * q))]; F.append([o, o + 1, o + 2, o + 3])
m.add("glass_clear", V, F)
def frame(n, rect, size, mat="wood_dark", stand=False, broken=False, mw=.022):
    m = P(n); w, h = size; R = rot(-14, 0, 0) if stand else rot(); up = Vector((0, 0, h / 2 + mw)) if stand else Vector((0, 0, 0)); T = lambda p: R @ (Vector(p) + up)
    for s in (-1, 1): m.box(mat, T((s * (w / 2 + mw / 2 - .003), 0, 0)), (mw, .016, h + mw * 2 - .006), R, .004); m.box(mat, T((0, 0, s * (h / 2 + mw / 2 - .003))), (w, .016, mw), R, .004)
    m.box("cardboard", T((0, .006, 0)), (w, .003, h), R, .0005); card(m, rect, T((0, .003, 0)), (w, h), R, tear=.02, edge=0)
    if stand: m.box("cardboard", T((0, .045, -h * .13)), (w * .3, .003, h * .8), rot(16, 0, 0), .0005)
    if broken:
        for k in range(5): a = k * 1.3; V = [T((0.02, -.003, -.01)), T((math.cos(a) * w * .5, -.003, math.sin(a) * h * .5)), T((math.cos(a + .9) * w * .5, -.003, math.sin(a + .9) * h * .5))]; m.add("glass_clear", V, [[0, 1, 2]])
PH = [(1420, 268, 296, 216), (1740, 268, 296, 216), (1420, 508, 296, 216), (1740, 508, 296, 216)]
frame("frame_family", PH[0], (.38, .28), broken=True); frame("frame_wedding", PH[1], (.30, .22), "foil_gold"); frame("frame_beach", PH[2], (.17, .125), "brass", True, mw=.012); frame("frame_xmas", PH[3], (.17, .125), "wood_dark", True, True, mw=.014)
m = P("photo_loose"); card(m, (1408, 256, 320, 240), (0, 0, .003), (.15, .11), FLAT, lambda u, v: .006 * (u - .5) ** 2 * 4, 6, 2, .12)
m = P("newspaper"); card(m, (896, 256, 512, 704), (0, 0, .012), (.34, .47), FLAT, lambda u, v: .010 * math.sin(u * 5) + .012 * math.sin(v * 3.1), 10, 10, .22); m.box("newsprint", (0, 0, .005), (.335, .465, .010), None, .002)
m = P("invitation"); card(m, (1280, 1152, 384, 512), (0, 0, .004), (.13, .175), FLAT, lambda u, v: .006 * v * v, 3, 6, .12)
m = P("y2k_note"); card(m, (1664, 1152, 256, 256), (0, -.002, 0), (.09, .09), bend=lambda u, v: -.02 * (1 - v) ** 2, nv=6, tear=.1)
m = P("kid_drawing"); card(m, (1664, 1408, 384, 288), (0, -.002, 0), (.28, .21), bend=lambda u, v: -.03 * (1 - v) ** 2 * u, nu=6, nv=6, tear=.14)
m = P("kid_poster"); card(m, (0, 1408, 384, 540), (0, -.004, 0), (.55, .77), bend=lambda u, v: -.12 * max(0, u + v - 1.35) ** 1.5, nu=14, nv=14, tear=.18)
# --- electronics, all pre-2000
m = P("crt_tv"); W_, H_, D_ = .66, .54, .50                       # 27-inch tube set in a black plastic cabinet
m.box("plastic_black", (0, -.04, H_ / 2), (W_, .16, H_), None, .022)
for s in (-1, 1): m.box("plastic_black", (s * (W_ / 2 - .035), -.135, H_ / 2), (.07, .05, H_ - .01), None, .014)
m.box("plastic_black", (0, -.135, H_ - .032), (W_ - .02, .05, .062), None, .014); m.box("plastic_black", (0, -.135, .055), (W_ - .02, .05, .108), None, .014)
V, F = [], []; prof = [(1.0, 0), (.97, .06), (.86, .20), (.60, .33), (.52, .36)]
sq = lambda a, w, h: (math.copysign(abs(math.cos(a)) ** .45, math.cos(a)) * w, math.copysign(abs(math.sin(a)) ** .45, math.sin(a)) * h)
for (k, d) in prof:
    for i in range(32): x, z = sq(i / 32 * 6.283, W_ / 2 * k - .01, H_ / 2 * k - .01); V.append((x, .035 + d, H_ / 2 + z - (1 - k) * .03))
for i in range(4):
    for j in range(32): a, b = i * 32 + j, i * 32 + (j + 1) % 32; F.append([a, a + 32, b + 32, b])
F.append([4 * 32 + j for j in range(32)][::-1]); m.add("plastic_black", V, F)
sw, sh = .27, .205; m.grid("crt_glass", lambda u, v: Vector(((2 * u - 1) * sw, -.146 - .020 * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2) ** .8 + .006, .318 + (2 * v - 1) * sh)), 24, 18)
for k in range(5): m.box("plastic_grey", (.10 + k * .032, -.162, .052), (.022, .006, .010), None, .003)
m.box("car_inner", (-.18, -.161, .052), (.19, .004, .045), None, .002); m.lathe("lens_red", [(0, 0), (.004, 0), (.004, .003), (0, .004)], (.275, -.160, .052), 10, r=rot(90, 0, 0)); [m.tube("silver", [(s * .02, .10, H_ - .01), (s * .25, .14, H_ + .42)], .0028, 6) for s in (-1, 1)]; m.box("plastic_black", (0, .09, H_ + .004), (.10, .06, .03), None, .010)
m = P("vcr"); m.box("plastic_black", (0, 0, .048), (.42, .30, .085), None, .006); m.box("plastic_grey", (0, -.151, .050), (.41, .006, .070), None, .003); m.box("car_inner", (-.07, -.155, .062), (.20, .005, .030), None, .002); m.box("vhs_window", (.12, -.155, .062), (.11, .003, .022), None, .002)
for k in range(6): m.box("plastic_black", (-.16 + k * .03, -.156, .030), (.022, .005, .009), None, .002)
for k in range(4): m.lathe("rubber", [(.012, 0), (.012, .006), (0, .006)], ((-.17, .17)[k % 2], (-.11, .11)[k // 2], 0), 10)
def vhs(n, i, label=True):
    m = P(n); m.box("plastic_black", (0, 0, .0125), (.187, .103, .025), None, .0025); m.box("vhs_window", (-.032, .006, .0254), (.040, .030, .0008), None, .0002); m.box("vhs_window", (.032, .006, .0254), (.040, .030, .0008), None, .0002); m.box("newsprint", (0, .006, .0252), (.022, .075, .0006), None, .0002)
    if label: card(m, (1408, 736 + i * 40, 400, 38), (0, -.0522, .0125), (.147, .019), tear=.08, edge=0)
for i in range(6): vhs(f"vhs_{i}", i)
def cd(n, i, case):
    m = P(n); z = .0085 if case else .001
    if case: m.box("glass_clear", (0, 0, .005), (.142, .125, .010), None, .001); m.box("plastic_black", (-.064, 0, .005), (.012, .124, .0085), None, .001); card(m, (i * 256, 896, 256, 256), (.005, 0, .0106), (.118, .118), FLAT, tear=0, edge=0)
    else:
        m.lathe("cd_foil", [(.0075, .0004), (.060, .0004), (.060, .0016), (.0075, .0016)], sides=48); card(m, (i * 256, 896, 256, 256), (0, 0, .0021), (.119, .119), FLAT, tear=0, edge=0)
for i in range(3): cd(f"cd_{i}", i, False); cd(f"cdcase_{i}", i, True)
def cassette(n, i):
    m = P(n); m.box("plastic_grey" if i else "plastic_black", (0, 0, .006), (.100, .064, .0095), None, .0015); m.box("plastic_black", (0, -.024, .006), (.070, .015, .0118), None, .001); card(m, (768 + i * 256, 970, 256, 160), (0, .004, .0113), (.088, .042), FLAT, tear=.05, edge=0)
    for s in (-1, 1): m.lathe("newsprint", [(.0040, .0), (.0058, .0), (.0058, .0014), (.0040, .0014)], (s * .0212, .003, .0106), 12)
cassette("cassette_0", 0); cassette("cassette_1", 1)
m = P("camera"); m.box("plastic_black", (0, 0, .029), (.108, .030, .056), None, .005)
wrap = (1280, 980, 512, 150)
card(m, wrap, (0, -.0156, .029), (.106, .050), tear=.08, edge=0); card(m, wrap, (0, .0156, .029), (.106, .050), rot(0, 0, 180), tear=.08, edge=0); m.lathe("plastic_black", [(.012, 0), (.012, .005), (.008, .006), (.0065, .003), (0, .003)], (.0, -.0155, .027), 20, r=rot(90, 0, 0)); m.box("lens_clear", (.036, -.0165, .044), (.020, .003, .012), None, .001); m.box("glass_clear", (-.002, -.0165, .049), (.012, .002, .008), None, .001); m.lathe("plastic_grey", [(.009, 0), (.009, .003), (0, .003)], (-.042, .004, .056), 18, mod=lambda a, i, r: r * (1 + .05 * math.cos(a * 18))); m.box("lens_red", (.030, 0, .0585), (.014, .010, .003), None, .001)
m = P("boombox"); m.box("plastic_grey", (0, 0, .085), (.46, .15, .17), None, .018); m.box("plastic_black", (0, -.074, .085), (.44, .010, .15), None, .010)
for s in (-1, 1): m.lathe("plastic_black", [(.062, 0), (.066, .007), (.060, .010), (.052, .004), (.018, -.012), (.016, .001), (0, .004)], (s * .150, -.079, .080), 32, r=rot(90, 0, 0)); [m.lathe("silver", [(q, .004), (q + .0016, .0055), (q + .003, .004)], (s * .150, -.079, .080), 28, r=rot(90, 0, 0)) for q in (.012, .026, .040, .054)]
m.box("vhs_window", (0, -.081, .062), (.115, .008, .066), None, .003); m.box("cd_foil", (0, -.081, .125), (.12, .004, .022), None, .002); [m.box("plastic_grey", (-.048 + k * .019, -.082, .103), (.015, .010, .009), None, .002) for k in range(6)]; m.lathe("plastic_grey", [(0, .172), (.07, .172), (.074, .176), (.066, .184), (0, .186)], (0, .0, 0), 36); m.tube("plastic_black", [(-.19, 0, .16), (-.185, 0, .225), (-.15, 0, .238), (.15, 0, .238), (.185, 0, .225), (.19, 0, .16)], .010, 8); m.tube("silver", [(.17, .06, .16), (.36, .07, .43)], .0025, 6)
m = P("phone"); m.box("plastic_cream", (0, 0, .025), (.17, .21, .05), rot(5, 0, 0), .014)
for r_ in range(4): 
    for c_ in range(3): m.box("plastic_grey", (.018 + c_ * .022, .045 - r_ * .021, .0535 + (.045 - r_ * .021) * .087), (.015, .013, .006), rot(5, 0, 0), .002)
hs = [(-.35, -.10, .02), (-.33, -.05, .035), (-.32, .02, .038), (-.33, .08, .022)]; m.tube("plastic_cream", hs, [.020, .014, .014, .021], 12, squash=.8); m.lathe("plastic_cream", [(0, -.01), (.027, -.008), (.028, .006), (0, .010)], (-.35, -.105, .012), 18); m.lathe("plastic_cream", [(0, -.01), (.027, -.008), (.028, .006), (0, .010)], (-.33, .085, .012), 18)
m.tube("plastic_cream", [Vector((-.35 + .27 * t + .010 * math.cos(t * 190), -.11 - .05 * math.sin(t * 3.14) + .0, .010 + .008 * math.sin(t * 190))) for t in np.linspace(0, 1, 380)], .0018, 5)
m = P("remote"); m.box("plastic_black", (0, 0, .011), (.052, .19, .020), None, .006); [m.box("plastic_grey", (-.015 + c_ * .015, .07 - r_ * .016, .0215), (.009, .008, .004), None, .0015) for r_ in range(8) for c_ in range(3)]
m = P("computer")                                                  # beige tower-era desktop for the den corner of the bedroom
m.box("plastic_cream", (0, .06, .07), (.42, .40, .13), None, .008); m.box("plastic_grey", (.10, -.143, .095), (.15, .006, .026), None, .002); m.box("car_inner", (.10, -.147, .055), (.10, .003, .005), None, .001); m.box("plastic_cream", (0, -.01, .33), (.38, .10, .34), None, .018); m.box("plastic_cream", (0, .13, .33), (.30, .24, .27), None, .05); m.grid("crt_glass", lambda u, v: Vector(((2 * u - 1) * .150, -.0615 - .010 * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2), .345 + (2 * v - 1) * .115)), 12, 10)
m.box("plastic_cream", (0, -.30, .014), (.44, .15, .022), rot(4, 0, 0), .006); [m.box("plastic_grey" if (r_ + c_) % 7 == 0 else "newsprint", (-.195 + c_ * .0205, -.250 - r_ * .021, .030 - r_ * .0015), (.0175, .0175, .009), rot(4, 0, 0), .003) for r_ in range(5) for c_ in range(20) if rnd.random() > .04]
export("props_story", list(O.values()))
