"""Episode 2 shots. The northern people wear blue, the southern people wear red, mixed families wear purple.
Set, lights, aerial camera and a few places come from the pilot's scene kit; all numbers come from this episode's run."""
import importlib.util, json, math
from pathlib import Path
import numpy as np
from mathutils import Vector
from worldlab.render import assets as A, core as C, island as I
from worldlab.render.core import Cam, hexc, lerp, smooth

W = H = EV = None; ROOT = Path(__file__).resolve().parents[2]
_s = importlib.util.spec_from_file_location("kit", ROOT / "experiments/pilot_island/shots.py"); K = importlib.util.module_from_spec(_s); _s.loader.exec_module(K)
NC = ["#2f6fb5", "#3f86c9", "#27568f"]; SC = ["#c8452f", "#d9663a", "#a93a2c"]; MC = ["#8a4fb0", "#a066c4", "#74409a"]; LAST = []


class Set(K.Set):
    stone = False
    def __init__(s, *a, **k): super().__init__(*a, **k); LAST[:] = [s]
    def huts(s, L, *a):
        """Late shots (year 540 on) get stone houses instead of thatched huts."""
        if Set.stone: s.town([(x * 1.15, y + 3) for x, y in L], [2, 3, 2, 2, 3, 2, 2][:len(L)], 6.3, .8, lambda x, y: 0)
        else: super().huts(L, *a)
    def folk(s, side, *a, **k): p = s.person(*a, **k); dress(p, side, len(s.P)); return p


K.Set = Set


def dress(p, side, i=0):
    """n = northern (blue), s = southern (red), m = family on both sides (purple)."""
    m = A.mat(dict(n=NC, s=SC, m=MC)[side][i % 3])
    for o in (p.body, *p.arm): o.material_slots[2].link = "OBJECT"; o.material_slots[2].material = m


def dressed(f, sides):
    """Dress everybody of a borrowed scene; sides(i, person, n) -> n / s / m."""
    def g(D):
        up = f(D); P = LAST[0].P
        for i, p in enumerate(P): dress(p, sides(i, p, len(P)), i)
        return up
    return g


mixture = lambda qn, qs: (lambda i, p, n: "n" if (i * .618) % 1 < qn else "s" if (i * .618) % 1 < qn + qs else "m")
CELL = dict(n=(31, 25), s=(74, 35)); FR = K.FR


def village(D, side, look="day", a=0, crowd=14, act="work", sides=None, rs=3, huts=7):
    s = Set(D, look, CELL[side], "beach" if side == "s" else "meadow", 5 if side == "s" else 9, 6500, 26, rs); r = s.r; s.huts([(-13, 13), (-6.5, 20), (3, 23), (11, 18), (16.5, 12), (-15, 22), (19, 23)][:huts]); b = [A.basket(i, c) for i, c in enumerate(FR)]
    s.fire(1.5, 6, 1, 90); s.ring(1.5, 6, 7, 2.0, gap=-1.57)
    for i in range(crowd):
        x, y = -8 + 16 * ((i * .618) % 1), 1.5 + 11 * i / crowd
        if math.hypot(x - 1.5, y - 6) < 3: y += 5
        k = i % 4; s.person(x, y, r.uniform(0, 6.28), ["walk", "carry", "talk", "tend"][k], int(r.integers(6, 66)), v=1.0 if k < 2 else 0, **(dict(carry=b[i % 4]) if k == 1 else {}))
    for i in range(6): s.put(b[i % 4], -3.6 + i * .7, .3 + .3 * (i % 2), i, 1.1)
    for i, p in enumerate(s.P): dress(p, sides(i, p, len(s.P)) if sides else side, i)
    return s.cam(*[((0, (-5.0, -6.2, 1.5), (0, 5, 1.0), 32, 2.6), (1, (-2.0, -7.0, 2.1), (.6, 5, 1.0), 32, 2.8)), ((0, (4.6, -3.4, 1.3), (-1, 5.2, .9), 38, 2.2), (1, (2.4, -4.2, 1.5), (0, 5.4, .9), 38, 2.2)), ((0, (0, -9, 4.2), (0, 6, .8), 30, 3.4), (1, (0, -13, 6.6), (0, 7, .8), 30, 3.6))][a])


