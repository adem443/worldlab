"""Original score + sound design, synthesised from scratch (nothing sampled, nothing to license)."""
import json
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
T = lambda d: np.arange(int(d * SR)) / SR


def bp(x, lo, hi, o=2):
    if lo and hi: return sosfilt(butter(o, [lo, hi], "band", fs=SR, output="sos"), x)
    return sosfilt(butter(o, lo or hi, "high" if lo else "low", fs=SR, output="sos"), x)


class Bus:
    def __init__(self, dur): self.b = np.zeros((int(dur * SR) + SR * 6, 2), np.float64)
    def add(self, x, t, g=1.0, pan=0.0):
        i = int(t * SR); k = 0
        if i < 0: k, i = -i, 0
        x = x[k:]; n = min(len(x), len(self.b) - i)
        if n <= 0: return
        x = x[:n] if x.ndim == 2 else np.stack([x[:n] * np.cos((pan + 1) * np.pi / 4), x[:n] * np.sin((pan + 1) * np.pi / 4)], 1) * 1.2
        self.b[i:i + n] += x * g


def piano(m, d=4.0, v=1.0):
    t = T(d); f = hz(m); y = sum(np.sin(2 * np.pi * f * k * np.sqrt(1 + 4e-4 * k * k) * t) * np.exp(-t * (.7 + .55 * k) * (f / 260) ** .5) / k ** (2.1 - .5 * v) for k in range(1, 9))
    return y * np.minimum(1, t / .006) * np.minimum(1, (d - t) / .1) * .3 * v + bp(np.random.default_rng(m).normal(size=len(t)), 200, 900) * np.exp(-t * 60) * .05 * v


def strings(ms, d, bright=1400, a=1.0, r=1.2, seed=0):
    t = T(d + r); g = np.random.default_rng(seed); out = np.zeros((len(t), 2))
    for m in ms:
        for k in range(5):
            f = hz(m) * 2 ** (g.normal(0, 7) / 1200); ph = np.cumsum(f * (1 + .0028 * np.sin(2 * np.pi * g.uniform(4.6, 5.6) * t + g.uniform(0, 6)))) / SR + g.random(); saw = 2 * (ph % 1) - 1; p = g.uniform(-.8, .8)
            out += np.stack([saw * np.cos((p + 1) * np.pi / 4), saw * np.sin((p + 1) * np.pi / 4)], 1)
    env = np.minimum(1, t / a) ** 1.3 * np.clip((d + r - t) / r, 0, 1) ** 1.5
    return np.stack([bp(out[:, c], None, bright) for c in (0, 1)], 1) * env[:, None] * .05 / len(ms) ** .5


def drum(f0=52, d=1.4, hit=.5, seed=0):
    t = T(d); ph = np.cumsum(f0 * (1 + 1.6 * np.exp(-t * 32))) / SR; n = np.random.default_rng(seed).normal(size=len(t))
    return np.sin(2 * np.pi * ph) * np.exp(-t * 3.6) + bp(n, 120, 900) * np.exp(-t * 26) * hit


def pluck(m, d=.9):
    t = T(d); f = hz(m); return (np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) * np.exp(-t * 8) + .12 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t * 14)) * np.exp(-t * 5.5) * np.minimum(1, t / .004)


def swell(d, seed=0, lo=300, hi=5000):
    t = T(d); n = np.random.default_rng(seed).normal(size=len(t)); u = t / d; return (bp(n, lo, hi) * u ** 3 + bp(n, None, 220) * u ** 2) * np.clip((d - t) / .04, 0, 1)


def bell(m, d=6):
    t = T(d); f = hz(m); return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * k) for r, a, k in ((.5, .5, .5), (1, 1, .7), (1.19, .5, 1), (1.56, .35, 1.4), (2, .5, 1.6), (2.74, .25, 2.6), (3.76, .15, 4))) * np.minimum(1, t / .003) * .3


