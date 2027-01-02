"""Hand-made things and plants at human scale (metres)."""
import math
import numpy as np
from ..cover.kit import B
from .build import thatch

def put(b, q, off=(0, 0, 0), s=1.0):
    for k in range(len(q.k)):
        F = [f for f, i in zip(q.f, q.i) if i == k]
        if F: b.add([(p[0] * s + off[0], p[1] * s + off[1], p[2] * s + off[2]) for p in q.v], F, q.k[k], True)
def tube(b, P, r, k, seg=8):
    """Bent rod through points; r may be a list."""
    P = np.asarray(P, float); n = len(P); r = np.broadcast_to(r, n); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; a0 = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (1, 0, 0)); V = []
    for p, t, q in zip(P, T, r): a0 = a0 - t * (a0 @ t); a0 /= np.linalg.norm(a0); c = np.cross(t, a0); V += [p + (a0 * math.cos(u) + c * math.sin(u)) * q for u in np.arange(seg) * 2 * math.pi / seg]
    b.add(V, [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(n - 1) for j in range(seg)] + [tuple(range(seg))[::-1], tuple((n - 1) * seg + j for j in range(seg))], k, True)
def basket(seed=0, R=.20, H=.26, fill="d2a24a"):
    b = B(seed); r = b.r; n = 26
    for i in range(n): a = i * 2 * math.pi / n; tube(b, [(math.cos(a) * R * q, math.sin(a) * R * q, z) for z, q in ((0, .72), (H * .4, .94), (H, 1.0))], .0055, "wood:8a6a3e", 5)
    for j in range(17): z = .008 + j * H / 17; q = np.interp(z, [0, H * .4, H], [.72, .94, 1.0]) * R; a = np.linspace(0, 2 * math.pi, 53); tube(b, np.stack([np.cos(a) * (q + .006 * np.cos(a * n / 2 + j * math.pi)), np.sin(a) * (q + .006 * np.cos(a * n / 2 + j * math.pi)), np.full(53, z)], 1), .0062, "wood:9c7a48" if j % 3 else "wood:7c5c34", 5)
    a = np.linspace(0, 2 * math.pi, 40); tube(b, np.stack([np.cos(a) * R, np.sin(a) * R, np.full(40, H)], 1), .011, "wood:7c5c34", 7); b.ring([(R * .93, H * .80), (R * .6, H * .92), (.01, H * .98)], "plain:" + fill, 24); 
    for _ in range(240): q = R * .9 * math.sqrt(r.random()); t = r.uniform(0, 6.28); z = H * (.98 - .16 * (q / R) ** 2); d = r.normal(size=3) * .012; p = np.array([math.cos(t) * q, math.sin(t) * q, z + .004]); tube(b, [p - d, p, p + d], [.002, .0055, .002], "gold:" + fill, 5)
    return b.mesh("basket")
def sack(seed=0):
    b = B(seed); P = [(.0005, 0), (.15, .012), (.175, .08), (.165, .20), (.13, .31), (.055, .37), (.035, .385), (.05, .42), (.065, .45)]; n = 40; V = []
    for r, z in P: V += [((r + .012 * math.sin(5 * a + z * 9) * (z > .02)) * math.cos(a), (r * .82 + .010 * math.sin(7 * a + z * 5) * (z > .02)) * math.sin(a), z) for a in np.arange(n) * 2 * math.pi / n]
    b.add(V, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(P) - 1) for j in range(n)], "plain:a58c64", True); a = np.linspace(0, 6.28, 24); tube(b, np.stack([.04 * np.cos(a), .034 * np.sin(a), np.full(24, .385)], 1), .006, "wood:5a4028", 6); return b.mesh("sack")
PROFILE = dict(jar=[(.05, 0), (.085, .01), (.13, .09), (.145, .17), (.13, .25), (.075, .32), (.06, .345), (.078, .375), (.070, .376), (.052, .345), (.05, .30)], amphora=[(.03, 0), (.06, .02), (.12, .16), (.14, .30), (.12, .40), (.055, .47), (.045, .56), (.062, .585), (.052, .586), (.036, .55)], bowl=[(.04, 0), (.06, .005), (.12, .05), (.14, .085), (.133, .087), (.11, .05), (.02, .02)], squat=[(.06, 0), (.10, .01), (.155, .09), (.15, .16), (.10, .215), (.088, .235), (.10, .255), (.09, .255), (.075, .23)])
def smoothp(P, n=40): P = np.array(P, float); t = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; from scipy.interpolate import PchipInterpolator as I; u = np.linspace(0, t[-1], n); return list(zip(I(t, P[:, 0])(u), I(t, P[:, 1])(u)))
def jar(kind="jar", col="96694f", seed=0, s=1.0):
    b = B(seed); b.ring([(r * s, z * s) for r, z in smoothp(PROFILE[kind])], "clay:" + col, 48, cap=False); b.ring([(.001, .004 * s), (PROFILE[kind][1][0] * s, .006 * s)], "clay:" + col, 24, cap=False)
    if kind == "amphora": [tube(b, [(sd * .05 * s, 0, .55 * s), (sd * .11 * s, 0, .54 * s), (sd * .135 * s, 0, .48 * s), (sd * .125 * s, 0, .385 * s)], .010 * s, "clay:" + col) for sd in (-1, 1)]
    return b.mesh("jar")
