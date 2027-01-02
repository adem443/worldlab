"""A person, sculpted in code. Metres, feet on z = 0, facing -y, right hand at -x. Rest pose: arms hang 38 degrees away from the body.

Who(seed, sex, age, build, role) draws the individual: face, body, hair, skin, clothes.
"""
import math
from dataclasses import dataclass, field
import numpy as np
from .sdf import Field, both, relax

A0 = math.radians(38)
rotx = lambda a: np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); roty = lambda a: np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]); rotz = lambda a: np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
SKIN = ["c6a58d", "b08c73", "9c7860", "84604a", "cfb19b", "6b4a38"]; HAIR = ["1d1512", "2a1c14", "3b2619", "4a3020", "16110f", "5c3d25"]


@dataclass
class Who:
    seed: int = 0; sex: str = "m"; age: float = 30; build: float = 0.0; role: str = "settler"; hair: str = ""; beard: float = -1; cloth: tuple = (); skin: str = ""; cloak: bool = False; band: bool = False; apron: bool = False; hood: bool = False; hi: bool = True
    def __post_init__(s):
        r = np.random.default_rng(s.seed + 900); s.r = r; f = s.sex == "f"; kid = s.age < 16; g = min(1, .46 + .54 * (s.age / 17) ** .8) if kid else 1.0; s.H = (1.62 if f else 1.745) * g * r.uniform(.965, 1.04); s.g = g; s.kid = kid; s.f = f; s.old = np.clip((s.age - 45) / 30, 0, 1); k = s.H / 1.75; s.k = k
        s.head = (1.0 if not kid else 1.0 + .0 * g) * (.965 if f else 1.0) * (1 if not kid else .86 + .14 * g); s.hipz = .525 * s.H * (1 if not kid else .96); s.shin = .245 * s.H; s.thigh = s.hipz - s.shin - .045 * s.H; s.sw = (.160 if f else .182) * k * (1 + .05 * s.build); s.hw = (.090 if f else .085) * k; s.shz = s.H * (.815 if not kid else .79); s.ua = .163 * s.H; s.fa = .148 * s.H; s.nz = s.H - .262 * s.head + .02 * (kid); s.w = 1 + .22 * s.build
        s.skin = s.skin or SKIN[int(r.integers(0, 4))]; s.haircol = "b9b4ab" if s.old > .75 else "6d665f" if s.old > .35 else HAIR[int(r.integers(0, len(HAIR)))]; s.hair = s.hair or str(r.choice(["bun", "long", "tail", "long"] if f else ["short", "short", "curly", "mid"])); s.beard = (0 if f or s.age < 20 else float(r.choice([0, .35, .8, 1.0, 1.4]))) if s.beard < 0 else s.beard
        s.cloth = s.cloth or tuple(r.choice([["a08a68", "6b5138"], ["8b7a5e", "4f3d2c"], ["b3a083", "70543a"], ["7d6a50", "5b4630"], ["9a7f5d", "3f4a4d"], ["a59673", "6f4434"]]).tolist()); s.face = {n: float(r.normal(0, 1)) for n in ("jaw", "chin", "nose", "nosew", "brow", "cheek", "lip", "eye", "long", "wide", "hook", "ear")}


# ------------------------------------------------------------------ skeleton
BONES = ["pelvis", "spine", "chest", "neck", "head", "uaR", "faR", "haR", "uaL", "faL", "haL", "thR", "shR", "foR", "thL", "shL", "foL"]; BI = {b: i for i, b in enumerate(BONES)}
PARENT = dict(spine="pelvis", chest="spine", neck="chest", head="neck", uaR="chest", faR="uaR", haR="faR", uaL="chest", faL="uaL", haL="faL", thR="pelvis", shR="thR", foR="shR", thL="pelvis", shL="thL", foL="shL")


def joints(w):
    d = np.array([math.sin(A0), 0, -math.cos(A0)]); J = dict(pelvis=(0, 0, w.hipz), spine=(0, .008, w.hipz + .10 * w.k), chest=(0, .012, w.hipz + .27 * w.k), neck=(0, .018, w.nz - .035 * w.k), head=(0, .012, w.nz + .065))
    for s, x in (("R", -1), ("L", 1)): q = d * (x, 1, 1); S = np.array([x * w.sw, .012, w.shz - .015]); J["ua" + s] = S; J["fa" + s] = S + q * w.ua; J["ha" + s] = S + q * (w.ua + w.fa); J["th" + s] = (x * w.hw, 0, w.hipz - .015); J["sh" + s] = (x * w.hw, -.006, w.shin + .045 * w.H); J["fo" + s] = (x * w.hw, .006, .045 * w.H)
    return {k: np.array(v, float) for k, v in J.items()}


