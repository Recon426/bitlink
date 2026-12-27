"""Procedural tileable PBR sets. Two images per material:
   <name>_a.webp = albedo RGB + height A,  <name>_n.webp = normal XY + roughness B + AO A."""
import numpy as np, sys, os
from PIL import Image
from scipy import ndimage as nd
from concurrent.futures import ProcessPoolExecutor
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../assets/textures"); N = 1024
R = np.random.default_rng(1999)
yy, xx = np.mgrid[0:N, 0:N] / N

def spec(beta=2.0, lo=1, hi=512, ax=1.0, ay=1.0, seed=0):
    """Tileable spectral noise 0..1. ax/ay stretch it (grain)."""
    r = np.random.default_rng(seed); fx = np.fft.fftfreq(N) * N; fy = fx[:, None]
    f = np.sqrt((fx * ax) ** 2 + (fy * ay) ** 2); f[0, 0] = 1
    a = np.where((f >= lo) & (f <= hi), f ** (-beta / 2 - .5), 0)
    n = np.fft.ifft2(np.fft.fft2(r.standard_normal((N, N))) * a).real
    n = (n - n.mean()) / n.std(); return np.clip(n * .2 + .5, 0, 1)
def worley(n, seed=0, k=2, jitter=1.0):
    """Tileable F1,F2 and cell id for ~n*n cells."""
    from scipy.spatial import cKDTree
    r = np.random.default_rng(seed); g = np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1).reshape(-1, 2)
    p = ((g + .5 + (r.random(g.shape) - .5) * jitter) / n) % 1
    d, i = cKDTree(p, boxsize=1).query(np.stack([xx, yy], -1).reshape(-1, 2), k=k)
    return d[:, 0].reshape(N, N) * n, d[:, 1].reshape(N, N) * n, i[:, 0].reshape(N, N), r.random(n * n)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if a.ndim == 1: a = a[None, None]
    if b.ndim == 1: b = b[None, None]
    return a + (b - a) * t[..., None]
def ramp(t, stops):
    t = np.clip(t, 0, 1); k = [s[0] for s in stops]; return np.stack([np.interp(t, k, [s[1][c] for s in stops]) for c in range(3)], -1)
def warp(img, d, amt):
    return nd.map_coordinates(img, [(yy * N + (d - .5) * amt) % N, (xx * N + (np.roll(d, 333, 0) - .5) * amt) % N], order=1, mode='wrap')
def cracks(n, seed, w=.02, wob=60):
    f1, f2, i, rr = worley(n, seed); e = warp(f2 - f1, spec(2, 2, 60, seed=seed + 5), wob); return 1 - ss(0, w, e), i, rr
def save(name, alb, h, rough, nstr=4.0, ao=None, metal=None):
    h = np.clip(h, 0, 1); g = lambda a, ax: (np.roll(a, -1, ax) - np.roll(a, 1, ax)) * .5
    dx, dy = -g(h, 1) * nstr * N / 64, g(h, 0) * nstr * N / 64; l = np.sqrt(dx * dx + dy * dy + 1)
    if ao is None: ao = np.clip(1 - (nd.gaussian_filter(h, 10, mode='wrap') - h) * 2.2, .25, 1)
    to = lambda *c: Image.fromarray((np.clip(np.stack(c, -1), 0, 1) * 255 + .5).astype(np.uint8), "RGBA")
    if np.ndim(rough) == 0: rough = np.full((N, N), float(rough))
    to(alb[..., 0], alb[..., 1], alb[..., 2], h).save(f"{OUT}/{name}_a.webp", quality=90, method=3, exact=True)
    to(dx / l * .5 + .5, dy / l * .5 + .5, np.clip(rough, .03, 1), ao).save(f"{OUT}/{name}_n.webp", quality=94, method=3, exact=True)

# colours are sRGB 0..1
def wood(name, c0, c1, c2, seed, gray=0.0, crack=1.0, rough=.75):
    g = spec(1.5, 3, 500, 1.0, .12, seed); g2 = spec(1.0, 20, 512, 1.0, .04, seed + 1); big = spec(2, 1, 8, seed=seed + 2)
    rings = .5 + .5 * np.sin((yy * 14 + (spec(2.4, 1, 24, 1, .25, seed + 3) - .5) * 9) * 2 * np.pi)
    t = .45 * g + .3 * g2 + .25 * rings
    ck = ss(.7, .82, spec(1.0, 8, 400, 1.0, .035, seed + 4)) * crack
    a = ramp(t, [(.2, c0), (.5, c1), (.85, c2)]); L = a.mean(-1, keepdims=True); a = a * (1 - gray) + (L * np.array([1.0, .98, .94])) * gray
    a = a * (.82 + .36 * big[..., None]) * (1 - .6 * ck[..., None]); save(name, a, .35 + .5 * t - .5 * ck, rough + .2 * (1 - t), 2.2)
