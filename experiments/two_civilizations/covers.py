"""Covers of episode 2, two peoples on one island: three separate worlds, none of them taken from the video."""
import math
import numpy as np
from worldlab.cover import kit as T, land as G, shoot as S
from worldlab.render import core as C

RED = dict(roof=["9a3b26", "a8482c", "86301f", "b25a34"], wall=["dcc9a4", "cdb488", "e6d8b8"], timber=True); BLUE = dict(roof=["2c5f8a", "356f9c", "254f76", "4481a6"], wall=["d6dadb", "bcc5c9", "e6e8e6"], steep=.95); PLUM = dict(roof=["6b3f78", "7b4a86", "5a3468"], wall=["dcd2c8", "cfc2b6"], steep=.8)


def a():
    """Two capitals on two bays of one island, a mountain between them."""
    n = 1200; size = 64; L = G.Land(np.zeros((n, n)), size, 4096); X, Y = L.xy(n); pk = G.peaks(n, 70, 8, 300000); q = np.hypot(X / 1.42, Y / .86) / 13.6 + .30 * G.fbm(n, 71, 4, 7, .55) + .28 * np.exp(-(X ** 2 / 9 + (Y + 13) ** 2 / 18)); m = 1 - G.ss(.35, 1.06, q); rg = np.exp(-((X + 1.0 * np.sin(Y * .35)) ** 2 / 13)) * np.exp(-((Y - 2) ** 2 / 90)); H0 = m * 1.9 + 13 * rg * (.2 + .9 * pk) * G.ss(.05, .5, m) - .55; k = n / size; e, _ = G.erode(H0 * k, 200000, 50, 2); L.H = e / k; L.H = np.where(L.H < 0, L.H * 1.6, L.H)
    ts = [G.Town(-11.2, -1.5, 5.6, 1, hole=1.1, rays=9), G.Town(11.2, -1.5, 5.6, 2, hole=1.1, rays=8)]; G.level(L, ts, .25); sl = L.slope(); H, ST = G.place(L, ts, lambda x, y: (L.z(x, y) > .17) & (L.z(x, y, sl) < .7), gap=.18); L.ground(seed=9, snow=6.2, grass=("4f6b2e", "6f8238", "3a5426")); G.streets(L, ST, H); L.build(); G.sea(L)
    G.homes(L, H, dict(list=[RED, BLUE], pick=lambda x, y, k, r: k)); [setattr(C.obj(T.cathedral(roof=rf), "c", (t.x, t.y, float(L.z(t.x, t.y)[0]))), "rotation_euler", (0, 0, ro)) for t, rf, ro in ((ts[0], "roof:86301f", .9), (ts[1], "roof:254f76", 2.2))]; f = G.free(H, .32, 64); z = L.z; nn = G.fbm(400, 5, 10, 4); G.woods(L, lambda x, y: (z(x, y) > .25) * f(x, y) * (z(x, y, sl) < 1.0) * (z(x, y) < 6) * G.ss(-.5, -.1, z(x, y, nn)) * .95, 120000, 3, high=1.9)
    S.sun(33, 212, 5.4, "ffdcae", .9, zenith="2f6ec4", horizon="e8dcc8"); S.lens((0, -36, 23), (0, .6, 1.6), 40)
    def done(A, d, z): A = S.fog(A, d, z, "b9ccd8", 42, 160); return S.title(S.develop(A, 1.0, sat=1.16), ["ONE VANISHED"], (.5, .045), .165, "c", fill=((255, 255, 255),))
    return done


