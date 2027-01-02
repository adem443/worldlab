"""Covers of episode 1, unlimited food: three separate worlds, none of them taken from the video."""
import math
import numpy as np
from worldlab.cover import kit as T, land as G, shoot as S
from worldlab.render import core as C

WARM = dict(roof=["7e4630", "8c563a", "6b3b2b", "9a6a48", "74503f"], wall=["d8c6a2", "c9b287", "e0d2b2"], timber=True); STONE = dict(roof=["5c4a42", "6e5648", "4d4744", "85583c"], wall=["cfc4ad", "bdb198"], steep=.75)
MIX = dict(list=[WARM, STONE], pick=lambda x, y, k, r: (r.random(len(x)) < .35) * 1)


def a():
    """A mountain of grain over a whole city: nobody here can starve."""
    n = 1400; size = 120; L = G.Land(np.zeros((n, n)), size, 4096); X, Y = L.xy(n); R0 = np.hypot(X, Y); pk = G.peaks(n, 40, 6, 300000); base = 1.1 + 1.1 * G.fbm(n, 4, 6, 6) + G.ss(17, 50, R0 - np.minimum(Y, 0) * .0) * G.ss(-20, 20, Y) * 24 * pk ** 1.3 + G.ss(15, 30, np.abs(X)) * 1.6 * (1 + G.fbm(n, 8, 9, 7, .55, True)); L.H = base
    t = G.Town(0, 0, 13.5, 3, hole=1.0, rays=9); G.level(L, [t], .1); gx, gy = .5, 4.6; a_ = np.arctan2(Y - gy, X - gx); rr = np.hypot(X - gx, Y - gy) * (1 + .05 * np.sin(3 * a_ + 1) + .035 * np.sin(7 * a_) + .02 * np.sin(13 * a_)); w = .9; c = 11.0 - 1.02 * np.sqrt(rr ** 2 + w) ; c = c + .22 * G.fbm(n, 6, 10, 5) ; c = np.where(c < 1.6, 1.6 - 1.6 * np.tanh((1.6 - c) / 1.9), c); grain = np.clip(c, 0, None); grain[rr > 12] = 0; ground = L.H.copy(); L.H = ground + np.where(grain > .25, grain, -.3 * (grain <= .25) * 0)
    M = grain > .25; L.ground(seed=3, sand=-9, snow=11.0); H, ST = G.place(L, [t], lambda x, y: L.z(x, y, grain) < .55, gap=.20); G.streets(L, ST, H); pm = G.ss(.15, .45, L.up(grain)); gold = G.mixc(T.lin("e2a22e"), T.lin("b87518"), G.ss(-.3, .4, G.fbm(L.px, 30, 40, 6, .6))); L.paint = G.mixc(L.paint, gold, pm); L.build(relief=.03)
    b = T.B(0); v = []
    for i in range(7): b_ = T.B(i); u = b_.r.normal(size=(60, 3)) * (.16, .16, .03); [b_.ring([(.002, -.05), (.016, -.03), (.021, 0), (.015, .03), (.002, .05)], "gold:e9ac38", 6) for _ in range(0)]; me = grains(i); v.append(me)
    r = np.random.default_rng(1); p = r.uniform(-11, 11, (420000, 2)) + (gx, gy); g = L.z(p[:, 0], p[:, 1], grain); p = p[(g > .22) & (p[:, 1] < gy + 4)]; G.scatter("grain", v, np.c_[p, L.z(p[:, 0], p[:, 1])], r.integers(0, 7, len(p)), r.uniform(.7, 1.3, len(p)), r.uniform(0, 6.28, len(p)))
    G.homes(L, H, MIX, lit=0); G.rampart(L, t, 14.0, gates=(-1.5708, .6, 2.6), tow=18); f = G.free(H, .42); G.woods(L, lambda x, y: np.clip((np.hypot(x, y) > 15) * (G.ss(-.35, .0, L.z(x, y, G.fbm(400, 5, 14, 4)))) * .9 * (y > -30) * (L.z(x, y) < 8.5) * (L.z(x, y, L.slope()) < 1.1) + (np.hypot(x, y) < 13.3) * f(x, y) * (L.z(x, y, grain) < .1) * .10, 0, 1), 190000, 2, high=3.2)
    S.sun(25, 208, 6.0, "ffd29a", .8, zenith="2f66b4", horizon="f3cfa2", clouds=.8); S.lens((-3, -35, 15.5), (-3.4, 2, 4.4), 46)
    def done(A, d, z): A = S.fog(A, d, z, "dcae86", 38, 150, (0, 22)); return S.title(S.develop(A, 1.0, warm=(1.03, 1, .95), cool=(.94, 1, 1.1)), ["INFINITE", "FOOD"], (.045, .07), .19, fill=((255, 255, 255), (255, 200, 64)))
    return done