def M_wood_weathered(): wood("wood_weathered", (.17, .13, .10), (.36, .31, .26), (.55, .50, .44), 10, .45, 1, .82)
def M_floor_wood(): wood("floor_wood", (.20, .11, .06), (.39, .235, .13), (.55, .36, .21), 20, .12, .8, .5)
def M_wood_raw(): wood("wood_raw", (.27, .19, .12), (.47, .35, .23), (.62, .49, .34), 30, .2, .7, .85)
def M_wood_dark(): wood("wood_dark", (.10, .055, .03), (.20, .115, .065), (.30, .185, .11), 40, .05, .5, .45)
def M_concrete():
    b = spec(1.8, 1, 512, seed=50); f = spec(.6, 40, 512, seed=51); ck, _, _ = cracks(4, 52, .012, 110); ck2, _, _ = cracks(9, 53, .01, 80)
    ck2 *= ss(.5, .62, spec(2, 1, 6, seed=54)); pit = ss(.72, .8, spec(.4, 60, 300, seed=55)); st = spec(2.2, 1, 20, seed=56)
    k = np.maximum(ck, ck2 * .8); a = ramp(.6 * b + .4 * f, [(.2, (.36, .35, .33)), (.5, (.50, .49, .465)), (.8, (.62, .61, .58))])
    a = mix(a, (.30, .27, .22), ss(.5, .75, st) * .6); a *= (1 - .75 * k - .3 * pit)[..., None]
    save("concrete", a, .55 + .3 * (b - .5) + .15 * (f - .5) - .5 * k - .2 * pit, .86 + .1 * f, 2.6)
def M_asphalt():
    f1, f2, i, rr = worley(110, 60); st = np.clip(1 - f1 * 1.5, 0, 1); b = spec(2, 1, 60, seed=61); ck, _, _ = cracks(5, 62, .022, 130); ck2, _, _ = cracks(16, 63, .05, 60); ck2 *= ss(.52, .6, spec(2.2, 1, 6, seed=64))
    k = np.maximum(ck, ck2); a = ramp(rr[i] * .5 + b * .5, [(.1, (.15, .15, .15)), (.5, (.25, .25, .245)), (.9, (.40, .39, .375))]) * (.55 + .5 * st[..., None]); a *= (1 - .7 * k)[..., None]
    save("asphalt", a, .3 + .35 * st + .2 * b - .5 * k, .88, 2.4)
def brick(name, rows, cols, mortar=.055):
    r = np.random.default_rng(70); w = (spec(1.4, 4, 90, seed=71) - .5) * .05; y = yy * rows + w * 1.5; ry = np.floor(y).astype(int); x = xx * cols + .5 * (ry % 2) + w; rx = np.floor(x).astype(int)
    fy, fx = y - ry, x - rx; e = np.minimum(np.minimum(fy, 1 - fy), np.minimum(fx, 1 - fx) * 3.0); chip = (spec(1.2, 10, 200, seed=72) - .5) * .13
    m = ss(mortar, mortar + .07, e + chip); T = r.random((rows, cols)); T2 = r.random((rows, cols)); t = T[ry % rows, rx % cols]; t2 = T2[ry % rows, rx % cols]
    g = spec(1, 8, 512, seed=73); a = ramp(t * .7 + g * .3, [(.05, (.23, .10, .075)), (.5, (.43, .19, .13)), (.95, (.56, .30, .21))]) * (.7 + .6 * g[..., None]); a = mix(a, (.62, .58, .53), (ss(.55, .8, spec(1.6, 2, 60, seed=74)) * .55 * t2))
    a = mix(ramp(g, [(.2, (.42, .39, .35)), (.8, (.62, .59, .54))]), a, m); save(name, a, .15 + m * (.5 + .22 * g + .1 * t2), .9 - .08 * m, 2.2)