# ------------------------------------------------------------------ head
def head(w, h=None):
    """-> (v, f), eyes [(centre, radius)], scalp test. Head origin = ear line centre."""
    F = w.face; f = w.f; h = h or (.0026 if w.hi else .0055); s = Field((-.10, -.135, -.25), (.10, .135, .135), h); B, R = s.ball, s.rod; w_ = 1 + .025 * F["wide"] - (.03 if f else 0); jw = (.049 if f else .055) * (1 + .05 * F["jaw"]); cz = -.103 - .004 * F["chin"] * (not f) + .012 * w.kid; cy = -.073 - .003 * F["chin"]; old = w.old; L = .004 * F["long"]
    s.add(B((0, .020, .040), (.0735 * w_, .094, .076)), .0); s.add(B((0, -.022, .044), (.063 * w_, .058, .056)), .03); s.add(B((0, -.030, -.022), (.057 * w_, .050, .074)), .03)
    s.add(both(s, lambda q: R((q * jw * 1.02, .004, -.050), (q * .016, cy + .008, cz + .012), .017, .0135)), .032); s.add(B((0, cy, cz + .009), (.020 if not f else .016, .0145, .0135)), .022); s.add(both(s, lambda q: B((q * .046 * w_, -.046, -.026 + .002 * F["cheek"]), (.021, .024, .017 - .004 * old))), .028)
    s.add(both(s, lambda q: R((q * .012, -.0790, .0190), (q * .044, -.0605, .0195), .0075 if f else .0092 + .0008 * F["brow"], .006)), .016)
    s.cut(both(s, lambda q: B((q * .0325, -.092, .0025), (.0190, .0190, .0115))), .017)                                  # eye sockets
    nl = -.1035 - .0028 * F["nose"] + (.006 if f else 0) + .008 * w.kid; nz = -.0335 - .002 * F["nose"]; hk = .0022 * max(F["hook"], -.3); nw = 1 + .09 * F["nosew"] - (.10 if f else 0)
    s.add(R((0, -.0790, .0120), (0, (nl - .0790) / 2 - .0035 - hk, -.010), .0062, .0066), .011); s.add(R((0, (nl - .0790) / 2 - .0035 - hk, -.010), (0, nl + .003, nz + .001), .0066, .0078 * nw), .008); s.add(B((0, nl + .001, nz), (.0092 * nw, .0085, .0080)), .007); s.add(both(s, lambda q: B((q * .0122 * nw, nl + .0135, nz - .0028), (.0068 * nw, .0095, .0068))), .006); s.add(R((0, nl + .006, nz - .005), (0, nl + .017, nz - .008), .0036), .006); s.cut(both(s, lambda q: B((q * .0062 * nw, nl + .0085, nz - .0085), (.0032 * nw, .0058, .0034))), .004)
    mz = -.0600 - L; my = -.0865 + .003 * w.kid; lp = (1.12 if f else .92) * (1 + .10 * F["lip"]) * (1 - .35 * old); s.add(B((0, -.0640, mz - .001), (.0300, .0240, .0235)), .016)
    s.add(both(s, lambda q: R((q * .0045, my - .0030, mz + .0042), (q * .0230, my + .0125, mz + .0004), .0046 * lp, .0018)), .005); s.add(both(s, lambda q: R((0, my - .0018, mz - .0052), (q * .0195, my + .0110, mz - .0018), .0058 * lp, .0020)), .005); s.cut(both(s, lambda q: R((0, my - .0085, mz - .0006), (q * .0235, my + .0075, mz - .0002), .0013, .0008)), .0030); s.cut(R((0, my - .0045, mz + .0125), (0, my - .0035, mz + .0200), .0020, .0024), .006); s.cut(B((0, my - .0085, mz - .0165), (.0150, .0060, .0040)), .012)
    ex, ey, ez, er = .0322 + .0006 * F["eye"], -.0715, .0022, .0122                                                     # lids wrap the eyeball and leave an almond opening
    s.add(both(s, lambda q: B((q * ex, ey, ez), er + .0024)), .0055); op = lambda q: np.maximum(np.maximum(s.ball((q * ex, ey - .010, ez - .0076), (.0155, .020, .0116 + (.0006 if f else 0))), s.ball((q * ex, ey - .010, ez + .0066), (.0155, .020, .0113))), -(er - .004 - s.ball((q * ex, ey, ez), er) * 0)); s.cut(both(s, op), .0012); s.cut(both(s, lambda q: np.minimum(B((q * ex, ey, ez), er + .0001), 1)), .0004)
    s.cut(both(s, lambda q: R((q * (ex - .011), ey - .0100, ez + .0090), (q * (ex + .013), ey - .0035, ez + .0086), .0011)), .0035)                  # lid crease
    if old > .1:
        for q in (-1, 1): s.cut(R((q * .0185, -.0880, -.0340), (q * .0320, -.0725, -.0600), .0012 * old), .007); s.cut(R((q * .020, -.0830, -.0120), (q * .038, -.0735, -.0135), .0009 * old), .006)
        for i in range(3): s.cut(R((-.030, -.0735, .040 + .0105 * i), (.030, -.0735, .041 + .0105 * i), .0007 * old), .005)
    t = rotz(.38) @ rotx(-.18); el = 1 + .06 * F["ear"] + .15 * old
    for q in (-1, 1): m = np.diag([q, 1, 1]) @ t @ np.diag([q, 1, 1]); c = np.array([q * .0765 * w_, .014, -.006]); s.add(s.turned(c, (.0058, .0165 * el, .0305 * el), m), .005); s.cut(s.turned(c + (q * .006, -.002, .003), (.0052, .0100, .0190), m), .004); s.add(s.turned(c + (q * .0005, -.010, -.002), (.004, .004, .007), m), .004)
    nr = (.047 if f else .058) * (1 + .12 * w.build) * (.80 if w.kid else 1); s.add(R((0, .020, -.055), (0, .030, -.25), nr * .98, nr * 1.05), .024); s.add(both(s, lambda q: R((q * .050, .030, -.045), (q * .012, -.016, -.225), .0095, .0080)), .020)
    if not f and not w.kid: s.add(B((0, -.022 - .004, -.150), (.0085, .0095, .0120)), .012)
    v, fc = s.mesh(); v = relax(v, fc, 2); return (v, fc), [((q * ex, ey, ez), er) for q in (-1, 1)], dict(w=w_, mz=mz, my=my, cy=cy, cz=cz)


