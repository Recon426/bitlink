"""Paints the alpha-masked foliage atlas (2048x1024, 4x2 cells of 512): colour+alpha and normal+thickness."""
import numpy as np, math, random, os
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd
r = random.Random(4); C = 512; SS = 2; N = C * SS; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../assets/textures")
col = Image.new("RGBA", (4 * C, 2 * C), (0, 0, 0, 0)); hgt = Image.new("L", (4 * C, 2 * C), 0)
def outline(kind, n=60):
    """leaf in unit space, stem at (0,0), tip at (0,1); returns right half profile"""
    P = []
    for i in range(n + 1):
        t = i / n
        if kind == "beech": w = .30 * math.sin(math.pi * t ** .85) ** .9 * (1 + .05 * math.sin(t * 44))
        elif kind == "oak": w = (.16 + .20 * t) * math.sin(math.pi * min(1, t ** .8)) ** .55 * (1 + .42 * math.sin(t * 27 - 1.2))
        P.append((max(w, .004), t))
    return P
def poly(kind):
    if kind == "maple":
        R = []
        for lobe, L, wd in ((-2.05, .42, .32), (-1.0, .78, .40), (0, 1.0, .40), (1.0, .78, .40), (2.05, .42, .32)):
            for k, (o, q) in enumerate(((-1, .36), (-.55, .62), (-.42, .55), (-.16, .84), (0, 1.0), (.16, .84), (.42, .55), (.55, .62), (1, .36))): a = lobe * .75 + o * wd * .85; R.append((math.sin(a) * L * q * .62, .30 + math.cos(a) * L * q * .66))
        return [(0, .0), (-.02, .16)] + R + [(.02, .16)]
    if kind == "ivy":
        R = []
        for lobe, L, wd in ((-1.95, .40, .5), (-1.0, .66, .46), (0, 1.0, .46), (1.0, .66, .46), (1.95, .40, .5)):
            for o, q in ((-1, .52), (-.5, .78), (0, 1.0), (.5, .78), (1, .52)): a = lobe * .8 + o * wd * .8; R.append((math.sin(a) * L * q * .60, .28 + math.cos(a) * L * q * .70))
        return [(0, .0), (-.015, .12)] + R + [(.015, .12)]
    P = outline(kind); return [(-w, t) for w, t in P] + [(w, t) for w, t in P[::-1]]
def leaf(d, h, kind, x, y, L, a, base, depth):
    ca, sa = math.cos(a), math.sin(a); fold = r.uniform(.75, 1); T = lambda p: (x + (p[0] * fold * ca + p[1] * sa) * L, y + (p[0] * fold * sa - p[1] * ca) * L); v = r.uniform(.72, 1.18); c = tuple(int(max(0, min(255, q * v + r.uniform(-7, 7)))) for q in base); P = [T(p) for p in poly(kind)]
    d.polygon(P, fill=c + (255,)); h.polygon(P, fill=int(depth)); dark = tuple(int(q * .80) for q in c); half = [T(p) for p in poly(kind) if p[0] <= .001] + [T((0, 1)), T((0, 0))]
    if kind in ("beech", "oak"): d.polygon([T((0, 0))] + [T((w_, t)) for w_, t in outline(kind)] + [T((0, 1))], fill=dark + (255,)); h.polygon([T((0, 0))] + [T((w_, t)) for w_, t in outline(kind)] + [T((0, 1))], fill=int(depth * .86))
    lt = tuple(min(255, int(q * 1.32 + 14)) for q in c) + (255,)
    if kind in ("maple", "ivy"):
        for lobe, q in ((-1.55, .36), (-.78, .62), (0, .92), (.78, .62), (1.55, .36)): d.line([T((0, .22)), T((math.sin(lobe) * q * .56, .26 + math.cos(lobe) * q * .66))], fill=lt, width=max(2, int(L * .014)))
    else:
        d.line([T((0, 0)), T((0, .96))], fill=lt, width=max(2, int(L * .018)))
        for i in range(1, 8):
            t = i / 8.5; w = outline(kind)[int(t * 60)][0] * .85
            for s in (-1, 1): d.line([T((0, t - .03)), T((s * w, t + w * .55))], fill=lt, width=max(1, int(L * .007)))
    for _ in range(r.choice((0, 0, 0, 1, 3))): px, py = T((r.uniform(-.14, .14), r.uniform(.2, .8))); q = L * r.uniform(.008, .03); d.ellipse((px - q, py - q, px + q, py + q), fill=(96, 72, 36, 255))