def M_brick(): brick("brick", 14, 5)
def M_brick_plain():
    g = spec(1, 6, 512, seed=75); b = spec(2, 1, 20, seed=76); p = ss(.7, .8, spec(.5, 30, 250, seed=77)); a = ramp(b * .6 + g * .4, [(.2, (.27, .115, .085)), (.5, (.44, .195, .135)), (.8, (.57, .31, .22))]); a = mix(a, (.6, .56, .51), ss(.6, .8, spec(1.6, 2, 80, seed=78)) * .6)
    save("brick_plain", a * (1 - .4 * p)[..., None], .5 + .35 * (g - .5) + .2 * (b - .5) - .3 * p, .9, 1.8)
def M_plaster():
    b = spec(2.2, 1, 200, seed=80); f = spec(.8, 60, 512, seed=81); ck, _, _ = cracks(3, 82, .008, 160); ck2, _, _ = cracks(10, 83, .012, 90); ck2 *= ss(.5, .62, spec(2, 1, 6, seed=84)); k = np.maximum(ck, ck2)
    a = ramp(b, [(.2, (.62, .59, .54)), (.6, (.76, .735, .69)), (.9, (.83, .81, .77))]) * (.94 + .12 * f[..., None]) * (1 - .55 * k[..., None]); save("plaster", a, .6 + .25 * (b - .5) + .06 * f - .5 * k, .9, 1.6)
def M_paint():     # old brushed gloss paint: neutral, tinted in shader; height drives the peeling front
    b = spec(2, 2, 120, 1, .3, 90); f = spec(.8, 60, 512, 1, .15, 91); f1, f2, i, rr = worley(22, 92); e = warp(f2 - f1, spec(2, 3, 80, seed=93), 40); k = (1 - ss(0, .05, e)) * ss(.42, .6, spec(2, 1, 8, seed=94))
    a = np.repeat((.80 + .12 * (b - .5) + .05 * (f - .5))[..., None], 3, -1) * np.array([1, .985, .95]) * (1 - .45 * k[..., None]); save("paint", a, .45 + .35 * rr[i] * ss(0, .3, e) + .12 * b + .05 * f - .3 * k, .5 + .22 * b + .2 * k, 1.5)
def M_rust():
    b = spec(1.7, 2, 512, seed=100); f = spec(.5, 50, 512, seed=101); p = ss(.6, .75, spec(1, 20, 300, seed=102)); a = ramp(.65 * b + .35 * f, [(.15, (.13, .065, .045)), (.4, (.30, .145, .075)), (.6, (.45, .225, .105)), (.85, (.60, .36, .19))])
    save("rust", a * (1 - .45 * p)[..., None], .4 + .5 * (b - .5) + .3 * (f - .5) - .25 * p, .88 + .1 * f, 2.6)
def M_moss():
    f1, f2, i, rr = worley(70, 110); f3, _, j, r2 = worley(26, 111); f = spec(.5, 60, 512, seed=112); cl = np.clip(1 - f1, 0, 1); big = np.clip(1.1 - f3 * 1.1, 0, 1); b = spec(2, 1, 30, seed=113)
    h = .25 + .4 * big + .25 * cl + .15 * (f - .5); a = ramp(h * .8 + b * .3 + rr[i] * .1, [(.2, (.085, .095, .040)), (.55, (.215, .245, .095)), (.8, (.34, .365, .145)), (1.05, (.47, .47, .22))]); save("moss", a, h, .95, 3.2)
def M_dirt():
    b = spec(1.8, 1, 512, seed=120); f1, _, i, rr = worley(48, 121); st = np.clip(1 - f1 * 2.1, 0, 1) * (rr[i] > .7); f = spec(.7, 40, 512, seed=122); a = ramp(.6 * b + .4 * f, [(.2, (.115, .085, .06)), (.5, (.22, .17, .12)), (.8, (.34, .275, .2))]); a = mix(a, (.42, .39, .35), ss(.1, .4, st) * .7)
    save("dirt", a, .35 + .5 * (b - .5) + .25 * (f - .5) + .4 * st, .95, 3)