# ------------------------------------------------------------------ limbs, built along their own rest line
def arm(w, side, grip):
    """Upper arm to fingertips. grip 0 = relaxed, 1 = closed around a handle, .5 = cupped."""
    J = joints(w); S, E, W = J["ua" + side], J["fa" + side], J["ha" + side]; x = -1 if side == "R" else 1; d = (W - E) / np.linalg.norm(W - E); k = w.k * (.90 if w.f else 1) * w.w; m = (1.0 if w.f else 1.16) * (.82 if w.kid else 1); tip = W + d * .20 * w.k; lo = np.minimum(S, tip) - .085; hi = np.maximum(S, tip) + .085; s = Field(lo, hi, .0042 if w.hi else .008); R, B = s.rod, s.ball; n = np.cross(d, (0, 1, 0)); p = lambda a, b, t: a + (b - a) * t
    s.add(R(S, p(S, E, .35), .050 * k * m, .044 * k * m), 0); s.add(R(p(S, E, .3), E, .043 * k * m, .034 * k), .03); s.add(R(p(S, E, .32) + (0, -.014 * m, 0), p(S, E, .78) + (0, -.010, 0), .030 * k * m, .024 * k), .025); s.add(R(p(S, E, .2) + (0, .016, 0), p(S, E, .7) + (0, .012, 0), .028 * k * m, .022 * k), .025); s.add(R(E, W, .033 * k, .0215 * k), .02); s.add(R(p(E, W, .08) + n * x * .006, p(E, W, .55), .031 * k * m, .018 * k), .02); s.add(B(E + (0, .018, 0), .017 * k), .02)
    q = w.k * (.90 if w.f else 1.0) * (1.06 if w.kid else 1); pa = np.array([0, -1.0, 0]); u = np.cross(d, pa); c = lambda a, b, e: W + d * a * q + pa * b * q + u * e * q                      # palm faces the thigh: fingers spread along y, curl toward the body
    inn = np.array([-x, 0, 0]) - d * (np.array([-x, 0, 0]) @ d); inn /= np.linalg.norm(inn); c = lambda a, b, e: W + d * a * q + pa * b * q + inn * e * q
    s.add(R(W, c(.030, 0, 0), .0205 * k, .022 * q), .015); [s.add(R(c(.028, -.020 + .0135 * i, .0), c(.084, -.027 + .0185 * i, .0), .0125 * q, .0105 * q), .013) for i in range(4)]; s.add(B(c(.040, .022, .010), (.016 * q,) * 3), .015)
    L = (.040, .025, .020)
    for i, (sc, rr) in enumerate(((.78, .0074), (.94, .0083), (1.02, .0087), (.95, .0084))):
        a0 = c(.088, -.027 + .0185 * i, .0); an = (.22 + .05 * i) * (1 - grip) + 1.15 * grip; st = an; P = a0
        for j, l in enumerate(L): e = P + (d * math.cos(st) + inn * math.sin(st)) * l * sc * q; s.add(R(P, e, rr * q * (1 - .09 * j), rr * q * (.93 - .09 * j)), .0035); P = e; st += an * (.9 if grip > .3 else 1.1)
    a0 = c(.030, .027, .010); a1 = c(.060, .047 - .012 * grip, .020 + .012 * grip); a2 = c(.086 - .004 * grip, .050 - .030 * grip, .028 + .022 * grip); a3 = c(.108 - .016 * grip, .046 - .046 * grip, .034 + .026 * grip); s.add(R(a0, a1, .0125 * q, .0100 * q), .010); s.add(R(a1, a2, .0100 * q, .0090 * q), .004); s.add(R(a2, a3, .0092 * q, .0072 * q), .003)
    v, f = s.mesh(); return relax(v, f, 2), f, W + d * .078 * q + inn * .020 * q


