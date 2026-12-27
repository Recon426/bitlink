"""Three derelict vehicles: a 1998-ish sedan, an 80s pickup and a mid-90s station wagon.
Bodies are lofted panel shells (station curves x cross-section curves) with cut wheel arches, shut-lines, glass and full interiors.
Local axes: +x is the nose, y is width, z up, ground at 0. Exported nose points to +x."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshlib import *
from scipy.interpolate import PchipInterpolator as PC
def curve(pts): a = np.array(pts, float); a = a[np.argsort(a[:, 0])]; f = PC(a[:, 0], a[:, 1]); lo, hi = a[0, 0], a[-1, 0]; return lambda x: float(f(min(max(x, lo), hi)))
SPEC = {
 "sedan": dict(paint="car_green", L=(-2.38, 2.40), wb=(-1.33, 1.36), wr=.315, half=[(-2.38, .74), (-2.2, .83), (-1.4, .87), (0, .885), (1.3, .87), (2.1, .80), (2.32, .70), (2.40, .60)],
    sill=[(-2.38, .42), (-2.2, .27), (-1.2, .20), (1.3, .19), (2.2, .24), (2.40, .34)], belt=[(-2.38, .84), (-2.25, .95), (-1.75, .985), (-1.0, .955), (.6, .90), (1.1, .87), (1.9, .74), (2.28, .64), (2.40, .52)],
    top=[(-2.38, .86), (-2.28, .985), (-1.62, 1.045), (-1.05, 1.36), (-.35, 1.425), (.15, 1.405), (.50, 1.33), (1.22, .945), (1.9, .80), (2.28, .67), (2.40, .53)], roofx=(-1.62, 1.22), glass=(-1.55, -1.02, .44, 1.14), pillars=[(-1.18, .15), (-.38, .07), (.62, .05)], doors=[.98, -.42, -1.30], seats=2),
 "wagon": dict(paint="car_maroon", L=(-2.42, 2.38), wb=(-1.35, 1.36), wr=.315, half=[(-2.42, .76), (-2.3, .82), (-1.4, .87), (0, .88), (1.3, .87), (2.1, .81), (2.3, .72), (2.38, .62)],
    sill=[(-2.42, .42), (-2.25, .29), (-1.2, .22), (1.3, .21), (2.2, .26), (2.38, .36)], belt=[(-2.42, .90), (-2.3, .955), (-1.0, .95), (.6, .91), (1.1, .885), (1.9, .78), (2.28, .69), (2.38, .56)],
    top=[(-2.42, .92), (-2.36, 1.04), (-2.10, 1.395), (-1.6, 1.455), (-.3, 1.47), (.2, 1.44), (.52, 1.36), (1.22, .96), (1.9, .84), (2.28, .72), (2.38, .57)], roofx=(-2.40, 1.22), glass=(-2.36, -2.06, .46, 1.14), pillars=[(-1.18, .08), (-.36, .07), (.64, .05), (-2.05, .09)], doors=[.98, -.40, -1.28], seats=2),
 "pickup": dict(paint="car_blue", L=(-2.55, 2.42), wb=(-1.55, 1.52), wr=.365, half=[(-2.55, .86), (-1.5, .90), (0, .905), (1.3, .90), (2.2, .87), (2.36, .82), (2.42, .76)],
    sill=[(-2.55, .52), (-1.2, .42), (1.3, .40), (2.2, .42), (2.42, .46)], belt=[(-2.55, 1.06), (-.72, 1.06), (.6, 1.06), (1.1, 1.055), (2.2, 1.01), (2.36, .97), (2.42, .88)],
    top=[(-2.55, 1.065), (-.76, 1.07), (-.70, 1.10), (-.60, 1.62), (-.40, 1.70), (.10, 1.705), (.36, 1.64), (.98, 1.10), (2.2, 1.065), (2.36, .99), (2.42, .89)], roofx=(-.74, .98), glass=(-.70, -.62, .32, .92), pillars=[(-.52, .10), (.42, .05)], doors=[.92, -.50], seats=1, bed=(-2.50, -.80)),
}
def build(name, q):
    m = Mesh(name); hf, sl, bl, tp = map(curve, (q["half"], q["sill"], q["belt"], q["top"])); x0, x1 = q["L"]; rx0, rx1 = q["roofx"]; r = random.Random(name)
    mould = lambda x: .085 * max(0, 1 - ((x - (rx0 + rx1) / 2) / (.62 * (rx1 - rx0))) ** 4)
    def section(x):
        """Half cross-section from sill to centreline: list of (y, z)."""
        h, s, b, t = hf(x), sl(x), bl(x), max(tp(x), bl(x) + .012); d = b - s; cab = max(0, t - b - .05); crown = .035
        side = [(h * .90, s), (h * .955, s + d * .06), (h * .985, s + d * .22), (h, s + d * .45), (h * 1.0, s + d * .60), (h * .992, s + d * .66), (h * .985, s + d * .82), (h * .955, s + d * .95), (h * .93, b)]
        if cab > .0: tum = min(.30, cab * .62) * h * .72; k = min(1, cab / .12)
        else: tum = 0; k = 0
        up = []
        for u in (.0, .25, .5, .75, 1.0):
            y = h * .93 - .012 - tum * u ** 1.15; z = b + .008 + (t - b - .008 - .045 * k) * u; up.append((y, z))
        yt = up[-1][0]; roof = [(yt - .035 * k - .01, up[-1][1] + (.026 * k + .002))] + [(yt * f, t - crown * f ** 2 * .55) for f in (.86, .6, .3, 0)]
        return side + up + roof
    arch = lambda x, z, g=0.05: any(math.hypot(x - w, (z - q["wr"]) * .98) < q["wr"] + g for w in q["wb"])
    nx = 120; xs = sorted({round(x0 + (x1 - x0) * i / nx, 4) for i in range(nx + 1)} | {round(w + a, 4) for w in q["wb"] for a in np.linspace(-q["wr"] - .05, q["wr"] + .05, 23)} | {round(x1 - e, 4) for e in (.004, .015, .03, .05)} | {round(x0 + e, 4) for e in (.004, .015, .03, .05)})
    secs = [section(x) for x in xs]; npt = len(secs[0]); g0, g1, g2, g3 = q["glass"]
    # refine vertically: resample each section to a dense polyline that keeps the original knots
    sub = 3; dense = []
    for sc in secs:
        o = []
        for i in range(npt - 1):
            for k in range(sub): f = k / sub; o.append((sc[i][0] * (1 - f) + sc[i + 1][0] * f, sc[i][1] * (1 - f) + sc[i + 1][1] * f))
        dense.append(o + [sc[-1]])
    nd = len(dense[0]); belt_i = 8 * sub; roof_i = 13 * sub
    bed = q.get("bed"); C = lambda x, z, y: (min(1, .13 + .62 * max(0, fbm((x * 1.1, z * 1.6, y * 1.1 + len(name)), 4)) + .4 * max(0, 1 - (z - .2) / .28) + .25 * max(0, (z - 1.2)) + .35 * (min(abs(math.hypot(x - w, z - q["wr"]) - q["wr"]) for w in q["wb"]) < .12)), max(0, .55 + .8 * fbm((x * .8, y, 3), 3)), .45, .5)
    def kind(x, j, z):
        if belt_i <= j < roof_i:                                 # greenhouse side
            if g0 < x < g3 and tp(x) - bl(x) > .11:
                front = x > g2 and j >= belt_i
                for (px, pw) in q["pillars"]:
                    lean = (z - bl(x)) * (.55 if px > .3 else -.35 if px < -.9 else 0)
                    if abs(x + lean - px) < pw: return "paint"
                return "glass" if belt_i + 1 <= j < roof_i - 1 else "rubber"
        if j >= roof_i:                                          # windscreens
            if g2 + .06 < x < g3 - .02 or g0 + .03 < x < g1 - .03: return "glass"
        return "paint"
    glass_y = .006
    for sgn in (1, -1):
        for i in range(len(xs) - 1):
            for j in range(nd - 1):
                a, b, c, d = dense[i][j], dense[i + 1][j], dense[i + 1][j + 1], dense[i][j + 1]; xm = (xs[i] + xs[i + 1]) / 2; zm = (a[1] + c[1]) / 2; ym = (a[0] + c[0]) / 2
                if arch(xm, zm) and j < belt_i: continue
                if bed and bed[0] < xm < bed[1] and j >= belt_i - 1 and ym < hf(xm) - .075: continue
                P = [(xs[i], a[0] * sgn, a[1]), (xs[i + 1], b[0] * sgn, b[1]), (xs[i + 1], c[0] * sgn, c[1]), (xs[i], d[0] * sgn, d[1])]
                k = kind(xm, j, zm)
                if k == "glass": continue                         # glazing is built separately, mostly smashed
                f = [0, 1, 2, 3] if sgn < 0 else [3, 2, 1, 0]
                shell[(k, sgn)].append((P, f)) if False else faces.append((k, P, f))
    # pull the ragged arch boundary onto a true circle
    def snap(p):
        for w in q["wb"]:
            R = q["wr"] + .05; dx, dz = p[0] - w, p[2] - q["wr"]; d = math.hypot(dx, dz)
            if abs(d - R) < .034 and p[2] < bl(p[0]) - .02 and p[2] > sl(p[0]) + .004: return (w + dx / d * R, p[1], q["wr"] + dz / d * R)
        return p
    faces[:] = [(k, [snap(p) for p in P], f) for (k, P, f) in faces]
    # weld per material
    for mat, key in (("paint", q["paint"]), ("rubber", "rubber")):
        idx, V_, F_, U_, C_ = {}, [], [], [], []
        for (k, P, f) in faces:
            if k != mat: continue
            ids = []
            for p in P:
                t = tuple(round(e, 4) for e in p)
                if t not in idx:
                    idx[t] = len(V_); dent = 0
                    V_.append(Vector(p) + Vector((0, math.copysign(.010 * fbm((p[0] * 2.2, p[2] * 2.2, 5 + p[1]), 2), p[1]) if p[1] else 0, .008 * fbm((p[0] * 2, p[1] * 2, 9), 2)))); C_.append(C(p[0], p[2], p[1]))
                ids.append(idx[t])
            fi = [ids[e] for e in f]; fi = [e for n_, e in enumerate(fi) if e != fi[n_ - 1]]
            if len(fi) < 3: continue
            F_.append(fi); U_.append([(V_[e].x, V_[e].z + abs(V_[e].y) * (1 if abs(V_[e].y) < .6 else 0)) for e in fi])
        m.add(key, V_, F_, U_, C_)
        m.add("car_inner", [v - Vector((0, math.copysign(.012, v.y), .010)) for v in V_], [f[::-1] for f in F_], U_, C_)
    faces.clear()
    def surf_y(x, z):
        sc = section(x); 
        for (y0, z0), (y1, z1) in zip(sc[:-1], sc[1:]):
            if z0 <= z <= z1 and z1 > z0: return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
        return sc[0][0]
    # --- glazing: panes per opening with radial breakage
    def pane(pts_fn, nu, nv, keep, impact):
        """Radial shards around an impact point, each strip subdivided so it follows the curved glass."""
        cu, cv = impact; V_, F_ = [], []; n = 30; per = []
        for i in range(n): t = (i + r.uniform(-.3, .3)) / n * 4 % 4; e, f = int(t), t % 1; per.append([(f, 0), (1, f), (1 - f, 1), (0, 1 - f)][e])
        per = sorted(per + [(0, 0), (1, 0), (1, 1), (0, 1)], key=lambda e: math.atan2(e[1] - cv, e[0] - cu)); rad = [min(.96, max(0, keep * r.uniform(.55, 1.5))) if keep > .05 else 0 for _ in per]
        for i in range(len(per)):
            if keep >= 1 or (keep > .05 and r.random() < .10): continue
            a, b = per[i], per[(i + 1) % len(per)]; ra, rb = rad[i], rad[(i + 1) % len(per)]; o = len(V_)
            for k in range(8):
                for (e, r0) in ((a, ra), (b, rb)): t = r0 + (1 - r0) * k / 7; V_.append(pts_fn(cu + (e[0] - cu) * t, cv + (e[1] - cv) * t))
            for k in range(7): F_.append([o + 2 * k, o + 2 * k + 1, o + 2 * k + 3, o + 2 * k + 2])
        if F_: m.add("glass_car", V_, F_, None, (0, 0, 0, r.random()))
    def side_pt(x, t, sgn):
        i = min(max(int(np.searchsorted(xs, x)), 1), len(xs) - 1); f = (x - xs[i - 1]) / (xs[i] - xs[i - 1]); j = belt_i + t * (roof_i - 1 - belt_i); j0 = min(int(j), nd - 2); g = j - j0
        y = z = 0
        for w, k in ((1 - f, i - 1), (f, i)): y += w * (dense[k][j0][0] * (1 - g) + dense[k][j0 + 1][0] * g); z += w * (dense[k][j0][1] * (1 - g) + dense[k][j0 + 1][1] * g)
        return Vector((x, (y - .012) * sgn, z))
    edges = sorted([p[0] for p in q["pillars"]] + [g3 - .10] + ([g0 + .2] if q["roofx"][0] < -2 else []))
    for sgn in (1, -1):
        for a, b in zip(edges[:-1], edges[1:]):
            if b - a > .2: pane(lambda u, v: side_pt(a + (b - a) * u, .04 + .92 * v, sgn), 18, 9, r.choice([.0, .45, .7, 1.3]), (r.uniform(.3, .7), r.uniform(.35, .7)))
    for sgn in (1, -1):                                          # window seals cover the pillar edges
        for (px, pw) in q["pillars"]:
            for e in (-1, 1):
                pts = []
                for t in np.linspace(.0, 1, 9):
                    x = px + e * pw
                    for _ in range(4): z = side_pt(x, t, 1).z; x = px + e * pw - (z - bl(x)) * (.55 if px > .3 else -.35 if px < -.9 else 0)
                    if tp(x) - bl(x) > .10: pts.append(side_pt(x, t, sgn) + Vector((0, sgn * .012, 0)))
                if len(pts) > 2: m.tube("rubber", pts, .014, 6)
        for t in (.02, .99):
            pts = [side_pt(x, t, sgn) + Vector((0, sgn * .010, 0)) for x in np.linspace(g0 + .08, g3 - .06, 40) if tp(x) - bl(x) > .115]; m.tube("rubber", pts, .011, 6)
        for w in q["wb"]:
            pts = [];  R = q["wr"] + .05
            for a_ in np.linspace(-.12, math.pi + .12, 30):
                x, z = w + math.cos(a_) * R, q["wr"] + math.sin(a_) * R
                if z > sl(x) - .01: pts.append((x, sgn * (surf_y(x, min(z, bl(x) - .01)) - .006), z))
            m.tube(q["paint"], pts, .017, 6, (.6, .4, .5, .5))
    def screen(a, b): return lambda u, v: Vector(((a + (b - a) * v), (2 * u - 1) * (section(a + (b - a) * v)[13][0] - .03), tp(a + (b - a) * v) - .028 * abs(2 * u - 1) ** 2 - .010))
    pane(screen(g3 - .02, g2 + .05), 26, 14, .26, (.32, .55)); pane(screen(g0 + .03, g1 - .02), 22, 8, r.choice([.3, .6]), (.6, .5))
    # --- shut-lines, handles, side moulding, mirrors
    for sgn in (1, -1):
        for d in q["doors"]:
            zs = np.linspace(sl(d) + .05, bl(d) - .005, 14); m.tube("car_inner", [(d + (.05 * math.sin((z - .4) * 2) if d < -1 else 0), sgn * (surf_y(d, z) + .0002), z) for z in zs if not arch(d, z, .04)] or [(d, 0, .5), (d, 0, .51)], .0042, 5)
        a, b = min(q["doors"]), max(q["doors"]); zs_ = sl(0) + .06; m.tube("car_inner", [(x, sgn * (surf_y(x, zs_) + .0002), zs_) for x in np.linspace(a, b, 24)], .004, 5)
        zm = sl(0) + (bl(0) - sl(0)) * .47; seg = [x for x in np.linspace(x0 + .3, x1 - .35, 60) if not arch(x, zm, .06)]
        run = []; 
        for x in seg + [99]:
            if run and x - run[-1] > .15:
                if len(run) > 2 and r.random() > .15: m.tube("rubber", [(e, sgn * (surf_y(e, zm) + .004), zm) for e in run], .017, 6, squash=.6)
                run = []
            run.append(x)
        for d, e in zip(q["doors"][:-1], q["doors"][1:]):
            hx = e + .16; hz = bl(hx) - .12; y = sgn * (surf_y(hx, hz) + .010); m.box("rubber", (hx, y, hz), (.15, .022, .028), None, .008); m.box("car_inner", (hx, y - sgn * .010, hz - .012), (.17, .008, .05), None, .003)
        if r.random() < .8:
            mx = g3 - .34; mz = bl(mx) + .09; y = sgn * (hf(mx) + .07); m.box(q["paint"], (mx, y, mz), (.09, .18, .12), rot(0, 0, sgn * -12), .03, (.5, .4, .4, .5)); m.box("chrome", (mx - .046, y, mz), (.004, .15, .095), rot(0, 0, sgn * -12), .001)
    # --- wheel wells + flat tyres + steel wheels
    for wi, w in enumerate(q["wb"]):
        for sgn in (1, -1):
            R = q["wr"]; yo = hf(w) - .10
            V_, F_ = [], []; n = 18
            for k in range(n + 1):
                a = math.pi * k / n; 
                for y in (yo + .085, yo - .20): V_.append((w + math.cos(a) * (R + .055), y * sgn, R + math.sin(a) * (R + .055) * .99))
            for k in range(n): F_.append([2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2] if sgn < 0 else [2 * k + 2, 2 * k + 3, 2 * k + 1, 2 * k])
            m.add("car_inner", V_, F_ + [f[::-1] for f in F_])
            flat = r.uniform(.055, .085); rr = R - .02; tw = .195 if name != "pickup" else .22; steer = rot(0, 0, r.uniform(8, 20)) if wi == 1 and sgn > 0 or wi == 1 else rot(); steer = rot(0, 0, 14 if name == "sedan" else -9) if wi == 1 else rot()
            c = Vector((w, sgn * (yo + .0), rr - flat)); prof = [(.55, -.42), (.60, -.47), (.80, -.52), (.94, -.47), (.99, -.36), (1.0, -.18), (1.0, 0), (1.0, .18), (.99, .36), (.94, .47), (.80, .52), (.60, .47), (.55, .42)]; sd = 44; V_, F_, U_ = [], [], []
            for k in range(sd):
                a = 2 * math.pi * k / sd
                for (pr, py) in prof:
                    x, z = math.cos(a) * pr * rr, math.sin(a) * pr * rr; lim = -(rr - flat); sq = max(0, lim - z); z2 = max(z, lim); bul = 1 + 2.6 * sq + .35 * max(0, -z / rr - .5) * (flat / .07)
                    tread = (.006 if k % 2 and abs(py) < .4 and pr > .985 else 0); V_.append(c + steer @ Vector((x * (1 - tread) * (1 + .4 * sq), py * tw * bul, z2)))
            np_ = len(prof)
            for k in range(sd):
                for j in range(np_ - 1): a, b = k * np_ + j, ((k + 1) % sd) * np_ + j; F_.append([a, b, b + 1, a + 1]); U_.append([(k / sd * 2, j * .05), ((k + 1) / sd * 2, j * .05), ((k + 1) / sd * 2, j * .05 + .05), (k / sd * 2, j * .05 + .05)])
            m.add("tyre", V_, F_, U_, (.4, .5, .6, r.random()))
            D = rot(-90 * sgn, 0, 0); Rq = steer @ D; rim = .60 * rr; hub = [(rim, -.09), (rim * 1.02, .045), (rim * .97, .055), (rim * .93, .040), (rim * .90, .0), (rim * .62, .018), (rim * .45, .030), (rim * .36, .020), (.045, .022), (.042, .052), (0, .055)]
            m.lathe("wheel_rust" if r.random() < .6 or name == "pickup" else "alu", hub, c, 40, r=Rq, mod=lambda a, i, rr_: rr_ * (1 - .0 * a))
            for k in range(8): a = k / 8 * 6.283; m.lathe("car_inner", [(0, 0), (.020, 0), (.017, .002), (0, .0025)], c + Rq @ Vector((math.cos(a) * rim * .74, math.sin(a) * rim * .74, .0125)), 8, r=Rq)
            for k in range(5): a = k / 5 * 6.283; m.lathe("metal_rust", [(.010, 0), (.010, .014), (0, .016)], c + Rq @ Vector((math.cos(a) * .055, math.sin(a) * .055, .022)), 6, r=Rq)
    # --- bumpers, grille, lights, plates, underbody
    def nose_x(y, sg):
        """x of the body outline at half-width y, walking in from the bumper end"""
        x = x1 if sg > 0 else x0
        while hf(x) < y and abs(x - (x1 if sg > 0 else x0)) < .45: x -= sg * .005
        return x
    def strip(xf, z0, z1, out, mat):
        V_, F_ = [], []; n = 36; prof = [(-.05, z0 - .01), (out * .7, z0), (out, z0 + .035), (out + .006, (z0 + z1) / 2 - .02), (out - .004, (z0 + z1) / 2 - .012), (out - .004, (z0 + z1) / 2 + .012), (out + .006, (z0 + z1) / 2 + .02), (out, z1 - .035), (out * .75, z1 - .008), (-.05, z1)]; sg = 1 if xf > 0 else -1; hw = hf(xf - sg * .42) + .015
        for k in range(n + 1):
            u = k / n * 2 - 1; u = math.copysign(abs(u) ** .8, u); y = u * hw; bx = nose_x(abs(y), sg)
            for (o, z) in prof: V_.append((bx + sg * (o + .015), y + math.copysign(max(0, abs(u) - .8) * o * 3, u), z + .008 * fbm((u * 3, 1, xf))))
        c = len(prof)
        for k in range(n):
            for j in range(c - 1): a = k * c + j; f = [a, a + c, a + c + 1, a + 1]; F_.append(f if sg > 0 else f[::-1])
        m.add(mat, V_, F_, None, (.4, .4, .6, .5))
    zf, zr = sl(x1) + .02, sl(x0) - .02; bm = "chrome_rust" if name == "pickup" else "rubber"
    strip(x1 - .02, zf - .03, zf + .19, .07, bm); strip(x0 + .02, zr - .02, zr + .20, .07, bm)
    fz = (zf + .19 + tp(x1 - .02)) / 2 + .02
    gw = .36 if name != "pickup" else .52; gx = x1 - .055 if name != "pickup" else x1 - .012
    gz = zf + .20 + (.05 if name != "pickup" else .14); gh = .10 if name != "pickup" else .25
    m.box("car_inner", (gx - .0, 0, gz + .02), (.05, gw * 2, gh), None, .01)
    for k in range(5): m.box("chrome_rust", (gx + .028, 0, gz + .02 - gh / 2 + gh * (k + .5) / 5), (.012, gw * 2 - .03, .008), None, .002)
    m.box("chrome_rust", (gx + .024, 0, gz + .02 + gh / 2), (.03, gw * 2 + .03, .018), None, .006)
    for sgn in (1, -1):
        lx = gx - .012 - (.05 if name != "pickup" else 0); ly = sgn * (gw + .15)
        R = rot(0, 0, sgn * (14 if name != "pickup" else 3)); m.box("car_inner", (lx, ly, gz + .02), (.05, .28, gh + .01), R, .01); m.box("lens_clear" if r.random() < .7 else "chrome_rust", (lx + .026, ly, gz + .02), (.03, .25, gh - .02), R, .012)
        m.lathe("chrome", [(.0, -.03), (.04, -.015), (min(.07, gh * .45), .015)], (lx + .0, ly, gz + .02), 16, r=rot(0, 90, 0))
        m.box("lens_amber", (lx - .03, sgn * (gw + .325), gz + .02), (.06, .07, gh - .02), R, .012)
        tz = bl(x0 + .05) - .10; tx = x0 + .012; m.box("lens_red", (tx, sgn * (hf(x0) - .15), tz), (.05, .26 if name != "pickup" else .13, .13 if name != "pickup" else .24), rot(0, 0, -sgn * 8), .012); m.box("lens_amber", (tx, sgn * (hf(x0) - .33), tz) if name != "pickup" else (tx, sgn * (hf(x0) - .15), tz - .15), (.045, .09, .11), rot(0, 0, -sgn * 5), .01)
    m.box("plate", (x0 - .012, 0, zr + .30), (.006, .305, .152), rot(0, 0, 0) @ rot(0, 6, 0), .002, (0, 0, 0, .5))
    m.box("car_inner", (0, 0, .27 if name != "pickup" else .46), (x1 - x0 - .5, 1.15, .05), None, .01); m.tube("metal_rust", [(x0 + .1, .45, .22), (-1.2, .42, .24), (-.4, .2, .22), (1.0, .15, .25)], .028, 8); m.lathe("metal_rust", [(.0, 0), (.09, .01), (.10, .05), (.10, .45), (.09, .49), (0, .5)], (x0 + .30, .45, .26), 14, r=rot(0, 90, 0))
    for w in q["wb"]: m.tube("metal_rust", [(w, -hf(w) + .2, q["wr"] - .07), (w, hf(w) - .2, q["wr"] - .07)], .035, 8)
    # --- interior
    fl = sl(0) + .10; fx = .35 if name != "pickup" else .22
    m.box("carpet_car", ((g3 + (-1.1 if name != "pickup" else -.65)) / 2, 0, fl), (g3 + (1.1 if name != "pickup" else .65), hf(0) * 1.82, .03), None, .01, (.6, .5, .6, .5))
    m.box("car_inner", (.92 if name != "pickup" else .80, 0, bl(.9) - .33), (.05, hf(0) * 1.8, .75), None, .01)
    dash = [(.60, -.30), (.44, -.24), (.40, -.08), (.46, -.02), (.62, .015), (.98, .02)]; base = bl(.7) - .02; ox = fx - .35; n = 10; V_, F_ = [], []
    for k in range(n + 1):
        y = (k / n * 2 - 1) * (hf(.6) - .06)
        for (dx, dz) in dash: V_.append((dx + ox + (.03 if y > .15 and dx < .5 else 0) * 0, y, base + dz))
    for k in range(n):
        for j in range(len(dash) - 1): a = k * len(dash) + j; F_.append([a + 1, a + len(dash) + 1, a + len(dash), a])
    m.add("vinyl", V_, F_ + [f[::-1] for f in F_], None, (.5, .3, .6, .5))
    drv = .37; m.box("vinyl", (.47 + ox, drv, base + .015), (.18, .36, .09), rot(0, 14, 0), .03); m.box("car_inner", (.385 + ox, drv, base - .02), (.012, .28, .09), rot(0, 14, 0), .004); m.box("car_inner", (.395 + ox, 0, base - .14), (.03, .22, .20), None, .006); m.box("rubber", (.378 + ox, 0, base - .12), (.012, .18, .05), None, .003)
    sw = Vector((.26 + ox, drv, base - .06)); Rw = rot(0, -62, 0)
    m.tube("vinyl", [sw + Rw @ Vector((math.cos(a) * .185, math.sin(a) * .185, 0)) for a in np.linspace(0, 6.283, 33)], .0145, 8, cap=False); m.lathe("vinyl", [(0, -.03), (.06, -.02), (.065, .005), (.05, .018), (0, .022)], sw, 18, r=Rw)
    for a in (0, 2.2, 4.08): m.box("vinyl", sw + Rw @ Vector((math.cos(a) * .115, math.sin(a) * .115, -.006)), (.13, .035, .014), Rw @ rot(0, 0, math.degrees(a)), .005)
    m.tube("car_inner", [sw, sw + Rw @ Vector((0, 0, -.25))], .025, 8)
    def seat(cx, cy, w):
        z = fl + .16; bench = w > .8
        def cushion(c, size, R):
            sx, sy, sz = size; nu, nv = 14, 18 if not bench else 34; 
            for face in (1, -1):
                def fn(u, v):
                    a, b = 2 * u - 1, 2 * v - 1; e = (1 - abs(a) ** 6) * (1 - abs(b) ** 8); bol = .035 * math.exp(-((abs(b) - .78) / .16) ** 2) if not bench else 0; tuft = -.007 * (abs(math.sin(u * 14)) < .25); return Vector(c) + R @ Vector((a * sx / 2, b * sy / 2, face * (sz / 2 * (.35 + .65 * e ** .5) + (bol + tuft + .012 * fbm((a * 2, b * 3, cx))) * e)))
                sub_ = Mesh("s"); sub_.grid("seat_cloth", fn, nu, nv, lambda u, v: (u * sx, v * sy), lambda u, v: (.35 + .5 * max(0, fbm((u * 3, v * 3, cy + cx), 3)), .3, .5, .5))
                if face < 0: sub_.F = [f[::-1] for f in sub_.F]; sub_.UV = [u[::-1] for u in sub_.UV]
                m.join(sub_)
        cushion((cx, cy, z + .06), (.52, w, .17), rot(0, -7, 0)); cushion((cx - .30, cy, z + .40), (.62, w, .15), rot(0, 102, 0)); m.box("car_inner", (cx, cy, z - .06), (.45, w * .8, .08), None, .01)
        if not bench: cushion((cx - .375, cy, z + .79), (.17, .27, .09), rot(0, 97, 0)); [m.tube("chrome_rust", [(cx - .36, cy + o, z + .66), (cx - .37, cy + o, z + .74)], .006, 6) for o in (-.06, .06)]
    if name == "pickup": seat(-.12, 0, 1.45)
    else: seat(-.16, .37, .54); seat(-.16, -.37, .54); seat(-1.02, 0, 1.38); m.box("vinyl", (-.05, 0, fl + .12), (.75, .16, .2), None, .03); m.tube("car_inner", [(.18, 0, fl + .2), (.15, 0, fl + .36)], .009, 6); m.lathe("vinyl", [(0, -.02), (.024, -.01), (.026, .015), (0, .035)], (.15, 0, fl + .37), 12)
    SEATS[name] = dict(driver=(-.16 if name != "pickup" else -.12, drv, fl + .16 + .135))
    for sgn in (1, -1): m.grid("vinyl", lambda u, v: Vector((-.45 + u * 1.3, sgn * (hf(0) * .93 - .035 - .02 * math.sin(v * 3.1)), fl + .05 + v * (bl(0) - fl - .06))), 12, 6, lambda u, v: (u * 1.3, v * .6), lambda u, v: (.45, .3, .6, .5)); m.grid("vinyl", lambda u, v: Vector((-.45 + (1 - u) * 1.3, sgn * (hf(0) * .93 - .036 - .02 * math.sin(v * 3.1)), fl + .05 + v * (bl(0) - fl - .06))), 12, 6, lambda u, v: (u * 1.3, v * .6), lambda u, v: (.45, .3, .6, .5))
    # sagging headliner
    a, b = q["glass"][1] + .05, q["glass"][2] - .05
    for flip in (0, 1): m.grid("cloth_khaki", lambda u, v: Vector((a + (b - a) * (1 - u if flip else u), (v * 2 - 1) * (section(a + (b - a) * (1 - u if flip else u))[13][0] - .06), tp(a + (b - a) * (1 - u if flip else u)) - .05 - .10 * max(0, fbm((u * 2, v * 2, 4))) * math.sin(u * 3.14) - .02 * (v * 2 - 1) ** 2)), 14, 10, lambda u, v: (u, v), lambda u, v: (.25, 0, .5, .3))
    if bed:
        b0, b1 = bed; w = hf(-1.5) - .10; z = .62; m.box("car_rust", ((b0 + b1) / 2, 0, z), (b1 - b0, w * 2, .03), None, .004, (.9, .7, .6, .5))
        for k in range(9): m.box("car_rust", ((b0 + b1) / 2, -w + .1 + k * (2 * w - .2) / 8, z + .018), (b1 - b0, .05, .012), None, .004, (.9, .7, .6, .5))
        for sgn in (1, -1):
            m.box(q["paint"], ((b0 + b1) / 2, sgn * (w + .012), (z + bl(-1.5)) / 2), (b1 - b0, .02, bl(-1.5) - z), None, .005, (.7, .4, .5, .5)); m.box(q["paint"], ((b0 + b1) / 2, sgn * (w + .045), bl(-1.5) + .004), (b1 - b0, .10, .022), None, .008, (.55, .5, .5, .5)); m.box("car_rust", (q["wb"][0], sgn * (w - .10), z + .12), (.80, .22, .24), None, .06, (.8, .6, .5, .5))
        for e in (b0, b1): m.box(q["paint"], (e, 0, (z + bl(-1.5)) / 2), (.035, w * 2, bl(-1.5) - z), None, .008, (.65, .5, .5, .5))
        m.box("tyre", (-1.1, .2, z + .1), (.1, .1, .1), None, .02)
    return m
faces = []; SEATS = {}
if __name__ == "__main__":
    for n in (sys.argv[1:] or SPEC): export("car_" + n, [build("car_" + n, SPEC[n]) if False else build(n, SPEC[n])])
    json.dump(SEATS, open(OUT + "/car_seats.json", "w"))