# ------------------------------------------------------------------ environments
def noise_bed(d, seed): return np.random.default_rng(seed).normal(size=(int(d * SR), 2))
def fades(x, a=.5, r=.5):
    n = len(x); e = np.minimum(1, np.minimum(np.arange(n) / (a * SR), (n - np.arange(n)) / (r * SR))); return x * (e[:, None] if x.ndim == 2 else e)
def filt(x, lo, hi): return np.stack([bp(x[:, c], lo, hi) for c in (0, 1)], 1)
def sea(d, seed=1):
    t = T(d); m = .45 + .55 * np.sin(2 * np.pi * t / 4.7 + seed) ** 2; return fades(filt(noise_bed(d, seed), 120, 1500) * m[:, None]) * .5
def wind(d, seed=2, f=420):
    t = T(d); m = .5 + .3 * np.sin(2 * np.pi * t / 3.9) + .2 * np.sin(2 * np.pi * t / 1.7 + 1); return fades(filt(noise_bed(d, seed), 150, f) * m[:, None])
def fire(d, seed=3, rate=16):
    g = np.random.default_rng(seed); x = filt(noise_bed(d, seed), 80, 500) * .18
    for _ in range(int(d * rate)):
        i = int(g.uniform(0, d - .05) * SR); n = int(g.uniform(.002, .014) * SR); x[i:i + n] += (g.normal(size=n) * np.exp(-np.arange(n) / n * 5) * g.uniform(.2, 1.3))[:, None] * [g.uniform(.4, 1), g.uniform(.4, 1)]
    return fades(filt(x, 60, 7000))
def birds(d, seed=4, n=9):
    g = np.random.default_rng(seed); x = np.zeros((int(d * SR), 2))
    for _ in range(n):
        f, t0, p = g.uniform(2300, 4600), g.uniform(0, max(d - 1, .1)), g.uniform(.15, .85)
        for k in range(g.integers(2, 6)):
            t = T(g.uniform(.05, .11)); y = np.sin(2 * np.pi * np.cumsum(f * (1 + g.uniform(-.25, .25) * t / t[-1] + .03 * np.sin(2 * np.pi * 45 * t))) / SR) * np.sin(np.pi * t / t[-1]) ** 2; i = int((t0 + k * .14) * SR); m = max(0, min(len(y), len(x) - i)); x[i:i + m] += y[:m, None] * [p, 1 - p]
    return x * .12
def crickets(d, seed=5):
    t = T(d); y = sum(np.sin(2 * np.pi * f * t) * (np.sin(2 * np.pi * r * t + p) > .2) * (np.sin(2 * np.pi * .9 * t + p) > -.2) for f, r, p in ((4300, 31, 0), (4750, 27, 2), (3900, 24, 4))); return fades(np.stack([y, np.roll(y, 700)], 1) * .02)
def murmur(d, seed=6, n=26, f=(110, 260), loud=1.0):
    """Wordless crowd: formant-filtered buzzes."""
    g = np.random.default_rng(seed); t = T(d); x = np.zeros((len(t), 2))
    for _ in range(n):
        f0 = g.uniform(*f); s = np.interp(t, np.linspace(0, d, int(d * 4) + 2), g.uniform(.86, 1.2, int(d * 4) + 2)); b = 2 * ((np.cumsum(f0 * s) / SR) % 1) - 1; e = np.clip(np.interp(t, np.linspace(0, d, int(d * 5) + 2), g.uniform(-.6, 1, int(d * 5) + 2)), 0, 1)
        y = bp(b, *(lambda c: (c * .8, c * 1.25))(g.uniform(420, 800))) + .5 * bp(b, *(lambda c: (c * .85, c * 1.2))(g.uniform(1000, 2100))); p = g.uniform(.1, .9); x += (y * e)[:, None] * [p, 1 - p]
    return fades(x / n ** .5 * loud)