def leg(w, side, boot=.0):
    J = joints(w); H, K, A = J["th" + side], J["sh" + side], J["fo" + side]; x = -1 if side == "R" else 1; k = w.k * w.w * (.96 if w.f else 1); s = Field((min(H[0], A[0]) - .11, -.22, -.004), (max(H[0], A[0]) + .11, .13, H[2] + .03), .006 if w.hi else .010); R, B = s.rod, s.ball; p = lambda a, b, t: a + (b - a) * t; m = 1.0 if not w.kid else .85
    s.add(R(H, K, .076 * k * m, .047 * k * m), 0); s.add(B(K + (0, -.018 * k, .004), (.032 * k, .028 * k, .036 * k)), .03); s.add(R(K, A + (0, 0, .04), .045 * k * m, .029 * k * m), .03); s.add(B(p(K, A, .27) + (0, .020 * k, 0), (.041 * k * m, .040 * k * m, .085 * w.k)), .03); q = w.k * (.93 if w.f else 1)
    toe = A + (x * .014, -.150 * q, 0); toe[2] = .026 * q; s.add(R(A + (0, .020 * q, -.02), A + (0, .034 * q, -.052 * w.k + .012), .032 * q, .026 * q), .025); s.add(R(A + (0, .0, -.008), toe, .036 * q, .028 * q), .03); s.add(R(A + (-x * .010, -.05 * q, -.045 * w.k + .01), toe + (-x * .022, .006, -.002), .030 * q, .025 * q), .025); s.add(B(toe + (x * .002, -.008, 0), (.041 * q, .045 * q, .021 * q)), .02); s.cut((s.P[..., 2] - .004) * -1 * -1 * 1.0 if False else -(s.P[..., 2] - .003) * -1 * -1, .002) if False else None
    s.d = np.maximum(s.d, .003 - s.P[..., 2]); s.d -= boot * (1 - np.clip((s.P[..., 2] - .30 * w.k) / .05, 0, 1)) * (1 + .5 * np.sin(s.P[..., 2] * 90 + s.P[..., 0] * 40) * .5); v, f = s.mesh(); return relax(v, f, 2), f


