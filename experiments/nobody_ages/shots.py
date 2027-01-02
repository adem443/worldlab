"""Episode 4 shots: an island where every grown body looks twenty-five.
Colour code: gold = settler 62, white = the other first settlers, any other colour = born on the island.
Grey hair exists only in scenes of the second island (AGING). Counts of people, jars and year slabs come from the run."""
import importlib.util, json, math
from pathlib import Path
import numpy as np
from mathutils import Vector
from worldlab.render import assets as A, core as C, island as I
from worldlab.render.core import Cam, hexc, lerp, smooth

W = H = EV = None; ROOT = Path(__file__).resolve().parents[2]; RUN = ROOT / "runs/nobody_ages/sim"; LAST = []; OLD = [False]; FLIP = [1]
_s = importlib.util.spec_from_file_location("ep3", ROOT / "experiments/million_each/shots.py"); E = importlib.util.module_from_spec(_s); _s.loader.exec_module(E); K = E.K; FR = K.FR; CELL = (60, 24); houses = E.houses; table = E.table
OTHER = ["#b5532f", "#3f6b6a", "#7b3b3f", "#5d7a45", "#4c5a7d", "#2f7f86", "#9a4a63"]; GOLD, WHITE = "#f2ae1c", "#f4efe4"


def dress(p, c):
    m = A.mat(c)
    for o in (p.body, *p.arm): o.material_slots[2].link = "OBJECT"; o.material_slots[2].material = m
    return p


class Set(K.Set.__mro__[1]):
    def __init__(s, *a, **k): super().__init__(*a, **k); s.q = np.random.default_rng(77); LAST[:] = [s]
    def person(s, x, y, face, act="idle", age=None, *a, **k):
        if not OLD[0] and age is not None and age > 20: age = 19 + int(age) % 7          # nobody on this island looks older
        if not OLD[0] and age is None: age = 18 + int(s.q.integers(0, 8))
        return dress(super().person(x, y, face, act, age, *a, **k), OTHER[int(s.q.integers(len(OTHER)))])
    def first(s, *a, **k): return dress(s.person(*a, **k), WHITE)
    def her(s, x, y, face, act="idle", **k):
        r, s.r = s.r, np.random.default_rng(62); p = dress(s.person(x, y, face, act, 25, True, **k), GOLD); s.r = r
        for o in (p.body, *p.arm, *p.leg):
            o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = A.mat(A.SKIN[2])
            if len(o.material_slots) > 1: o.material_slots[1].link = "OBJECT"; o.material_slots[1].material = A.mat(A.HAIR[0])
        return p
    def cam(s, *keys, **k):
        f = FLIP[0]; m = lambda p: (p[0] * f, p[1], p[2]); return super().cam(*[(q[0], m(q[1]), m(q[2]), q[3], q[4]) for q in keys], **k)
    def item(s, me, x, y, rot=0, k=1.0, dz=0.0): return s.put(me, x, y, rot, k, dz)


K.Set = E.Set = Set


def crowd(s, n, y0=5.5, y1=10, v=.9, seed=1):
    r = np.random.default_rng(seed); b = [A.basket(i, c) for i, c in enumerate(FR)]
    for i in range(n):
        x = -9 + 18 * ((i * .618) % 1); k = i % 3; s.person(x, lerp(y0, y1, i / max(n, 1)), [.05, 3.1, 1.5][k] + r.normal(0, .12), ["walk", "carry", "talk"][k], v=v if k < 2 else 0, **(dict(carry=b[i % 4]) if k == 1 else {}))


def her(D, a=0, look="gold", n=14, act="idle", rs=3, lit=0.0):
    """Settler 62 in the middle of ordinary life."""
    s = Set(D, look, CELL, "meadow", 10, 4200, 30, rs); houses(s, lit); s.her(0, 1.4, -1.57, act); crowd(s, n, 4.6, 9.5, seed=rs)
    return s.cam(*[((0, (-1.9, -3.4, 1.55), (0, 1.5, 1.05), 36, 2.2), (1, (-.5, -2.5, 1.5), (0, 1.5, 1.15), 40, 2.0)), ((0, (.75, -.25, 1.6), (.02, 1.4, 1.48), 46, 1.7), (1, (.15, -.05, 1.58), (.0, 1.4, 1.5), 50, 1.7)), ((0, (2.6, -1.6, 1.2), (-.1, 1.5, 1.15), 36, 2.0), (1, (1.0, -3.6, 1.9), (0, 2.2, 1.1), 32, 2.4))][a])


