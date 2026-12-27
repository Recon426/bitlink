"""Climbing ivy: branching stems grown on wall planes round the openings, vines through the broken windows, hanging strands."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from meshlib import *; from trees import card, puff
LEAF = [(.02, .52, .46, .46), (.52, .52, .46, .46), (.02, .02, .46, .46), (.52, .02, .46, .46)]
OUTM = []
def leaf(m, p, nrm, r, s, ao=.8):
    up = Vector((0, 0, 1)); t = nrm.cross(up).normalized() if abs(nrm.z) < .9 else Vector((1, 0, 0)); dn = nrm.cross(t).normalized(); dn = dn if dn.z < 0 or abs(nrm.z) > .9 else -dn; a = r.gauss(0, .75) if abs(nrm.z) < .9 else r.random() * 6.28; d = (dn * math.cos(a) + t * math.sin(a) + nrm * r.uniform(.15, .75)).normalized(); side = d.cross(nrm).normalized(); card(m, p, d, side, s, 4, (.7, ao, r.random(), r.random()), "ivy", bow=.10, sub=LEAF[r.choice((0, 0, 1, 1, 2, 2, 3))])
def wall(name, org, u, n, W, H_, holes, seeds, seed, dens=1.0, off=.035):
    """org + u*s + z*h, growing from the ground; holes are (s0,h0,s1,h1)"""
    r = random.Random(seed); L, S = Mesh(name + "_leaves"), Mesh(name + "_stems"); org, u, n = Vector(org), Vector(u), Vector(n); hit = lambda s, h: any(a - .02 < s < c + .02 and b - .02 < h < d + .02 for a, b, c, d in holes) or not (-.05 < s < W + .05) or h > H_
    P = lambda s, h: org + u * s + Vector((0, 0, h)); st = [(s, -.15, 1.57 + r.gauss(0, .2), r.uniform(.7, 1) * H_ * 1.35, .016, 0) for s in seeds]; nn = 0
    while st and nn < 420:
        s, h, a, Lh, w, g = st.pop(0); nn += 1; pts, rd = [P(s, h) + n * .02], [w]; q = 0
        while q < Lh:
            a += r.gauss(0, .30) + (1.57 - a) * .07; a = max(-.3, min(3.44, a)); s2, h2 = s + math.cos(a) * .075, h + math.sin(a) * .075
            if hit(s2, h2):
                a += r.choice((-1, 1)) * 1.2; q += .12
                if r.random() < .25: break
                continue
            s, h, q = s2, h2, q + .075; pts.append(P(s, h) + n * r.uniform(.008, .022)); rd.append(max(.002, w * (1 - q / Lh)))
            for _ in range(int(dens * r.choice((1, 1, 2, 2, 3)))): leaf(L, P(s + r.gauss(0, .06), h + r.gauss(0, .06)) + n * r.uniform(off * .5, off * 2.3), n, r, r.uniform(.065, .135) * (1 - .3 * min(1, q / max(Lh, .1))), r.uniform(.5, 1))
            if r.random() < .12 and g < 4: st.append((s, h, a + r.choice((-1, 1)) * r.uniform(.4, 1.1), (Lh - q) * r.uniform(.4, .85), w * .65, g + 1))
        if len(pts) > 3: S.tube("vine_stem", pts, rd, 5, cap=False)
    OUTM.extend((L, S))
def vine(name, paths, seed, lf=2.0, w=.012, size=(.06, .12)):
    r = random.Random(seed); L, S = Mesh(name + "_leaves"), Mesh(name + "_stems")
    for path in paths:
        P = [Vector(p) for p in path]; Q = []
        for i in range(len(P) - 1):                                # Catmull-Rom through the control points
            a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]; k = max(2, int((c - b).length / .06))
            for j in range(k): t = j / k; Q.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) + Vector((r.gauss(0, .006), r.gauss(0, .006), r.gauss(0, .004))))
        S.tube("vine_stem", Q, [w * (1 - .8 * i / len(Q)) for i in range(len(Q))], 5, cap=False)
        for i, q in enumerate(Q):
            for _ in range(int(lf) + (r.random() < lf % 1)): a = r.random() * 6.28; nr = Vector((math.cos(a), math.sin(a), r.uniform(.2, 1.4))).normalized(); leaf(L, q + nr * .02, nr, r, r.uniform(*size) * (1 - .3 * i / len(Q)), r.uniform(.5, 1))
    OUTM.extend((L, S))
def hang(name, pts, seed, l0=.5, l1=1.4):
    r = random.Random(seed); L = Mesh(name + "_hang")
    for p in pts:
        for _ in range(r.choice((1, 2, 2, 3))): a = r.random() * 3.14; s = Vector((math.cos(a), math.sin(a), 0)); h = r.uniform(l0, l1); k = r.choice((0, 1, 2)) / 3; card(L, Vector(p) + Vector((r.gauss(0, .06), r.gauss(0, .04), 0)), Vector((r.gauss(0, .05), r.gauss(0, .05), -1)).normalized(), s, h, 7, (.6, .75, r.random(), r.random()), "ivy", bow=.05, sub=(k + .02, 0, .30, .98))
    # atlas strand grows downward from the cell top
    L.UV = [[(a, .5 - b) for a, b in uv] for uv in L.UV]
    OUTM.append(L)
if __name__ == "__main__":
    r = random.Random(1); g = -.45; X = (1, 0, 0); Y = (0, 1, 0)
    wall("ivy_west", (-9.13, -6, g), Y, (-1, 0, 0), 12, 3.2, [(1.6, 1.15, 3.6, 2.7), (4.1, 0, 5.7, 3.3), (6.6, 1.3, 7.2, 2.6), (8.8, 1.25, 10.6, 2.6)], [.3, .7, 1.1, 1.5, 6.1, 6.5, 7.6, 8.0, 8.4, 11, 11.5], 2, 1.3)
    wall("ivy_south", (-9, -6.13, g), X, (0, -1, 0), 4.8, 3.2, [(1.4, .95, 5.4, 2.7)], [.15, .4, .8, 1.2, 2.4], 3, 1.4); wall("ivy_chimney", (-9.64, -1.76, g), Y, (-1, 0, 0), 1.32, 6.0, [], [.2, .5, .9, 1.15], 4, 1.3)
    wall("ivy_dining", (2.5, -6.13, g), X, (0, -1, 0), 4.4, 3.2, [(-.4, 1.15, 2.8, 2.65)], [3.1, 3.5, 4.0, 4.3, 1.4], 5, 1.3); wall("ivy_north", (-9, 6.13, g), X, (0, 1, 0), 10.8, 3.2, [(1.0, 1.25, 3.0, 2.6), (5.3, 1.25, 7.2, 2.6), (9.05, 1.75, 10.05, 2.55)], [.3, .7, 3.4, 4.1, 4.7, 7.7, 8.3], 6, 1.1)
    wall("ivy_garage", (13.53, -7.5, g), Y, (1, 0, 0), 9, 3.1, [(3.8, 1.0, 5.4, 2.6)], [.5, 1.2, 2.4, 3.2, 6.1, 7.4, 8.3], 7, 1.2)
    vine("vine_living", [[(-6.3, -6.5, -.45), (-6.2, -6.25, .2), (-6.1, -6.06, .60), (-5.95, -5.8, .56), (-5.8, -5.72, .2), (-5.6, -5.45, .03), (-5.2, -4.9, .02), (-5.3, -4.3, .02)], [(-6.1, -6.06, .60), (-6.5, -5.95, 1.0), (-6.75, -5.90, 1.7), (-6.7, -5.86, 2.3), (-7.2, -5.86, 2.5), (-8.0, -5.86, 2.45), (-8.75, -5.8, 2.3)], [(-4.2, -6.3, .1), (-4.1, -6.05, .62), (-3.95, -5.86, .7), (-3.5, -5.84, 1.1), (-3.1, -5.85, 1.0), (-2.7, -5.85, 1.5)]], 8, 1.5)
    vine("vine_dining", [[(4.9, -6.5, -.4), (4.85, -6.06, .82), (4.8, -5.82, .75), (4.9, -5.75, .3), (5.1, -5.6, .03), (5.6, -5.1, .02), (6.0, -4.9, .02)], [(4.85, -6.06, .82), (5.1, -5.95, 1.6), (5.3, -5.86, 2.2), (6.0, -5.86, 2.4), (6.6, -5.84, 2.1)]], 9, 1.4)
    vine("vine_master", [[(-9.4, 3.4, -.4), (-9.08, 3.5, .9), (-8.85, 3.6, .8), (-8.8, 3.7, .3), (-8.5, 3.9, .03), (-8.0, 4.0, .02), (-7.6, 3.7, .03)], [(-9.08, 3.5, .9), (-9.0, 3.2, 1.6), (-8.86, 2.9, 2.2), (-8.85, 2.2, 2.4)], [(-7.6, 4.2, 2.75), (-7.5, 4.25, 2.2), (-7.55, 4.3, 1.4), (-7.4, 4.2, .8)]], 10, 1.6)
    vine("vine_kitchen", [[(2.7, 6.5, -.2), (2.8, 6.06, 1.10), (2.85, 5.85, 1.05), (2.7, 5.7, .95), (2.4, 5.6, .94), (2.2, 5.3, .94)], [(6.4, 6.3, -.1), (6.5, 6.1, .8), (6.45, 6.05, 2.0), (6.0, 5.88, 2.25), (5.0, 5.88, 2.3), (4.4, 5.86, 2.2)]], 11, 1.4)
    vine("vine_garage", [[(13.9, -2.9, -.4), (13.55, -2.9, .6), (13.2, -2.95, .55), (13.1, -3.2, .1), (12.7, -3.6, -.28), (12.2, -3.8, -.28)]], 12, 1.7)
    vine("vine_porch", [[(-4.4, -8.9, -.45), (-4.05, -8.65, .3), (-4.2, -8.45, .9), (-4.0, -8.65, 1.5), (-4.2, -8.42, 2.0), (-3.9, -8.62, 2.4), (-3.2, -8.65, 2.50), (-2.4, -8.6, 2.44), (-1.6, -8.66, 2.52), (-.9, -8.62, 2.46)], [(-4.4, -8.8, -.45), (-4.2, -8.45, .5), (-4.0, -8.66, 1.1), (-4.18, -8.44, 1.7), (-4.0, -8.6, 2.45), (-4.1, -7.8, 2.6), (-4.1, -7.0, 2.7)], [(2.5, -8.8, -.45), (2.25, -8.4, .4), (2.4, -8.62, 1.0), (2.2, -8.42, 1.7), (2.3, -8.6, 2.4), (1.5, -8.64, 2.5), (.7, -8.62, 2.45)], [(-1.95, -8.85, -.4), (-1.85, -8.42, .3), (-2.03, -8.55, .8), (-1.87, -8.42, 1.2)]], 13, 2.8, .015, (.07, .14))
    hang("ivy_porch", [(-4.0 + 6.2 * i / 17 + .1 * math.sin(i * 5), -8.63, 2.5) for i in range(18) if i not in (9, 10)], 14, .35, .95); hang("ivy_holes", [(-7.5 + math.cos(a) * 1.0, 4.3 + math.sin(a) * .85, 2.72) for a in np.linspace(0, 5.8, 11)] + [(-5 + math.cos(a) * .7, -2.3 + math.sin(a) * .6, 2.72) for a in (.3, 1.2, 2.5, 3.6)] + [(11.7 + math.cos(a) * .7, -3.6 + math.sin(a) * 1.0, 2.6) for a in (.4, 1.5, 2.4, 3.9, 5)], 15, .5, 1.5)
    reset(); [m.build() for m in OUTM if m.F]; export_scene("ivy"); print("tris", sum(len(f) - 2 for m in OUTM for f in m.F))
    for nm, paths in dict(vines_pickup=[[(-1.3, 1.25, 0), (-1.2, .98, .5), (-1.1, .9, 1.02), (-.7, .85, 1.45), (-.2, .82, 1.72), (.5, .8, 1.5)], [(-1.2, .98, .5), (-1.7, .7, 1.05), (-2.0, .2, .8), (-1.6, -.4, .78), (-2.2, -.9, 1.05), (-2.3, -1.05, .5)], [(.5, -1.3, 0), (.45, -1.0, .6), (.3, -.92, 1.1), (.2, -.55, 1.0), (.4, -.2, .9)]], vines_sedan=[[(-1.0, 1.3, 0), (-1.0, 1.0, .5), (-.95, .86, .95), (-.8, .6, 1.25), (-.5, .2, 1.45), (-.1, -.2, 1.46)], [(-.95, .86, .95), (-1.5, .8, .95), (-2.0, .6, .98), (-2.4, .5, .7)], [(.2, 1.25, 0), (.2, .98, .55), (.15, .88, .95), (.1, .6, .9), (.2, .3, .7)]]).items(): OUTM.clear(); vine(nm, paths, 20, 2.2, .012, (.06, .12)); reset(); [m.build() for m in OUTM]; export_scene(nm)