def landing(D, side, a=0):
    s = Set(D, "gold" if side == "s" else "mist", (74, 35), "beach", 5 if side == "s" else 12, 6000, 26, 4 if side == "s" else 9); b = [A.basket(i, c) for i, c in enumerate(FR)]
    for i, x in enumerate((-11, -5, 2, 9, 15)): s.put(A.boat(i), x, -18.5 + i % 2, 1.4 + i * .15, 1.4)
    for i in range(34):
        x = -9 + (i % 9) * 2.1 + s.r.normal(0, .3); y = -13 + (i // 9) * 3.2 + s.r.normal(0, .4); ch = i % 6 == 4
        s.folk(side, x, y, 1.57 + s.r.normal(0, .15), "walk" if ch or i % 3 else "carry", int(s.r.integers(4, 11)) if ch else None, v=.9, **({} if ch or i % 3 else dict(carry=b[i % 4])))
    return s.cam((0, (-7.5 if side == "s" else 8, 5, 2.2), (0, -12, 1), 32, 3), (1, (-4 if side == "s" else 4, 6.5, 2.7), (0, -11, 1), 32, 3))


def meet(D, a=0, mode="stand", look="gold", n=22):
    """Two peoples and the gap between them. mode: stand, vanish (the northern side empties), one (the last person goes)."""
    s = Set(D, look, (60, 24), "meadow", 14, 7500, 26, 21); out = []
    for sd in (-1, 1):
        for i in range(n):
            row, k = divmod(i, 6); p = s.folk("n" if sd < 0 else "s", sd * (2.4 + row * .95 + s.r.uniform(-.1, .1)), .2 + k * 1.05 + row * .2 + s.r.uniform(-.15, .15), 0 if sd < 0 else math.pi, "idle", int(s.r.integers(6, 70)))
            if sd < 0: out.append((p, p.k))
    if mode != "stand":
        s.r.shuffle(out)
        def go(t):
            for j, (p, k) in enumerate(out):
                q = smooth(0, .5, t - (.08 + .72 * j / len(out)) * D) if mode == "vanish" else (0 if j == 0 else 1)
                if mode == "one" and j == 0: q = smooth(0, .7, t - .62 * D)
                p.root.scale = (max(k * (1 - q), .001),) * 3
        s.fn.append(go)
        if mode == "one": o = out[0][0]; o.loc = Vector((-1.6, 1.6, s.z(-1.6, 1.6)))
    return s.cam(*[((0, (0, -6.2, 1.35), (0, 3, 1.05), 27, 3), (1, (0, -4.6, 1.3), (0, 3, 1.05), 27, 3)), ((0, (-1.4, -4.4, 1.5), (-1.6, 2.4, .9), 32, 2.4), (1, (-1.1, -3.4, 1.4), (-1.6, 2.4, .9), 34, 2.4)), ((0, (-7, -5.4, 2.6), (0, 3, .8), 30, 3), (1, (-3.6, -7.2, 3.4), (0, 3, .8), 30, 3))][a])


def family(D, a=0, look="night", babe=2, extra=0, mixed_crowd=False):
    """One parent from each side and the first child of both."""
    s = Set(D, look, CELL["n"], "meadow", 9, 7000, 24, 7); s.fire(0, 3.6, 1.1, 130); s.huts([(-7, 11), (6, 13), (0, 18)])
    s.folk("n", -.72, 1.7, .15, "idle", 27, True); s.folk("s", .74, 1.75, 3.0, "idle", 29, False); c = s.person(0, 1.35, -1.57, "idle", babe); dress(c, "m", 1)
    if look == "night": C.point((-1.4, -.9, s.z(0, 0) + 2.0), (1, .80, .56), 80, .4)
    for i in range(extra): t = i / max(extra, 1) * 3.0 + .1; s.folk("ns"[i % 2] if not mixed_crowd else "m", 5.0 * math.cos(t), 3.6 + 3.8 * math.sin(t), t + math.pi, ["idle", "cheer"][i % 2])
    return s.cam(*[((0, (-1.7, -2.9, 1.3), (0, 1.6, .75), 40, 2.0), (1, (-.5, -2.5, 1.0), (0, 1.6, .7), 44, 2.0)), ((0, (.2, -1.6, .72), (0, 1.4, .56), 46, 1.8), (1, (-.3, -1.35, .68), (0, 1.4, .56), 50, 1.8)), ((0, (1.6, -3.6, 1.2), (0, 2, .8), 36, 2.4), (1, (.4, -8.6, 3.4), (0, 3, .9), 30, 3))][a])


def custom(D, a):                                 # food, music, burials of the two sides
    if a == 0:
        s = Set(D, "gold", (60, 24), "meadow", 14, 6000, 24, 8); b = [A.basket(i, c) for i, c in enumerate(FR)]; pt = [A.pot(i) for i in range(6)]
        for i in range(8): s.put(b[2 + i % 2], -3.6 + (i % 4) * .62, .2 + (i // 4) * .7, i, 1.1); s.put(pt[i % 6], 1.5 + (i % 4) * .6, .2 + (i // 4) * .7, i, 1.1)
        s.put(A.fish_rack(1), 3.6, 3.0, .3)
        for i in range(5): s.folk("n", -3.8 + i * .7, 1.9 + .3 * (i % 2), -1.2, ["tend", "idle", "talk"][i % 3]); s.folk("s", 1.2 + i * .7, 1.9 + .3 * (i % 2), -1.9, ["tend", "talk", "idle"][i % 3])
        return s.cam((0, (-4.6, -3.8, 1.4), (-2, 1, .6), 36, 2.4), (1, (4.0, -4.2, 1.5), (2, 1, .6), 36, 2.4))
    s = Set(D, "dusk", CELL["n"], "meadow", 9, 7000, 24, 6); m = [A.mound(i) for i in range(4)]
    for i in range(6): s.put(m[i % 4], -5.2 + (i % 3) * 1.6, 2.2 + (i // 3) * 2.4, 1.57, .8)
    s.fire(3.4, 4, .9, 100)
    for i in range(6): t = i / 6 * 6.283; s.folk("s", 3.4 + 1.9 * math.cos(t), 4 + 1.9 * math.sin(t), t + math.pi, "cheer" if i % 2 else "sit")
    for i in range(4): s.folk("n", -5.0 + i * .9, .9, 1.5, "idle", stern=True)
    return s.cam((0, (-3.4, -5.4, 1.5), (-1, 3, .9), 32, 2.6), (1, (.8, -5.8, 1.7), (0.6, 3.4, .9), 32, 2.6))


def woods(D, a):                                  # a scout sees smoke that is not his
    s = Set(D, "mist", (60, 24), "meadow", 14, 9000, 40, 13); r = s.r; T = [A.tree_broad(i) for i in range(5)]; bu = [A.bush(i) for i in range(3)]
    for i in range(46):
        x, y = r.uniform(-17, 17), r.uniform(3, 34)
        if abs(x - .02 * y) < 2.2: x += 4 * np.sign(x + .01)
        s.put(T[i % 5], x, y, i, r.uniform(.9, 1.3)); s.put(bu[i % 3], x + r.uniform(-2, 2), y - 1.2, i, .8)
    p = s.folk("n", 0, 2.4, 1.57, "walk", 31, True, v=.8, carry=A.spear())
    if a:
        s.fire(0, 30, 1.2, 160); m = C.M("smoke"); mt = m.done(m.n("ShaderNodeMixShader", {0: .16, 1: m.n("ShaderNodeBsdfTransparent").outputs[0], 2: m.bsdf(hexc("e9ddd0"), .9)}).outputs[0], False); b = C.Build(3); b.ico((0, 0, 0), 1, 0, 3, jitter=.25); me = b.mesh("puff", [mt]); z = s.z(0, 30); O = [C.obj(me, "puff") for _ in range(14)]
        def puff(t):
            for i, o in enumerate(O): u = ((i / 14) + t * .05) % 1; o.location = (u * 2.6 + .4 * math.sin(i * 2.1), 30, z + 1 + u * 15); o.scale = (.5 + 1.9 * u,) * 3
        s.fn.append(puff)
        for i in range(4): s.folk("s", -1.8 + i * 1.2, 28.6 + i % 2, -1.57, "idle")
        return s.cam((0, (-.9, -1.4, 1.75), (0, 14, 2.6), 36, 4), (1, (-.7, -.2, 1.75), (0, 20, 3.4), 40, 5))
    return s.cam((0, (3.0, 9.0, 1.2), (0, 2.4, 1.1), 36, 2.4), (1, (2.2, 7.8, 1.3), (0, 3.0, 1.1), 38, 2.4))


def writing(D, a):                                # the first written wall: invented signs, no real script
    s = Set(D, "gold", (60, 24), "meadow", 10, 3500, 30, 5); r = np.random.default_rng(6); b = C.Build(4); b.box((0, 0, 1.2), (5.2, .3, 2.5), 0); y = -.165
    for row in range(5):
        x = -2.2
        while x < 2.1:
            w = r.uniform(.16, .26); z = 2.05 - row * .40
            for _i in range(int(r.integers(2, 5))):
                if r.random() < .5: b.box((x + r.uniform(0, w), y, z + r.uniform(-.03, .03)), (.028, .03, r.uniform(.12, .24)), 1)
                else: b.box((x + w / 2, y, z + r.uniform(-.11, .11)), (w, .03, .028), 1)
            x += w + (.10 if r.random() < .75 else .26)
    s.put(b.mesh("written", [A.mat("#c9ab7c"), A.mat("#2a1d16")]), 0, 4.0); s.town([(-12, 9), (12, 9), (-6, 16), (6, 16)], [2, 3, 2, 2], 6.4)
    p = [s.person(-1.5, 3.2, 1.3, "tend", 38, True), s.person(1.3, 2.3, 1.9, "idle", 8), s.person(2.0, 2.4, 1.7, "idle", 33, False), s.person(-2.7, 2.6, 1.0, "idle", 60)]
    for i, q in enumerate(p): dress(q, "msmm"[i], i)
    return s.cam(*[((0, (-2.6, -4.4, 1.7), (0, 3.6, 1.2), 34, 2.6), (1, (-.6, -3.2, 1.6), (0, 3.7, 1.3), 36, 2.6)), ((0, (-1.9, .9, 1.7), (-.5, 3.85, 1.6), 40, 2.4), (1, (1.2, .9, 1.6), (.7, 3.85, 1.4), 40, 2.4))][a])


def trade(D, a=0, look="day", n=3, busy=False):
    s = Set(D, look, (74, 35) if not busy else (60, 24), "beach" if not busy else "meadow", 5, 6500, 24, 17); b = [A.basket(i, c) for i, c in enumerate(FR)]; pt = [A.pot(i) for i in range(6)]
    for i in range(3 if not busy else 9): s.put(b[i % 4], -1.0 - (i % 3) * .55, .2 + (i // 3) * .6, i, 1.05); s.put(pt[i % 6], 1.0 + (i % 3) * .5, .2 + (i // 3) * .6, i, 1.1)
    for i in range(n): s.folk("n", -1.7 - .9 * (i // 2) - .2 * (i % 2), .7 + 1.1 * (i % 3), .1, ["talk", "idle", "carry"][i % 3], **(dict(carry=b[1]) if i % 3 == 2 else {})); s.folk("s", 1.7 + .9 * (i // 2) + .2 * (i % 2), .7 + 1.1 * (i % 3), 3.05, ["idle", "talk", "carry"][i % 3], **(dict(carry=pt[2]) if i % 3 == 2 else {}))
    if a == 1:
        for p in s.P: d = -1 if p.loc.x < 0 else 1; p.face = math.pi if d < 0 else 0; p.act = "walk"; s.mv.append((p, p.loc.copy(), p.face, .9))
    return s.cam(*[((0, (-2.2, -4.0, 1.35), (0, .9, .75), 36, 2.4), (1, (1.2, -3.8, 1.3), (0, .9, .75), 38, 2.4)), ((0, (0, -4.6, 1.5), (0, 2, .8), 30, 2.8), (1, (0, -7.4, 2.6), (0, 2, .8), 28, 3))][a])


def feast(D, a=0, sides=None, look="night"):      # a wedding
    s = Set(D, look, (60, 24), "meadow", 14, 6500, 26, 23); s.fire(0, 6.6, 1.8, 320); s.huts([(-12, 15), (0, 20), (12, 15)]); s.folk("n", -.42, 3.2, -.75, "idle", 24, True); s.folk("s", .42, 3.2, -2.4, "idle", 26, False)
    for i in range(30):
        t = i / 30 * 6.283; R = 4.4 + 1.2 * (i % 2)
        if abs((t + 1.571 + math.pi) % 6.283 - math.pi) < .5: continue
        p = s.person(R * math.cos(t), 4.6 + R * math.sin(t), t + math.pi, "cheer" if i % 3 else "idle"); dress(p, sides(i, p, 30) if sides else "ns"[math.cos(t) > 0], i)
    C.point((-1.8, -.4, s.z(0, 0) + 2.6), (1, .80, .56), 170, .5); C.point((1.8, .2, s.z(0, 0) + 2.4), (1, .74, .5), 90, .5)
    return s.cam(*[((0, (-2.0, -4.6, 1.8), (0, 4, 1.1), 32, 2.6), (1, (.6, -2.6, 1.4), (0, 3.4, 1.05), 38, 2.4)), ((0, (0, -.6, 1.25), (0, 3.2, 1.05), 42, 2.0), (1, (0, -6.4, 3.0), (0, 4.4, 1.0), 30, 3))][a])


def fading(D, n0, n1, look="gold", a=0):
    """A crowd of today; the blue ones are the people still belonging to the north alone."""
    s = Set(D, look, CELL["n"], "meadow", 9, 6000, 26, 29); s.town([(-15, 16), (-7, 20), (2, 22), (10, 19), (17, 14)], [2, 1, 2, 2, 1], 6.3, .8 if look != "gold" else 0, lambda x, y: 0); B = []
    for i in range(60):
        x = -7.6 + (i % 12) * 1.38 + s.r.normal(0, .14); y = .4 + (i // 12) * 1.6 + s.r.normal(0, .14); p = s.folk("m" if i % 7 else "s", x, y, -1.57 + s.r.normal(0, .4), ["idle", "talk"][i % 2], int(s.r.integers(6, 70)))
        if (i * 37) % 60 < n0: q = s.folk("n", x, y, -1.57, "idle", 20 + i % 45); B.append((q, q.k, p, p.k))
    def go(t):
        for j, (q, k, p, kp) in enumerate(B): u = smooth(0, .6, t - (.12 + .7 * j / len(B)) * D) if j >= n1 else 0; q.root.scale = (max(k * (1 - u), .001),) * 3; p.root.scale = (max(kp * u, .001),) * 3
    s.fn.append(go); return s.cam(*[((0, (-4.6, -5.6, 2.2), (0, 3, .8), 32, 2.8), (1, (-1.0, -6.4, 2.6), (0, 3, .8), 32, 2.8)), ((0, (3.2, -4.0, 1.5), (-.6, 2.4, .9), 36, 2.4), (1, (.6, -4.6, 1.7), (-.4, 2.6, .9), 36, 2.4))][a])


def last_two(D, n=2):
    s = Set(D, "dusk", (74, 35), "beach", 5, 6000, 26, 31); p = [s.folk("n", -.5 + i, 0, -1.57 + .2 * (1 - 2 * i), "idle", 71 - 3 * i, i == 0) for i in range(2)]; k = [q.k for q in p]
    if not n: s.fn.append(lambda t: [setattr(q.root, "scale", (max(c * (1 - smooth(0, 1.2, t - (.25 + .3 * i) * D)), .001),) * 3) for i, (q, c) in enumerate(zip(p, k))])
    s.put(A.basket(2, FR[2]), 1.5, .4, 0, 1.0); return s.cam((0, (-1.6, 4.0, 1.7), (0, -4, 1.0), 34, 2.6), (1, (0, 5.2, 1.9), (0, -5, 1.1), 34, 2.8))


# ------------------------------------------------------------------ the island, coloured by ancestry
def tint(q): return lerp(np.array(hexc("0a5cff")[:3]), np.array(hexc("ff2408")[:3]), np.clip(q, 0, 1))


def chart(D, y0, y1, look, k0, k1, c=(0, 0), size=1.0, only=None, **k):
    """Aerial move with a coloured beacon over each village: blue = northern ancestry, red = southern."""
    st = json.loads((ROOT / "runs/two_civilizations/sim/stats.json").read_text()); box = []; up = K.air(D, y0, y1, look, k0, k1, c, extra=box.append, **k); isl = box[0]; Q = {}
    for i, (x, y, z) in isl.cent.items():
        b = C.Build(5); b.ico((0, 0, 0), 1, 0, 3); b.tube([(0, 0, -6), (0, 0, 0)], [.10, .16], 0, 8)
        m = C.M(f"tint{i}"); e = m.n("ShaderNodeEmission", {"Strength": .9 if look in ("night", "dusk") else 1.15}); mt = m.done(e.outputs[0], False); o = C.obj(b.mesh(f"beacon{i}", [mt]), "beacon", (x, y, z)); o.visible_shadow = False; Q[i] = (o, e, z)
    p0, p1 = k.get("pause", (.3, .8))
    def go(t):
        up(t); u = float(np.clip((t - p0) / max(D - p0 - p1, .1), 0, 1)); yr = lerp(y0, y1, u); T = isl.h.towns(yr); a = int(yr // 5) * 5; b_ = min(a + 5, 1000); f = (yr - a) / 5; A0, A1 = (st[v]["share_b"] for v in (a, b_))
        for i, (o, e, z) in Q.items():
            n = T[i][3] if i in T else 0; v0, v1 = A0.get(str(i)), A1.get(str(i)); v0 = v1 if v0 is None else v0; v1 = v0 if v1 is None else v1
            if n < 5 or v0 is None or (only and i not in only): o.scale = (.001,) * 3; continue
            s = size * (.42 + .02 * math.sqrt(n)); o.location.z = z + 1.6 + s * 5; o.scale = (s,) * 3; e.inputs["Color"].default_value = (*tint(lerp(v0, v1, f)), 1)
    return go


def isles(D, mode):
    """Sixteen real terrains with their real landing sites; the lights show what the 1,000 recorded years did."""
    from worldlab.sim.terrain import make_island
    R = json.loads((ROOT / "runs/two_civilizations/sim/ensemble.json").read_text()); two_, one_ = R[:16], R[16:]; K.light((("2c4570", .0016, .6), (24, 238, .95, 4.4, (1, .80, .62), 1.5, "1a2f5c", "5a78ac")))(); sp, L = 21, 18; lin = lambda h: np.array(hexc(h)[:3]); g = np.linspace(-.5, .5, 192) * L; X, Y = np.meshgrid(g, -g); m = C.M("isl"); mt = m.done(m.bsdf(m.attr("col").outputs["Color"], .9, m.bump(m.noise(6, 3), .4, .08))); BL = []
    GL = dict(n=C.glow("north", "0a5cff", 2.2), s=C.glow("south", "ff2408", 2.2), g=C.glow("gold", "ffc45c", 5), r=C.glow("war", "ff1a10", 6))
    for i, e in enumerate(two_):
        w = make_island(e["seed"]); z = w.height[::2, ::2]; px, py = (i % 4 - 1.5) * sp, (1.5 - i // 4) * sp; Z = np.where(z > 0, z / 100 * 1.5 * L / 160 * 1.6, -.25); c = lin("35552b") * np.ones(z.shape + (3,)); c = lerp(c, lin("857c70"), smooth(420, 700, z)[..., None]); c = lerp(c, lin("e9edf2"), smooth(900, 1020, z)[..., None]); c = lerp(c, lin("e3cd9b"), (1 - smooth(4, 26, z))[..., None])
        me = I.grid_mesh(X + px, Y + py, Z, "w"); I.add_attr(me, "col", c.reshape(-1, 3)); me.materials.append(mt); C.obj(me, "w"); n = z.shape[0]
        def beam(cell, col, h=5.0, r=.16):
            a, b_ = (min(int((v + .5) / 96 * n), n - 1) for v in cell); b = C.Build(i); b.tube([(0, 0, 0), (0, 0, h)], [r, r * .4], 0, 8); b.ico((0, 0, h), r * 3.4, 0, 2); o = C.obj(b.mesh("beam", [GL[col]]), "beam", (px + X[a, b_], py + Y[a, b_], Z[a, b_])); o.visible_shadow = False; return o
        A_, B_ = e["sites"]; mid = [(A_[0] + B_[0]) // 2, (A_[1] + B_[1]) // 2]; d0 = .10 + i * .035
        if mode == "together": s0 = one_[i]["sites"][0]; BL += [(beam(s0, "n", 4.4), "on", d0), (beam((s0[0], s0[1] + 3), "s", 4.4), "on", d0)]
        elif mode in ("child", "child2"): BL.append((beam(mid, "g", 5.5, .22), "on" if mode == "child" else "stay", d0))
        elif mode == "war": BL += [(beam(mid, "r", 5.5, .22), "on", d0)] if e["cross"] else []
        elif mode == "after": BL += [(beam(q, col), "stay", 0) for q, col, k in ((A_, "n", "a"), (B_, "s", "b")) if not e["gone"][k]]
        else: BL += [(beam(q, col), "off" if mode == "gone" and e["gone"][k] else "on" if mode == "intro" else "stay", .15 + .7 * (e["gone"][k] or 0) / 1000 if mode == "gone" else d0) for q, col, k in ((A_, "n", "a"), (B_, "s", "b"))]
    S = C.M("sea16"); C.obj(C.mesh_from([(-400, -400, 0), (400, -400, 0), (400, 400, 0), (-400, 400, 0)], [(0, 1, 2, 3)], "sea", [S.done(S.bsdf(hexc("0b2c44"), .16, S.bump(S.noise(.8, 3), .25, .1), spec=.5))]))
    ks = dict(intro=[((-28, -36, 9), (-31, 32, 0)), ((-14, -78, 46), (0, 0, 0))], after=[((-34, -60, 30), (-4, 0, 0)), ((-52, -48, 34), (-4, 2, 0))], gone=[((0, -70, 44), (0, -2, 0)), ((8, -80, 52), (0, -1, 0))], lang=[((40, -56, 28), (4, 2, 0)), ((24, -70, 38), (2, 0, 0))], war=[((34, -64, 34), (0, -2, 0)), ((10, -74, 42), (0, -2, 0))], child2=[((20, -40, 20), (0, 4, 0)), ((30, -58, 30), (0, 2, 0))], child=[((-10, -74, 42), (0, -2, 0)), ((0, -84, 56), (0, 0, 0))], together=[((-44, -34, 16), (-6, 6, 0)), ((-50, -56, 30), (-2, 2, 0))])[mode]; cam = Cam([(0, *ks[0], 34, 5), (D, *ks[1], 34, 5)], dof_scale=30)
    def up(t):
        for o, w, at in BL: q = smooth(0, .35, t - at * D); h = 1 if w == "stay" else q if w == "on" else 1 - q; o.scale = (1, 1, max(h, .001)); o.hide_render = bool(h < .01)
        cam.apply(t)
    return up


LATE = "a22c a28a a28b a30a a30b a31a a31b a34b a38b a39a".split()


def _bind(k, f):
    def g(D): K.W, K.H, K.EV = W, H, EV; Set.stone = k in LATE; return f(D)
    return g


_ = lambda f, *p, **k: (lambda D: f(D, *p, **k)); P_ = lambda name: K.SHOTS[name]; ev = lambda i, p, n: "ns"[i % 2]; both = mixture(.12, .14); most = mixture(.02, .08)
sidewar = lambda l, r: (lambda i, p, n: l if i < n // 2 else r); half = mixture(.25, .25); air = lambda *p, **k: (lambda D: K.air(D, *p, **k))
o1, o2 = ((-70, -96, 44), (-4, 0, 0)), ((-40, -112, 50), (0, 0, 0)); hi = ((10, -120, 74), (0, -4, 0)); hi2 = ((-16, -124, 84), (0, -2, 0))
SHOTS = {
 "a01a": _(meet), "a01b": _(meet, 2, "vanish"), "a01c": _(meet, 1, "one", "dusk"), "a01d": dressed(P_("f13a"), ev), "a01e": _(family, 0, "gold"),
 "a02a": _(landing, "n"), "a02b": _(landing, "s"), "a02c": _(chart, 0, 0, "gold", ((-96, -40, 40), (-4, 4, 0)), ((-84, -78, 48), (0, 0, 0)), size=2.2), "a03a": _(custom, 0), "a03b": _(custom, 1), "a03c": _(village, "s", "gold", 1),
 "a04a": _(meet, 0, "stand", "mist"), "a04b": _(trade, 0, "gold"), "a04c": dressed(P_("f07a"), lambda *a: "n"), "a04d": air(0, 5, "day", o1, o2), "a05a": _(woods, 0), "a05b": _(woods, 1), "a06a": _(meet, 2, "stand", "day"), "a06b": _(village, "s", "day", 2),
 "a07a": _(trade, 1), "a07b": _(chart, 11, 50, "day", ((-30, -100, 46), (-6, 0, 0)), ((-54, -92, 42), (-6, 0, 0)), size=1.8), "a07c": _(chart, 50, 50, "dusk", ((-50, -70, 30), (-8, 4, 0)), ((-64, -50, 34), (-8, 4, 0)), size=1.6, lights=.8), "a08a": _(village, "n", "gold", 0, 18), "a08b": _(village, "s", "gold", 0, 18, rs=6),
 "a09a": dressed(P_("f07b"), lambda *a: "n"), "a09b": dressed(P_("f09a"), lambda *a: "n"), "a10a": _(family, 1), "a10b": _(family, 0), "a10c": _(family, 2, "dusk", 2, 14), "a11a": dressed(P_("f09b"), lambda *a: "s"), "a11b": _(chart, 80, 200, "day", hi, hi2, size=1.5),
 "a12a": _(meet, 1, "stand", "mist"), "a12b": _(chart, 200, 200, "gold", ((50, -80, 36), (6, 0, 0)), ((30, -96, 44), (2, 0, 0)), size=1.5), "a12c": _(village, "n", "gold", 1, 14, sides=mixture(.35, .35)), "a13a": _(feast, 0),
 "a14a": dressed(P_("f16a"), lambda *a: "s"), "a14b": air(60, 76, "gold", ((-60, 10, 26), (-22, 26, 0)), ((-48, -6, 30), (-22, 26, 0)), fires=True), "a14c": dressed(P_("f06a"), half), "a15a": dressed(P_("f18a"), ev), "a16a": _(chart, 284, 284, "night", ((-14, -36, 20), (-12, 2, 0)), ((-12, -30, 16), (-12, 2, 0)), c=8, size=1.0, lights=2.6, only=(4, 8)),
 "a16b": dressed(P_("f12a"), sidewar("n", "s")), "a16c": dressed(_(K.battle, 2), sidewar("s", "s")), "a16d": dressed(P_("f12b"), lambda *a: "s"), "a17a": _(chart, 284, 290, "dawn", hi2, hi, size=1.5), "a17b": dressed(P_("f19a"), mixture(.23, .25)),
 "a18a": air(336, 336, "dusk", ((-40, -80, 34), (-2, 0, 0)), ((-20, -92, 42), (0, 0, 0)), lights=5, dark=lambda i, u: K.spread(i, u, 336)), "a18b": dressed(P_("f20a"), half), "a18c": _(village, "n", "night", 0, 8, sides=half), "a18d": dressed(P_("f05b"), half),
 "a19a": dressed(P_("f22b"), sidewar("s", "s")), "a19b": dressed(_(K.battle, 1), sidewar("s", "s")), "a19c": air(352, 440, "dusk", ((70, -76, 34), (10, -4, 0)), ((88, -48, 38), (12, 0, 0)), lights=1.0), "a20a": air(440, 482, "grey", ((-90, -60, 36), (-4, 0, 0)), ((-100, -24, 42), (0, 0, 0))), "a20b": dressed(_(K.battle, 0), sidewar("n", "s")), "a20c": dressed(_(K.after, 1), ev),
 "a21a": dressed(_(K.battle, 1), both), "a21b": dressed(_(K.battle, 2), both), "a22a": dressed(P_("f29a"), both), "a22b": _(chart, 794, 794, "night", ((60, -70, 32), (8, -4, 0)), ((38, -88, 40), (4, -2, 0)), size=1.3, lights=2.0), "a22c": _(village, "s", "dusk", 1, 14, sides=both, rs=12),
 "a23a": dressed(P_("f25b"), both), "a23b": dressed(P_("f21c"), both), "a23c": dressed(P_("f27a"), both), "a23d": air(500, 600, "gold", ((-96, -50, 38), (-4, 2, 0)), ((-84, -88, 46), (0, 0, 0))), "a24a": _(trade, 0, "gold", 6, True), "a24b": _(chart, 500, 600, "day", ((66, -84, 40), (10, -6, 0)), ((40, -104, 50), (6, -4, 0)), size=1.3),
 "a25a": dressed(P_("f20a"), both), "a25b": air(663, 663, "night", ((-30, -88, 40), (0, 2, 0)), ((-12, -106, 54), (0, 0, 0)), lights=2.6, dark=lambda i, u: K.spread(i, u, 663)), "a25c": dressed(P_("f30a"), both), "a25d": dressed(P_("f05a"), both), "a25e": air(731, 731, "night", ((50, -78, 34), (6, -2, 0)), ((70, -66, 40), (8, 0, 0)), lights=2.4, dark=lambda i, u: K.spread(i, u, 731)),
 "a26a": dressed(P_("f15a"), both), "a26b": _(writing, 0), "a26c": _(writing, 1), "a27a": dressed(P_("f25a"), both), "a27b": _(fading, 12, 12), "a27c": _(fading, 12, 6, "gold", 1), "a27d": _(fading, 6, 1, "dusk"), "a28a": _(village, "n", "gold", 0, 16, sides=most, rs=14), "a28b": _(feast, 0, most, "dusk"), "a28c": _(last_two), "a28d": _(last_two, 0),
 "a29a": _(meet, 2, "vanish", "dusk"), "a30a": _(feast, 1, most), "a30b": _(village, "n", "gold", 2, 20, sides=most, rs=22), "a30c": _(custom, 0), "a30d": _(chart, 940, 940, "gold", ((-20, -60, 26), (0, 0, 0)), ((-6, -112, 62), (0, -2, 0)), size=1.3), "a30e": _(custom, 1), "a30f": dressed(P_("g05b"), most),
 "a31a": _(village, "s", "gold", 0, 18, sides=mixture(0, .5)), "a31b": _(village, "s", "day", 2, 18, sides=mixture(0, .08), rs=8), "a32a": dressed(P_("f27b"), most), "a32b": air(1000, 1000, "dawn", ((-22, 28, 14), (0, 0, .6)), ((-40, 56, 28), (0, -4, 0)), lights=.3), "a32c": dressed(P_("g04a"), most),
 "a33a": _(chart, 1000, 1000, "dusk", ((20, -130, 60), (0, 0, 0)), ((30, -170, 96), (0, 0, 0)), size=1.3, lights=1.0), "a33b": _(isles, "intro"), "a33c": _(isles, "gone"), "a33d": _(isles, "after"), "a33e": _(chart, 554, 560, "dusk", ((-60, -84, 40), (-2, 0, 0)), ((-40, -100, 48), (0, 0, 0)), size=1.3, lights=1.0), "a33f": dressed(P_("f19a"), half), "a34a": _(isles, "lang"), "a34b": _(family, 2, "dusk", 9, 14, True), "a35a": _(isles, "war"), "a35b": _(isles, "child"),
 "a36a": _(isles, "together"), "a36b": dressed(_(landing, "s"), ev), "a36c": air(0, 0, "day", ((-80, -70, 30), (-4, 0, 0)), ((-60, -92, 38), (0, 0, 0))), "a36d": dressed(P_("f13a"), ev), "a36e": dressed(P_("f07b"), half), "a37a": _(meet, 0, "stand", "dusk"), "a37b": _(feast, 0), "a37c": air(0, 0, "dawn", ((40, -90, 34), (4, 0, 0)), ((20, -104, 44), (0, 0, 0))),
 "a38a": dressed(P_("f22b"), sidewar("n", "s")), "a38b": _(feast, 1), "a39a": _(family, 1, "gold", 6), "a11c": _(village, "s", "gold", 1, 16, sides=mixture(.4, .5), rs=17), "a12d": _(chart, 200, 200, "day", ((-60, 40, 34), (-8, 6, 0)), ((-44, 66, 44), (-4, 0, 0)), size=1.5), "a17c": _(feast, 1, half), "a22d": dressed(_(K.battle, 0, True), sidewar("s", "s")), "a22e": _(chart, 736, 736, "night", ((-60, -76, 30), (-4, 0, 0)), ((-46, -92, 40), (0, 0, 0)), size=1.3, lights=2.0),
 "a26d": dressed(P_("g05a"), both), "a26e": air(743, 900, "day", ((-20, -130, 60), (0, 0, 0)), ((20, -124, 54), (0, 0, 0)), sun=25), "a28e": air(940, 940, "dusk", ((30, -96, 26), (0, 0, 1)), ((44, -110, 34), (0, 0, 1)), lights=1.2), "a28f": air(940, 940, "night", ((4, -110, 60), (0, -2, 0)), ((0, -134, 88), (0, 0, 0)), lights=2.2), "a32d": dressed(P_("f19b"), most), "a35c": _(isles, "child2"),
 "a40a": dressed(P_("g05a"), most), "a40b": air(0, 0, "dawn", ((-3, -26, 9), (0, 6, .8)), ((-1, -18, 6), (0, 6, .8)), 1, n=5)}
SHOTS = {k: _bind(k, f) for k, f in SHOTS.items()}