# ------------------------------------------------------------------ clothes
def tunic(w, L=.50, sleeve=.55, loose=1.0, seed=0, sash=False):
    """Cloth shell over the torso, gathered at the belt, falling in folds to L (share of the leg) with sleeves of the given length."""
    J = joints(w); r = np.random.default_rng(seed + w.seed); k = w.k; W = w.w; zb = w.hipz + .085 * k; zt = w.shz + .012 * k; z0 = w.hipz - (w.hipz - .05) * L; X = w.sw + w.ua * .9; s = Field((-X - .02, -.36, z0 - .03), (X + .02, .36, zt + .09), .0078 if w.hi else .0115); P = s.P; x, y, z = P[..., 0], P[..., 1], P[..., 2]; f = w.f
    ph = r.uniform(0, 6.28, 9); th = np.arctan2(x, -y); u = np.clip((zb - z) / (zb - z0), 0, 1.1); fold = (np.sin(7 * th + ph[0] + 1.2 * np.sin(2 * th + ph[1])) + .6 * np.sin(13 * th + ph[2] + 3 * u) + .35 * np.sin(23 * th + ph[3] - 2 * u)) * .5
    zs = np.array([z0 - .1, z0, w.hipz - .10 * k, w.hipz + .0, zb, zb + .06 * k, w.hipz + .25 * k, w.hipz + .37 * k, zt - .035 * k, zt + .03 * k, zt + .10]); fl = .035 + .055 * L + (.03 if f else 0)
    rx = np.array([(.178 + fl) * k * W, (.178 + fl) * k * W, (.186 if f else .178) * k * W, .172 * k * W, (.134 if f else .150) * k * W, (.146 if f else .160) * k * W, (.158 if f else .176) * k * W, (.166 if f else .186) * k, .140 * k, .062, .050]); ry = np.array([(.140 + fl) * k * W, (.140 + fl) * k * W, .148 * k * W, .132 * k * W, (.104 if f else .112) * k * W, (.114 if f else .122) * k * W, (.125 if f else .132) * k * W, .122 * k, .088 * k, .060, .050])
    if w.build > .4 or w.old > .5: ry[3:6] *= 1.10
    A = np.interp(z, zs, rx) * loose; C = np.interp(z, zs, ry) * loose; amp = .020 * k * np.clip(u, 0, 1) ** .7 + .0055 * np.exp(-((z - zb - .05) / .05) ** 2) + .0030; q = np.sqrt((x / A) ** 2 + ((y - .010) / C) ** 2); s.d = ((q - 1) * np.minimum(A, C) - fold * amp).astype(np.float32); s.d = np.maximum(s.d, z - (zt + .055 * k))
    for sd in ("R", "L"):
        S, E = J["ua" + sd], J["fa" + sd]; W_ = J["ha" + sd]; e = S + (E - S) * min(1, sleeve / .62); q = 1 if sd == "L" else -1; s.add(s.rod((q * .055 * k, .016, w.shz + .034 * k), S + np.array([-q * .006, .004, -.016]) * k, .032 * k, .042 * k * (.90 if f else 1)), .045); s.add(s.rod(S, e, .047 * k * W * (.9 if f else 1), (.050 + .008 * loose) * k * W) - .004 * np.sin(14 * th + ph[4] + 30 * (P @ np.float32((E - S) / np.linalg.norm(E - S)))) + 0, .024)
    if f and not w.kid: s.add(both(s, lambda q: s.ball((q * .072 * k, -.088 * k * W, w.hipz + .305 * k), (.064 * k * W, .056 * k * W, .062 * k * W))), .055)
    wr = .0026 * np.sin(38 * z + 5 * np.sin(3 * th + ph[5]) + ph[6]) * np.exp(-((z - zb - .03) / .09) ** 2); s.d += wr.astype(np.float32); gap = np.maximum(s.d, z0 + .018 * np.sin(5 * th + ph[7]) * L + .008 * np.sin(11 * th + ph[8]) - z); inner = s.d + .017
    nk = s.ball((0, -.020 * k, zt + .045 * k), ((.088 if f else .080) * k, .105 * k, .070 * k)); g2 = np.maximum(gap, -np.maximum(inner, 0 * inner - 1)); g2 = np.maximum(gap, -inner); body_open = np.maximum(g2, -nk)
    for sd in ("R", "L"):                                                               # open the cuffs
        S, E = J["ua" + sd], J["fa" + sd]; v = np.float32((E - S) / np.linalg.norm(E - S)); t = (P - np.float32(S)) @ v; off = np.linalg.norm((P - np.float32(S)) - t[..., None] * v, axis=-1); body_open = np.where(off < .125 * k, np.maximum(body_open, t - np.linalg.norm(E - S) * min(1, sleeve / .62) - .01), body_open)
    s.d = body_open.astype(np.float32); v, fc = s.mesh(); return relax(v, fc, 2), fc, dict(zb=zb, rx=float(np.interp(zb, zs, rx) * loose), ry=float(np.interp(zb, zs, ry) * loose))