def grains(seed):
    """Handful of loose kernels."""
    b = T.B(seed); r = b.r
    for _ in range(14):
        c = np.r_[r.normal(0, .06, 2), .012]; d = r.normal(size=3) * (1, 1, .35); d /= np.linalg.norm(d); u = np.cross(d, (0, 0, 1.0)); u /= np.linalg.norm(u) + 1e-9; w = np.cross(d, u); P = [c - d * .034]; [P.extend(c + d * q + (u * math.cos(a) + w * math.sin(a)) * .014 for a in np.arange(5) * 1.2566) for q in (-.012, .012)]; P.append(c + d * .034); b.add(P, [(0, 1 + i, 1 + (i + 1) % 5) for i in range(5)] + [(1 + i, 6 + i, 6 + (i + 1) % 5, 1 + (i + 1) % 5) for i in range(5)] + [(11, 6 + (i + 1) % 5, 6 + i) for i in range(5)], "gold:eeb240", True)
    return b.mesh("grains")


def b():
    """A walled town on fire in an endless sea of ripe wheat."""
    n = 1100; size = 100; L = G.Land(np.zeros((n, n)), size); X, Y = L.xy(n); L.H = .9 + 1.0 * G.fbm(n, 14, 3, 5) + G.ss(20, 50, Y) * 17 * G.peaks(n, 50, 6, 200000) ** 1.3; t = G.Town(0, 1, 6.6, 8, hole=1.2, rays=7); G.level(L, [t], .1); L.ground(seed=5, sand=-9); R = np.hypot(X, Y - 1)
    H, ST = G.place(L, [t], lambda x, y: x < 99, gap=.20); G.streets(L, ST, H); wob = L.up(G.fbm(n, 21, 4, 5)); XX, YY = L.xy(L.px); rr = np.hypot(XX, YY - 1); field = G.ss(7.6, 7.9, rr) * (1 - G.ss(19, 26, YY + 4 * wob)); gold = G.mixc(T.lin("b98428"), T.lin("8a5d1c"), G.ss(-.3, .3, G.fbm(L.px, 33, 30, 6, .6))); L.paint = G.mixc(L.paint, gold, field); road = np.minimum(np.abs(XX - 1.2 * np.sin(YY * .28)) + 99 * (YY > -4), np.abs(YY - 3 - 1.5 * np.sin(XX * .2)) + 99 * (np.abs(XX) < 5)); L.paint = G.mixc(L.paint, T.lin("c9ab7c"), 1 - G.ss(.22, .34, road)); L.build()
    r = np.random.default_rng(3); p = r.uniform((-34, -22), (34, 27), (360000, 2)); q = np.hypot(p[:, 0], p[:, 1] - 1); rd = np.minimum(np.abs(p[:, 0] - 1.2 * np.sin(p[:, 1] * .28)) + 99 * (p[:, 1] > -4), np.abs(p[:, 1] - 3 - 1.5 * np.sin(p[:, 0] * .2)) + 99 * (np.abs(p[:, 0]) < 5)); fx = np.abs((p[:, 0] * .86 + p[:, 1] * .5) % 5.3 - 2.6) < .07; p = p[(q > 7.75) & (rd > .36) & ~fx & (p[:, 1] + 4 * L.z(p[:, 0], p[:, 1], G.fbm(n, 21, 4, 5)) < 22)]; c = (np.floor((p[:, 0] * .86 + p[:, 1] * .5) / 5.3) * 7 + np.floor((p[:, 1] * .86 - p[:, 0] * .5) / 7) * 3).astype(int) % 3; G.scatter("wheat", [T.sheaf(i * 3 + j, h) for i, h in enumerate(("e0a93c", "cf9530", "eabb55")) for j in range(3)], np.c_[p, L.z(p[:, 0], p[:, 1])], c * 3 + r.integers(0, 3, len(p)), r.uniform(.9, 1.35, len(p)), r.uniform(0, 6.28, len(p)))
    G.homes(L, H, MIX, lit=0); G.rampart(L, t, 7.1, gates=(-1.5708, .25, 2.9), tow=11, h=1.15); C.obj(T.cathedral(), "c", (0, 1, float(L.z(0, 1)[0]))).rotation_euler = (0, 0, .5); G.woods(L, lambda x, y: G.ss(21, 25, y) * .9 * (L.z(x, y) < 8) + (np.hypot(x, y - 1) < 6.5) * G.free(H, .42, 100)(x, y) * .1, 110000, 2, high=4)
    hot = H[(np.hypot(H[:, 0] - 2.9, H[:, 1] - 1.0) < 2.2) & (r.random(len(H)) < .42)]; G.blaze(L, np.c_[hot[:, :2], np.full(len(hot), .24)], 1.1, power=26); G.smoke(2.9, 1.6, 1.3, 12, .9, .24, (.42, .45), 2.4, "4a423c")
    S.sun(22, 203, 5.5, "ffcf94", .8, zenith="2c5a9c", horizon="f0c698", clouds=.8); S.lens((-3, -20.5, 11.5), (-.6, 1.5, 2.2), 40)
    def done(A, d, z): A = S.fog(A, d, z, "d9a67c", 26, 120, (0, 16)); return S.title(S.develop(A, 1.05, .16, warm=(1.03, 1, .95), cool=(.92, .99, 1.12)), ["WHY WAR?"], (.045, .07), .20)
    return done


