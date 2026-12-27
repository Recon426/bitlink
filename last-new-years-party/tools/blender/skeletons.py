"""Eight individually posed, individually dressed skeletons."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshlib import *
import sdf as S
from sdf import V, smin, smax, cap, ell, box, poly
from concurrent.futures import ProcessPoolExecutor
# rest pose: standing, z up, facing -y, metres
J = dict(root=(0, .01, .97), spine=(0, .025, 1.03), chest=(0, .03, 1.20), neck=(0, .03, 1.475), head=(0, .012, 1.575), jaw=(0, .010, 1.593))
for n, s in (("L", 1), ("R", -1)):
    J.update({"sh" + n: (s * .172, .035, 1.41), "el" + n: (s * .185, .04, 1.105), "wr" + n: (s * .19, .02, .865), "hip" + n: (s * .088, .005, .915), "kn" + n: (s * .092, .0, .495), "an" + n: (s * .092, .02, .075)})
P = dict(spine="root", chest="spine", neck="chest", head="neck", jaw="head")
for n in "LR": P.update({"sh" + n: "chest", "el" + n: "sh" + n, "wr" + n: "el" + n, "hip" + n: "root", "kn" + n: "hip" + n, "an" + n: "kn" + n})
B = []                                                          # (joint, verts, faces, tone)
def add(j, fn, lo, hi, step=.0032, keep=.35, tone=0.): v, f = S.mesh(fn, lo, hi, step, keep); B.append((j, v, f, tone))

def cranium(p):
    d = ell(p, (0, .022, 1.655), (.071, .089, .071)); d = smin(d, ell(p, (0, -.035, 1.665), (.058, .042, .052)), .03)      # vault + forehead
    d = smin(d, ell(p, (0, .05, 1.62), (.055, .055, .045)), .02)
    d = smin(d, box(p, (0, -.055, 1.60), (.030, .026, .032), .018), .022)                                                    # maxilla
    q = p.copy(); q[:, 0] = np.abs(q[:, 0])
    d = smin(d, poly(q, [(.012, -.078, 1.650), (.034, -.078, 1.655), (.056, -.058, 1.645)], .008), .010)                      # brow
    d = smin(d, poly(q, [(.030, -.070, 1.602), (.050, -.058, 1.606), (.064, -.028, 1.608), (.067, .0, 1.606), (.064, .018, 1.606)], [.010, .011, .0055, .0045, .006]), .006)
    d = smin(d, cap(q, (.056, -.057, 1.645), (.054, -.056, 1.608), .0065), .006)                                              # orbit wall
    d = smax(d, -ell(q, (.072, -.018, 1.625), (.016, .030, .036)), .012)                                                      # temporal fossa
    d = smax(d, -ell(q, (.031, -.082, 1.628), (.0195, .036, .0175), S.rz(-14)), .005)                                         # orbits
    d = smax(d, -smin(ell(q, (.006, -.088, 1.592), (.0085, .030, .015)), cap(p, (0, -.10, 1.612), (0, -.075, 1.612), .005), .006), .003)
    d = smin(d, poly(p, [(0, -.080, 1.632), (0, -.090, 1.614)], [.006, .004]), .005)                                          # nasal bone
    d = smax(d, -ell(p, (0, -.030, 1.566), (.021, .032, .014)), .006)                                                         # palate
    d = smin(d, cap(q, (.052, .038, 1.60), (.053, .032, 1.575), .012, .007), .012)                                            # mastoid
    return d + .0007 * S.n3(p, 160)
ARC = [(math.sin(a) * .0262, -.052 - math.cos(a) * .0265) for a in np.linspace(-1.75, 1.75, 14)]
def teeth(z0, z1, off=0):
    def f(p):
        d = np.full(len(p), 9.)
        for i, (x, y) in enumerate(ARC):
            if (i, z1 > z0) in ((3, True), (11, False)): continue                                                             # a couple lost
            r = .0042 if 4 <= i <= 9 else .0050; d = np.minimum(d, cap(p, (x, y + off, z0), (x * .98, y + off, z1), r * .8, r))
        return d
    return f
def mandible(p):
    q = p.copy(); q[:, 0] = np.abs(q[:, 0])
    d = poly(q, [(0, -.079, 1.527), (.017, -.071, 1.530), (.033, -.045, 1.533), (.045, -.008, 1.538)], [.0105, .010, .009, .008])
    e = poly(q, [(.045, -.008, 1.538), (.048, .006, 1.565), (.050, .010, 1.593)], [.0085, .0065, .006]); e = smin(e, poly(q, [(.046, -.004, 1.552), (.049, -.013, 1.590)], [.007, .004]), .008)
    d = smin(d, e, .008); d = smin(d, poly(q, [(0, -.077, 1.541), (.018, -.069, 1.542), (.029, -.045, 1.545)], .0062), .006); return smin(d, ell(p, (0, -.082, 1.520), (.013, .008, .008)), .006)
def vertebra(c, w, h, sp, tr, down):
    c = V(*c)
    def f(p):
        d = smax(np.linalg.norm((p - c)[:, :2] / V(1.18, .95), axis=1) - w, np.abs((p - c)[:, 2]) - h * .5, .004); d = smin(d, smax(-(np.linalg.norm((p - c)[:, :2] / V(1.18, .95), axis=1) - w * .86), d, .003), .002)
        q = p.copy(); q[:, 0] = np.abs(q[:, 0] - c[0]) + c[0]
        d = smin(d, cap(q, c + V(w * .55, w * .8, 0), c + V(w * .45, w * 1.55, 0), h * .16), .004); d = smin(d, cap(q, c + V(w * .4, w * 1.6, 0), c + V(tr, w * 1.75, h * .05), h * .17, h * .12), .005)
        return smin(d, cap(p, c + V(0, w * 1.6, 0), c + V(0, w * 1.6 + sp, -down), h * .17, h * .13), .005)
    r = max(tr, w * 1.3) + .012; add(None, f, c - V(r, w + .008, h * .6 + .006), c + V(r, w * 1.6 + sp + .012, h * .6 + down * 0 + .006) if False else c + V(r, w * 1.6 + sp + .012, h * .6 + .006), .0032, .35)
    return B.pop()
def femur(s):
    def f(p):
        d = poly(p, [(s * .128, .012, .885), (s * .125, .004, .80), (s * .110, -.012, .68), (s * .097, -.004, .54)], [.0165, .0135, .0125, .0145]); d = smin(d, cap(p, (s * .125, .008, .885), (s * .092, .004, .918), .0125), .014)
        d = smin(d, ell(p, (s * .088, .003, .921), (.0235,) * 3), .006); d = smin(d, ell(p, (s * .132, .012, .905), (.014, .018, .020)), .012)
        for o in (-.022, .022): d = smin(d, ell(p, (s * .094 + o, .010, .512), (.019, .028, .021)), .014)
        return smax(d, -ell(p, (s * .094, .036, .505), (.009, .018, .02)), .008)
    return f
def tibia(s):
    def f(p):
        d = poly(p, [(s * .090, -.002, .465), (s * .088, -.008, .40), (s * .088, -.004, .25), (s * .090, .012, .105)], [.017, .0135, .0105, .013]); d = smin(d, box(p, (s * .092, .004, .476), (.036, .024, .010), .010), .016)
        d = smin(d, ell(p, (s * .078, .012, .088), (.009, .012, .016)), .010); return smin(d, ell(p, (s * .090, -.024, .435), (.009, .008, .014)), .010)
    return f
def ulna_radius(s):
    r = lambda p: smin(poly(p, [(s * .198, .022, 1.085), (s * .202, .018, 1.04), (s * .206, .012, .96), (s * .204, .012, .885)], [.0095, .0065, .0075, .0115]), ell(p, (s * .198, .022, 1.090), (.0105, .0105, .006)), .004)
    u = lambda p: smin(poly(p, [(s * .176, .048, 1.115), (s * .176, .042, 1.08), (s * .174, .032, .98), (s * .176, .020, .880)], [.0105, .0095, .0062, .0062]), ell(p, (s * .176, .018, .876), (.008,) * 3), .005)
    return r, u
def humerus(s):
    def f(p):
        d = poly(p, [(s * .178, .036, 1.375), (s * .182, .038, 1.25), (s * .185, .040, 1.14)], [.0140, .0108, .0125]); d = smin(d, ell(p, (s * .170, .038, 1.408), (.0235, .022, .022)), .012); d = smin(d, ell(p, (s * .190, .028, 1.400), (.011, .012, .016)), .010)
        d = smin(d, cap(p, (s * .163, .040, 1.117), (s * .205, .036, 1.115), .0125, .0105), .012); return smax(d, -ell(p, (s * .184, .058, 1.130), (.010, .012, .010)), .006)
    return f
def ilium(s):
    def f(p):
        w = S.rz(s * 38) @ S.ry(s * -17); d = np.abs(ell(p, (s * .062, .030, 1.005), (.072, .062, .082), None)) - .0035
        d = smax(d, -(p @ V(0, 0, 1) - .955), .006); d = smax(d, -(np.abs(p[:, 0]) - .045 - (p[:, 1] - .03) * -.1), .006); d = smax(d, p[:, 1] - .083, .006); d = smax(d, -(p[:, 1] + .034), .006)
        crest = poly(p, [(s * .118, -.030, 1.000), (s * .130, -.005, 1.035), (s * .118, .035, 1.060), (s * .080, .072, 1.052), (s * .048, .082, 1.020)], [.0075, .008, .0085, .0085, .008]); d = smin(d, crest, .012)
        d = smin(d, poly(p, [(s * .118, -.030, 1.0), (s * .108, -.028, .965), (s * .100, -.004, .935)], [.0085, .010, .016]), .014); d = smin(d, poly(p, [(s * .05, .078, 1.02), (s * .058, .06, .975), (s * .092, .022, .935)], [.010, .010, .015]), .016)
        d = smin(d, ell(p, (s * .098, .010, .925), (.024, .033, .033)), .012); d = smax(d, -ell(p, (s * .110, .000, .917), (.030, .0255, .0255)), .003)                 # acetabulum
        d = smin(d, poly(p, [(s * .085, -.012, .930), (s * .050, -.036, .925), (s * .010, -.044, .905), (s * .012, -.038, .885), (s * .040, -.004, .850), (s * .058, .022, .842), (s * .078, .034, .870), (s * .085, .030, .905)], [.012, .0085, .0095, .0080, .0078, .0135, .0125, .012]), .008)
        return d + .0006 * S.n3(p, 120)
    return f
def sacrum(p):
    d = poly(p, [(0, .062, 1.010), (0, .082, .975), (0, .090, .935), (0, .080, .900), (0, .066, .885)], [.020, .017, .013, .008, .005]); q = p.copy(); q[:, 0] = np.abs(q[:, 0]); d = smin(d, poly(q, [(.02, .062, 1.015), (.040, .072, 1.0), (.030, .083, .960)], [.013, .012, .009]), .014)
    for z in (.995, .97, .948): d = smax(d, -cap(q, (.017, .05, z), (.017, .12, z), .0035), .003)
    return d
def scapula(s):
    a, b, c = V(s * .066, .098, 1.415), V(s * .150, .062, 1.415), V(s * .092, .112, 1.275); n = np.cross(b - a, c - a); n /= np.linalg.norm(n)
    def f(p):
        d = np.abs((p - a) @ n) - .0024
        for (u, w, o) in ((a, b, c), (b, c, a), (c, a, b)): m = np.cross(w - u, n); m /= np.linalg.norm(m); m = m if (o - u) @ m < 0 else -m; d = smax(d, (p - u) @ m, .012)
        d = smin(d, poly(p, [tuple(a), tuple(c), tuple(b)], .0042), .006); d = smin(d, poly(p, [(s * .068, .104, 1.39), (s * .120, .094, 1.415), (s * .172, .058, 1.442), (s * .184, .032, 1.440)], [.004, .006, .0075, .008]), .006); d = smin(d, ell(p, (s * .152, .050, 1.41), (.010, .017, .021)), .008)
        return smin(d, poly(p, [(s * .148, .045, 1.428), (s * .142, .020, 1.437), (s * .152, .004, 1.422)], .006), .006)
    return f
def tube_vf(pts, w, t, sides=8):
    """flat-section rib"""
    m = Mesh("t"); m.tube("x", pts, [w] * len(pts), sides, squash=t / w); return np.array([tuple(v) for v in m.V]), m.F

def build_rest():
    lo, hi = (-.09, -.115, 1.55), (.09, .125, 1.745)
    add("head", cranium, lo, hi, .0022, .28); add("head", teeth(1.583, 1.5655), (-.04, -.09, 1.555), (.04, -.03, 1.59), .0016, .4, 1); add("jaw", mandible, (-.065, -.10, 1.505), (.065, .03, 1.605), .0024, .35); add("jaw", teeth(1.541, 1.5605, .003), (-.04, -.09, 1.533), (.04, -.03, 1.568), .0016, .4, 1)
    zs = []
    for i in range(5): B.append(("L%d" % i, *vertebra((0, .040 - .010 * math.sin(i / 4 * 3.1), 1.035 + i * .036), .0215, .028, .030, .042, .004)[1:]))
    for i in range(12): t = i / 11; B.append(("T%d" % i, *vertebra((0, .042 + .030 * math.sin(t * 3.0), 1.212 + i * .0232), .0178 - .005 * t, .0195, .030, .030, .006)[1:]))
    for i in range(7): B.append(("C%d" % i, *vertebra((0, .040 - .020 * math.sin(i / 6 * 1.6), 1.487 + i * .0145), .0118, .0118, .016 + (.008 if i == 0 else 0), .024, .002)[1:]))
    for i in range(12):                                          # ribs, top (i=0) to bottom; last two float
        t = i / 11; z0 = 1.462 - i * .0232; W = .062 + .072 * math.sin(min(1, .18 + t * .95) * math.pi * .62) - (.02 if i > 9 else 0); D = .058 + .062 * math.sin(min(1, .15 + t) * math.pi * .60); end = 1.0 if i < 7 else (.86 - (i - 7) * .035 if i < 10 else .45 - (i - 10) * .1)
        ys = .042 + .030 * math.sin((1 - t) * 3.0); cy = ys - D * .72
        for s in (-1, 1):
            pts = []
            for k in range(21):
                a = k / 20 * end; th = a * math.pi * .93 + .10; x = math.sin(th) * W * (1 + .06 * math.sin(th * 2)); y = cy + math.cos(th) * D; drop = .115 * (a ** 1.15) * (.45 + .75 * t) - (.050 * max(0, a - .72) / .28 if i > 3 else 0); pts.append((s * max(x, .014), y, z0 - drop))
            v, f = tube_vf(pts, .0062, .0033); B.append(("chest", v, f, 0.))
    add("chest", lambda p: smin(smin(box(p, (0, -.062, 1.425), (.022, .0045, .022), .005, S.rx(-16)), box(p, (0, -.082, 1.352), (.0145, .0042, .058), .005, S.rx(-12)), .006), cap(p, (0, -.096, 1.292), (0, -.095, 1.27), .005, .003), .004), (-.03, -.11, 1.255), (.03, -.04, 1.455), .0028, .4)
    for n, s in (("L", 1), ("R", -1)):
        x = lambda a, b: (min(s * a, s * b), max(s * a, s * b)); X = x(.0, .16)
        add("chest", lambda p: poly(p, [(s * .020, -.062, 1.440), (s * .060, -.066, 1.448), (s * .110, -.030, 1.450), (s * .165, .012, 1.448)], [.0095, .0068, .0062, .0085]), (x(0, .185)[0], -.085, 1.42), (x(0, .185)[1], .035, 1.47), .003, .4)
        a, b = x(.045, .205); add("chest", scapula(s), (a, -.015, 1.255), (b, .135, 1.465), .0032, .35); a, b = x(.13, .22); add("sh" + n, humerus(s), (a, .0, 1.09), (b, .075, 1.445), .0034, .3)
        r, u = ulna_radius(s); add("el" + n, r, (a, -.01, .865), (b + .005, .05, 1.11), .003, .35); add("el" + n, u, (a, -.01, .86), (b, .07, 1.135), .003, .35)
        a, b = x(.055, .16); add("hip" + n, femur(s), (a, -.05, .475), (b, .06, .955), .004, .3); add("kn" + n, tibia(s), (x(.04, .14)[0], -.05, .06), (x(.04, .14)[1], .045, .50), .0036, .3)
        add("kn" + n, lambda p: poly(p, [(s * .124, .020, .465), (s * .122, .022, .30), (s * .115, .022, .09), (s * .115, .02, .065)], [.0095, .0055, .0065, .009]), (x(.09, .15)[0], 0, .045), (x(.09, .15)[1], .05, .485), .0034, .3); add("kn" + n, lambda p: ell(p, (s * .093, -.036, .500), (.020, .0095, .021)), (x(.06, .13)[0], -.06, .47), (x(.06, .13)[1], -.015, .53), .0035, .4)
        a, b = x(.0, .15); add("root", ilium(s), (a - .005, -.065, .82), (b + .005, .11, 1.085), .0036, .35)
        # hand: carpals, metacarpals, phalanges with curl handled as separate joints
        hx = s * .190
        add("wr" + n, lambda p: smin(smin(ell(p, (hx, .012, .858), (.021, .010, .011)), ell(p, (hx, .010, .843), (.022, .009, .010)), .003), ell(p, (hx + s * .012, .01, .850), (.010, .009, .012)), .002) + .002 * S.n3(p, 260), (hx - .035, -.01, .82), (hx + .035, .035, .88), .0028, .45)
        for k in range(5):
            if k == 4: base, dr, ls = V(hx, -.008, .845), V(s * -.01, -.75, -.62), (.040, .030, .022)                         # thumb points forward
            else: o = (k - 1.5) * .0135; base, dr, ls = V(hx + o * 0, .010 + o * 1.0, .835), V(0, o * 3.2, -1), (.058, (.036, .041, .038, .030)[k], (.021, .025, .023, .018)[k], .016)
            dr = dr / np.linalg.norm(dr); q = base
            for m, l in enumerate(ls):
                e = q + dr * l * .94; w = (.0042, .0036, .0031, .0026)[m]; g = Mesh("g"); g.tube("x", [q, q + dr * l * .10, q + dr * l * .3, q + dr * l * .7, q + dr * l * .88, e], [w * .9, w * 1.45, w * .85, w * .8, w * 1.3, w * .7], 7)
                B.append((f"F{n}{k}{m}", np.array([tuple(v) for v in g.V]), g.F, 0., q.copy())); q = q + dr * l
        ax = s * .092
        add("an" + n, lambda p: smin(smin(ell(p, (ax, .055, .036), (.020, .034, .026)), ell(p, (ax, .012, .056), (.019, .026, .017)), .006), ell(p, (ax, -.030, .044), (.024, .024, .016)), .005) + .0015 * S.n3(p, 200), (ax - .04, -.065, 0), (ax + .04, .1, .085), .0034, .4)
        for k in range(5):
            o = (k - 2) * .0135 * s; q = V(ax + o, -.045, .042 - .003 * k); m = Mesh("g"); r = .0075 if k == 0 else .0045; L = (.062, .072, .068, .064, .058)[k]; e = q + V(o * .25, -L, -.026 + .002 * k); m.tube("x", [q, q * .8 + e * .2, q * .5 + e * .5, e * .85 + q * .15, e], [r, r * .85, r * .75, r * 1.2, r], 7)
            T = (.045, .042, .038, .033, .028)[k]; m.tube("x", [e + V(0, -.002, 0), e + V(0, -T * .5, .002), e + V(0, -T * .55, .001), e + V(0, -T, -.006)], [r, r * .7, r * .9, r * .5], 7); B.append(("an" + n, np.array([tuple(v) for v in m.V]), m.F, 0.))
    add("root", sacrum, (-.065, .03, .875), (.065, .115, 1.035), .0034, .35)

# ---- posing -------------------------------------------------------------------------------------
def E3(r): return Euler([math.radians(a) for a in r], 'XYZ').to_matrix()
def fk(pose):
    """joint -> 4x4 taking rest coordinates to posed coordinates."""
    M = {}
    def get(j):
        if j in M: return M[j]
        c = Vector(J[j]); L = Matrix.Translation(c) @ E3(pose.get(j, (0, 0, 0))).to_4x4() @ Matrix.Translation(-c)
        M[j] = (get(P[j]) @ L) if j in P else Matrix.Translation(Vector(pose.get("at", (0, 0, 0)))) @ L; return M[j]
    for j in J: get(j)
    def spread(a, b, t, piv):                                     # share a joint's bend across its vertebrae
        q = (a.inverted() @ b).to_quaternion(); r = Quaternion().slerp(q, t).to_matrix().to_4x4(); return r
    for pre, n, par, j in (("L", 5, "root", "spine"), ("T", 12, "spine", "chest"), ("C", 7, "chest", "neck")):
        a = M[par]; q = (a.inverted() @ M[j]).to_quaternion(); c = Vector(J[j])
        for i in range(n):
            t = min(1, (i + 1) / (n if pre != "T" else 3)); M[f"{pre}{i}"] = a @ Matrix.Translation(c) @ Quaternion().slerp(q, t).to_matrix().to_4x4() @ Matrix.Translation(-c)
    return M
from mathutils import Quaternion
def tf(M, v): A = np.array(M); return v @ A[:3, :3].T + A[:3, 3]

def assemble(name, pose, outfit, ground=None):
    M = fk(pose); m = Mesh(name); r = random.Random(name)
    for b in B:
        j, v, f, tone = b[:4]
        if j[0] == "F" and len(j) == 4:                          # finger segment: accumulate curl
            n, k, s = j[1], int(j[2]), int(j[3]); T = M["wr" + n].copy(); curl = pose.get("curl" + n, 25)
            for q in range(1, s + 1):
                piv = Vector(next(c[4] for c in B if c[0] == f"F{n}{k}{q}")); sg = -1 if n == "L" else 1
                T = T @ Matrix.Translation(piv) @ (rot(0, -sg * curl * (1 + .12 * k) * (1 if k < 4 else .3), 0)).to_4x4() @ Matrix.Translation(-piv)
        else: T = M[j]
        w = tf(T, v); c = r.random(); m.add("tooth" if tone else "bone", w, [list(map(int, q)) for q in f], [[(0, 0)] * len(q) for q in f] if False else [[(float(w[i][0]), float(w[i][1] + w[i][2])) for i in q] for q in f], (.5, .35, .5, c))
    J2 = {j: np.array(M[j] @ Vector(J[j])) for j in J}
    pt = lambda j, p: np.array(M[j] @ Vector(p))
    for piece in outfit: cloth(m, piece, M, J2, pt, r, ground)
    # settle onto z=0 when lying or sitting on the ground
    return m
def cloth(m, piece, M, jj, pt, r, ground):
    kind, mat = piece[0], piece[1]; o = piece[2] if len(piece) > 2 else {}; seed = r.random() * 50; k = o.get("fit", 1.0); parts, cuts, extra = [], [], []
    if kind == "trousers":
        for n, s in (("L", 1), ("R", -1)):
            hem = pt("kn" + n, (s * .1, .02, .10)); a, b = jj["hip" + n], jj["kn" + n]; parts += [(a, b, .066 * k, .046 * k), (b, hem, .045 * k, .050 * k)]; d = hem - b; cuts.append((hem, d / np.linalg.norm(d)))
        parts += [(pt("root", (-.075, .02, .985)), pt("root", (.075, .02, .985)), .078 * k, .078 * k), (pt("root", (-.05, .03, .93)), pt("root", (.05, .03, .93)), .085 * k, .085 * k)]; cuts.append((pt("root", (0, 0, 1.045)), np.array(M["root"])[:3, 2]))
    if kind in ("shirt", "jacket", "sweater", "dress"):
        e = {"shirt": 0, "jacket": .012, "sweater": .010, "dress": -.004}[kind]
        A = np.array(M["chest"].inverted()); T = lambda p: p @ A[:3, :3].T + A[:3, 3]
        extra.append(lambda p: smin(ell(T(p), (0, -.020, 1.325), (.150 + e, .122 + e, .165)), ell(T(p), (0, .030, 1.415), (.178 + e, .072 + e, .052)), .05))
        parts += [(pt("spine", (-.03, .03, 1.12)), pt("spine", (.03, .03, 1.12)), .074 + e, .074 + e), (pt("root", (-.06, .02, 1.0)), pt("root", (.06, .02, 1.0)), (.088 + e) * k, (.088 + e) * k)]
        cuts.append((pt("chest", (0, .0, 1.468)), np.array(M["chest"])[:3, 2]))
        for n, s in (("L", 1), ("R", -1)):
            if kind == "dress": continue
            end = pt("el" + n, (s * .19, .02, .90 if kind != "shirt" or o.get("long", True) else 1.03)); parts += [(jj["sh" + n], jj["el" + n], .040 + e, .032 + e), (jj["el" + n], end, .032 + e, .035 + e)]; d = end - jj["el" + n]; cuts.append((end, d / np.linalg.norm(d)))
        if kind != "dress": cuts.append((pt("root", (0, 0, .925 if kind == "jacket" else .965)), -np.array(M["root"])[:3, 2]))
        else:
            for n, s in (("L", 1), ("R", -1)): kn = pt("kn" + n, (s * .1, .01, .36)); parts += [(jj["hip" + n], jj["kn" + n], .088, .078), (jj["kn" + n], kn, .075, .085)]; d = kn - jj["kn" + n]; cuts.append((kn, d / np.linalg.norm(d)))
            parts += [((jj["kn" + "L"] + jj["knR"]) / 2 - V(0, 0, .01), (jj["hipL"] + jj["hipR"]) / 2, .055, .09)]
    if kind == "shoes":
        for n, s in (("L", 1), ("R", -1)):
            if o.get("only", n) != n: continue
            A = np.array(M["an" + n]); fn = lambda p: smin(smax(smin(smin(cap(p, (s * .092, .06, .045), (s * .092, -.05, .036), .040, .036), cap(p, (s * .094, -.05, .034), (s * .097, -.135, .027), .042, .034), .03), cap(p, (s * .092, .035, .06), (s * .092, .03, .092), .043, .045), .02), -(p[:, 2] - .004), .006), box(p, (s * .094, -.03, .0), (.041, .135, .008), .006), .004)
            f2 = lambda p: smax(smax(fn(p), -(fn(p) + .004), .001), p[:, 2] - .1, .002); v, f = S.mesh(f2, (s * .092 - .06, -.19, -.012), (s * .092 + .06, .115, .108), .0042, .4); w = tf(M["an" + n], v)
            m.add(mat, w, f.tolist(), [[(float(w[i][0]), float(w[i][1])) for i in q] for q in f], (.4, .4, .6, .5))
        return
    P_ = np.array([p for a in parts for p in a[:2]]); lo, hi = P_.min(0) - .16, P_.max(0) + .16
    def fn(p):
        d = None
        for (a, b, ra, rb) in parts: e = cap(p, a, b, ra, rb); d = e if d is None else smin(d, e, .035)
        for x in extra: d = smin(d, x(p), .05)
        d = d + .009 * S.n3(p, 17, seed) + .0055 * S.n3(p * V(1, 1, .5), 48, seed + 3)            # sag and folds
        if ground is not None: d = smax(d, ground - p[:, 2] + .004, .02)
        return d
    v, f = S.mesh(fn, lo, hi, .0105, .55); c = v[f].mean(1); keep = np.ones(len(f), bool)
    for (q, n) in cuts:                                          # open the hems with a ragged line, only near that hem
        near = np.linalg.norm(c - q, axis=1) < .24; keep &= ~(near & ((c - q) @ n > .012 * S.n3(c, 60, seed)))
    f = f[keep]; used = np.unique(f); ix = -np.ones(len(v), int); ix[used] = np.arange(len(used)); v, f = v[used], ix[f]
    edge = np.min([np.linalg.norm(v - q, axis=1) for q, _ in cuts], 0); C = [(float(np.clip(1 - a / .16, 0, 1) * .5 + .18), .3, .5, seed / 50) for a in edge]
    fuv = [[(float(v[i][0] + v[i][1] * .6), float(v[i][2] + v[i][1] * .5)) for i in q] for q in f]; m.add(mat, v, f.tolist(), fuv, C)

SIT = dict(hipL=(-86, 0, 6), hipR=(-86, 0, -6), knL=(84, 0, 0), knR=(84, 0, 0))
POSES = {
 # at = offset so the seat contact (rest z .84 at the ischium) meets z=0 of the seat, y=0 the sit bones
 "couch_him":   (dict(SIT, at=(0, 0, -.83), root=(-16, 0, 0), spine=(4, -4, 0), chest=(8, -5, -6), neck=(18, -14, 0), head=(14, -16, 8), jaw=(12, 0, 0), hipL=(-70, 0, 9), hipR=(-68, 0, -14), knL=(66, 0, 0), knR=(80, 0, 0),
                      shR=(-22, 58, 12), elR=(-64, 0, -30), shL=(-12, -10, 0), elL=(-58, 0, 26), curlL=34, curlR=28), [("trousers", "cloth_charcoal"), ("shirt", "cloth_white"), ("jacket", "cloth_charcoal"), ("shoes", "leather_black")]),
 "couch_her":   (dict(SIT, at=(0, 0, -.83), root=(-13, 17, 0), spine=(4, 10, 0), chest=(6, 9, 10), neck=(12, 20, 0), head=(12, 18, -12), jaw=(9, 0, 0), hipL=(-70, -14, 0), hipR=(-72, -10, 8), knL=(86, 0, 0), knR=(94, 0, 0),
                      shL=(-46, 10, 10), elL=(-40, 0, 50), shR=(-14, 8, 0), elR=(-52, 0, -30), curlL=18, curlR=30), [("dress", "cloth_sequin")]),
 "dining_fall": (dict(at=(0, 0, -.84), root=(84, 0, 0), spine=(-3, 6, 12), chest=(4, 0, 8), neck=(-14, 0, 24), head=(-6, 12, 52), jaw=(16, 0, 0), hipL=(-38, 0, 8), knL=(68, 0, 0), hipR=(-6, 0, -10), knR=(22, 0, 0), anL=(34, 0, 0), anR=(46, 0, 0),
                      shL=(-150, 0, -26), elL=(-34, 0, 0), shR=(-24, 34, 0), elR=(-72, 0, 0), curlL=30, curlR=48), [("trousers", "cloth_khaki"), ("shirt", "cloth_blue"), ("shoes", "leather_brown", dict(only="L"))]),
 "door_reach":  (dict(at=(0, 0, -.84), root=(87, 0, 0), spine=(-5, 0, 5), chest=(-8, 0, 4), neck=(-24, 0, 4), head=(-20, 0, 10), jaw=(14, 0, 0), hipL=(-46, 0, 26), knL=(78, 0, 0), hipR=(2, 0, -6), knR=(8, 0, 0), anL=(42, 0, 0), anR=(48, 0, 0),
                      shR=(-168, 0, 8), elR=(-10, 0, 0), wrR=(-8, 0, 0), shL=(-105, 40, 0), elL=(-88, 0, 0), curlR=10, curlL=30), [("trousers", "cloth_navy"), ("shirt", "cloth_white"), ("shoes", "leather_black")]),
 "armchair":    (dict(SIT, at=(0, 0, -.83), root=(-20, 0, 0), spine=(5, 0, 0), chest=(9, 3, 0), neck=(20, 6, 0), head=(16, 8, 4), jaw=(16, 0, 0), hipL=(-66, 0, 10), hipR=(-66, 0, -10), knL=(74, 0, 0), knR=(66, 0, 0),
                      shL=(-20, -30, 0), elL=(-58, 0, 0), shR=(-20, 30, 0), elR=(-58, 0, 0), curlL=26, curlR=40), [("trousers", "cloth_khaki"), ("sweater", "cloth_wool"), ("shoes", "leather_brown")]),
 "garden_him":  (dict(at=(0, 0, -.83), root=(-20, 0, 0), spine=(6, 3, 0), chest=(10, 6, 0), neck=(14, 14, 0), head=(12, 14, 0), jaw=(10, 0, 0), hipL=(-66, 0, 12), hipR=(-96, 0, -10), knL=(6, 0, 0), knR=(78, 0, 0), anL=(-8, 0, 20),
                      shL=(-6, -26, 0), elL=(-20, 0, 0), shR=(-44, 14, 0), elR=(-42, 0, 0), curlL=20, curlR=34), [("trousers", "cloth_charcoal"), ("shirt", "cloth_white"), ("shoes", "leather_black")]),
 "garden_her":  (dict(at=(0, 0, -.83), root=(-17, -14, 0), spine=(5, -8, 0), chest=(8, -8, 0), neck=(12, -20, 0), head=(10, -20, 0), jaw=(8, 0, 0), hipL=(-70, 0, 6), hipR=(-68, 0, 2), knL=(16, 0, 0), knR=(8, 0, 0),
                      shR=(-6, 27, 0), elR=(-20, 0, 0), shL=(-24, -12, 0), elL=(-54, 0, 20), curlR=22, curlL=30), [("dress", "cloth_red")]),
 "driver":      (dict(SIT, at=(0, 0, -.83), root=(-8, 0, 0), spine=(17, 0, 0), chest=(24, 4, 0), neck=(20, 10, 0), head=(16, 14, 16), jaw=(14, 0, 0), hipL=(-80, 0, 6), hipR=(-78, 0, -6), knL=(52, 0, 0), knR=(44, 0, 0),
                      shL=(-72, 4, 0), elL=(-28, 0, 0), shR=(-26, -4, 0), elR=(-34, 0, -10), curlL=62, curlR=30), [("trousers", "cloth_navy"), ("jacket", "cloth_wool"), ("shoes", "leather_brown")]),
}
def one(n):
    B.clear(); B.extend(REST); pose, outfit = POSES[n]; low = n in ("dining_fall", "door_reach", "garden_him", "garden_her")
    m = assemble(n, pose, outfit, None); zmin = None
    if low:                                                      # rest exactly on the floor, flatten cloth against it
        zmin = float(np.percentile([v.z for v, c in zip(m.V, m.C)], .3)); m.V = [Vector((v.x, v.y, max(v.z - zmin, .002 + (v.z - zmin) * .08))) for v in m.V]
    export("skeleton_" + n, [m]); return n
if __name__ == "__main__":
    build_rest(); REST = list(B); print("bones", len(B), "tris", sum(len(b[2]) for b in B))
    names = sys.argv[1:] or list(POSES)
    import multiprocessing as mp
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex: list(ex.map(one, names))
