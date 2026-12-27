"""The house: framed walls, drywall, lap siding, plank floors, rafters, shingles, windows, porch, patio, plus collision data."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshlib import *
H = 2.7; GZ = -0.42
MAIN = (-9, 7, -6, 6); GAR = (7, 13.4, -7.5, 1.5)
meshes = {}; COL = []; OCC = []
def M(n):
    if n not in meshes: meshes[n] = Mesh(n)
    return meshes[n]
def coll(c, s, r=(0, 0, 0), surf="wood"): COL.append(dict(c=list(c), s=list(s), r=list(r), surf=surf))

# ---- where the roof has fallen in ------------------------------------------------------------
HOLES = [(-7.5, 4.3, 1.9, 1.7), (-5.0, -2.3, 1.15, .95), (4.9, 3.0, .75, .6), (11.7, -3.6, 1.0, 1.3)]
def hole(x, y, grow=0.0):
    d = 9
    for (a, b, rx, ry) in HOLES: d = min(d, math.hypot((x - a) / (rx + grow), (y - b) / (ry + grow)))
    return d + .28 * fbm((x * 1.3, y * 1.3, 4.2), 3)       # <1 is missing
def wet(x, y): return max(0, min(1, 1.55 - hole(x, y) * .55))

# ---- walls -----------------------------------------------------------------------------------
def intervals(a, b, cuts):
    out = []; p = a
    for c0, c1 in sorted(cuts):
        if c0 > p: out.append((p, min(c0, b)))
        p = max(p, c1)
    if p < b: out.append((p, b))
    return [(q, w) for q, w in out if w - q > .02]

def cells(a, b, step, extra):
    n = max(1, round((b - a) / step)); s = {round(a + (b - a) * i / n, 4) for i in range(n + 1)}
    ex = [round(e, 4) for e in extra if a < e < b]
    s = {q for q in s if all(abs(q - e) > .05 for e in ex) or q in (round(a, 4), round(b, 4))} | set(ex)
    return sorted(s)

class Wall:
    """Runs along x (axis 0) or y (axis 1) at coordinate k. side + is the +k face."""
    def __init__(s, name, axis, k, a, b, openings=(), minus="paint_hall", plus="paint_hall", ext=None, z0=0.0, z1=H, t=.14, dmg=.0):
        s.name, s.axis, s.k, s.a, s.b, s.op, s.ext, s.z0, s.z1 = name, axis, k, a, b, list(openings), ext, z0, z1
        s.t = t; m = M(name)
        P = lambda u, d, z: Vector((u, k + d, z)) if axis == 0 else Vector((k + d, u, z))
        s.P = P
        S = lambda l, d, z: (l, d, z) if axis == 0 else (d, l, z)
        # drywall skins, tessellated for painted damage; the shader dissolves holes and shows the studs
        for sg, mat in ((-1, minus), (1, plus)):
            if ext == sg: continue
            d = sg * t / 2
            us = cells(a, b, .28, [e for o in s.op for e in o[:2]]); zs = cells(z0, z1, .28, [e for o in s.op for e in o[2:4]])
            V, F, U, C = [], [], [], []
            for z in zs:
                for u in us:
                    p = P(u, d + .012 * fbm((u * .7, z * .7, k * 3 + sg)), z); V.append(p)
                    w = wet(p.x, p.y)
                    n = fbm((p.x * .55 + 9, p.y * .55, z * .5 + k), 4)
                    da = dmg + .42 * w + .55 * n + (.18 if z < .3 else 0)
                    C.append((da, min(1, w * (.45 + .55 * z / H) + .3 * max(0, n)), .25 + .6 * max(0, 1 - z / .7), z / H))
            nu = len(us)
            for j in range(len(zs) - 1):
                for i in range(nu - 1):
                    uc, zc = (us[i] + us[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
                    if any(o[0] < uc < o[1] and o[2] < zc < o[3] for o in s.op): continue
                    f = [j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i]
                    q = [(us[i], zs[j]), (us[i + 1], zs[j]), (us[i + 1], zs[j + 1]), (us[i], zs[j + 1])]
                    if (sg > 0) == (axis == 0): f = f[::-1]; q = q[::-1]
                    F.append(f); U.append(q)
            m.add(mat, V, F, U, C)
            # baseboard + crown, interrupted by openings, a few lengths pulled off the wall
            for z, hh, tt, cuts in ((z0 + .06, .12, .018, [(o[0] - .09, o[1] + .09) for o in s.op if o[2] < .1]), (z1 - .035, .07, .03, [])):
                for (q, w) in intervals(a + t / 2, b - t / 2, cuts):
                    x = q
                    while x < w - .02:
                        l = min(w - x, rnd.uniform(1.6, 2.8)); mid = P(x + l / 2, d + sg * tt / 2, z)
                        if hole(mid.x, mid.y) > 1.05 and rnd.random() > .05:
                            loose = rnd.random() < .1
                            m.box("trim", mid + (P(0, sg * .02, 0) - P(0, 0, 0) if loose else Vector()), S(l - .003, tt, hh),
                                  rot(0, 0, rnd.uniform(-1.2, 1.2)) if loose else None, .005, segs=3, warp=.004)
                        x += l
        # studs, plates, headers
        dep = t - .03; x = a + .02
        while x < b:
            blocked = [(o[2], o[3]) for o in s.op if o[0] - .02 < x < o[1] + .02]
            for (q, w) in intervals(z0 + .04, z1 - .04, blocked):
                m.box("wood_raw", P(x, 0, (q + w) / 2), S(.04, dep, w - q), None, .003)
            x += .41
        for z in (z0 + .02, z1 - .02):
            for (q, w) in intervals(a, b, [o[:2] for o in s.op] if z < .1 else []): m.box("wood_raw", P((q + w) / 2, 0, z), S(w - q, dep, .04), None, .003)
        for o in s.op: s.trim_opening(m, o, S)
        if ext: s.siding(m, S)
        # collision & occluders straight from the solid intervals
        for (q, w) in intervals(a - t / 2, b + t / 2, [o[:2] for o in s.op]):
            c = P((q + w) / 2, 0, (z0 + z1) / 2); coll(c, S(w - q, t + (.05 if ext else 0), z1 - z0), surf="plaster")
            if w - q > 1.2 and dmg < .2: OCC.append(dict(c=list(P((q + w) / 2, 0, (z0 + z1) / 2)), s=list(S(w - q - .1, .02, z1 - z0 - .1))))
        for o in s.op:
            if o[3] < z1 - .01: coll(P((o[0] + o[1]) / 2, 0, (o[3] + z1) / 2), S(o[1] - o[0], t, z1 - o[3]), surf="plaster")
            if o[2] > z0 + .01:
                coll(P((o[0] + o[1]) / 2, 0, (o[2] + z0) / 2), S(o[1] - o[0], t, o[2] - z0), surf="plaster")
                coll(P((o[0] + o[1]) / 2, 0, (o[2] + o[3]) / 2), S(o[1] - o[0], .04, o[3] - o[2]), surf="glass")

    def trim_opening(s, m, o, S):
        a0, a1, z0, z1, kind = o; P, t = s.P, s.t; mid = (a0 + a1) / 2
        J = t + (.07 if s.ext else .012)
        off = (.03 * s.ext if s.ext else 0)
        for u in (a0 + .012, a1 - .012): m.box("trim", P(u, off, (z0 + z1) / 2), S(.024, J, z1 - z0), None, .004)
        m.box("trim", P(mid, off, z1 - .012), S(a1 - a0, J, .024), None, .004)
        for sg in (-1, 1):
            d = sg * (t / 2 + .011) + (.045 * sg if s.ext == sg else 0)
            for u in (a0 - .04, a1 + .04): m.box("trim", P(u, d, (z0 + z1 + .08) / 2), S(.085, .022, z1 - z0 + .08), None, .007, segs=3, warp=.002)
            m.box("trim", P(mid, d, z1 + .045), S(a1 - a0 + .2, .026, .095), None, .007)
            if z0 > s.z0 + .05:
                m.box("trim", P(mid, d + sg * .025, z0 - .012), S(a1 - a0 + .22, .1, .03), None, .008)
                m.box("trim", P(mid, d, z0 - .07), S(a1 - a0 + .12, .02, .08), None, .005)
        if kind.startswith('win'): s.window(m, o, S, *([int(c) for c in kind[3:]] or [2, 2]))
        if kind == 'slider': s.window(m, o, S, 2, 1, True)

    def window(s, m, o, S, nx=2, ny=2, slider=False):
        a0, a1, z0, z1, _ = o; P = s.P; f = .045; off = .02 * (s.ext or 0)
        a0 += .024; a1 -= .024; z1 -= .024
        for u in (a0 + f / 2, a1 - f / 2): m.box("trim", P(u, off, (z0 + z1) / 2), S(f, .045, z1 - z0), None, .006)
        for z in (z0 + f / 2, z1 - f / 2): m.box("trim", P((a0 + a1) / 2, off, z), S(a1 - a0, .045, f), None, .006)
        W, Hh = a1 - a0 - 2 * f, z1 - z0 - 2 * f
        for i in range(1, nx):
            m.box("trim", P(a0 + f + W * i / nx, off, (z0 + z1) / 2), S(.05 if slider or i * 2 == nx else .022, .04, Hh), None, .005, warp=.004, segs=3)
        for j in range(1, ny):
            for i in range(nx):
                if rnd.random() > .12: m.box("trim", P(a0 + f + W * (i + .5) / nx, off, z0 + f + Hh * j / ny), S(W / nx, .036, .04 if j * 2 == ny else .022), None, .005)
        for i in range(nx):
            for j in range(ny):
                u0, u1 = a0 + f + W * i / nx, a0 + f + W * (i + 1) / nx; w0, w1 = z0 + f + Hh * j / ny, z0 + f + Hh * (j + 1) / ny
                s.shards(m, P, u0, u1, w0, w1, off, rnd.choice([0, 1, 1, 2, 2, 3]))

    def shards(s, m, P, u0, u1, z0, z1, off, state):
        """state 0 gone (rim teeth), 1/2 smashed around an impact, 3 cracked but whole."""
        cx, cz = rnd.uniform(.35, .65) * (u1 - u0) + u0, rnd.uniform(.35, .7) * (z1 - z0) + z0
        n = rnd.randint(11, 16); per = []
        for i in range(n):
            t = (i + rnd.uniform(-.3, .3)) / n * 4; e, f = int(t) % 4, t % 1
            per.append([(u0 + (u1 - u0) * f, z0), (u1, z0 + (z1 - z0) * f), (u1 - (u1 - u0) * f, z1), (u0, z1 - (z1 - z0) * f)][e])
        corners = [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]
        ang = lambda p: math.atan2(p[1] - cz, p[0] - cx)
        per = sorted(per + corners, key=ang)
        keep = {0: .22, 1: .6, 2: .8, 3: 1.0}[state]; r0 = {0: .8, 1: .5, 2: .28, 3: .0}[state]
        for i in range(len(per)):
            if rnd.random() > keep: continue
            p, q = per[i], per[(i + 1) % len(per)]
            k = min(.95, max(0, r0 + rnd.uniform(-.12, .2))) if state < 3 else 0
            k2 = min(.95, max(0, r0 + rnd.uniform(-.12, .2))) if state < 3 else 0
            g = .0015; mix = lambda e, t: (cx + (e[0] - cx) * t, cz + (e[1] - cz) * t)
            poly = [p, q, mix(q, k2), mix(p, k)] if k > 0 or k2 > 0 else [p, q, (cx, cz)]
            tilt = rnd.uniform(-.004, .004); V = []
            for d in (-.0025, .0025): V += [P(e[0], off + d + tilt * h, e[1]) for h, e in enumerate(poly)]
            l = len(poly); F = [list(range(l))[::-1], [l + i for i in range(l)]] + [[i, (i + 1) % l, l + (i + 1) % l, l + i] for i in range(l)]
            m.add("glass_dirty", V, F, None, (0, 0, 0, rnd.random()), smooth=True)

    def siding(s, m, S, gable=None):
        P, sg = s.P, s.ext; d0 = sg * (s.t / 2)
        # sheathing plane behind the boards
        us = cells(s.a - .07, s.b + .07, .6, [e for o in s.op for e in o[:2]]); zs = cells(-.15, s.z1 + .16, .6, [e for o in s.op for e in o[2:4]])
        for i in range(len(us) - 1):
            for j in range(len(zs) - 1):
                uc, zc = (us[i] + us[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
                if any(o[0] < uc < o[1] and o[2] < zc < o[3] for o in s.op): continue
                m.box("plywood", P(uc, d0 + sg * .006, zc), S(us[i + 1] - us[i], .012, zs[j + 1] - zs[j]), None, .001)
        siding_rows(m, P, S, sg, d0, -.15, s.z1 + .16, lambda z: intervals(s.a - .1, s.b + .1, [(o[0] - .085, o[1] + .085) for o in s.op if o[2] - .09 < z + .08 < o[3] + .08]))

def siding_rows(m, P, S, sg, d0, z0, z1, span):
    ex = .155; z = z0
    while z < z1 - .03:
        for (q, w) in span(z):
            x = q
            while x < w - .02:
                l = min(w - x, rnd.uniform(1.8, 3.8)); l = w - x if w - x - l < .25 else l
                n = fbm((x * .5, z * .8, d0 + sg * 3), 3)
                if rnd.random() > .025 + max(0, n) * .1:
                    tilt = 6.5 + rnd.uniform(-.6, .6); slip = rnd.uniform(-1.6, 1.6) if rnd.random() < .05 else 0
                    R = rot(sg * tilt, slip, 0) if S(1, 0, 0)[0] else rot(0, -sg * tilt, 0) @ rot(slip, 0, 0)
                    m.box("siding", P(x + l / 2, d0 + sg * .024, z + .085), S(l - .004, .014, ex + .035), R, .004,
                          (max(0, .35 + n), max(0, 1 - (z - z0) / .9), .3, rnd.random()), segs=max(1, int(l / .8)), warp=.003)
                x += l
        z += ex

W = Wall
DOOR = 2.08
# exterior
W("wall_s_living", 0, -6, -9, -2.2, [(-7.5, -3.7, .55, 2.15, 'win42')], plus="wallpaper_living", ext=-1, t=.16, dmg=.0)
W("wall_s_entry", 0, -6, -2.2, .6, [(-1.35, -.35, 0, DOOR + .04, 'door'), (-.2, .2, .1, DOOR, 'win14')], plus="paint_hall", ext=-1, t=.16)
W("wall_s_dining", 0, -6, .6, 7, [(2.2, 5.2, .75, 2.15, 'win32')], plus="wallpaper_dining", ext=-1, t=.16)
W("wall_n_master", 0, 6, -9, -4.6, [(-7.9, -6.1, .85, 2.1, 'win22')], minus="paint_master", ext=1, t=.16, dmg=.16)
W("wall_n_bed2", 0, 6, -4.6, -.8, [(-3.6, -1.9, .85, 2.1, 'win22')], minus="wallpaper_kid", ext=1, t=.16)
W("wall_n_bath", 0, 6, -.8, 1.8, [(.15, .95, 1.35, 2.05, 'win12')], minus="tile_wall", ext=1, t=.16, dmg=-.2)
W("wall_n_kitchen", 0, 6, 1.8, 7, [(2.3, 3.9, 1.05, 2.1, 'win22'), (4.5, 6.4, 0, DOOR, 'open')], minus="paint_kitchen", ext=1, t=.16)
W("wall_w_living", 1, -9, -6, .2, [(-4.4, -2.4, .75, 2.15, 'win22')], plus="wallpaper_living", ext=-1, t=.16)
W("wall_w_corr", 1, -9, .2, 1.6, [(.6, 1.2, .9, 2.1, 'win12')], plus="paint_hall", ext=-1, t=.16)
W("wall_w_master", 1, -9, 1.6, 6, [(2.8, 4.6, .85, 2.1, 'win22')], plus="paint_master", ext=-1, t=.16, dmg=.2)
W("wall_e_dining", 1, 7, -6, .2, [], minus="wallpaper_dining", plus="paint_garage", t=.16)
W("wall_e_kitchen_g", 1, 7, .2, 1.5, [(.42, 1.27, 0, DOOR, 'door')], minus="paint_kitchen", plus="paint_garage", t=.16)
W("wall_e_kitchen", 1, 7, 1.5, 6, [(2.6, 4.2, 1.05, 2.1, 'win22')], minus="paint_kitchen", ext=1, t=.16)
# interior
W("wall_i_liv_ent", 1, -2.2, -6, .2, [(-4.6, -1.8, 0, 2.3, 'open')], minus="wallpaper_living", plus="paint_hall")
W("wall_i_ent_din", 1, .6, -6, .2, [(-4.3, -2.0, 0, 2.3, 'open')], minus="paint_hall", plus="wallpaper_dining")
W("wall_i_liv_cor", 0, .2, -9, -2.2, [], minus="wallpaper_living", plus="paint_hall")
W("wall_i_ent_cor", 0, .2, -2.2, .6, [(-1.9, .3, 0, 2.3, 'open')], minus="paint_hall", plus="paint_hall")
W("wall_i_din_cor", 0, .2, .6, 1.8, [], minus="wallpaper_dining", plus="paint_hall")
W("wall_i_din_kit", 0, .2, 1.8, 7, [(2.6, 5.0, 0, 2.3, 'open')], minus="wallpaper_dining", plus="paint_kitchen")
W("wall_i_cor_kit", 1, 1.8, .2, 1.6, [(.38, 1.42, 0, 2.2, 'open')], minus="paint_hall", plus="paint_kitchen")
W("wall_i_cor_mas", 0, 1.6, -9, -4.6, [(-6.3, -5.4, 0, DOOR, 'door')], minus="paint_hall", plus="paint_master", dmg=.06)
W("wall_i_cor_bed2", 0, 1.6, -4.6, -.8, [(-3.6, -2.7, 0, DOOR, 'door')], minus="paint_hall", plus="wallpaper_kid")
W("wall_i_cor_bath", 0, 1.6, -.8, 1.8, [(.0, .85, 0, DOOR, 'door')], minus="paint_hall", plus="tile_wall", dmg=-.1)
W("wall_i_mas_bed2", 1, -4.6, 1.6, 6, [], minus="paint_master", plus="wallpaper_kid", dmg=.06)
W("wall_i_bed2_bath", 1, -.8, 1.6, 6, [], minus="wallpaper_kid", plus="tile_wall")
W("wall_i_bath_kit", 1, 1.8, 1.6, 6, [], minus="tile_wall", plus="paint_kitchen")
# garage
GF = -.3
W("wall_g_s", 0, -7.5, 7, 13.4, [(7.8, 12.6, GF, 1.95, 'garage')], plus="paint_garage", ext=-1, t=.16, z0=GF)
W("wall_g_w", 1, 7, -7.5, -6, [], plus="paint_garage", ext=-1, t=.16, z0=GF)
W("wall_g_e", 1, 13.4, -7.5, 1.5, [(-3.6, -2.2, .9, 2.0, 'win22')], minus="paint_garage", ext=1, t=.16, z0=GF, dmg=.1)
W("wall_g_n", 0, 1.5, 7, 13.4, [(9.2, 10.4, .9, 2.0, 'win22')], minus="paint_garage", ext=1, t=.16, z0=GF)
# corner boards
for (x, y) in ((-9, -6), (-9, 6), (7, 6), (7, -7.5), (13.4, -7.5), (13.4, 1.5)):
    M("corner_boards").box("trim", (x + (.055 if x > 5 and y != -7.5 or x > 12 else -.055), y + (.055 if y > 0 else -.055), 1.36), (.13, .13, 3.02), None, .008)

# ---- floors ----------------------------------------------------------------------------------
def planks(name, x0, x1, y0, y1, z=0, mat="floorboard", w=.095, along=0, warp=.004, gaps=.01):
    m = M(name); n = int(((y1 - y0) if along == 0 else (x1 - x0)) / w); a, b = (x0, x1) if along == 0 else (y0, y1); base = y0 if along == 0 else x0
    for i in range(n + 1):
        c = base + (i + .5) * w; p = a - rnd.random() * 1.2
        while p < b:
            l = rnd.uniform(1.0, 2.4); q0, q1 = max(p, a), min(p + l, b); p += l
            if q1 - q0 < .04: continue
            u = (q0 + q1) / 2; x, y = (u, c) if along == 0 else (c, u); r = wet(x, y); h = hole(x, y)
            if rnd.random() < gaps + max(0, r - .6) * .3: continue
            up = max(0, r - .3) * .02; R = None
            if rnd.random() < .012 + .1 * max(0, r - .4): R = rot(rnd.uniform(-2, 2), rnd.uniform(-1.6, 1.6), rnd.uniform(-1, 1)); up += .012
            m.box(mat, (x, y, z - .011 + up * rnd.random()), ((q1 - q0 - .003, w - .003, .022) if along == 0 else (w - .003, q1 - q0 - .003, .022)), R, .0025,
                  (r * .8, r, .35 + .3 * fbm((x, y, 0)), rnd.random()), segs=max(1, int((q1 - q0) / .5)), warp=warp * (1 + 3 * max(0, r - .4)))
def slab(name, mat, x0, x1, y0, y1, z, th=.12, step=.3, amp=.006, surf="concrete", moss=.2, damage=.2, edge=True):
    nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
    def fn(u, v): x, y = x0 + u * (x1 - x0), y0 + v * (y1 - y0); return Vector((x, y, z + amp * fbm((x * .8, y * .8, z), 4)))
    def cf(u, v):
        x, y = x0 + u * (x1 - x0), y0 + v * (y1 - y0); w = wet(x, y)
        return (damage + .5 * fbm((x * .4, y * .4, 7)) + .3 * w, moss + .6 * fbm((x * .5, y * .5, 2)) + .4 * w, .3 + .4 * fbm((x, y, 5)), .5)
    M(name).grid(mat, fn, nx, ny, lambda u, v: (x0 + u * (x1 - x0), y0 + v * (y1 - y0)), cf)
    if edge: M(name).box(mat, ((x0 + x1) / 2, (y0 + y1) / 2, z - th / 2 - .008), (x1 - x0, y1 - y0, th), None, .012, (damage, moss, .4, .5))
planks("floor_living", -9, -2.2, -6, .2); planks("floor_entry", -2.2, .6, -6, .2, along=1); planks("floor_dining", .6, 7, -6, .2)
planks("floor_corridor", -9, 1.8, .2, 1.6)
slab("floor_master", "carpet_master", -9, -4.6, 1.6, 6, .004, amp=.02, surf="carpet", damage=.1); slab("floor_bed2", "carpet_kid", -4.6, -.8, 1.6, 6, .004, amp=.012, damage=0)
slab("floor_bath", "tile_floor", -.8, 1.8, 1.6, 6, .002, damage=.05, amp=.003); slab("floor_kitchen", "lino", 1.8, 7, .2, 6, .002, amp=.004, damage=.15)
slab("floor_garage", "concrete", 7, 13.4, -7.6, 1.5, GF, th=.3, damage=.3)
for (n, x0, x1, y0, y1, s) in (("l", -9, .6, -6, .2, "wood"), ("d", .6, 7, -6, .2, "wood"), ("c", -9, 1.8, .2, 1.6, "wood"), ("m", -9, -.8, 1.6, 6, "carpet"), ("b", -.8, 1.8, 1.6, 6, "tile"), ("k", 1.8, 7, .2, 6, "tile")):
    coll(((x0 + x1) / 2, (y0 + y1) / 2, -.15), (x1 - x0, y1 - y0, .3), surf=s)
coll((10.2, -3.05, GF - .15), (6.4, 9.1, .3), surf="concrete")
M("subfloor").box("wood_raw", (-1, 0, -.1), (15.9, 11.9, .12), None, .001)

# ---- ceilings (dissolving drywall) + joists --------------------------------------------------
def ceiling(name, x0, x1, y0, y1, z=H):
    n1, n2 = max(2, round((x1 - x0) / .2)), max(2, round((y1 - y0) / .2)); m = M(name)
    def pos(u, v):
        x, y = x0 + u * (x1 - x0), y0 + v * (y1 - y0); h = hole(x, y, .12)
        edge = min(x - x0, x1 - x, y - y0, y1 - y); sag = max(0, 1.9 - h) ** 2 * .16 * min(1, edge / .5) if h < 1.9 else 0
        return Vector((x, y, z - sag - .01 * abs(fbm((x * .6, y * .6, 1)))))
    V, F, U, C = [], [], [], []
    for j in range(n2 + 1):
        for i in range(n1 + 1):
            p = pos(i / n1, j / n2); V.append(p); h = hole(p.x, p.y, .12); w = wet(p.x, p.y)
            C.append((min(1, .3 * w + .4 * fbm((p.x * .6, p.y * .6, 3)) + max(0, 1.35 - h) * 1.2), w * .9 + .2 * fbm((p.x * .5, p.y * .5, 8)), .15, 1))
    for j in range(n2):
        for i in range(n1):
            p = pos((i + .5) / n1, (j + .5) / n2)
            if hole(p.x, p.y, .12) < 1: continue
            a = j * (n1 + 1) + i; f = [a, a + n1 + 1, a + n1 + 2, a + 1]; F.append(f); U.append([(V[q].x, V[q].y) for q in f])
    m.add("ceiling", V, F, U, C)
for n, a in (("living", (-9, -2.2, -6, .2)), ("entry", (-2.2, .6, -6, .2)), ("dining", (.6, 7, -6, .2)), ("corridor", (-9, 1.8, .2, 1.6)), ("master", (-9, -4.6, 1.6, 6)),
             ("bed2", (-4.6, -.8, 1.6, 6)), ("bath", (-.8, 1.8, 1.6, 6)), ("kitchen", (1.8, 7, .2, 6))): ceiling("ceil_" + n, *a)
def broken_beam(m, mat, a, b, w, h, seg=.35, grow=-.15, segw=.0):
    """Beam a->b that stops, splintered, where the roof is missing."""
    a, b = Vector(a), Vector(b); L = (b - a).length; n = max(1, round(L / seg)); run = None; d = (b - a) / L
    q = Matrix((d, Vector((0, 0, 1)).cross(d).normalized(), d.cross(Vector((0, 0, 1)).cross(d).normalized()))).transposed()
    for i in range(n + 1):
        p = a + (b - a) * ((i + .5) / n); ok = i < n and hole(p.x, p.y, grow) >= 1
        if ok and run is None: run = i
        if not ok and run is not None:
            s0, s1 = L * run / n, L * i / n; cut0, cut1 = run > 0, i < n
            s0 += rnd.uniform(-.25, .1) if cut0 else 0; s1 += rnd.uniform(-.1, .25) if cut1 else 0
            droop = rot(0, rnd.uniform(0, 3), 0) if (cut0 or cut1) and rnd.random() < .6 else rot()
            m.box(mat, a + d * (s0 + s1) / 2, (s1 - s0, w, h), q @ droop, .004, (.2, .1, .3, rnd.random()), segs=3, warp=.006)
            for cut, s, sg in ((cut0, s0, -1), (cut1, s1, 1)):
                if cut:
                    for _ in range(4): m.box("wood_raw", a + d * (s + sg * .07) + Vector((0, rnd.uniform(-w, w) * .35, rnd.uniform(-h, h) * .35)), (rnd.uniform(.12, .32), w * .25, h * .16), q @ rot(0, rnd.uniform(-7, 7), rnd.uniform(-7, 7)), .002, taper=.2 if sg > 0 else 1)
            run = None
RY = lambda y: 2.88 + (6.1 - abs(y)) * .42
RG = lambda x: 2.88 + (3.3 - abs(x - 10.2)) * .42
x = -8.9
while x < 7:
    m = M("attic_%d" % int((x + 9) // 5.4))
    broken_beam(m, "wood_raw", (x, -6.05, H + .09), (x, 6.05, H + .09), .045, .14)
    for sg in (-1, 1): broken_beam(m, "wood_raw", (x, sg * 6.55, RY(6.55) - .08), (x, 0, RY(0) - .08), .045, .14)
    x += .6
M("attic_ridge").box("wood_raw", (-1, 0, RY(0) - .1), (16.4, .045, .2), None, .004)
y = -7.4
while y < 1.55:
    m = M("attic_g")
    broken_beam(m, "wood_raw", (7.1, y, H + .02), (13.3, y, H + .02), .045, .16)
    for sg in (-1, 1): broken_beam(m, "wood_raw", (10.2 + sg * (3.65 if sg > 0 else 3.15), y, RG(10.2 + sg * (3.65 if sg > 0 else 3.15)) - .08), (10.2, y, RG(10.2) - .08), .045, .14)
    y += .6

# ---- roof decking + individually laid shingles -----------------------------------------------
SL = math.sqrt(1 + .42 ** 2); ANG = math.degrees(math.atan(.42))
def roof(prefix, u0, u1, eave, zf, P, R, chunk=5.5):
    """u along the ridge, v horizontal distance from the ridge."""
    v = .1
    while v < eave:                                              # skip sheathing
        u = u0
        while u < u1 - .02:
            l = min(u1 - u, .55 if hole(*P(u + .8, v)[:2]) < 2 else 2.2); q = P(u + l / 2, v)
            if hole(*q[:2]) >= 1 and rnd.random() > .01: M(prefix + "_deck%d" % int((u - u0) // chunk)).box("wood_raw", (q[0], q[1], zf(v) - .005), (l - .004, .185, .018) if R == 'y' else (.185, l - .004, .018), q[2], .002, (.15, .2, .3, rnd.random()))
            u += l
        v += .19 / SL
    v = eave + .03; row = 0
    while v > .02:                                               # shingle tabs, eave to ridge
        u = u0 - (.16 if row % 2 else 0)
        while u < u1:
            w = .3 + rnd.uniform(-.015, .015); q = P(min(max(u + w / 2, u0 + .1), u1 - .1), v); h = hole(q[0], q[1], .1); n = fbm((q[0] * .5, q[1] * .5, 6), 3)
            if h >= 1.03 and rnd.random() > .02 + .16 * max(0, n) + .3 * max(0, 1.3 - h):
                j = rnd.uniform(-1, 1); sl = rnd.random() < .03
                rr = q[2] @ rot(0, 0, rnd.uniform(-14, 14) if sl else j * .8) @ (rot(1.5, 0, 0) if R == 'y' else rot(0, -1.5, 0))
                M(prefix + "_shingle%d" % int((u - u0) // chunk)).box("shingle", (q[0], q[1], zf(v) + .016 + rnd.random() * .004), (w - .008, .29, .007) if R == 'y' else (.29, w - .008, .007), rr, .002,
                      (.3 + n * .5, .25 + .8 * max(0, fbm((q[0] * .35 + 5, q[1] * .35, 1), 4)) + .25 * (q[1] > 0), .3, rnd.random()))
            u += w
        v -= .145 / SL; row += 1
roof("roof_s", -9.4, 7.12, 6.6, lambda v: RY(v), lambda u, v: (u, -v, rot(ANG, 0, 0)), 'y')
roof("roof_n", -9.4, 7.35, 6.6, lambda v: RY(v), lambda u, v: (u, v, rot(-ANG, 0, 0) @ rot(0, 0, 180)), 'y')
roof("roof_ge", -7.95, 1.8, 3.7, lambda v: RG(10.2 + v), lambda u, v: (10.2 + v, u, rot(0, ANG, 0)), 'x')
roof("roof_gw", -7.95, 1.8, 3.2, lambda v: RG(10.2 - v), lambda u, v: (10.2 - v, u, rot(0, -ANG, 0) @ rot(0, 0, 180)), 'x')
m = M("roof_trim")
for i in range(55): m.box("shingle", (-9.25 + i * .3, 0, RY(0) + .035), (.31, .2, .012), rot(rnd.uniform(-2, 2), 2, 0), .003, (.4, .5, .3, rnd.random()))
for i in range(32): m.box("shingle", (10.2, -7.8 + i * .3, RG(10.2) + .035), (.2, .31, .012), rot(2, 0, 0), .003, (.4, .4, .3, rnd.random()))
for x in (-9.42, 7.2):                                            # rakes, fascia, gutters
    for sg in (-1, 1): m.box("trim", (x, sg * 3.3, RY(3.3) - .07), (.025, 6.62 * SL, .17), rot(-sg * ANG, 0, 0), .005, segs=6, warp=.01)
for y in (-7.97, 1.82):
    for sg, e in ((-1, 3.2), (1, 3.7)): m.box("trim", (10.2 + sg * e / 2, y, RG(10.2 + sg * e / 2) - .07), (e * SL, .025, .17), rot(0, sg * ANG, 0), .005, segs=4, warp=.01)
for y, x0, x1 in ((-6.62, -9.4, -4.2), (-6.62, 2.4, 6.9), (6.62, -9.4, 7.3)):
    m.box("trim", ((x0 + x1) / 2, y, RY(6.6) - .09), (x1 - x0, .025, .18), None, .005, segs=8, warp=.015)
    pts = [(x0 + (x1 - x0) * i / 12, y + math.copysign(.075, y), RY(6.6) - .06 - (.0 if i < 9 else (i - 8) ** 2 * .012)) for i in range(13)]; m.tube("metal_rust", pts, .06, 8)
for (x, y) in ((-9.12, -6.72), (7.15, 6.72), (-9.12, 6.72)):
    m.tube("metal_rust", [(x, y, RY(6.6) - .1), (x, y * .985, 2.3), (x, y * .925, 2.05), (x, y * .925, .1), (x - .02, y * .95, -.25), (x, y * 1.02, -.35)], .04, 8)
for y in (-5.6, 5.6): pass
for (x0, x1, y0, y1) in ((-9.4, 6.95, -6.6, -6.1), (-9.4, 7.3, 6.1, 6.6)): m.box("plywood", ((x0 + x1) / 2, (y0 + y1) / 2, RY(6.6) - .16), (x1 - x0, y1 - y0, .01), None, .001)
# gable walls
def gable(name, k, c, half, zf, z0, sg, axis=1):
    m = M(name); P = (lambda u, d, z: Vector((k + d, u, z))) if axis == 1 else (lambda u, d, z: Vector((u, k + d, z)))
    S = (lambda l, d, z: (d, l, z)) if axis == 1 else (lambda l, d, z: (l, d, z)); top = zf(c)
    hw = lambda z: max(0, (top - z) / .42)
    siding_rows(m, P, S, sg, sg * .08, z0, top - .15, lambda z: [(c - min(half, hw(z + .16)), c + min(half, hw(z + .16)))])
    n = 12
    V = [P(c - half, 0, z0), P(c + half, 0, z0), P(c + half, 0, zf(c + half) - .1), P(c, 0, top - .1), P(c - half, 0, zf(c - half) - .1)]
    for d in (-.01, .06): 
        vv = [v + (P(0, sg * d, 0) - P(0, 0, 0)) for v in V]; f = [0, 1, 2, 3, 4]; m.add("plywood", vv, [f], None, (0, .2, .3, .5)); m.add("plywood", vv, [f[::-1]], None, (0, .2, .3, .5))
    m.lathe("trim", [(0, .02), (.27, .02), (.3, 0), (.3, .05), (.24, .06), (.22, .03), (0, .03)], P(c, sg * .12, top - .85), 20, r=rot(0, sg * 90, 0) if axis == 1 else rot(-sg * 90, 0, 0))
    for i in range(-3, 4): m.box("trim", P(c, sg * .15, top - .85 + i * .065), S(.44 * math.sqrt(max(.02, 1 - (i / 3.9) ** 2)), .012, .05), None, .002)
gable("gable_w", -9, 0, 6, RY, 2.86, -1); gable("gable_e", 7, 0, 6, RY, 2.86, 1); gable("gable_g", -7.5, 10.2, 3.2, RG, 2.86, -1, 0); gable("gable_gn", 1.5, 10.2, 3.2, RG, 2.86, 1, 0)

# ---- foundation, porch, patio, chimney -------------------------------------------------------
m = M("foundation")
for (c, s) in (((-1, -6.02, -.5), (16.2, .2, .7)), ((-1, 6.02, -.5), (16.2, .2, .7)), ((-9.02, 0, -.5), (.2, 12, .7)), ((7.02, 4, -.5), (.2, 4.2, .7))):
    n = max(2, int(max(s) / .8))
    L = 0 if s[0] > s[1] else 1
    for i in range(n):
        p = list(c); q = list(s); q[L] = s[L] / n; p[L] = c[L] - s[L] / 2 + (i + .5) * q[L]; m.box("brick", p, q, None, .008, (.2, .6 + .3 * rnd.random(), .5, .5))
for i in range(4): m.box("concrete", (10.2, -7.62, -.42), (6.6, .2, .3), None, .01) if i == 0 else None
PX0, PX1, PY = -4.2, 2.4, -8.6
planks("porch_deck", PX0, PX1, PY, -6.12, z=-.04, mat="deckboard", w=.14, along=1, warp=.008, gaps=.05)
m = M("porch")
for x in [PX0 + .02 + (PX1 - PX0 - .04) * i / 8 for i in range(9)]: m.box("wood_raw", (x, (PY - 6.1) / 2, -.14), (.045, 2.45, .14), None, .004)
m.box("trim", ((PX0 + PX1) / 2, PY - .01, -.14), (PX1 - PX0 + .04, .025, .2), None, .005, segs=6, warp=.006)
for x in (PX0, PX1): m.box("trim", (x, (PY - 6.1) / 2, -.14), (.025, 2.5, .2), None, .005)
for i in range(3): m.box("concrete", (-.85, PY - .18 - i * .3, -.13 - i * .13 - .12), (1.9, .32, .26), rot(0, rnd.uniform(-1, 1), rnd.uniform(-1, 1)), .02, (.5, .7, .4, .5), segs=4)
posts = [PX0 + .1, -1.95, .25, PX1 - .1]
for i, x in enumerate(posts):
    r = rot(0, 2.6, 0) if i == 0 else None
    m.box("trim", (x, PY + .1, .06), (.16, .16, .22), r, .012); m.box("trim", (x, PY + .1, 1.24), (.115, .115, 2.5), r, .012); m.box("trim", (x, PY + .1, 2.42), (.16, .16, .1), r, .012); m.box("trim", (x, PY + .1, .95), (.14, .14, .04), r, .01)
    coll((x, PY + .1, 1.2), (.14, .14, 2.4))
def rail(p, q, skip=()):
    p, q = Vector(p), Vector(q); L = (q - p).length; a = math.degrees(math.atan2(q.y - p.y, q.x - p.x)); R = rot(0, 0, a)
    for z, h in ((.88, .06), (.14, .05)): m.box("trim", (p + q) / 2 + Vector((0, 0, z)), (L, .06, h), R, .008, segs=4, warp=.012)
    n = int(L / .115)
    for i in range(1, n):
        if rnd.random() < .13 or i in skip: continue
        c = p + (q - p) * i / n; prof = [(.014, .16), (.014, .26), (.02, .28), (.013, .3), (.022, .46), (.013, .66), (.02, .7), (.014, .73), (.014, .86)]
        m.lathe("trim", prof, c, 8, r=rot(rnd.uniform(-2, 2), rnd.uniform(-1, 1), 0))
rail((posts[0], PY + .1, 0), (posts[1], PY + .1, 0)); rail((posts[2], PY + .1, 0), (posts[3], PY + .1, 0)); rail((posts[0], PY + .1, 0), (posts[0], -6.15, 0)); rail((posts[3], PY + .1, 0), (posts[3], -6.15, 0))
for c, s in ((((posts[0] + posts[1]) / 2, PY + .1, .45), (2.1, .08, .9)), (((posts[2] + posts[3]) / 2, PY + .1, .45), (2, .08, .9)), ((posts[0], -7.3, .45), (.08, 2.4, .9)), ((posts[3], -7.3, .45), (.08, 2.4, .9))): coll(c, s)
coll(((PX0 + PX1) / 2, (PY - 6.1) / 2, -.2), (PX1 - PX0, 2.5, .3)); coll((-.85, PY - .52, -.36), (1.9, 1.35, .2), (17.5, 0, 0), "concrete")
m.box("trim", ((PX0 + PX1) / 2, PY + .1, 2.56), (PX1 - PX0 + .2, .12, .2), None, .01, segs=6, warp=.01)
# porch roof: shed, tied under main eave
PZ = lambda y: 2.72 + (y - PY) * .13
for x in [PX0 - .1 + (PX1 - PX0 + .2) * i / 11 for i in range(12)]: m.box("wood_raw", (x, -7.45, PZ(-7.45) - .06), (.04, 2.9, .1), rot(7.4, 0, 0), .004)
for i in range(17):
    y = PY - .25 + i * .175
    for x0 in (PX0 - .15, -.9): 
        if rnd.random() > .04: m.box("deckboard", (x0 + 1.72, y, PZ(y)), (3.44, .17, .018), rot(7.4, 0, 0), .003, segs=3, warp=.004)
v = PY - .28; r_ = 0
while v < -6.15:
    u = PX0 - .2 - (r_ % 2) * .15
    while u < PX1 + .2:
        if rnd.random() > .08 + .25 * max(0, fbm((u * .7, v, 3))): M("porch_shingle").box("shingle", (min(max(u + .15, PX0 - .1), PX1 + .1), v, PZ(v) + .022), (.292, .29, .007), rot(8.9, 0, rnd.uniform(-1, 1)), .002, (.4, .5 + .5 * fbm((u, v, 1)), .3, rnd.random()))
        u += .3
    v += .14; r_ += 1
# patio slabs behind the kitchen
m = M("patio")
for i in range(5):
    for j in range(4):
        c = (2.2 + i * 1.22, 6.8 + j * 1.22); up = .05 * fbm((c[0], c[1], 3)); s_ = 1.2
        R = rot(rnd.uniform(-2.2, 2.2), rnd.uniform(-2.2, 2.2), rnd.uniform(-1, 1))
        m.box("concrete", (c[0], c[1], -.27 + up), (s_, s_, .14), R, .02, (.35 + .4 * rnd.random(), .5 + .4 * rnd.random(), .5, rnd.random()))
coll((4.64, 8.6, -.29), (6.2, 5, .2), surf="concrete"); m.box("concrete", (5.45, 6.32, -.13), (2.2, .5, .16), rot(1, 1, 0), .02, (.4, .7, .4, .4)); coll((5.45, 6.5, -.16), (2.2, .9, .12), (-12, 0, 0), "concrete")
# brick chimney + fireplace on the living room west wall
m = M("chimney")
def bricks(cx, cy, w, d, z0, z1, missing=.0, hole_=None):
    z = z0; row = 0
    while z < z1:
        for (ux, L, D, dirx) in ((1, w, d, 1), (0, d, w, 0)):
            for sg in (-1, 1):
                n = max(1, round(L / .215)); bl = L / n
                for i in range(n + (row % 2)):
                    a = -L / 2 + (i + .5 - .5 * (row % 2)) * bl; l = bl
                    if row % 2 and i in (0, n): a = -L / 2 + bl / 4 if i == 0 else L / 2 - bl / 4; l = bl / 2
                    x, y = (cx + a, cy + sg * (D / 2 - .05)) if ux else (cx + sg * (D / 2 - .05), cy + a)
                    if hole_ and hole_(x, y, z): continue
                    if rnd.random() < missing * max(0, (z - z1 + 1.2)): continue
                    m.box("brick_single", (x, y, z + .034), (l - .01, .1, .065) if ux else (.1, l - .01, .065), rot(0, 0, rnd.uniform(-1, 1)), .006, (.2, .35 + .4 * fbm((x, y, z)), .3, rnd.random()))
        z += .075; row += 1
bricks(-9.35, -1.1, .55, 1.3, -.45, 6.0, missing=.35); m.box("mortar", (-9.35, -1.1, 2.6), (.48, 1.22, 6.1), None, .01)
bricks(-8.78, -1.1, .3, 1.6, 0, 1.18, hole_=lambda x, y, z: abs(y + 1.1) < .48 and z < .74 and x > -8.85)
m.box("mortar", (-8.8, -1.1, .97), (.24, 1.5, .4), None, .01); m.box("soot", (-8.9, -1.1, .4), (.04, 1.0, .78), None, .01)
for sg in (-1, 1): m.box("mortar", (-8.8, -1.1 + sg * .64, .4), (.24, .24, .78), None, .01)
m.box("deckboard", (-8.72, -1.1, 1.23), (.38, 1.86, .07), None, .012, segs=3, warp=.004); m.box("brick", (-8.4, -1.1, .02), (.5, 1.6, .06), None, .01)
for i in range(3): m.tube("bark", [(-8.8 + i * .06, -1.4, .1 + i * .05), (-8.74, -1.1, .14 + i * .03), (-8.8, -.8, .1 + i * .06)], .045, 9)
coll((-8.78, -1.1, .62), (.4, 1.7, 1.25), surf="concrete"); coll((-9.35, -1.1, 2.6), (.6, 1.4, 6), surf="concrete")

# ---- doors, garage door, shutters ------------------------------------------------------------
def door(name, hinge, ang, w=.86, h=2.04, mat="door_paint", panels=((.12, .42), (.52, .9)), fallen=None, knob="brass", light=False):
    d = Mesh(name)
    st = .11
    for x in (st / 2, w - st / 2): d.box(mat, (x, 0, h / 2), (st, .04, h), None, .004)
    for z, hh in ((.11, .22), (h - .06, .12), (h * .47, .16)): d.box(mat, (w / 2, 0, z), (w - 2 * st, .04, hh), None, .004)
    d.box(mat, (w / 2, 0, h * .7), (.09, .038, h * .5), None, .004); d.box(mat, (w / 2, 0, h * .27), (.09, .038, h * .36), None, .004)
    for sx in (-1, 1):
        for z0, z1 in ((.22, h * .39), (h * .55, h - .12)):
            c = w / 2 + sx * (w / 2 - st + .045) / 2; pw = w / 2 - st - .045
            d.box(mat, (c, 0, (z0 + z1) / 2), (pw, .016, z1 - z0), None, .002); d.box(mat, (c, 0, (z0 + z1) / 2), (pw - .07, .03, z1 - z0 - .07), None, .014)
    for sg in (-1, 1):
        d.lathe(knob, [(.0, 0), (.028, 0), (.028, .006), (.011, .01), (.011, .03), (.026, .04), (.029, .055), (.02, .068), (0, .072)], (w - .06, sg * .02, 1.0), 16, r=rot(-90 * sg, 0, 0))
    for z in (.25, 1.0, 1.8): d.tube("metal_rust", [(0, .024, z - .045), (0, .024, z + .045)], .007, 8)
    T = Matrix.Translation(hinge) @ (fallen if fallen is not None else rot(0, 0, ang)).to_4x4()
    M("doors").join(d, T)
    c = T @ Vector((w / 2, 0, h / 2)); 
    if fallen is None: coll(c, (w, .05, h), (0, 0, ang))
door("front", (-1.32, -5.98, .012), 63, w=.94, mat="door_front")
door("master", (-5.42, 1.68, .012), 105, w=.84); door("bed2", (-3.58, 1.68, .012), 74, w=.84); door("bath", (.83, 1.7, .01), 98, w=.8)
door("garagedoor", (7.02, 1.25, .01), 180 + 20, w=.8, mat="door_paint")
# sliding patio door panels: one shut and smashed, one off its track
pm = M("patio_door"); w = Wall.__new__(Wall); w.ext = 1; w.P = lambda u, d, z: Vector((u, 6 + d, z)); w.t = .16
def slide(x0, x1, d, state):
    for u in (x0 + .03, x1 - .03): pm.box("alu", (u, 6 + d, 1.02), (.06, .035, 2.02), None, .005)
    for z in (.05, 2.0): pm.box("alu", ((x0 + x1) / 2, 6 + d, z), (x1 - x0, .035, .07), None, .005)
    w.shards(pm, w.P, x0 + .06, x1 - .06, .085, 1.965, d, state)
slide(5.45, 6.37, .02, 1); slide(5.3, 6.2, -.03, 2); coll((5.85, 6, 1.02), (1.1, .1, 2.04), surf="glass")
gm = M("garage_door")                                            # sectional door jammed two-thirds open and skewed
for i in range(4):
    zc = 1.72 - i * .0 ; 
for i, (z, y, a) in enumerate(((1.02, -7.44, -2), (1.5, -7.36, -14), (1.86, -7.1, -52), (2.02, -6.66, -84))):
    Rr = rot(-a, 3.2 if i == 0 else 1.8, 0); gm.box("garage_metal", (10.2, y, z), (4.7, .03, .5), Rr, .006, (.5, .3, .4, rnd.random()), segs=6, warp=.02)
    for k in range(8): gm.box("garage_metal", Vector((10.2, y, z)) + Rr @ Vector((-2.05 + k * .585, -.018, 0)), (.5, .02, .36), Rr, .01, (.5, .3, .4, .5))
coll((10.2, -7.4, 1.65), (4.8, .3, 1.1), surf="metal")
for x in (7.85, 12.55): gm.tube("metal_rust", [(x, -7.36, -.3), (x, -7.36, 1.7), (x, -7.2, 2.0), (x, -6.9, 2.12), (x, -4.8, 2.15)], .025, 6)
SHUT = []
def shutter(c, h, a, axis=0):
    s_ = Mesh("shutter"); w_ = .42
    for x in (.03, w_ - .03): s_.box("shutter", (x, 0, h / 2), (.05, .032, h), None, .004)
    for z in (.035, h / 2, h - .035): s_.box("shutter", (w_ / 2, 0, z), (w_ - .1, .03, .07), None, .004)
    n = int(h / .045)
    for i in range(2, n - 1):
        if abs(i * .045 - h / 2) > .05 and rnd.random() > .06: s_.box("shutter", (w_ / 2, 0, i * .045), (w_ - .1, .008, .045), rot(35, 0, 0), .002)
    return s_
for i, (x, z, h, a, tilt) in enumerate(((-7.99, .5, 1.7, 0, 0), (-3.63, .5, 1.7, 0, 5), (5.28, .7, 1.5, 0, -4))):
    M("shutters").join(shutter(None, h, 0), Matrix.Translation((x, -6.16, z)) @ rot(0, tilt, a).to_4x4())
loose = shutter(None, 1.5, 0); sh = Mesh("shutter_loose"); sh.join(loose)   # animated in-engine, hinge at origin

# ---- debris beneath the holes ----------------------------------------------------------------
def rubble(name, cx, cy, r, n, z=0):
    m = M(name)
    for i in range(n):
        a, d = rnd.random() * 6.28, r * rnd.random() ** .7; x, y = cx + math.cos(a) * d, cy + math.sin(a) * d; h = max(0, 1 - d / r)
        z_ = z + rnd.random() * h * .22; k = rnd.random()
        if k < .5: s = rnd.uniform(.05, .28); m.box("drywall_chunk", (x, y, z_ + .012), (s * 1.4, s, .014), rot(rnd.uniform(-22, 22) * h, rnd.uniform(-22, 22) * h, rnd.uniform(0, 360)), .003)
        elif k < .85: m.box("shingle", (x, y, z_ + .01), (.3, .27, .007), rot(rnd.uniform(-20, 20) * h, rnd.uniform(-20, 20) * h, rnd.uniform(0, 360)), .002, (.5, .6, .4, rnd.random()))
        else: m.box("wood_raw", (x, y, z_ + .03), (rnd.uniform(.3, .9), .045, .03), rot(rnd.uniform(-9, 9), rnd.uniform(-12, 12) * h, rnd.uniform(0, 360)), .003)
rubble("rubble_master", -7.4, 4.1, 1.7, 170); rubble("rubble_living", -5.0, -2.35, 1.0, 45); rubble("rubble_kitchen", 4.9, 3.0, .6, 26); rubble("rubble_garage", 11.7, -3.6, 1.2, 70, GF)
m = M("rubble_master")
for (a, b) in (((-8.7, 2.9, .05), (-6.9, 5.4, 2.75)), ((-7.9, 5.6, .06), (-6.4, 3.0, .5)), ((-8.2, 3.2, .1), (-8.5, 5.7, 1.7)), ((-6.6, 5.2, .1), (-7.7, 3.4, 2.9))):
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); s_ = d.cross(Vector((0, 0, 1))).normalized(); m.box("wood_raw", (a + b) / 2, ((b - a).length, .045, .14), Matrix((d, s_, d.cross(s_))).transposed(), .005, segs=5, warp=.02)
coll((-7.5, 4.3, .3), (1.3, 1.5, .6))

if __name__ == "__main__":
    export("house", list(meshes.values())); export("shutter_loose", [sh])
    json.dump(dict(col=COL, occ=OCC), open(OUT + "/house_collision.json", "w"))