def belt(w, t, wd=.046, k=1.0):
    n, m = 72, 7; a = np.arange(n) * 2 * math.pi / n; V = []; P = [(-1, -.002), (-1, .008), (-.5, .0105), (.5, .0105), (1, .008), (1, -.002)]; V = [((t["rx"] * .99 + .003 + o) * k * math.sin(q), -(t["ry"] * .99 + .003 + o) * k * math.cos(q) + .010, t["zb"] + u * wd / 2 + .006 * math.sin(q * 2)) for u, o in P for q in a]; F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(P) - 1) for j in range(n)]; return np.array(V, np.float32), np.array(F)


def cloak(w, seed=0):
    """Wool mantle over both shoulders, open at the front, falling to the calves behind."""
    r = np.random.default_rng(seed + w.seed + 5); J = joints(w); k = w.k; n, m = 90, 60; ph = r.uniform(0, 6.28, 5); V = []
    for i in range(m):
        u = i / (m - 1); z = w.shz + .060 * k - u * (w.shz - .24 * w.H) * 1.0
        for j in range(n):
            a = (j / (n - 1) - .5) * 2 * (2.62 - .55 * min(1, u * 1.6)); s_ = min(1, u / .16); rx = (.075 + (.170 + .03 * u) * s_ ** .6) * k * w.w; ry = (.080 + (.075 + .10 * u) * s_ ** .7) * k * w.w; fo = (.006 + .030 * u) * k * (math.sin(6 * a + ph[0] + .8 * math.sin(2 * a)) + .5 * math.sin(11 * a + ph[1] + 2 * u)); V.append(((rx + fo) * math.sin(a), (ry + fo) * math.cos(a) + .020, z - .035 * s_ * (1 - abs(a) / 3) * (u < .3) + .0 * a))
    F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(m - 1) for j in range(n - 1)]; return np.array(V, np.float32), np.array(F)


# ------------------------------------------------------------------ skinning
def segs(w): J = joints(w); tip = lambda s: J["ha" + s] + (J["ha" + s] - J["fa" + s]) * .7; return J, dict(pelvis=(J["pelvis"], J["spine"]), spine=(J["spine"], J["chest"]), chest=(J["chest"], J["neck"]), neck=(J["neck"], J["head"]), head=(J["head"], J["head"] + (0, 0, .2)), **{f"{a}{s}": (J[a + s], (J[b + s] if b else tip(s))) for s in "RL" for a, b in (("ua", "fa"), ("fa", "ha"), ("ha", None), ("th", "sh"), ("sh", "fo"))}, **{"fo" + s: (J["fo" + s], J["fo" + s] + (0, -.15, -.05)) for s in "RL"})


def weights(w, v, bones, soft=.045):
    _, S = segs(w); D = []
    for b in bones:
        a, e = S[b]; u = e - a; t = np.clip((v - a) @ u / (u @ u), 0, 1); D.append(np.linalg.norm(v - a - t[:, None] * u, axis=1))
    D = np.array(D).T; q = np.exp(-((D - D.min(1, keepdims=True)) / soft) ** 1.5 * 2); W = np.zeros((len(v), len(BONES)), np.float32); W[:, [BI[b] for b in bones]] = q; return W / W.sum(1, keepdims=True)


def skirt_weights(w, v):
    """Torso cloth: the skirt follows both thighs, more so low down and at the sides."""
    W = weights(w, v, ["pelvis", "spine", "chest", "uaR", "uaL"], .05); z = np.clip((w.hipz + .03 - v[:, 2]) / (w.thigh * .75), 0, 1) ** .8 * .92; s = 1 / (1 + np.exp(-v[:, 0] / (.035 * w.k))); W *= (1 - z)[:, None]; W[:, BI["thL"]] += z * s; W[:, BI["thR"]] += z * (1 - s); lo = np.clip((w.shin + .10 * w.H - v[:, 2]) / (.12 * w.H), 0, 1) * .5; 
    for a, b in (("thL", "shL"), ("thR", "shR")): m = W[:, BI[a]] * lo; W[:, BI[a]] -= m; W[:, BI[b]] += m
    return W