def M_litter():    # forest floor: thousands of stamped dead leaves over dirt
    r = np.random.default_rng(130); h = .15 + .15 * spec(1.6, 2, 300, seed=131); a = ramp(spec(1.6, 1, 400, seed=132), [(.2, (.09, .065, .045)), (.8, (.21, .155, .105))]); rg = .95 * np.ones((N, N))
    pal = np.array([(.40, .25, .12), (.32, .19, .10), (.50, .34, .17), (.27, .17, .10), (.44, .36, .21), (.36, .30, .14), (.23, .15, .10), (.55, .42, .24)])
    for k in range(3400):
        L = r.uniform(22, 52); w_ = L * r.uniform(.28, .5); t = r.random() * 6.283; cx, cy = r.random(2) * N; q = int(L * .6) + 2; Y, X = np.mgrid[-q:q + 1, -q:q + 1]; u = (X * np.cos(t) + Y * np.sin(t)) / (L / 2); v = (-X * np.sin(t) + Y * np.cos(t)) / (w_ / 2)
        prof = np.clip(1 - np.abs(u) ** 1.7, 0, 1) ** .8 * (1 + .12 * np.sin(u * 14)); m = (np.abs(v) < prof) & (np.abs(u) < 1); lvl = .25 + .55 * k / 3400; hh = lvl + .1 * np.abs(v) * r.uniform(-1, 1.4) + .05 * u * r.uniform(-1, 1); vein = np.minimum(np.abs(v), np.abs(((u * 5 + np.abs(v) * 1.6) % 1) - .5) * 1.4 + .05)
        iy, ix = (int(cy) + Y) % N, (int(cx) + X) % N; c = pal[r.integers(8)] * r.uniform(.6, 1.15); sh = (.8 + .25 * ss(0, .16, vein))
        h[iy[m], ix[m]] = hh[m]; a[iy[m], ix[m]] = c * sh[m][:, None]; rg[iy[m], ix[m]] = r.uniform(.6, .9)
    save("litter", a, h, rg, 3.4)
def M_soilgrass():
    b = spec(1.7, 1, 512, seed=140); g = spec(.6, 40, 512, .5, 1, 141); s = spec(2, 1, 12, seed=142); a = ramp(.5 * b + .5 * g, [(.2, (.10, .085, .045)), (.5, (.20, .185, .085)), (.8, (.33, .32, .15))]); a = mix(a, a * np.array([.8, 1.1, .7]), ss(.4, .6, s)); save("soilgrass", a, .5 + .5 * (g - .5) + .4 * (b - .5), .95, 3)
def M_stone():
    b = spec(1.9, 1, 512, seed=150); f = spec(.7, 40, 512, seed=151); p = ss(.68, .78, spec(.9, 16, 200, seed=152)); s = spec(2.2, 1, 24, seed=153); a = ramp(.6 * b + .4 * f, [(.2, (.41, .385, .34)), (.5, (.58, .55, .49)), (.85, (.71, .68, .62))]); a = mix(a, (.36, .345, .29), ss(.5, .72, s) * .55)
    save("stone", a * (1 - .4 * p)[..., None], .55 + .45 * (b - .5) + .15 * (f - .5) - .32 * p, .82 + .12 * f, 2.4)
def M_shingle():
    f1, _, i, rr = worley(170, 160); g = np.clip(1 - f1, 0, 1); b = spec(2, 1, 50, seed=161); a = ramp(rr[i] * .6 + b * .4, [(.1, (.12, .115, .11)), (.5, (.24, .225, .205)), (.9, (.40, .375, .34))]) * (.65 + .45 * g[..., None]); save("shingle", a, .3 + .4 * g + .3 * b, .93, 1.8)
def M_carpet():
    f1, _, i, rr = worley(150, 170); g = np.clip(1 - f1, 0, 1); b = spec(2.2, 1, 40, seed=171); st = ss(.52, .7, spec(2.3, 1, 14, seed=172)); a = np.repeat((.45 + .35 * g + .25 * (b - .5) + .12 * (rr[i] - .5))[..., None], 3, -1); a = mix(a, a * np.array([.55, .47, .36]), st * .8); save("carpet", a, .2 + .6 * g + .2 * b, .98, 2.2)
def M_fabric():
    n = 96; u = np.abs(np.sin(xx * n * np.pi)); v = np.abs(np.sin(yy * n * np.pi)); c = ((np.floor(xx * n) + np.floor(yy * n)) % 2); w = np.where(c > 0, u * (.6 + .4 * v), v * (.6 + .4 * u)); b = spec(2, 1, 60, seed=181); st = ss(.5, .7, spec(2.2, 1, 16, seed=182)); f = spec(.6, 60, 512, seed=183)
    a = np.repeat((.5 + .3 * w + .3 * (b - .5) + .15 * (f - .5))[..., None], 3, -1); a = mix(a, a * np.array([.6, .5, .38]), st * .75); save("fabric", a, .3 + .45 * w + .25 * b, .95, 1.1)