def hundred(D, n0=100, n1=100, a=0, look="gold", white=True, rs=12, she=True):
    """One hundred people on the beach; the number that stays standing is the number in the run."""
    s = Set(D, look, (74, 35), "beach", 5, 7000, 26, rs); r = s.r; out = []; od = np.random.default_rng(4).permutation(99)
    for j in range(100):
        x, y = -9 + (j % 20) * .95 + r.normal(0, .08), 2 + (j // 20) * 1.25 + r.normal(0, .05)
        if j == 10 and she: s.her(x, y, -1.57); continue
        age = int(r.integers(4, 15)) if j % 10 in (3, 7, 9) and n0 == 100 and white else 25; p = s.person(x, y, -1.57 + r.normal(0, .12), "idle", age); out.append((p, p.k))
        if white: dress(p, WHITE)
    out = [out[i] for i in od]; keep0, keep1 = n0 - she, n1 - she
    def go(t):
        for j, (p, k) in enumerate(out): g = 1.0 if j < keep1 else 0.0 if j >= keep0 else 1 - float(smooth(0, .6, t - (.10 + .66 * (keep0 - 1 - j) / max(keep0 - keep1, 1)) * D)); p.root.scale = (max(k * g, .001),) * 3
    s.fn.append(go); go(0); s.huts([(-13, 16), (-4, 20), (6, 20), (15, 16)])
    return s.cam(*[((0, (-7.0, -3.4, 1.6), (-1, 4, .9), 30, 2.8), (1, (-3.2, -4.6, 1.8), (0, 4, .9), 30, 3)), ((0, (0, -9.0, 3.6), (0, 4, .7), 28, 4), (1, (0, -11.5, 5.0), (0, 4, .6), 28, 4)), ((0, (2.4, -2.6, 1.5), (.3, 2.6, 1.0), 36, 2.2), (1, (1.2, -1.8, 1.45), (.4, 2.4, 1.05), 38, 2.2))][a])


def line(D, n=3, a=0, look="gold", rs=5):
    """A mother and the women who come after her. All of them look the same age."""
    s = Set(D, look, CELL, "meadow", 12, 5000, 28, rs); houses(s, 0 if look != "dusk" else .8); X = np.linspace(-.8 * (n - 1) / 2, .8 * (n - 1) / 2, n)
    for i, x in enumerate(X):
        st = s.q; s.q = np.random.default_rng(i + 3); R = s.r; s.r = np.random.default_rng(9 if n == 3 else 9 + i % 2); dress(s.person(x, 1.0 + .08 * (i % 2), -1.57 + .10 * (i - n / 2), ["idle", "talk"][i % 2], 25, True), ["#2f7f86", "#3f6b6a", "#4c5a7d", "#5d7a45", "#7b3b3f"][i % 5]); s.q, s.r = st, R
    crowd(s, 9, 5.5, 9, seed=3); return s.cam(*[((0, (-1.9, -3.1, 1.5), (0, 1, 1.05), 38, 2.0), (1, (.6, -2.8, 1.45), (0, 1, 1.1), 40, 2.0)), ((0, (-1.7, -1.5, 1.55), (.2, 1.0, 1.3), 42, 1.8), (1, (1.5, -1.6, 1.5), (-.1, 1.0, 1.3), 42, 1.8))][a])


def council(D, a=0, look="gold", n=7, whites=0, she=False, out=0, rs=7, empty=0, sad=False):
    """A ring of stumps: the seats of a village council. out = people standing outside the low wall."""
    s = Set(D, look, CELL, "meadow", 10, 4200, 30, rs); houses(s, 1.0 if look in ("night", "dusk") else 0); s.fire(0, 3.4, .55, 60 if look != "night" else 190); R = 2.1
    for i in range(n):
        q = 1.571 + (i - (n - 1) / 2) * 4.6 / n; x, y = math.cos(q) * R, 3.4 + math.sin(q) * R; s.item(A.stump(i), x, y, i, .92)
        if i < empty: continue
        k = dict(stern=sad); mid = i == n // 2; p = s.her(x, y, q + math.pi, "sit") if mid and she else s.first(x, y, q + math.pi, "sit", 25, **k) if abs(i - n // 2) <= (whites + she) // 2 and whites else s.person(x, y, q + math.pi, "sit", 52 + i * 4, **k); p.lift = .34
        f = p.pose; p.pose = (lambda t, p=p, f=f: (f(t), setattr(p.root, "location", p.root.location + Vector((0, 0, .27)))))
    if out:
        for i in range(5): s.item(A.wall_part(i, 2.6, .55), -5.2 + 2.6 * i, .15, 0)
        for i in range(out): s.person(-4.4 + 8.8 * (i + .5) / out + s.r.normal(0, .08), -.75 - .75 * (i % 2), 1.57 + s.r.normal(0, .1), "idle", 24, stern=True)
    return s.cam(*[((0, (-3.0, -3.2, 2.1), (0, 3.4, .8), 34, 2.6), (1, (-1.0, -3.0, 1.9), (0, 3.5, .8), 36, 2.6)), ((0, (-2.2, -5.0, 2.1), (0, 2.6, .9), 32, 2.8), (1, (1.0, -5.4, 2.3), (0, 2.6, .9), 32, 2.8)), ((0, (1.0, 2.2, 1.35), (0, 5.4, 1.0), 42, 1.9), (1, (.3, 2.1, 1.3), (0, 5.5, 1.02), 46, 1.9)), ((0, (3.2, -1.2, 1.6), (-.6, 3.6, .7), 36, 2.4), (1, (1.6, -1.9, 1.6), (-.3, 3.6, .7), 36, 2.4))][a])


def waiting(D, n=18, a=0, look="day", share=1.0, rs=9):
    """Inside the wall: owners and their houses. Outside: grown people without land. share = part of the line that stands there."""
    s = Set(D, look, CELL, "meadow", 10, 4200, 30, rs); s.town([(-7.5 + 5 * i, 6.5) for i in range(4)] + [(-9 + 6 * i, 14) for i in range(4)], [1, 2, 1, 2, 2, 1, 2, 1], 5.2, .8 if look == "dusk" else 0, lambda x, y: 0)
    for i in range(8): s.item(A.wall_part(i, 2.7, .8), -9.5 + 2.7 * i, 2.0, 0)
    for i in range(5): s.person(-6.6 + 3.3 * i, 3.6 + .3 * (i % 2), -1.57, ["idle", "talk"][i % 2], 25)
    for i in range(int(n * share)):
        s.person(-6.2 + 12.4 * ((i // 2 + .5) / (n / 2)), .4 - 1.0 * (i % 2) + s.r.normal(0, .05), 1.45 + s.r.normal(0, .25), "idle", 25, stern=True)
    if a == 2: C.point((1.6, 3.4, s.z(1.6, 3.4) + 2.6), (1, .86, .68), 260, .9)
    return s.cam(*[((0, (-4.8, -5.2, 2.5), (0, 2.0, .9), 30, 2.8), (1, (-1.6, -6.0, 2.9), (.2, 2.0, .9), 30, 2.8)), ((0, (-5.2, 1.25, 1.55), (2, .1, 1.15), 38, 2.0), (1, (-3.9, 1.3, 1.5), (3, .1, 1.15), 38, 2.0)), ((0, (2.1, 2.95, 1.75), (.9, .1, 1.1), 34, 2.2), (1, (1.2, 2.95, 1.75), (.5, .1, 1.1), 34, 2.2)), ((0, (0, -9.5, 5.0), (0, 3.0, .8), 30, 3.4), (1, (1.6, -11.5, 6.4), (0, 3.4, .8), 30, 3.6))][a])


def rising(D, a=0, n=22, rs=15):
    """The night in year 312: torches come up the street towards the council. Nothing is shown but the walk."""
    s = Set(D, "night", CELL, "meadow", 10, 4000, 30, rs); houses(s, 1.2); to = A.torch_mesh(); L = []
    for i in range(n):
        x, y = (-2.9 + 1.15 * (i % 6) + s.r.normal(0, .12), 7.5 - 1.25 * (i // 6) + s.r.normal(0, .12)); t = i % 3 == 0; p = s.person(x, y, -1.57, "walk", 25, v=.75, stern=True, **(dict(carry=to) if t else {}))
        if t: f = A.Flame(p.loc, .28, 0, i); L.append((p, f, C.point((0, 0, 0), (1, .5, .2), 120, .12)))
    def go(t):
        for p, f, l in L: q = p.tip(); f.move(q); f.update(t); l.location = q + Vector((0, -.3, .25)); l.data.energy = 125 * (1 + .2 * math.sin(t * 15 + p.ph))
    s.fn.append(go); return s.cam(*[((0, (-2.6, -3.0, 1.2), (0, 5, 1.3), 32, 2.6), (1, (-1.0, -3.6, 1.3), (0, 4.4, 1.3), 32, 2.6)), ((0, (5.6, 1.0, 1.5), (-.6, 5, 1.2), 34, 2.4), (1, (5.0, -.6, 1.6), (-.6, 3.8, 1.2), 34, 2.4))][a])


def farewell(D, a=0):
    """a 0: she sits by the fire with friends, 1: closer, 2: morning, one grave and a seedling."""
    if a == 2:
        s = Set(D, "gold", CELL, "meadow", 12, 6000, 26, 21); houses(s); s.item(A.mound(1), 0, 1.6, -1.57, 1.0); sd = s.item(A.seedling(), .0, .75, .4, 1.6, .18); s.fn.append(lambda t: setattr(sd, "rotation_euler", (.05 * math.sin(t * 1.7), .04 * math.sin(t * 1.3 + 1), .4)))
        for i in range(9): s.person(-3.2 + .8 * i, 3.6 + .35 * (i % 2), -1.57, "idle", 25 if i != 4 else 8, stern=True)
        return s.cam((0, (-2.0, -3.0, 1.4), (0, 2.0, .7), 36, 2.4), (1, (-.3, -2.5, 1.1), (0, 1.9, .65), 40, 2.2))
    s = Set(D, "night", CELL, "meadow", 12, 5000, 26, 20); houses(s, 1.1); s.fire(0, 3.0, .7, 75); s.her(0, 4.9, -1.57, "sit"); C.point((-1.2, 2.2, s.z(0, 3) + 1.9), (1, .78, .55), 26, .5)
    for i, x in enumerate((-1.9, -1.0, 1.0, 1.9)): s.person(x, 4.7 - .5 * (abs(x) > 1.5), .25 if x < 0 else 2.9, "sit", 25)
    for i in range(6): s.person(-3.0 + 1.2 * i, 6.4 + .3 * (i % 2), -1.57, "idle", 25, stern=True)
    return s.cam(*[((0, (-2.4, -1.6, 1.5), (0, 4.4, .8), 36, 2.4), (1, (-.7, -1.2, 1.3), (0, 4.5, .8), 38, 2.4)), ((0, (1.0, 1.2, 1.15), (0, 4.9, .95), 46, 1.9), (1, (.45, 1.0, 1.1), (0, 4.9, .95), 50, 1.9))][a])


def seat(D, who="her", a=0, look="gold"):
    """One stump, one seat."""
    s = Set(D, look, CELL, "meadow", 12, 5000, 26, 23); houses(s, .9 if look == "dusk" else 0); s.item(A.stump(2), 0, 1.6, .3, .95)
    for i, x in enumerate((-2.1, 2.1, -3.0, 3.0)): s.item(A.stump(i), x, 2.1 + .9 * (i // 2), i, .9); p = s.person(x, 2.1 + .9 * (i // 2), -1.57 - x * .25, "sit", 25); f = p.pose; p.pose = (lambda t, p=p, f=f: (f(t), setattr(p.root, "location", p.root.location + Vector((0, 0, .27)))))
    if who != "none": p = s.her(0, 1.6, -1.57, "sit") if who == "her" else s.first(0, 1.6, -1.57, "sit", 25, False) if who == "his" else dress(s.person(0, 1.6, -1.57, "sit", 25, True), "#2f7f86"); f = p.pose; p.pose = (lambda t, p=p, f=f: (f(t), setattr(p.root, "location", p.root.location + Vector((0, 0, .27)))))
    crowd(s, 8, 6, 9, seed=6); return s.cam(*[((0, (-1.9, -3.2, 1.5), (0, 1.6, .85), 38, 2.0), (1, (-.5, -2.4, 1.35), (0, 1.6, .9), 42, 2.0)), ((0, (1.3, -2.2, 1.2), (0, 1.6, .8), 42, 1.9), (1, (.4, -3.2, 1.5), (0, 1.8, .85), 38, 2.1))][a])


def jars(D, n=(16, 15), p=(25, 10), a=0, look="gold", rs=27):
    """Every jar is one discovery; the crowd behind each table keeps the real proportion of the two populations."""
    s = Set(D, look, CELL, "meadow", 10, 4500, 32, rs); houses(s, .8 if look == "dusk" else 0); P = [A.pot(i) for i in range(6)]; J = []; t3 = table(3.9)
    for g, x0 in enumerate((-2.6, 2.6)):
        if not n[g]: continue
        s.item(t3, x0, 1.2)
        for i in range(n[g]): J.append((s.item(P[(i * 5) % 6], x0 - 1.68 + .42 * (i % 9) + .1 * (i // 9), 1.02 + .36 * (i // 9), i, .62, .775), g, i))
        for i in range(p[g]):
            was, OLD[0] = OLD[0], g == 1; s.person(x0 - 1.9 + .78 * (i % 6) + .2 * (i // 6 % 2), 2.5 + .72 * (i // 6), -1.57 + s.r.normal(0, .1), "idle", 24 + (i * 17) % 50 if g else 25); OLD[0] = was
    z = [(o, o.scale[0]) for o, *_ in J]
    def go(t):
        for (o, g, i), (_o, k) in zip(J, z): q = float(smooth(0, .3, t - .15 - .45 * D * i / 22)); o.scale = (max(k * q, .001),) * 3
    s.fn.append(go); go(0); return s.cam(*[((0, (-2.0, -7.4, 2.9), (0, 1.9, 1.0), 31, 3), (1, (.6, -7.0, 2.7), (0, 1.9, 1.0), 31, 3)), ((0, (-5.4, -2.8, 2.0), (-2.5, 1.6, .9), 36, 2.4), (1, (-3.4, -3.3, 1.9), (-2.4, 1.6, .9), 36, 2.4)), ((0, (4.9, -2.6, 2.0), (2.5, 1.7, .9), 36, 2.4), (1, (3.2, -3.2, 1.9), (2.5, 1.7, .9), 36, 2.4))][a])


def slabs(D, n=(62, 68), a=0, look="gold", rs=31):
    """One slab per year of life: how old the adults were who died in the last fifty years."""
    s = Set(D, look, CELL, "meadow", 10, 4500, 32, rs); houses(s, 0); b = C.Build(3); b.box((0, 0, .019), (.95, .6, .034), 0); m = b.mesh("slab", [A.mat("stone_warm")]); b = C.Build(4); b.box((0, 0, .019), (.95, .6, .034), 0); m2 = b.mesh("slab2", [A.mat(GOLD)]); Q = []
    for g, x in enumerate((-1.25, 1.25)):
        if not n[g]: continue
        r = np.random.default_rng(g); z = s.z(x, 1.4); S = C.Scatter("sl", np.array([(x + r.normal(0, .012), 1.4 + r.normal(0, .012), z + i * .038) for i in range(n[g])]), 0, C.asset_collection("slc", [m2 if g else m]), 0, r.normal(0, .03, n[g])); Q.append((S, n[g]))
        was, OLD[0] = OLD[0], g == 0
        for i in range(4): s.person(x + (-1 if g == 0 else 1) * (.95 + .72 * i), 1.5 + .25 * (i % 2), -1.57, "idle", (74, 66, 58, 70)[i] if g == 0 else 25, bool(i % 2))
        OLD[0] = was
    def go(t):
        for S, k in Q: S.set("scl", np.clip(float(smooth(0, 1, (t - .2) / max(D * .6, .4))) * (k + 1) - np.arange(k), 0, 1))
    s.fn.append(go); go(0); return s.cam(*[((0, (-1.6, -5.4, 1.9), (0, 1.5, 1.25), 34, 2.6), (1, (.5, -5.0, 1.8), (0, 1.5, 1.3), 34, 2.6)), ((0, (-3.4, -3.0, 1.5), (-1.5, 1.4, 1.2), 36, 2.2), (1, (-2.2, -3.4, 1.7), (-1.5, 1.4, 1.25), 36, 2.2)), ((0, (3.6, -3.0, 1.5), (1.5, 1.4, 1.2), 36, 2.2), (1, (2.3, -3.4, 1.7), (1.5, 1.4, 1.3), 36, 2.2))][a])


def isles(D, mode="one", a=0):
    """Sixteen real islands. Gold light = nobody ages, blue light = the twin that grows old. Heights are results of the 16 + 16 (+ 16) runs."""
    from worldlab.sim.terrain import make_island
    R = json.loads((RUN / "ensemble.json").read_text()); N = [r for r in R if r["ageless"] and r["stubborn"]]; T = [r for r in R if not r["ageless"]]; O = [r for r in R if not r["stubborn"]]; K.light((("2c4570", .0016, .6), (24, 238, .95, 4.4, (1, .80, .62), 1.5, "1a2f5c", "5a78ac")))(); sp, L = 21, 18; lin = lambda h: np.array(hexc(h)[:3]); g = np.linspace(-.5, .5, 192) * L; X, Y = np.meshgrid(g, -g); m = C.M("isl"); mt = m.done(m.bsdf(m.attr("col").outputs["Color"], .9, m.bump(m.noise(6, 3), .4, .08))); BL = []
    GL = dict(g=C.glow("never", "ff9a0a", 1.7), b=C.glow("twin", "0a5cff", 2.2), r=C.glow("rise", "ff2a10", 3.0), w=C.glow("open", "fff0c8", 1.6)); hs = [A.house(k, i) for k in (1, 2) for i in range(4)]; P, r = [], np.random.default_rng(1)
    for i, e in enumerate(N):
        w = make_island(e["seed"]); z = w.height[::2, ::2]; px, py = (i % 4 - 1.5) * sp, (1.5 - i // 4) * sp; Z = np.where(z > 0, z / 100 * 1.5 * L / 160 * 1.6, -.25); c = lin("35552b") * np.ones(z.shape + (3,)); c = lerp(c, lin("857c70"), smooth(420, 700, z)[..., None]); c = lerp(c, lin("e9edf2"), smooth(900, 1020, z)[..., None]); c = lerp(c, lin("e3cd9b"), (1 - smooth(4, 26, z))[..., None])
        me = I.grid_mesh(X + px, Y + py, Z, "w"); I.add_attr(me, "col", c.reshape(-1, 3)); me.materials.append(mt); C.obj(me, "w"); ok = np.argwhere((z > 14) & (z < 160)); o = ok[np.argsort(np.hypot(*(ok - np.array([130, 96])).T))]; t = o[0]; near = o[np.argsort(np.hypot(*(o - t).T))[:260]]
        for y, x in near[r.choice(len(near), min(16, len(near)), False)]: P.append((X[y, x] + px, Y[y, x] + py, Z[y, x]))
        B = dict(one=[("g", 4.0)], two=[("g", 4.0), ("b", 4.0)], last=[("g", e["last_founder"] / 80)], rise=[("r", 1.5 + e["risings"] * .6)], died=[("g", e["died_at"][-1] / 12), ("b", T[i]["died_at"][-1] / 12)], ideas=[("g", e["techs"][-1] / 4), ("w", O[i]["techs"][-1] / 4)], out=[("g", 4.0)])[mode]
        for j, (cl, h) in enumerate(B):
            b = C.Build(i); b.tube([(0, 0, 0), (0, 0, h)], [.20, .16], 0, 10); b.ico((0, 0, h), .42, 0, 2); ob = C.obj(b.mesh("beam", [GL[cl]]), "beam", (X[t[0], t[1]] + px + (1.1 * j - .55 * (len(B) - 1)), Y[t[0], t[1]] + py, Z[t[0], t[1]])); ob.visible_shadow = False; BL.append((ob, .06 + i * .03 + j * .12))
    C.Scatter("hs", np.array(P), r.integers(0, 8, len(P)), C.asset_collection("hh", hs), .62, r.uniform(0, 6, len(P))); S = C.M("sea16"); C.obj(C.mesh_from([(-400, -400, 0), (400, -400, 0), (400, 400, 0), (-400, 400, 0)], [(0, 1, 2, 3)], "sea", [S.done(S.bsdf(hexc("0b2c44"), .16, S.bump(S.noise(.8, 3), .25, .1), spec=.5))]))
    k0, k1 = ([((-28, -36, 11), (-28, 20, 0)), ((34, -64, 34), (0, -2, 0)), ((-30, -50, 22), (-8, -6, 1)), ((10, -40, 16), (8, 0, 1)), ((0, -84, 52), (0, -2, 0))][a], [((-14, -74, 42), (0, 0, 0)), ((14, -74, 42), (0, -2, 0)), ((-42, -46, 24), (-6, -4, 1)), ((20, -52, 24), (4, -2, 1)), ((0, -100, 72), (0, 0, 0))][a]); cam = Cam([(0, *k0, 34, 5), (D, *k1, 34, 5)], dof_scale=30)
    def up(t):
        for o, at in BL: q = float(smooth(0, .4, t - at * D)); q = 1 - q if mode == "out" else q; o.scale = (1, 1, max(q, .001)); o.hide_render = bool(q < .01)
        cam.apply(t)
    return up


_ = lambda f, *p, **k: (lambda D: f(D, *p, **k)); P_ = lambda n: K.SHOTS[n]; E_ = lambda n: (lambda D: getattr(E, n[0])(D, *n[1:])); air = lambda y0, y1, *p, **k: (lambda D: K.air(D, y0, y1, *p, **k))
near, near2 = ((-9, -20, 9), (0, 3, .2)), ((-4, -15, 6.5), (0, 3, .3)); wide, wide2 = ((-60, -100, 44), (-4, 0, 0)), ((-34, -112, 50), (0, 0, 0)); side, side2 = ((16, -24, 11), (1, 3, .2)), ((9, -28, 14), (0, 4, 0)); far, far2 = ((30, -62, 26), (2, 4, 0)), ((14, -72, 32), (0, 4, 0)); hi, hi2 = ((10, -120, 74), (0, -4, 0)), ((-16, -124, 84), (0, -2, 0)); west, west2 = ((-90, -60, 36), (-4, 0, 0)), ((-104, -20, 42), (0, 0, 0))
AGING = set("a02e a07c a21a".split()); MIRROR = set("a07d a09c a10b a13b a17b a19b a20f a24b a25b a03e a15e".split())


def _bind(k, f):
    def g(D):
        for m in (K, E): m.W, m.H, m.EV = W, H, EV
        OLD[0] = k in AGING; FLIP[0] = -1 if k in MIRROR else 1; return f(D)
    return g


plague = lambda y: (lambda i, u: K.spread(i, u, y))
SHOTS = {
 "a01a": _(line, 5, 0, "gold"), "a01b": _(line, 3, 1, "gold", 6), "a01c": _(hundred, 100, 1, 1, "dusk", she=False), "a01d": P_("f05b"), "a01e": _(her, 1, "gold"),
 "a02a": air(0, 0, "day", wide, wide2), "a02b": P_("f07a"), "a02c": _(line, 5, 1, "day", 7), "a02d": P_("f03a"), "a02e": _(hundred, 100, 100, 0, "mist", False, 14, False), "a02f": air(0, 0, "dawn", far, far2, c=0),
 "a03a": P_("f01a"), "a03b": P_("f01b"), "a03c": _(line, 3, 0, "gold", 8), "a03d": air(0, 100, "gold", near, far, c=0), "a03e": P_("f37a"), "a04a": _(her, 0, "day"), "a04b": _(her, 1, "day", 10, rs=4), "a04c": _(hundred, 100, 100, 0, "gold"), "a04d": _(hundred, 100, 35, 1, "gold"),
 "a05a": air(100, 100, "grey", side, side2, c=0, n=0), "a05b": P_("f21b"), "a05c": P_("f05a"), "a05d": P_("f16a"), "a05e": P_("f24a"), "a06a": _(hundred, 100, 100, 2, "mist", False, 15, False), "a06b": _(hundred, 100, 50, 1, "mist", False, 16, False), "a06c": P_("f13a"),
 "a07a": _(council, 0, "gold", 7, 2, True), "a07b": _(council, 3, "day", 7, 2, False, rs=8), "a07c": _(council, 0, "day", 7, 0, False, rs=9), "a07d": _(council, 3, "gold", 7, 4, True, rs=10), "a07e": _(council, 1, "gold", 9, 4, True, 0, rs=11), "a07f": _(council, 2, "gold", 7, 2, True, rs=12),
 "a08a": air(200, 300, "day", hi, hi2, n=5), "a08b": P_("f15a"), "a08c": P_("f01c"), "a08d": _(waiting, 0, 3, "day", rs=10), "a09a": _(waiting, 16, 2, "day"), "a09b": _(waiting, 18, 0, "mist", rs=11), "a09c": _(waiting, 16, 1, "gold", rs=12),
 "a10a": _(waiting, 20, 3, "dusk", rs=13), "a10b": _(council, 1, "dusk", 7, 0, False, 8, rs=13), "a10c": air(300, 300, "grey", near, near2, c=0, n=0), "a11a": air(312, 312, "night", ((-9, -22, 10), (0, 3, .2)), ((-5, -17, 8), (0, 3, .3)), c=10, lights=2.2), "a11b": _(rising, 0), "a11c": _(rising, 1, rs=16), "a11d": _(council, 0, "mist", 7, rs=14), "a11e": air(390, 560, "grey", west, west2),
 "a12a": P_("f18a"), "a12b": air(200, 300, "grey", far2, far, c=0), "a12c": air(137, 137, "night", side2, side, c=0, lights=2.2), "a12d": P_("f12a"), "a12e": P_("f12b"), "a13a": _(council, 1, "gold", 9, 2, True, 6, rs=17), "a13b": _(seat, "his", 1), "a13c": P_("f22b"), "a13d": _(hundred, 1, 1, 1, "dusk"),
 "a14a": _(her, 2, "mist", 16, rs=6), "a14b": _(her, 0, "day", 22, rs=7), "a14c": _(farewell, 0), "a14d": _(farewell, 1), "a14e": _(farewell, 2), "a15a": air(396, 396, "dawn", ((40, -90, 34), (4, 0, 0)), ((20, -104, 44), (0, 0, 0)), n=3), "a15b": air(500, 800, "gold", hi2, hi, n=5), "a15c": P_("f19a"), "a15d": P_("f15a"), "a15e": P_("g09a"),
 "a16a": P_("f21a"), "a16b": P_("f28a"), "a16c": _(jars, (16, 0), (25, 0), 1), "a16d": _(jars, (0, 15), (0, 10), 2), "a16e": _(jars, (16, 15), (25, 10), 0), "a17a": P_("f28b"), "a17b": P_("f06a"), "a17c": _(council, 1, "day", 9, 0, False, 7, rs=18), "a17d": _(council, 3, "dusk", 7, 0, False, rs=19, sad=True), "a17e": _(council, 1, "mist", 7, 0, False, 11, rs=20, sad=True),
 "a18a": _(isles, "one"), "a18b": _(isles, "ideas", 1), "a18c": _(isles, "ideas", 2), "a18d": _(isles, "ideas", 4), "a19a": _(waiting, 22, 0, "dusk", rs=21), "a19b": _(waiting, 22, 2, "mist", rs=22), "a19c": air(817, 817, "night", ((-30, -88, 40), (0, 2, 0)), ((-12, -106, 54), (0, 0, 0)), lights=2.6, dark=plague(817)), "a19d": P_("f20a"),
 "a20a": air(1000, 1000, "dawn", ((-22, 28, 14), (0, 0, .6)), ((-40, 56, 28), (0, -4, 0)), lights=.3), "a20b": P_("f27b"), "a20f": P_("f25a"), "a20g": P_("f19b"), "a20c": P_("f24b"), "a20d": P_("g05b"), "a20e": air(950, 1000, "dusk", west2, west, lights=.8), "a21a": _(slabs, (62, 0), 1), "a21b": _(slabs, (0, 68), 2), "a21c": _(slabs, (62, 68), 0), "a21d": P_("f38a"), "a21e": _(hundred, 100, 100, 2, "dusk", False, 18, False),
 "a22a": _(isles, "two", 0), "a22b": _(isles, "last", 1), "a22f": _(isles, "last", 3), "a22c": _(isles, "rise", 2), "a22d": _(isles, "died", 3), "a22e": _(isles, "out", 4), "a23a": P_("g05a"), "a23b": P_("f21c"), "a23c": air(1000, 1000, "day", wide, wide2, n=10),
 "a24a": _(waiting, 14, 1, "gold", rs=24), "a24b": P_("f25b"), "a24c": _(hundred, 100, 1, 1, "gold"), "a25a": _(seat, "her", 0, "dusk"), "a25b": _(seat, "new", 0, "gold"), "a26a": air(0, 0, "night", ((-9, -24, 9), (0, 4, .6)), ((-4, -18, 7), (0, 4, .6)), c=0, lights=2.4, n=0), "a26b": air(0, 0, "night", ((-3, -40, 14), (0, 6, .8)), ((-1, -60, 26), (0, 6, .8)), c=0, lights=2.6, n=0)}
SHOTS = {k: _bind(k, f) for k, f in SHOTS.items()}