def b():
    """Straight down on one town: red roofs from one side, blue from the other, and a new colour in the middle."""
    n = 900; size = 44; L = G.Land(np.zeros((n, n)), size, 4096); X, Y = L.xy(n); L.H = 1 + .5 * G.fbm(n, 81, 3, 5); t = G.Town(0, 0, 19, 4, hole=1.5, rays=12); H, ST = G.place(L, [t], lambda x, y: np.hypot(x, y * 1.2) < 19, gap=.20); L.ground(seed=4, sand=-9); G.streets(L, ST, H); L.build(); w = G.fbm(600, 82, 5, 6, .6)
    def pick(x, y, k, r): u = x * .93 + y * .36 + 4.2 * L.z(x, y, w) + r.normal(0, .55, len(x)); d = np.hypot(x, y) + r.normal(0, .7, len(x)); return np.where((d < 5.2) | (np.abs(u) < .5), 2, (u > 0) * 1)
    G.homes(L, H, dict(list=[RED, BLUE, PLUM], pick=pick)); C.obj(T.cathedral(stone="stone:d8ccb4", roof="roof:5a3468"), "c", (-.1, 0, float(L.z(0, 0)[0]))).rotation_euler = (0, 0, 1.2); G.woods(L, lambda x, y: G.free(H, .36, 44)(x, y) * .16 * (np.hypot(x, y) > 1.7), 30000, 2, high=5)
    S.sun(38, 205, 5.6, "ffdcae", .8, zenith="2f6ec4", horizon="e8dcc8"); S.lens((1.5, -15.5, 21.5), (0, .9, 1), 44)
    def done(A, d, z): return S.title(S.develop(A, 1.0, sat=1.2, vig=.42), ["2 BECAME 1"], (.5, .745), .20, "c")
    return done


def c():
    """Two towns on two cliffs and the one bridge where they met."""
    n = 1200; size = 90; L = G.Land(np.zeros((n, n)), size, 4096); X, Y = L.xy(n); w = G.fbm(n, 91, 6, 8, .55); gx = X + 1.3 * np.sin(Y * .22 + .6) + 2.2 * w; side = np.abs(gx) + .5 * G.fbm(n, 93, 30, 5, .6); pk = G.peaks(n, 95, 6, 200000); top = 6.3 + .8 * G.fbm(n, 92, 5, 6) + G.ss(14, 45, Y) * 20 * pk ** 1.3 + .05 * np.abs(X); L.H = -.8 + (top + .8) * (.34 * G.ss(2.1, 2.8, side) + .30 * G.ss(2.9, 3.4, side) + .36 * G.ss(3.5, 4.1, side)); ts = [G.Town(-9.6, .5, 5.3, 1, hole=1.1, rays=8), G.Town(9.6, .5, 5.3, 2, hole=1.1, rays=8)]; S_ = L.H.copy(); G.level(L, ts, .15); L.H = np.where(side < 4.6, S_, L.H); sl = L.slope(); dz = 6.25
    flat = np.exp(-(Y / .9) ** 4) * (side > 3.5) * (np.abs(X) < 8); L.H = L.H * (1 - flat) + dz * flat; H, ST = G.place(L, ts, lambda x, y: (L.z(x, y, sl) < .55) & (L.z(x, y, side) > 4.5) & ~((np.abs(y) < .35) & (np.abs(x) < 8.6)), gap=.18); L.ground(seed=6, sand=-9, snow=14, grass=("4f6b2e", "6f8238", "3a5426")); ST += [(np.linspace(s * 3.5, s * 9, 400), np.zeros(400), 0) for s in (-1, 1)]; G.streets(L, ST, H); L.build(cliff=("40362e", "b39a78")); G.sea(L, z=0.0, deep="0a4a5c", mid="0f7480", shore="3fb0a8", reach=1.2)
    G.homes(L, H, dict(list=[RED, BLUE], pick=lambda x, y, k, r: k)); C.obj(T.bridge(9.0, 7.5, 5), "bridge", (0, 0, dz)); [setattr(C.obj(T.cathedral(roof=rf), "c", (t.x, t.y, float(L.z(t.x, t.y)[0]))), "rotation_euler", (0, 0, ro)) for t, rf, ro in ((ts[0], "roof:86301f", .9), (ts[1], "roof:254f76", 2.2))]; f = G.free(H, .34, 90); z = L.z; nn = G.fbm(400, 5, 14, 4); G.woods(L, lambda x, y: (z(x, y) > 4) * f(x, y) * (z(x, y, sl) < .9) * (z(x, y, side) > 4.2) * (z(x, y) < 13) * ~((np.abs(y) < .5) & (np.abs(x) < 9)) * G.ss(-.5, -.1, z(x, y, nn)) * .95, 170000, 3, high=8.0)
    S.sun(28, 236, 5.8, "ffd29a", .9, zenith="2c62b0", horizon="f0cba0", clouds=.8); S.lens((1.0, -21, 14.5), (0, 1.2, 5.6), 34)
    def done(A, d, z): A = S.fog(A, d, z, "d3b596", 26, 130, (0, 22)); return S.title(S.develop(A, 1.0, sat=1.14), ["THEN THEY MET"], (.5, .05), .16, "c")
    return done