def tile(name, n, c, gc, grout=.035, chk=None, bev=.05, rough=.22, seed=190):
    r = np.random.default_rng(seed); x, y = xx * n, yy * n; ix, iy = np.floor(x).astype(int), np.floor(y).astype(int); e = np.minimum(np.minimum(x - ix, 1 - x + ix), np.minimum(y - iy, 1 - y + iy)); m = ss(grout, grout + bev, e); t = r.random((n, n))[iy, ix]; g = spec(1.6, 2, 300, seed=seed + 1); ck, i, rr = cracks(5, seed + 2, .012, 120); ck *= (r.random((n, n))[iy, ix] > .55)
    a = np.broadcast_to(np.array(c), (N, N, 3)) * (.9 + .16 * t + .1 * (g - .5))[..., None]
    if chk is not None: a = np.where((((ix + iy) % 2) > 0)[..., None], np.array(chk) * (.9 + .2 * t + .2 * (g - .5))[..., None], a)
    a = mix(np.array(gc), a, m); d = ss(.5, .75, spec(2, 1, 40, seed=seed + 5)); a = mix(a, a * np.array([.55, .47, .36]), d * .7); a = a * (1 - .7 * ck[..., None]); save(name, a, .2 + .6 * m + .04 * t - .3 * ck * m, rough + .5 * (1 - m) + .45 * d, 1.5)
def M_tile_wall(): tile("tile_wall", 8, (.70, .78, .74), (.40, .37, .31))
def M_tile_floor(): tile("tile_floor", 12, (.76, .74, .69), (.30, .27, .23), chk=(.25, .30, .30), seed=200)
def M_lino(): tile("lino", 6, (.70, .63, .50), (.40, .33, .24), .008, chk=(.60, .50, .37), bev=.015, rough=.4, seed=210)
def aged(a, seed):
    s = ss(.48, .8, spec(2.2, 1, 24, seed=seed)); f = spec(1, 20, 512, seed=seed + 1); a = mix(a, a * np.array([.80, .69, .5]), s); a = mix(a, a.mean(-1, keepdims=True) * np.array([1.05, .97, .8]), np.full((N, N), .3)); return a * (.92 + .16 * f[..., None])
def paperh(seed): f = spec(.7, 60, 512, seed=seed); b = spec(2, 2, 60, seed=seed + 1); return .55 + .1 * (f - .5) + .35 * (b - .5)
def M_wallpaper_living():       # faded burgundy/cream stripe with small damask medallions
    x = (xx * 8) % 1; s = ss(.48, .5, x) * (1 - ss(.98, 1.0, x)); a = mix((.75, .67, .52), (.50, .25, .20), s); ln = np.exp(-((x - .53) / .008) ** 2) + np.exp(-((x - .95) / .008) ** 2); a = mix(a, (.72, .58, .32), np.clip(ln, 0, 1) * .8)
    u = ((xx * 8 - .24) % 1 - .5) * 2; v = ((yy * 6 + .5 * (np.floor(xx * 8 - .24 + .5) % 2)) % 1 - .5) * 2.4; rr = np.hypot(u * 2.2, v); th = np.arctan2(v, u * 2.2); m = ss(.03, -.03, rr - .55 * (.72 + .28 * np.cos(th * 6)) * (1 + .3 * np.abs(np.sin(th)))) * ss(.1, .16, np.abs(rr - .28) + .1 * np.cos(th * 6)); a = mix(a, (.56, .36, .25), m * (1 - s) * .8); save("wallpaper_living", aged(a, 220), paperh(221), .8, 1.4)