def cell(i, fn):
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0)); h = Image.new("L", (N, N), 0); fn(ImageDraw.Draw(im), ImageDraw.Draw(h)); A = np.asarray(im.resize((C, C), Image.LANCZOS)).astype(float); a = A[..., 3:] / 255.; rgb = A[..., :3]; idx = nd.distance_transform_edt(a[..., 0] < .5, return_distances=False, return_indices=True); rgb = rgb[idx[0], idx[1]]
    col.paste(Image.fromarray(np.dstack([rgb, a * 255]).astype(np.uint8), "RGBA"), ((i % 4) * C, (i // 4) * C)); hgt.paste(h.resize((C, C), Image.LANCZOS), ((i % 4) * C, (i // 4) * C))
def spray(kind, base, n, L0, twig=(82, 64, 46), spreadk=1.0):
    def f(d, h):
        def branch(x, y, a, l, w, dep):
            pts = [(x, y)]
            for k in range(8): a += r.uniform(-.12, .12); x += math.sin(a) * l / 8; y -= math.cos(a) * l / 8; pts.append((x, y))
            d.line(pts, fill=twig + (255,), width=int(w)); h.line(pts, fill=90, width=int(w)); return pts, a
        main, a0 = branch(N * .5, N * .985, r.uniform(-.06, .06), N * .60, 11, 0); tips = [(main, 1.0)]
        for k in (2, 3, 4, 5, 6): s = -1 if k % 2 else 1; p, _ = branch(*main[k], s * r.uniform(.75, 1.15) * spreadk, N * r.uniform(.22, .36), 7, 0); tips.append((p, .8))
        L = []
        for p, q in tips:
            for k in range(1, len(p)):
                for s in (-1, 1): 
                    if r.random() < n: L.append((p[k], math.atan2(p[k][0] - p[k - 1][0], p[k - 1][1] - p[k][1]) + s * r.uniform(.45, 1.35)))
            L.append((p[-1], math.atan2(p[-1][0] - p[-2][0], p[-2][1] - p[-1][1]) + r.uniform(-.2, .2)))
        r.shuffle(L)
        for i, ((x, y), a) in enumerate(L):
            l = N * L0 * r.uniform(.72, 1.18); tx, ty = x + math.sin(a) * l, y - math.cos(a) * l; k = max(abs(tx - N / 2), abs(ty - N / 2)) / (N / 2 * .97)
            if k > 1: l *= .7
            if max(abs(x + math.sin(a) * l - N / 2), abs(y - math.cos(a) * l - N / 2)) > N * .49: continue
            leaf(d, h, ("maple", "oak", "beech")[("maple", "oak", "beech").index(kind)], x, y, l, a, tuple(b * (.62 + .5 * i / len(L)) for b in base), 110 + 140 * i / len(L))
    return f
cell(0, spray("maple", (104, 128, 52), .72, .20)); cell(1, spray("oak", (92, 112, 46), .85, .19)); cell(2, spray("beech", (118, 140, 58), .95, .145)); cell(3, spray("beech", (128, 98, 54), .5, .15, spreadk=.9))
def ivy4(d, h):
    for i in range(4): cx, cy = (i % 2 + .5) * N / 2, (i // 2) * N / 2 + N * .485; leaf(d, h, "ivy", cx, cy, N * .455, 0, ((70, 96, 44), (86, 108, 48), (58, 84, 42), (112, 112, 52))[i], 220)
cell(4, ivy4)
def grass(dry):
    def f(d, h):
        for i in range(64 if not dry else 40):
            x = N * r.uniform(.12, .88); L = N * r.uniform(.45, .97); lean = (x / N - .5) * r.uniform(.1, .8) + r.uniform(-.18, .18); w = N * r.uniform(.006, .013) * (.6 if dry else 1); P = []; Q = []; b = r.uniform(.65, 1.15); c = tuple(int(q * b) for q in ((150, 132, 82) if dry or r.random() < .16 else (104, 122, 52)))
            for k in range(15): t = k / 14; cx = x + lean * L * t * t * .8; cy = N - L * t * (1 - .14 * abs(lean) * t); q = w * (1 - t ** 2.2) + 1; P.append((cx - q, cy)); Q.append((cx + q, cy))
            d.polygon(P + Q[::-1], fill=c + (255,)); h.polygon(P + Q[::-1], fill=r.randint(90, 250)); d.line([((p[0] + q[0]) / 2, p[1]) for p, q in zip(P, Q)][:12], fill=tuple(int(e * .82) for e in c) + (255,), width=2)
            if dry and L > N * .62:
                for k in range(26): t = .74 + .26 * k / 26; cx = x + lean * L * t * t * .8; cy = N - L * t * (1 - .14 * abs(lean) * t); s = 1 if k % 2 else -1; e = N * .017 * (1.2 - (t - .74) * 2.6); d.line([(cx, cy), (cx + s * e, cy - e * 1.6)], fill=tuple(int(q * 1.12) for q in c) + (255,), width=6)
    return f
cell(5, grass(False)); cell(6, grass(True))
def vine(d, h):
    for x0 in (.17, .5, .83):
        pts = [(N * (x0 + .035 * math.sin(t * 9 + x0 * 9)), N * t) for t in np.linspace(0, .97, 40)]; d.line(pts, fill=(84, 68, 44, 255), width=6)
        for i in range(2, 40): leaf(d, h, "ivy", *pts[i], N * r.uniform(.055, .10) * (1.15 - i / 70), math.pi + r.choice((-1, 1)) * r.uniform(.3, 1.4), (78, 102, 46), 120 + 3 * i)
cell(7, vine)
A = np.asarray(col).copy(); H = nd.gaussian_filter(np.asarray(hgt).astype(float) / 255, .8); dx, dy = np.gradient(H, axis=1) * -5, np.gradient(H, axis=0) * 5; l = np.sqrt(dx ** 2 + dy ** 2 + 1); th = np.clip(H * 1.1, 0, 1)
col.save(OUT + "/foliage_a.webp", quality=92, method=4, exact=True); Image.fromarray((np.dstack([dx / l * .5 + .5, dy / l * .5 + .5, th, np.clip(.45 + H * .6, 0, 1)]) * 255).astype(np.uint8), "RGBA").save(OUT + "/foliage_n.webp", quality=92, method=4, exact=True)
bg = Image.new("RGB", col.size, (120, 130, 150)); bg.paste(col, mask=col.split()[3]); bg.resize((1400, 700)).save("/tmp/claude-0/s/682762653167/scratchpad/leaf.jpg")