def c():
    """The whole island from the air: one last forest, and houses up to its edge."""
    n = 1100; size = 50; L = G.Land(np.zeros((n, n)), size, 4096); X, Y = L.xy(n); pk = G.peaks(n, 60, 7, 250000); q = np.hypot(X / 1.18, Y / .92) / 15.5 + .32 * G.fbm(n, 31, 4, 7, .55); m = 1 - G.ss(.35, 1.06, q); H0 = m * 2.4 + 11 * np.exp(-((X - 3) ** 2 / 34 + (Y - 6) ** 2 / 15)) * (.25 + .9 * pk) * G.ss(.05, .5, m) - .55; k = n / size; e, flow = G.erode(H0 * k, 260000, 50, 1); L.H = e / k; L.H = np.where(L.H < 0, L.H * 1.6, L.H)
    ts = [G.Town(-8.5, -3.5, 4.6, 1, hole=.5), G.Town(-1.5, -6.8, 4.4, 2, hole=.5), G.Town(6.3, -5.4, 4.2, 3, hole=.5), G.Town(-9.5, 4, 3.6, 4, hole=.5), G.Town(11.5, -.5, 3.6, 5, hole=.5), G.Town(-4.5, 8.5, 3.4, 6, hole=.5), G.Town(12.5, 5.5, 2.8, 7, hole=.5)]; G.level(L, ts, .35); sl = L.slope(); fx, fy = -1.6, 0.2; wood = lambda x, y: np.hypot((x - fx) / 1.35, y - fy) * (1 + .10 * np.sin(3 * np.arctan2(y - fy, x - fx) + 1) + .06 * np.sin(7 * np.arctan2(y - fy, x - fx)))
    H, ST = G.place(L, ts, lambda x, y: (L.z(x, y) > .17) & (L.z(x, y, sl) < .62) & (wood(x, y) > 3.5), gap=.16); L.ground(seed=7, snow=5.6, grass=("7d7546", "8c8050", "62592f"), rock=("7a6c5a", "453d35")); G.streets(L, ST, H); L.build(); G.homes(L, H, MIX, lit=0); G.sea(L, chop=.05); f = G.free(H, .30, 50); z = lambda x, y, A=None: L.z(x, y, A)
    G.woods(L, lambda x, y: ((wood(x, y) < 3.35) & (z(x, y) > .2)) * 1.0, 130000, 4, high=9, broad=("3f7a24", "55902c", "2f6420")); G.woods(L, lambda x, y: ((wood(x, y) > 3.8) & f(x, y) & (z(x, y) > .3) & (z(x, y, sl) < .7)) * .012, 90000, 5, high=3)
    r = np.random.default_rng(5); p = r.uniform(-17, 17, (40000, 2)); p = p[(wood(p[:, 0], p[:, 1]) > 3.4) & f(p[:, 0], p[:, 1]) & (z(p[:, 0], p[:, 1]) > .3) & (z(p[:, 0], p[:, 1], sl) < .8) & (z(p[:, 0], p[:, 1]) < 4)]; s = T.B(0); s.ring([(.055, -.05), (.042, .03), (.038, .07)], "wood:7a5a3a", 8); s.ring([(.036, .07), (.034, .072)], "wood:d8b27a", 8); G.scatter("stumps", [s.mesh("s")], np.c_[p, z(p[:, 0], p[:, 1])], np.zeros(len(p), int), r.uniform(.8, 1.4, len(p)), 0)
    S.sun(36, 215, 5.2, "ffe2b8", .9, zenith="2f6ec4", horizon="e8dcc8"); S.lens((-5, -36, 25), (-2.3, 1.2, 1.2), 44)
    def done(A, d, z): A = S.fog(A, d, z, "bcd0dc", 38, 130); return S.title(S.develop(A, 1.0, sat=1.18), ["WHAT", "RAN OUT?"], (.04, .06), .17)
    return done