def M_wallpaper_dining():       # sage with cream sprigs, 90s
    a = np.broadcast_to(np.array((.52, .57, .44)), (N, N, 3)).copy(); r = np.random.default_rng(5)
    for k in range(6):
        for j in range(6):
            cx, cy = (k + .5 * (j % 2) + .25) / 6, (j + .5) / 6
            for t in range(9):
                an = t / 9 * 6.283 + .3; rad = .036 if t % 2 else .025; px, py = cx + np.cos(an) * rad, cy + np.sin(an) * rad * 1.3; dx = (xx - px + .5) % 1 - .5; dy = (yy - py + .5) % 1 - .5; u = dx * np.cos(an) + dy * np.sin(an); v = -dx * np.sin(an) + dy * np.cos(an); a = mix(a, (.83, .79, .65) if t % 2 else (.35, .42, .30), ss(1.15, .85, np.hypot(u / .015, v / .006)))
            d = np.hypot((xx - cx + .5) % 1 - .5, (yy - cy + .5) % 1 - .5); a = mix(a, (.68, .42, .34), ss(.0125, .010, d))
    save("wallpaper_dining", aged(a, 230), paperh(231), .8, 1.4)
def M_wallpaper_kid():          # faded blue with stars and moons
    a = np.broadcast_to(np.array((.40, .50, .62)), (N, N, 3)).copy(); r = np.random.default_rng(8)
    for k in range(46):
        px, py = r.random(2); s = r.uniform(.014, .032); dx = (xx - px + .5) % 1 - .5; dy = (yy - py + .5) % 1 - .5; th = np.arctan2(dy, dx) + r.random(); rr = np.hypot(dx, dy); m = ss(s * 1.05, s * .92, rr / (.62 + .38 * np.abs(np.cos(th * 2.5)) ** 1.5)) if k % 5 else ss(s * 1.05, s * .95, rr) * ss(s * .8, s * .9, np.hypot(dx - s * .5, dy)); a = mix(a, (.85, .79, .52), m * .9)
    save("wallpaper_kid", aged(a, 240), paperh(241), .8, 1.4)
def M_bark():
    v = spec(1.3, 3, 300, 1.0, .16, 250); f1, f2, i, rr = worley(18, 251); r = np.abs(spec(1.6, 4, 120, 1, .14, 252) - .5) * 2; h = np.clip(.15 + ss(0, .35, r) * .6 + .35 * (v - .5), 0, 1); f = spec(.8, 30, 512, seed=253); a = ramp(h * .8 + f * .25, [(.1, (.10, .08, .065)), (.5, (.27, .225, .18)), (.95, (.44, .39, .33))]); a = mix(a, (.34, .39, .27), ss(.58, .72, spec(1.8, 2, 100, seed=254)) * .5); save("bark", a, h, .93, 3.6)
def M_lichen():                 # mineral scale / lichen crust
    f1, f2, i, rr = worley(14, 260); d = warp(f1, spec(1.5, 4, 200, seed=261), 60); m = ss(.62, .45, d) * (rr[i] > .35); g = spec(.8, 30, 512, seed=262); a = mix(ramp(g, [(.2, (.50, .48, .42)), (.8, (.70, .68, .61))]), ramp(rr[i], [(.3, (.70, .69, .58)), (.7, (.80, .78, .70)), (1, (.72, .60, .33))]), m * .9); save("lichen", a, .35 + .4 * m * (.6 + .6 * g), .88, 2.0)
def M_carpaint():
    b = spec(2, 1, 80, seed=270); ck, i, rr = cracks(30, 271, .06, 50); ck *= ss(.55, .7, spec(2, 1, 10, seed=272)); sc = ss(.78, .84, spec(.9, 6, 400, .05, 1, 273)); a = np.repeat((.82 + .1 * (b - .5) - .2 * ck + .06 * sc)[..., None], 3, -1); save("carpaint", a, .5 + .25 * (b - .5) + .12 * rr[i] - .25 * ck, .36 + .3 * b + .3 * ck, .5)
def M_noise():                  # four decorrelated fbm channels for blending, puddles, wind
    c = [spec(2.0, 2, 200, seed=280), spec(1.4, 6, 400, seed=281), spec(.8, 24, 512, seed=282), spec(2.6, 1, 12, seed=283)]
    Image.fromarray((np.stack([nd.zoom(q, .5, order=1, mode='grid-wrap', grid_mode=True) for q in c], -1) * 255).astype(np.uint8), "RGBA").save(f"{OUT}/noise.webp", lossless=True, exact=True)
def run(n): globals()[n](); return n
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); names = [n for n in list(globals()) if n.startswith("M_")]
    if len(sys.argv) > 1: names = ["M_" + a for a in sys.argv[1:]]
    with ProcessPoolExecutor(4) as ex: print(len(list(ex.map(run, names))), "sets")