def reverb(x, d=2.8, seed=9, damp=4200):
    t = T(d); ir = np.random.default_rng(seed).normal(size=(len(t), 2)) * np.exp(-t * 6.9 / d)[:, None]; ir = filt(ir, 180, damp); ir /= np.sqrt((ir ** 2).sum(0)); return np.stack([fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1)


# ------------------------------------------------------------------ pilot score: cues follow the shot timeline
def pilot(tl, lines):
    S = {s["id"]: (s["start"], s["end"] - s["start"]) for s in tl["shots"]}; D = tl["duration"]; mu, fx = Bus(D), Bus(D); L = lambda k: next(l["start"] for l in lines if k in l["text"])
    # 1-2 warmth, wonder
    t, d = S["s1"]; fx.add(fire(d + .6), t, .55); fx.add(murmur(d + .6, 6, 24), t, .16); fx.add(sea(d + 1), t, .20); fx.add(birds(d, 4, 6), t, .5)
    for i, (dt, m) in enumerate(((0, 62), (.0, 50), (1.25, 69), (1.9, 66), (2.55, 74), (3.2, 73), (3.85, 69))): mu.add(piano(m, 5, .8), t + .05 + dt, .5, (-.2, .1, .25)[i % 3])
    mu.add(strings([50, 57, 62, 66], d, 900, 2.2), t, .9); fx.add(swell(1.5, 1), t + d - 1.5, .10)
    t, d = S["s2"]; mu.add(strings([43, 55, 62, 67, 71], d * .5, 1700, .5), t, 1.15); mu.add(strings([45, 57, 61, 64, 69, 76], d * .5, 2000, .4), t + d * .5, 1.15); mu.add(drum(48, 2), t, .55); fx.add(sea(d + 1, 7), t, .32); fx.add(wind(d + .6), t, .22)
    for i, m in enumerate((67, 71, 74, 79, 78, 74, 76, 81)): mu.add(piano(m, 3, .8), t + i * d / 8, .36, (-1) ** i * .3)
    # 3 growth: ostinato
    t, d = S["s3"]; b = d / 16
    for i in range(16): c = [50, 57, 62, 66, 69, 66, 62, 57] if i < 8 else [47, 54, 59, 62, 66, 62, 59, 54]; mu.add(pluck(c[i % 8] + 12), t + i * b, .26, (-1) ** i * .4); mu.add(drum(60, .5, .9, i), t + i * b, .20 if i % 4 else .42)
    mu.add(strings([50, 57, 62, 66], d / 2, 1500, .4), t, .8); mu.add(strings([47, 54, 59, 62], d / 2, 1500, .4), t + d / 2, .8); fx.add(birds(d, 9, 9), t, .4); fx.add(wind(d), t, .15); fx.add(swell(1.1, 5), t + d - 1.1, .18)
    for i in range(6): fx.add(bp(np.random.default_rng(i).normal(size=int(.09 * SR)), 500, 2600) * np.exp(-T(.09) * 60), t + .5 + i * .68, .5, (-1) ** i * .5)      # axes
    # 4 war
    t, d = S["s4"]; mu.add(drum(40, 2.6, .4), t, 1.2); mu.add(strings([38, 45, 50, 53], d - .6, 700, .8), t, 1.2); mu.add(strings([62, 63], d - 1.2, 1500, 3.2, .3, 4), t + .4, .55); fx.add(crickets(d * .55), t, .7); fx.add(fire(d, 13, 20), t, .5); fx.add(wind(d, 8, 300), t, .35)
    for k, g in (("Not over food", .75), ("Over wood", 1.25)): mu.add(drum(42, 2.2, .7), L(k) - .06, g)
    q = np.cumsum(np.r_[0, np.linspace(.42, .17, 11)]); q = q[q < d * .34]
    for i, x in enumerate(q): mu.add(drum(56, .6, 1, i), t + d * .66 + x, .30 + .05 * i, (-1) ** i * .3)
    fx.add(murmur(d * .36, 16, 34, (120, 330), 1.6), t + d * .66, .55); fx.add(swell(1.3, 3), t + d - 1.3, .35)
    # 5 forest
    t, d = S["s5"]; b = d / 12; mu.add(drum(38, 3, .5), t, 1.3)
    for i in range(12): mu.add(pluck([50, 53, 57, 58][i % 4] + 12), t + i * b, .22, (-1) ** i * .5); mu.add(strings([38 if i < 6 else 34], b * .5, 900, .02, .1, i), t + i * b, 1.0)
    mu.add(strings([50, 53, 57, 65], d / 2, 1600, .5), t, .85); mu.add(strings([46, 53, 58, 65], d / 2, 1900, .5), t + d / 2, .9); fx.add(fire(d * .5, 23, 30), t + d * .5, .8); fx.add(wind(d + .5, 9), t, .3)
    # 6 plague
    t, d = S["s6"]; mu.add(bell(50), t + .05, .75); mu.add(bell(50), t + d * .52, .5); mu.add(strings([46, 53, 57, 61], d, 650, 1.8), t, .9); fx.add(wind(d + .4, 11, 380), t, .5); fx.add(sea(d, 12), t, .2)
    for i, m in enumerate((69, 65, 64, 57)): mu.add(piano(m, 4, .5), t + .9 + i * 1.15, .42, .2)
    # 7 dawn, unresolved
    t, d = S["s7"]; w = L("And war came"); fx.add(birds(w - t, 31, 8), t, .4); fx.add(sea(d, 14), t, .25); fx.add(wind(d, 15), t, .2); mu.add(strings([43, 50, 59, 62], (w - t) / 2, 1200, 1.0), t, 1.0); mu.add(strings([45, 52, 61, 64, 69], (w - t) / 2, 1700, .8), t + (w - t) / 2, 1.05)
    for i, m in enumerate((74, 71, 67, 69, 73, 76)): mu.add(piano(m, 4, .7), t + .2 + i * (w - t) / 6, .40, (-1) ** i * .25)
    fx.add(swell(1.2, 8), w - 1.25, .25); mu.add(drum(36, 4, .6), w - .05, 1.5); mu.add(strings([38, 45, 50, 53, 57], D - w - 1.0, 1100, .15, 1.4), w, 1.3); mu.add(piano(50, 6), w, .6); mu.add(piano(81, 6, .6), w + 1.45, .35); mu.add(drum(34, 3, .3), D - 1.5, 1.1)
    return mu, fx


# ------------------------------------------------------------------ long form: one musical block per scene, harmony by mood
MOOD = dict(  # chord roots/shapes (midi), layers, seconds per chord
    calm=([(50, 57, 62, 66), (47, 54, 62, 66), (43, 55, 59, 62), (45, 57, 61, 64)], "pad piano", 4.6), hope=([(43, 55, 59, 62), (50, 57, 62, 66), (52, 59, 64, 67), (48, 55, 60, 64)], "pad piano pluck", 4.0),
    wonder=([(43, 55, 62, 67, 71), (50, 57, 62, 66, 69), (48, 55, 60, 64, 67), (45, 57, 61, 64, 69)], "pad piano low", 4.4), tense=([(38, 50, 53, 57), (46, 53, 58, 62), (43, 50, 55, 58), (45, 52, 57, 61)], "pad pluck pulse", 3.8),
    sad=([(46, 53, 57, 62), (41, 53, 57, 60), (43, 50, 58, 62), (45, 52, 57, 60)], "pad piano bell", 5.2), dread=([(38, 45, 50, 53), (39, 46, 51, 55), (38, 45, 50, 53), (36, 43, 48, 51)], "pad low pulse trem", 3.6))


def ambience(k, d, s):
    return dict(village=lambda: [(birds(d, s, max(3, int(d))), .4), (murmur(d, s, 14), .10), (wind(d, s), .12)], forest=lambda: [(birds(d, s, max(4, int(d * 1.3))), .5), (wind(d, s), .2)], beach=lambda: [(sea(d, s), .35), (murmur(d, s, 14), .10), (birds(d, s, 4), .3)],
                night=lambda: [(crickets(d, s), .7), (fire(d, s, 12), .4), (wind(d, s, 300), .2)], axes=lambda: [(wind(d, s), .2), (birds(d, s, 3), .3), (chops(d, s), .5)], wind=lambda: [(wind(d, s), .4), (sea(d, s), .14)], walk=lambda: [(steps(d, s), .45), (birds(d, s, 6), .35), (wind(d, s), .2)],
                fire=lambda: [(fire(d, s, 22), .7), (wind(d, s, 300), .3), (murmur(d, s, 30, (110, 300), 1.3), .16)], morning=lambda: [(birds(d, s, int(d * 1.6)), .55), (wind(d, s), .22)], build=lambda: [(chops(d, s, 900, 4200), .4), (murmur(d, s, 14), .12), (birds(d, s, 5), .3)],
                storm=lambda: [(filt(fades(noise_bed(d, s)), 900, 9000), .16), (wind(d, s, 700), .9), (sea(d, s), .8), (thunder(d, s), 1.0)], crowd=lambda: [(murmur(d, s, 40), .34), (birds(d, s, 4), .2)], birds=lambda: [(birds(d, s, int(d * 1.4)), .5), (sea(d, s), .2)],
                harbour=lambda: [(sea(d, s), .5), (murmur(d, s, 24), .2), (birds(d, s, 8), .4)], room=lambda: [(wind(d, s, 260), .35), (birds(d, s, 2), .2)], forge=lambda: [(fire(d, s, 30), .8), (anvil(d, s), .30)], sea=lambda: [(sea(d, s), .3), (wind(d, s, 300), .3)])[k]()


def hits(d, seed, f, gap):
    g = np.random.default_rng(seed); x = np.zeros((int(d * SR), 2)); t = .5
    while t < d - .6: y = f(g); i = int(t * SR); n = min(len(y), len(x) - i); p = g.uniform(.2, .8); x[i:i + n] += y[:n, None] * [p, 1 - p]; t += g.uniform(*gap)
    return x
def chops(d, s, lo=500, hi=2600): return hits(d, s, lambda g: bp(g.normal(size=int(.12 * SR)), lo, hi) * np.exp(-T(.12) * 55) * g.uniform(.5, 1), (.45, .9))
def steps(d, s): return hits(d, s, lambda g: bp(g.normal(size=int(.08 * SR)), 200, 1100) * np.exp(-T(.08) * 60) * g.uniform(.3, .7), (.09, .2))
def anvil(d, s): return hits(d, s, lambda g: sum(np.sin(2 * np.pi * f * T(.9)) * np.exp(-T(.9) * k) for f, k in ((1870, 6), (2930, 8), (4410, 11))) * .3, (.9, 1.3))
def thunder(d, s): return hits(max(d, 2), s, lambda g: bp(np.cumsum(g.normal(size=int(3 * SR))) * .02, 30, 160) * np.exp(-T(3) * 1.3) * np.minimum(1, T(3) / .05), (3, 5))[:int(d * SR)]


def bed(tl, spec, seen, fx):
    """Environment made from what each shot shows (seen.py): a sound starts and stops with the picture that carries it."""
    S = []
    for sh, sp in zip(tl["shots"], spec["shots"]):
        v = seen[sh["id"]]; look, air, amb = v["look"], v["aerial"], sp["amb"]; day = look in ("day", "gold", "dawn", "mist", "grey"); beach = v["mode"] == "beach"; n = v["people"]
        S.append(dict(wind=.34 if air else .16, sea=.30 if air or look is None else .34 if beach else 0, crickets=0 if look != "night" else .30 if air else .62, birds=0 if not day or look == "grey" else .14 if air else .40, fire=.75 * v["fire"], murmur=0 if n < 4 else min(.34, .05 + .011 * n),
                      chops=.5 if v["chop"] else 0, anvil=.3 if amb == "forge" else 0, storm=1.0 if amb == "storm" else 0))
    make = dict(wind=lambda d, s: wind(d, s), sea=lambda d, s: sea(d, s), crickets=lambda d, s: crickets(d, s), birds=lambda d, s: birds(d, s, max(3, int(d))), fire=lambda d, s: fire(d, s, 20), murmur=lambda d, s: murmur(d, s, 26), chops=lambda d, s: chops(d, s), anvil=lambda d, s: anvil(d, s),
                storm=lambda d, s: .16 * filt(fades(noise_bed(d, s)), 900, 9000) + .9 * wind(d, s, 700) + .8 * sea(d, s) + thunder(d, s))
    for q, (k, f) in enumerate(make.items()):
        fade = .30 if k in ("wind", "sea", "birds", "crickets") else .10; i = 0                       # the air crossfades, a thing that is seen goes with its picture
        while i < len(S):
            if not S[i][k]: i += 1; continue
            j = i
            while j + 1 < len(S) and S[j + 1][k]: j += 1
            a, e = tl["shots"][i]["start"], tl["shots"][j]["end"]; x = f(e - a + 1.2, 40 + 50 * q + i); t = np.arange(len(x)) / SR + a - .6; p, g = [a - fade / 2, a + fade / 2], [0, S[i][k]]
            for m in range(i, j): c = tl["shots"][m + 1]["start"]; p += [c - fade / 2, c + fade / 2]; g += [S[m][k], S[m + 1][k]]
            y = x * np.interp(t, p + [e - fade / 2, e + fade / 2], g + [S[j][k], 0])[:, None]; n0 = max(0, int(round((.6 - a) * SR))); fx.add(y[n0:], max(a - .6, 0), .8); i = j + 1


def long(tl, lines, spec, seen=None):
    """Cold open keeps its hand-made cue; then every scene gets a block that follows its own length and mood."""
    n0 = next(i for i, s in enumerate(spec["shots"]) if s["mood"] != "open"); T0 = tl["shots"][n0]["start"]; mu, fx = Bus(tl["duration"]), Bus(tl["duration"])
    B = []
    if n0: a, b = pilot(dict(shots=tl["shots"][:n0], duration=T0), lines); mu.b[:len(a.b)] += a.b; fx.b[:len(b.b)] += b.b * .9
    for sh, sp in zip(tl["shots"][n0:], spec["shots"][n0:]):
        k = sh["id"][:3]
        if B and B[-1][0] == k: B[-1][2] = sh["end"]
        else: B.append([k, sh["start"], sh["end"], sp["mood"], sp["amb"]])
    if seen is not None: bed(tl, spec, seen, fx)
    kept = 0
    for q, (k, t, e, mood, amb) in enumerate(B):
        d = e - t; P, lay, bar = MOOD[mood]; kept = kept + 1 if q and B[q - 1][3] == mood else 0; n = max(1, round(d / bar)); c = d / n; nxt = B[q + 1][3] if q + 1 < len(B) else None; key = (0, 0, 2, -3, 0, 5, 2, -2)[q * 8 // len(B)]
        if seen is None:
            for x, g in ambience(amb, d + .5, 40 + q): fx.add(x, max(t - .15, 0), g * .8)
        for i in range(n):
            ch = [m + key for m in P[(i + kept * n) % 4]]; u = t + i * c
            mu.add(strings(ch, c, dict(dread=800, sad=800, tense=1100, calm=1200, hope=1600, wonder=2000)[mood], .9 if i else 1.2, 1.3, q * 9 + i), u, .85)
            if "low" in lay: mu.add(drum(42, 2.4, .35, i), u, .7 if i % 2 == 0 else .4)
            if "bell" in lay and i % 2 == 0: mu.add(bell(ch[1] + 12, 5), u + .1, .28)
            if "piano" in lay:
                r = np.random.default_rng(q * 31 + i); m = [ch[-1] + 12, ch[-2] + 12, ch[1] + 12, ch[-1] + 12, ch[-3] + 24 if len(ch) > 3 else ch[-1]]
                for j in range(4 if mood != "sad" else 3): mu.add(piano(m[(j + int(r.integers(2))) % 5], 3.2, .6), u + j * c / (4 if mood != "sad" else 3) + .03, .34, (-1) ** j * .3)
            if "pluck" in lay:
                w = round(c / .42)
                for j in range(w): mu.add(pluck(ch[(0, 2, 1, 3)[j % 4] % len(ch)] + 12, .7), u + j * c / w, .13 if mood == "hope" else .17, (-1) ** j * .45)
            if "pulse" in lay:
                w = round(c / .84)
                for j in range(w): mu.add(drum(56, .6, .6, j), u + j * c / w, .28 if mood == "tense" else .42, (-1) ** j * .2)
            if "trem" in lay: mu.add(strings([ch[2] + 12, ch[2] + 13], c, 1500, .6, .4, i), u, .30)
        if nxt == "dread" and mood != "dread": fx.add(swell(1.6, q), e - 1.6, .35)
        elif nxt in ("wonder", "hope") and mood in ("sad", "dread"): fx.add(swell(1.2, q, 800, 7000), e - 1.2, .14)
        if mood == "dread" and (q == 0 or B[q - 1][3] != "dread"): mu.add(drum(36, 3.2, .6), t, 1.3)
    e = tl["duration"]; mu.add(drum(34, 4, .5), e - 2.9, 1.4); mu.add(strings([38, 45, 50, 53, 57], 1.2, 900, .1, 1.5), e - 2.9, 1.1)
    # level each half minute so quiet and loud moods stay within a few dB of each other
    w = int(20 * SR); r = np.array([np.sqrt((mu.b[i:i + w] ** 2).mean() + 1e-9) for i in range(0, len(mu.b), w // 2)]); g = (np.median(r) / np.maximum(r, np.median(r) * .3)) ** .5; mu.b *= np.interp(np.arange(len(mu.b)), np.arange(len(r)) * (w // 2) + w // 4, g)[:, None]; return mu, fx


def mix(audio: Path, spec=None, seen=None):
    cue = (lambda tl, L: long(tl, L, spec, seen)) if (spec or {}).get("score") == "long" else pilot
    tl = json.loads((audio / "timeline.json").read_text()); v, _ = sf.read(audio / "voice.wav"); mu, fx = cue(tl, tl["lines"]); n = int(tl["duration"] * SR)
    m = mu.b + .32 * reverb(mu.b); e = fx.b + .12 * reverb(fx.b, 1.6, 10); m, e = m[:n], e[:n]; v = np.pad(v, (0, max(0, n - len(v))))[:n]
    v = bp(v, 75, None); v = v + .22 * bp(v, 2600, 6500, 1); env = np.sqrt(np.maximum(fftconvolve(v ** 2, np.ones(2400) / 2400, "same"), 0)); v = v * (np.maximum(env, 1e-4) / .11).clip(.3, 4) ** -.28
    on = fftconvolve((env > .012).astype(float), np.hanning(int(.45 * SR)) / np.hanning(int(.45 * SR)).sum(), "same").clip(0, 1); duck = 1 - .52 * on      # music breathes around the voice
    m *= .115 / (np.sqrt((m ** 2).mean()) + 1e-9); e *= .030 / (np.sqrt((e ** 2).mean()) + 1e-9)
    y = np.stack([v, v], 1) * 1.05 + .035 * reverb(np.stack([v, v], 1), 1.1, 12)[:n] + (m * .62 + e) * duck[:, None]; k = int(.7 * SR); y[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5; y = np.tanh(y * 1.1) / 1.1
    sf.write(audio / "mix_raw.wav", y, SR); return tl
