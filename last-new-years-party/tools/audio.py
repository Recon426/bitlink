"""Original synthesized sound set (no samples used), written as mono Ogg Vorbis."""
import numpy as np, subprocess, os, sys
from scipy import signal as sg
from concurrent.futures import ProcessPoolExecutor
SR = 44100; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../audio")
def rng(n): return np.random.default_rng(abs(hash(n)) % 2**32 if False else sum(ord(c) * 131 ** i for i, c in enumerate(n)) % 2**32)
def noise(r, n, beta=0): f = np.fft.rfftfreq(n, 1 / SR); f[0] = 1; s = np.fft.rfft(r.standard_normal(n)) * f ** (-beta / 2); x = np.fft.irfft(s, n); return x / np.abs(x).max()
def bp(x, lo, hi, o=2): return sg.sosfilt(sg.butter(o, [lo, min(hi, SR * .49)], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sg.sosfilt(sg.butter(o, f, 'low', fs=SR, output='sos'), x)
def slow(r, n, rate, loop=True):                                   # periodic control curve 0..1
    k = max(2, int(n / SR * rate)); p = r.random(k); x = np.linspace(0, k, n, endpoint=False); i = x.astype(int); f = x - i; f = f * f * (3 - 2 * f); return p[i % k] * (1 - f) + p[(i + 1) % k] * f
def loop(x, fade=1.0): k = int(fade * SR); w = np.linspace(0, 1, k); y = x[k:].copy(); y[-k:] = y[-k:] * np.sqrt(1 - w) + x[:k] * np.sqrt(w); return y
def add(y, x, at): e = min(len(y), at + len(x)); y[at:e] += x[:max(0, e - at)]
def env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-np.maximum(0, t - a) / d)
def save(name, x, peak=.8):
    x = x / np.abs(x).max() * peak; p = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libvorbis", "-q:a", "5", f"{OUT}/{name}.ogg"], input=x.astype(np.float32).tobytes()); assert p.returncode == 0
def bubble(r, f, d): n = int(d * 5 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * (f * t + f * r.uniform(.3, 2.2) * t * t)) * np.exp(-t / d) * np.minimum(1, t / .0008)
def S_fountain():
    r = rng("fountain"); n = 13 * SR; y = bp(noise(r, n, .6), 350, 7500) * .20 * (.8 + .4 * slow(r, n, 6)) + bp(noise(r, n, 1), 120, 700) * .20
    for _ in range(5200): add(y, bubble(r, np.exp(r.uniform(np.log(380), np.log(3600))), r.uniform(.004, .022)) * r.random() ** 2.2 * .55, r.integers(0, n))
    save("fountain", loop(y), .7)
def S_wind():
    r = rng("wind"); n = 25 * SR; y = np.zeros(n); w = noise(r, n, .8)
    for lo, hi, g, k in ((60, 240, 1, .25), (200, 620, .7, .4), (500, 1500, .28, .6)): y += bp(w, lo, hi) * g * (.25 + .9 * slow(r, n, k) ** 2)
    save("wind", loop(y, 2), .6)
def S_leaves():
    r = rng("leaves"); n = 19 * SR; y = bp(noise(r, n, .1), 1800, 11000) * (.06 + .8 * slow(r, n, .5) ** 2.5) * (.55 + .45 * slow(r, n, 9)); 
    for _ in range(2600): m = r.integers(200, 1400); add(y, r.standard_normal(m) * np.exp(-np.arange(m) / (m * .22)) * r.random() ** 3 * .5, r.integers(0, n))
    save("leaves", loop(bp(y, 1200, 11000), 2), .5)
def S_crickets():
    r = rng("crickets"); n = 17 * SR; y = np.zeros(n)
    for c in range(5):
        f = r.uniform(3900, 5200); per = r.uniform(.55, 1.05); g = r.uniform(.2, 1); t0 = r.random()
        while t0 < 17:
            for q in range(3): m = int(.024 * SR); t = np.arange(m) / SR; add(y, np.sin(2 * np.pi * f * t) * np.sin(np.pi * t / .024) ** 2 * g, int((t0 + q * .036) * SR))
            t0 += per * r.uniform(.94, 1.06)
    save("crickets", loop(y + noise(r, n) * .002, .5), .35)
def S_flies():
    r = rng("flies"); n = 11 * SR; t = np.arange(n) / SR; f = 185 + 26 * slow(r, n, 1.6) + 9 * slow(r, n, 9); ph = 2 * np.pi * np.cumsum(f) / SR; y = sum(np.sin(ph * k) / k ** .8 for k in range(1, 9)) * slow(r, n, .9) ** 3; save("flies", loop(bp(y, 150, 4000), .8), .4)
def S_room():
    r = rng("room"); n = 21 * SR; t = np.arange(n) / SR; y = lp(noise(r, n, 1.7), 260) * 1.0 + bp(noise(r, n, 1), 300, 900) * .05 * slow(r, n, .4); y += .035 * np.sin(2 * np.pi * 48 * t) * slow(r, n, .3)
    for _ in range(16): m = int(.05 * SR); add(y, bp(r.standard_normal(m), 700, 3500) * env(m, .001, .006) * r.random() * .10, r.integers(0, n))
    save("room", loop(y, 2), .5)
def S_birds():
    for i in range(6):
        r = rng("bird%d" % i); n = int(2.6 * SR); y = np.zeros(n); t0 = .05
        if i == 4:                                                 # mourning dove
            for (d, f0, f1) in ((.35, 480, 620), (.55, 560, 500), (.5, 500, 480), (.5, 500, 480)): m = int(d * SR); t = np.arange(m) / m; f = f0 + (f1 - f0) * np.sin(t * np.pi * .5); add(y, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t) ** .8 + 0, int(t0 * SR)); t0 += d + .12
        elif i == 5:                                               # distant crow
            for _ in range(3): m = int(.32 * SR); t = np.arange(m) / SR; f = 560 + 90 * np.sin(np.pi * t / .32); ph = 2 * np.pi * np.cumsum(f) / SR; x = sum(np.sin(ph * k + k) / k ** .5 for k in range(1, 9)); add(y, bp(x * (1 + .6 * r.standard_normal(m)), 700, 3200) * np.sin(np.pi * t / .32) ** .6 * .3, int(t0 * SR)); t0 += .62
        else:
            base = r.uniform(2600, 4600); motif = [(r.uniform(.05, .16), r.uniform(-.35, .35), r.uniform(.8, 1.25), r.uniform(.02, .09)) for _ in range(r.integers(3, 6))]
            for rep in range(2):
                for (d, sw, k, gap) in motif: m = int(d * SR); t = np.arange(m) / m; f = base * k * (1 + sw * (t - .5) + .03 * np.sin(t * d * 2 * np.pi * r.uniform(18, 45))); add(y, (np.sin(2 * np.pi * np.cumsum(f) / SR) + .12 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * np.sin(np.pi * t) ** .7 * r.uniform(.5, 1), int(t0 * SR)); t0 += d + gap
                t0 += .22
        tail = r.standard_normal(int(.5 * SR)) * np.exp(-np.arange(int(.5 * SR)) / (.13 * SR)); y = y + sg.fftconvolve(y, tail)[:n] * .012; save(f"bird_{i}", y, .5)
def S_creaks():
    for i in range(5):                                             # stick-slip pulses through wooden resonances
        r = rng("creak%d" % i); d = r.uniform(.6, 1.7); n = int(d * SR); x = np.zeros(n); t = 0.; f0 = r.uniform(26, 60)
        while t < d - .05: u = t / d; x[int(t * SR)] = (.4 + .6 * r.random()) * np.sin(np.pi * u) ** .7; t += 1 / (f0 * (1 + 1.4 * np.sin(np.pi * u * r.uniform(.9, 1.1))) * r.uniform(.9, 1.1))
        y = np.zeros(n)
        for _ in range(7): f = np.exp(r.uniform(np.log(260), np.log(2600))); q = r.uniform(12, 32); b, a = sg.iirpeak(f, q, fs=SR); y += sg.lfilter(b, a, x) * r.uniform(.4, 1)
        save(f"creak_{i}", np.r_[y, np.zeros(2000)] + lp(np.r_[x, np.zeros(2000)], 400) * .15, .6)
def S_misc():
    r = rng("misc"); n = int(.7 * SR); y = np.zeros(n)
    for at, g in ((0, 1), (.11, .45), (.17, .2)): m = n - int(at * SR); y[int(at * SR):] += (bp(r.standard_normal(m), 180, 2400) * env(m, .001, .028) + sum(np.sin(2 * np.pi * f * np.arange(m) / SR) * env(m, .001, d) * a for f, d, a in ((172, .09, .9), (311, .06, .6), (655, .03, .4)))) * g
    save("shutter", y, .8); n = int(.09 * SR); y = np.zeros(n); add(y, bp(r.standard_normal(700), 1800, 8000) * env(700, .0004, .002), 0); add(y, bp(r.standard_normal(700), 1200, 6000) * env(700, .0004, .003) * .7, int(.035 * SR)); save("click", y, .5)
    n = int(.6 * SR); save("drip", sum(np.r_[np.zeros(int(a * SR)), bubble(r, f, .02), np.zeros(n)][:n] * g for a, f, g in ((0, 900, 1), (.09, 1500, .4))), .5)
def S_steps():
    P = {"wood": (90, 900, .045, 1.0, .10), "carpet": (60, 420, .05, .8, .02), "tile": (200, 3200, .018, .6, .2), "concrete": (150, 2600, .022, .6, .5), "metal": (240, 4200, .04, .5, .2)}
    for s in ("wood", "carpet", "tile", "concrete", "metal", "grass", "leaves", "glass"):
        for i in range(4):
            r = rng(s + str(i)); n = int(.42 * SR); y = np.zeros(n)
            if s in P:
                lo, hi, d, thump, grit = P[s]
                for at, g in ((0, 1), (r.uniform(.07, .11), .55)): m = n - int(at * SR); t = np.arange(m) / SR; y[int(at * SR):] += g * (bp(r.standard_normal(m), lo, hi) * env(m, .0015, d) + thump * np.sin(2 * np.pi * r.uniform(72, 105) * t) * env(m, .002, .035)); 
                for _ in range(int(60 * grit)): m = 300; add(y, bp(r.standard_normal(m), 1500, 9000) * env(m, .0003, .0015) * r.random() * .4, r.integers(0, int(.2 * SR)))
                if s == "wood" and i % 2: k = int(.2 * SR); x = np.zeros(k); x[::int(SR / r.uniform(60, 110))] = 1; b, a = sg.iirpeak(r.uniform(500, 1200), 18, fs=SR); add(y, sg.lfilter(b, a, x) * np.sin(np.linspace(0, np.pi, k)) * 1.6, int(.05 * SR))
            else:
                lo, hi, c, tail = {"grass": (900, 6500, 90, .16), "leaves": (1500, 10000, 190, .24), "glass": (3000, 14000, 46, .2)}[s]; y += lp(bp(r.standard_normal(n), 70, 500), 500) * env(n, .003, .04) * .6
                for _ in range(c):
                    at = int(abs(r.normal(0, tail * .5)) * SR)
                    if s == "glass": m = int(.05 * SR); t = np.arange(m) / SR; x = np.sin(2 * np.pi * r.uniform(3200, 9500) * t) * np.exp(-t / r.uniform(.003, .014)) * r.random()
                    else: m = r.integers(150, 900); x = r.standard_normal(m) * np.exp(-np.arange(m) / (m * .25)) * r.random() ** 2
                    add(y, x, at)
                y = bp(y, 80, hi) if s != "glass" else y
                y[-2000:] *= np.linspace(1, 0, 2000)
            save(f"step_{s}_{i}", y, .7)
def run(n): globals()[n]()
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with ProcessPoolExecutor(4) as ex: list(ex.map(run, [n for n in list(globals()) if n.startswith("S_")]))
