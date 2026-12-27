"""Decal textures: water stain, plaster crack web, moss film, mud/drag, leaf drift. Albedo with alpha."""
import numpy as np, os; from PIL import Image, ImageDraw, ImageFilter; from scipy import ndimage as nd; import random
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../assets/textures/"); N = 1024; rg = np.random.default_rng(3); r = random.Random(3)
def noise(b, s=0):
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(N), np.fft.fftfreq(N))); f[0, 0] = 1; n = np.fft.ifft2(np.fft.fft2(np.random.default_rng(s).normal(size=(N, N))) * f ** -b).real; return (n - n.mean()) / n.std()
y, x = np.mgrid[-1:1:N * 1j, -1:1:N * 1j]; R = np.hypot(x, y); ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
def save(n, rgb, a): Image.fromarray((np.dstack([np.clip(rgb, 0, 1), np.clip(a, 0, 1)]) * 255).astype(np.uint8), "RGBA").save(O + f"decal_{n}.webp", quality=88, exact=True)
C = lambda c, m: np.asarray(c)[None, None] * m[..., None]; edge = ss(1, .72, R)
a = 0
for i, (cx, cy, rr) in enumerate(((0, 0, .62), (.22, .16, .42), (-.25, .1, .34), (.05, -.3, .3))): d = np.hypot(x - cx, y - cy) + noise(1.7, i) * .055; a = np.maximum(a, ss(rr, rr - .07, d) * .32 + .75 * np.exp(-((d - rr + .02) / .016) ** 2) + .3 * np.exp(-((d - rr * .8) / .02) ** 2))
save("stain", C((.30, .19, .085), 1 + .15 * noise(1.2, 9)), a * edge * (.75 + .2 * noise(1.4, 8)))
im = Image.new("L", (N, N), 0); d = ImageDraw.Draw(im)
def crack(px, py, an, L, w):
    while L > 0 and 20 < px < N - 20 and 20 < py < N - 20:
        an += r.gauss(0, .34); q = r.uniform(6, 18); nx, ny = px + np.cos(an) * q, py + np.sin(an) * q; d.line([(px, py), (nx, ny)], fill=255, width=max(1, int(w))); px, py = nx, ny; L -= q; w *= .985
        if r.random() < .10 and w > 1.2: crack(px, py, an + r.choice((-1, 1)) * r.uniform(.5, 1.3), L * .6, w * .6)
for k in range(6): crack(N / 2 + r.uniform(-60, 60), N / 2 + r.uniform(-60, 60), k * 1.05 + r.uniform(-.3, .3), 520, 6)
k = np.asarray(im.filter(ImageFilter.GaussianBlur(.8)), float) / 255; h = np.asarray(im.filter(ImageFilter.GaussianBlur(9)), float) / 255
save("crack", C((.055, .045, .035), 1 + 0 * x), np.clip(k * .95 + h * .8, 0, 1) * edge)
v = ss(-1.0, -.9, y) * ss(1, .2, y); st = noise(1.3, 21); col = np.repeat(nd.gaussian_filter1d(rg.normal(size=N), 7)[None], N, 0); col = (col - col.mean()) / col.std(); st = nd.gaussian_filter(st, (70, 2)); st /= st.std()
save("leak", C((.13, .095, .05), 1 + .1 * noise(1, 5)), np.clip(ss(-.1, 1.6, col * .8 + st * .7 + (.35 - y) * .9) * v * ss(1, .75, abs(x)), 0, 1) * .85)
m = noise(1.6, 31); save("moss", C((.085, .115, .03), 1 + .28 * noise(.9, 32)) , ss(-.1, .5, m * .5 + noise(.8, 33) * .25 + .75 - R * 1.5) * edge * .95)
m = noise(1.7, 41); save("mud", C((.115, .085, .055), 1 + .2 * noise(1, 42)), ss(-.2, .9, m * .5 + noise(.9, 43) * .2 + .8 - R * 1.4) * edge * .85)
m = noise(1.6, 51); save("damp", C((.05, .045, .035), 1 + 0 * x), ss(-.2, .9, m * .5 + .8 - R * 1.3) * edge * .6)