def sickle(metal=False):
    """Flint blade on a wooden haft; metal only once the run has smelted some."""
    b = B(0); tube(b, [(0, 0, -.06), (0, 0, .07)], [.015, .012], "wood:6b4a2e"); a = np.linspace(-.35, 2.5, 18); c = np.stack([.0 * a, -.115 + .125 * np.cos(a), .125 + .125 * np.sin(a)], 1); w = np.interp(np.linspace(0, 1, 18), [0, .5, 1], [.010, .016, .002]); V = [(sd * .002, p[1] * 1 + o * q * math.cos(t), p[2] + o * q * math.sin(t)) for p, q, t in zip(c, w, a) for sd, o in ((-1, -1), (1, -1), (0, 1))]; b.add(V, [(i * 3 + j, i * 3 + (j + 1) % 3, i * 3 + 3 + (j + 1) % 3, i * 3 + 3 + j) for i in range(17) for j in range(3)], "metal:b9b0a0" if metal else "plain:a79f8c"); return b.mesh("sickle")
def mallet():
    b = B(0); tube(b, [(0, 0, -.10), (0, 0, .30)], [.016, .014], "wood:7a5838"); b.box((0, 0, .33), (.085, .17, .095), "wood:5e4128"); return b.mesh("mallet")
def post(L=2.6, r=.055, seed=0, col="6e5a46"):
    b = B(seed); u = np.linspace(0, 1, 12); tube(b, np.stack([.02 * np.sin(u * 5 + seed), .02 * np.cos(u * 4 + seed * 2), u * L], 1), r * (1 - .15 * u), "wood:" + col, 12); return b.mesh("post")
def stool(h=.36):
    b = B(0); b.ring([(.17, h - .05), (.175, h - .045), (.175, h - .005), (.168, h)], "wood:7a5a3a", 24); [tube(b, [(math.cos(a) * .10, math.sin(a) * .10, h - .04), (math.cos(a) * .15, math.sin(a) * .15, 0)], .018, "wood:5f4329") for a in (0.5, 2.6, 4.7)]; return b.mesh("stool")
def wheel():
    b = B(0); b.ring([(.30, 0), (.305, .01), (.305, .045), (.295, .055), (.001, .056)], "wood:6e5236", 48); [tube(b, [(math.cos(a) * .30, math.sin(a) * .30, .052), (math.cos(a) * .05, math.sin(a) * .05, .058)], .006, "wood:4b3623") for a in np.arange(6) * 1.047]; b.ring([(.15, .056), (.15, .064), (.001, .066)], "clay:7d5a42", 32); return b.mesh("wheel")
def stump(h=.45, r=.22, seed=0):
    b = B(seed); n = 28; V = [((r * (1 + .30 * max(0, 1 - z / .12)) * (1 + .06 * math.sin(4 * a + 1) + .04 * math.sin(9 * a))) * math.cos(a), (r * (1 + .30 * max(0, 1 - z / .12)) * (1 + .06 * math.sin(4 * a + 1) + .04 * math.sin(9 * a))) * math.sin(a), z) for z in (-.1, 0, .05, .12, h) for a in np.arange(n) * 2 * math.pi / n]; b.add(V, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(4) for j in range(n)], "bark:5a4532", True); b.ring([(r * .97, h), (.001, h + .004)], "cutwood:b08a5a", n); return b.mesh("stump")


# ------------------------------------------------------------------ plants
def grass(seed, n=90, R=.16, H=.16, cols=("6a7d35", "7f8c42", "93935a")):
    b = B(seed); r = b.r
    for i, c in enumerate(cols):
        m = n // len(cols); a, q = r.uniform(0, 6.28, m), R * np.sqrt(r.random(m)); x, y = q * np.cos(a), q * np.sin(a); h = H * r.uniform(.45, 1.2, m); d = r.uniform(0, 6.28, m); lean = h * r.uniform(.1, .7, m); w = r.uniform(.0016, .0032, m); sx, sy = -np.sin(d) * w, np.cos(d) * w; V = []
        for t, k in ((0, 1), (.5, .85), (1, .05)): X, Y, Z = x + np.cos(d) * lean * t * t, y + np.sin(d) * lean * t * t, h * t * (1 - .12 * t); V += [np.stack([X - sx * k, Y - sy * k, Z - .01], 1), np.stack([X + sx * k, Y + sy * k, Z - .01], 1)]
        V = np.stack(V, 1).reshape(-1, 3); b.add(V, [(6 * j + o, 6 * j + 1 + o, 6 * j + 3 + o, 6 * j + 2 + o) for j in range(m) for o in (0, 2)], "leaf:" + c)
    return b.mesh("grass")
def wheat(seed, n=46, R=.24, H=.95, col="cfa04a"):
    """Ripe wheat: bent stalks, leaves, and full ears with awns."""
    b = B(seed); r = b.r
    for _ in range(n):
        x, y = r.uniform(-R, R, 2); h = H * r.uniform(.84, 1.08); d = r.uniform(0, 6.28); l = r.uniform(.03, .13); D = np.array([math.cos(d), math.sin(d), 0]); P = lambda t: np.array([x, y, 0]) + D * l * t ** 2.2 + np.array([0, 0, h * t]); S = np.array([-math.sin(d), math.cos(d), 0]) * .0019; T = np.linspace(0, 1, 5); V = [P(t) + S * s for t in T for s in (-1, 1)]; b.add(V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(4)], "straw:b8924a"); S2 = D * .0019; b.add([P(t) + S2 * s for t in T for s in (-1, 1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(4)], "straw:b8924a")
        e0 = P(1); u = D * (.25 + l * 4) + np.array([0, 0, 1 - l * 3]); u /= np.linalg.norm(u); s1 = np.cross(u, (0, 0, 1.0)) + 1e-3; s1 /= np.linalg.norm(s1); s2 = np.cross(u, s1); V, F = [], []
        for k in range(14): c = e0 + u * k * .0052; o = (s1 if k % 2 else -s1) * .0045 + s2 * (.0035 if k % 4 < 2 else -.0035); m = len(V); z = c + o; V += [z - u * .004, z + s1 * .0034, z + s2 * .0034, z - s1 * .0034, z - s2 * .0034, z + u * .009 + o * .4]; F += [(m, m + 1, m + 2), (m, m + 2, m + 3), (m, m + 3, m + 4), (m, m + 4, m + 1), (m + 5, m + 2, m + 1), (m + 5, m + 3, m + 2), (m + 5, m + 4, m + 3), (m + 5, m + 1, m + 4)]
        b.add(V, F, "gold:" + col); V, F = [], []
        for k in range(10): z = e0 + u * (.01 + k * .006); w = u * .055 + (s1 * r.normal(0, .012) + s2 * r.normal(0, .012)); m = len(V); V += [z - s1 * .0005, z + s1 * .0005, z + w]; F.append((m, m + 1, m + 2))
        b.add(V, F, "straw:d8b468")
        if r.random() < .6: t0 = r.uniform(.3, .7); q = P(t0); a = r.uniform(0, 6.28); E = np.array([math.cos(a), math.sin(a), 0]); W = np.array([-math.sin(a), math.cos(a), 0]) * .004; V = [q - W * .5, q + W * .5, q + E * .07 + W + (0, 0, .05), q + E * .07 - W + (0, 0, .05), q + E * .16 - (0, 0, .03)]; b.add(V, [(0, 1, 2, 3), (3, 2, 4)], "straw:b39a55")
    return b.mesh("wheat")
def shock(seed=0):
    """A bound sheaf standing on the stubble."""
    b = B(seed); r = b.r
    for _ in range(420): a = r.uniform(0, 6.28); q = math.sqrt(r.random()); R0, R1, R2 = .13 * q, .055 * q, .17 * q; h = r.uniform(.86, 1.0); D = np.array([math.cos(a), math.sin(a), 0]); tube(b, [D * R0, D * R1 + (0, 0, .48), D * R2 + (0, 0, h)], .0016, "straw:c09a4e", 3); e = D * R2 + np.array([0, 0, h]); tube(b, [e, e + D * .02 + (0, 0, .04), e + D * .05 + (0, 0, .075)], [.003, .0065, .002], "gold:d2a44c", 5)
    a = np.linspace(0, 6.28, 30); [tube(b, np.stack([.063 * np.cos(a), .063 * np.sin(a), np.full(30, .48 + o)], 1), .007, "straw:a88238", 6) for o in (-.01, .008)]; return b.mesh("shock")
def stubble(seed):
    b = B(seed); r = b.r; n = 70; V = []
    for _ in range(n): x, y = r.uniform(-.25, .25, 2); h = r.uniform(.04, .11); a = r.uniform(0, 3.14); dx, dy = math.cos(a) * .0022, math.sin(a) * .0022; l = r.normal(0, .012, 2); V += [(x - dx, y - dy, 0), (x + dx, y + dy, 0), (x + dx + l[0], y + dy + l[1], h), (x - dx + l[0], y - dy + l[1], h)]
    b.add(V, [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)], "straw:c2a058"); return b.mesh("stubble")
def pebbles(seed):
    b = B(seed); r = b.r
    for _ in range(9): x, y = r.normal(0, .12, 2); s = r.uniform(.006, .022); n, m = 9, 5; V = [(x + s * 1.4 * math.sin(j / (m - 1) * math.pi) * math.cos(i * 6.283 / n) * r.uniform(.85, 1.1), y + s * math.sin(j / (m - 1) * math.pi) * math.sin(i * 6.283 / n) * r.uniform(.85, 1.1), s * .55 * -math.cos(j / (m - 1) * math.pi)) for j in range(m) for i in range(n)]; b.add(V, [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)], "plain:" + str(r.choice(["8f8778", "a39a86", "77705f"])), True)
    return b.mesh("pebbles")
