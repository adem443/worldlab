"""Episode 3 shots: a small town, its market, its ovens and its money. Coins are counted, not decorated:
price stacks hold as many coins as the price has multiplied, and every wealth column is one twentieth of the town."""
import importlib.util, json, math
from pathlib import Path
import numpy as np
from mathutils import Vector
from worldlab.render import assets as A, core as C, island as I
from worldlab.render.core import Cam, hexc, lerp, smooth

W = H = EV = None; ROOT = Path(__file__).resolve().parents[2]; RUN = ROOT / "runs/million_each/sim"; LAST = []; FLIP = [1]
_s = importlib.util.spec_from_file_location("kit3", ROOT / "experiments/pilot_island/shots.py"); K = importlib.util.module_from_spec(_s); _s.loader.exec_module(K); FR = K.FR


class Set(K.Set):
    def __init__(s, *a, **k): super().__init__(*a, **k); LAST[:] = [s]
    def cam(s, *keys, **k):
        f = FLIP[0]; m = lambda p: (p[0] * f, p[1], p[2]); return super().cam(*[(q[0], m(q[1]), m(q[2]), q[3], q[4]) for q in keys], **k)
    def item(s, me, x, y, rot=0, k=1.0, dz=0.0): return s.put(me, x, y, rot, k, dz)


K.Set = Set
_m = {}


def gold():
    try: return _m["g"] if _m["g"].name else None
    except (KeyError, ReferenceError): _m["g"] = C.plain("coin", "f2b632", .30, .10, .0, metallic=.55, spec=.6); return _m["g"]


def coin(r=.16, h=.05): b = C.Build(0); b.tube([(0, 0, 0), (0, 0, h * .9)], [r, r], 0, 20, False); b.tube([(0, 0, h * .9), (0, 0, h)], [r * .72, r * .70], 0, 16, False); return b.mesh("coin", [gold()])


def chest(seed=0):
    """A wooden chest heaped with coins: the million."""
    b = C.Build(seed); r = b.rng; b.box((0, 0, .17), (.74, .46, .34), 0)
    for x in (-.30, .30): b.box((x, 0, .18), (.05, .485, .37), 1)
    b.box((0, .27, .50), (.74, .05, .40), 0)
    for i in range(150):
        x, y = r.uniform(-.33, .33), r.uniform(-.19, .19); z = .34 + .17 * max(0, 1 - (x / .36) ** 2 - (y / .24) ** 2) * r.uniform(.6, 1); q = r.uniform(-.5, .5, 2); n = Vector((q[0], q[1], 1)).normalized() * .010; b.tube([Vector((x, y, z)) - n, Vector((x, y, z)) + n], [.055, .055], 2, 10, False)
    return b.mesh("chest", [A.mat("timber"), A.mat("timber_dark"), gold()])


def empty_basket(): return A_(lambda b: [b.tube([(0, 0, .02), (0, 0, .12), (0, 0, .3), (0, 0, .34)], [.2, .27, .31, .33], 0, 18, cap=False), b.tube([(0, 0, .02), (0, 0, .05)], [.21, .21], 1, 18)] + [b.tube([(math.cos(a) * R, math.sin(a) * R, z) for a in np.linspace(0, 6.283, 25)], [.018] * 25, 0, 5) for z, R in ((.08, .25), (.16, .29), (.24, .31), (.33, .34))], "basket", "timber_dark")


def loaf(): return A_(lambda b: [b.ico((0, 0, .09), .15, 0, 3, (1.45, .85, .68), .08)], "bread")


def table(w=2.2): return A_(lambda b: [b.box((0, 0, .74), (w, .8, .07), 0)] + [b.box((x, y, .36), (.08, .08, .74), 1) for x in (-w / 2 + .1, w / 2 - .1) for y in (-.32, .32)], "timber", "timber_dark")


def stall(c="#b8432f"):
    def f(b):
        b.box((0, 0, .74), (2.4, .85, .07), 0)
        for x in (-1.12, 1.12):
            for y, h in ((-.38, 1.95), (.38, 2.35)): b.box((x, y, h / 2), (.07, .07, h), 1)
        for i in range(8): x = -1.225 + .35 * i; b.poly([(x, -.75, 1.86), (x + .35, -.75, 1.86), (x + .35, .55, 2.45), (x, .55, 2.45)], [(0, 1, 2, 3)], 2 + i % 2); b.poly([(x, -.76, 1.86), (x + .35, -.76, 1.86), (x + .35, -.77, 1.68), (x, -.77, 1.68)], [(0, 1, 2, 3)], 2 + i % 2)
        b.box((0, -.36, .38), (2.3, .04, .62), 1)
    return A_(f, "timber", "timber_dark", c, "cloth")


def A_(f, *mats): b = C.Build(1); f(b); return b.mesh("prop", [A.mat(m) for m in mats])


def houses(s, lit=0.0, back=True):
    s.town([(-15, 9), (-8.6, 12.5), (-2.2, 14), (4.6, 13.6), (11, 11.6), (16.6, 7.6)] + ([(-18, 18), (-10, 21), (-2, 22), (6, 22), (14, 19.5)] if back else []), ([2, 1, 2, 1, 2, 1] + [1, 2, 1, 2, 1])[:11 if back else 6], 6.3, lit, lambda x, y: math.atan2(x, 26) * .6)


CELL = (60, 24)


def shelves(s, x, y, full, seed=0, fruit=True):
    """Goods on a stall; `full` is the share of the shelf that still holds something (number, or function of time)."""
    r = np.random.default_rng(seed); z = s.z(x, y) + .775; P = [(x - 1.0 + .29 * (i % 8), y - .24 + .24 * (i // 8), z + .0) for i in range(24)]; P += [(x - .85 + .29 * i, y - .12, z + .17) for i in range(7)]; n = len(P); o = np.r_[r.permutation(24)[::-1] + 7, r.permutation(7)]; L = C.Scatter("loaves", np.array(P), 0, C.asset_collection("lf", [loaf()]), 1, r.normal(0, .25, n))
    def f(t): q = full(t) if callable(full) else full; L.set("scl", np.clip(q * n - (n - 1 - (n - 1 - o)), 0, 1) * .92)
    s.fn.append(f); f(0)


def market(D, a=0, look="day", full=1.0, n=16, act="walk", rich=False, stern=False, rs=3, lit=0.0):
    """The food market: three stalls, sellers, customers. act: walk = ordinary day, queue = waiting, cheer, gone = nobody at the stalls."""
    s = Set(D, look, CELL, "meadow", 10, 4000, 30, rs); r = s.r; houses(s, lit); b = [A.basket(i, c) for i, c in enumerate(FR)]; e = empty_basket(); ch = chest() if rich else None; cs = ("#b8432f", "#2f6f8f", "#c08a2a"); q = full if not isinstance(full, tuple) else (lambda t: lerp(full[0], full[1], float(np.clip((t - .3) / max(D - .9, .1), 0, 1))))
    f0 = full if not isinstance(full, tuple) else full[1]
    for i, x in enumerate((-3.6, 0, 3.6)):
        s.item(stall(cs[i]), x, 4.0); shelves(s, x, 4.0, q, i + rs)
        if act != "gone": s.person(x + .2, 4.95, -1.57, "talk" if f0 > .4 else "idle", 40 + i * 6, i == 1, stern=f0 < .4)
        for j in range(3): s.item(b[(i + j) % 4] if f0 > .5 else e, x - .8 + j * .8, 3.05, i + j, .95)
    if act == "queue":
        for k, x in enumerate((-3.6, 0, 3.6)):
            for j in range(n // 3):
                p = s.person(x + r.normal(0, .10), 2.05 - j * .95 + r.normal(0, .06), 1.57 + r.normal(0, .18), "talk" if (j + k) % 4 == 3 else "idle", int(r.integers(19, 66)), stern=True)
                if rich and (j + k) % 2 == 0: s.item(ch, x + .62, 2.0 - j * .95, 1.57 + r.normal(0, .2), .78)
    elif act == "cheer":
        for i in range(n):
            x, y = -6.5 + 13 * ((i * .618) % 1), -1.6 + 3.8 * i / n; s.person(x, y, r.uniform(-2.6, -.5), "cheer" if i % 3 else "idle", int(r.integers(20, 64)))
            if rich and i % 2: s.item(ch, x + .65, y + .1, -1.57 + r.normal(0, .3), .8)
    elif act in ("walk", "gone"):
        for i in range(n):
            x, y = -7 + 14 * ((i * .618) % 1), -1.8 + (2.2 if a == 1 else 4.1) * i / n; go = i % 3; s.person(x, y, [.05, 3.1, 1.5][go] + r.normal(0, .15), ["walk", "carry", "talk"][go], int(r.integers(16, 68)), v=[.8, .8, 0][go], **(dict(carry=b[i % 4]) if go == 1 else {}))
    return s.cam(*[((0, (-4.6, -6.4, 2.1), (0, 3.6, 1.0), 31, 2.8), (1, (-2.0, -5.6, 1.9), (.3, 3.8, 1.0), 31, 2.8)), ((0, (-1.8, 1.5, 1.55), (.1, 4.0, .92), 36, 2.0), (1, (-.7, 1.1, 1.5), (.15, 4.0, .92), 36, 2.0)), ((0, (5.9, -3.2, 1.5), (-.6, 2.6, 1.05), 36, 2.4), (1, (4.9, -4.0, 1.7), (-.8, 2.6, 1.05), 36, 2.4)), ((0, (0, -10.5, 5.2), (0, 3.4, .8), 30, 3.6), (1, (0, -8.6, 4.2), (0, 3.6, .8), 30, 3.6))][a])


def gift(D, a=0, look="gold", share=1, rs=5, act="cheer", n=6):
    """The morning of the gift: families in front of their doors, one chest for every adult."""
    s = Set(D, look, CELL, "meadow", 10, 4500, 30, rs); r = s.r; c = chest(); s.town([(-12.5 + 5 * i, 6.4) for i in range(6)] + [(-10 + 6.5 * i, 15) for i in range(4)], [2, 1, 2, 1, 2, 1, 1, 2, 2, 1], 5.2, .3, lambda x, y: 0)
    for i in range(n):
        x = -11 + 22 * (i + .5) / n; y = 1.9 + .5 * (i % 2); ok = share == 1 or i % 2 == 0
        for sd in (-1, 1):
            p = s.person(x + sd * .55, y, -1.57 - sd * .25, act if ok and (i + sd) % 3 else "idle", int(r.integers(22, 60)), sd > 0, stern=not ok)
            if share < 1: m = A.mat("#e0a52c" if ok else "#6d7f92"); [setattr(o.material_slots[2], "link", "OBJECT") or setattr(o.material_slots[2], "material", m) for o in (p.body, *p.arm)]
            if ok: s.item(c, x + sd * .5, y - .85, r.normal(0, .15), .92)
        if i % 2:
            p = s.person(x, y - .1, -1.4, "cheer" if ok else "idle", int(r.integers(4, 11)))
            if share < 1: [setattr(o.material_slots[2], "link", "OBJECT") or setattr(o.material_slots[2], "material", m) for o in (p.body, *p.arm)]
    return s.cam(*[((0, (-5.2, -5.6, 1.9), (-.4, 2.6, .9), 31, 2.6), (1, (-1.8, -5.0, 1.7), (.4, 2.6, .9), 31, 2.6)), ((0, (-3.0, -2.5, 1.35), (-1.75, 1.5, .92), 36, 2.0), (1, (-1.9, -2.3, 1.2), (-1.75, 1.5, .95), 36, 2.0)), ((0, (0, -9.5, 4.8), (0, 3, .8), 29, 3.6), (1, (2.4, -10.5, 5.6), (0, 3.2, .8), 29, 3.6))][a])


def bakery(D, a=0, on=True, look="day", n=6, leave=0, one=False, rs=7, rich=False):
    """The bakery: an oven, a table, bakers. Cold and empty when nobody comes to work."""
    s = Set(D, look, CELL, "meadow", 10, 4200, 30, rs); r = s.r; houses(s, .8 if look in ("night", "dusk") else 0, False); kl = A.kiln(); s.item(kl, 2.0, 3.4, .25, 1.25)
    if not on: [kl.materials.__setitem__(i, A.mat("char")) for i, m in enumerate(kl.materials) if m.name.startswith("ember")]
    if on: s.fire(2.28, 1.9, .5, 60, False)
    for x in (-2.2, .2): s.item(table(2.0), x, 1.3)
    if on or n:
        z = s.z(-1, 1.3) + .775; P = [(-3.05 + .33 * (i % 6) + (2.4 if i >= 12 else 0), 1.1 + .34 * (i // 6 % 2), z) for i in range(24)]; C.Scatter("lf", np.array(P), 0, C.asset_collection("lf", [loaf()]), .95 * (np.arange(24) < (24 if not one else 5)), r.normal(0, .2, 24))
    else:
        e = empty_basket(); [s.item(e, -2.9 + i * 1.15, 1.3, i, .9, .775) for i in range(4)]
    for i in range(3): s.item(A.log_pile(i), 4.6 + i * .2, 2.2 + i * 1.3, .3, .7) if i < 2 else None
    for i in range(n): x, y, q, ac = ((-2.6, 2.15, -1.57, "tend"), (-1.5, 2.2, -1.6, "tend"), (.3, 2.1, -1.5, "tend"), (1.15, 2.35, .3, "tend"), (-.6, 2.9, -.4, "talk"), (3.6, 2.4, 2.8, "idle"))[i] if not one else (1.45, 1.75, .25, "tend"); s.person(x, y, q, ac, 28 + 5 * i, i % 2 == 0)
    for i in range(leave): s.person(-1.5 - i * 1.05, -.4 - .5 * (i % 3), 3.0 + r.normal(0, .15), "walk", v=1.15)
    if rich: [s.item(chest(), x, y, q, .95) for x, y, q in ((-4.2, 2.3, .4), (3.4, .6, -.4))]
    return s.cam(*[((0, (-4.4, -4.6, 1.9), (0, 2.0, .9), 31, 2.6), (1, (-2.2, -4.9, 1.8), (.2, 2.0, .9), 31, 2.6)), ((0, (-3.5, -.9, 1.5), (-1.6, 1.5, .8), 38, 2.0), (1, (-1.6, -1.2, 1.45), (-.7, 1.6, .8), 38, 2.0)), ((0, (.2, -1.0, 1.35), (1.9, 2.8, .95), 34, 2.2), (1, (1.0, -.4, 1.25), (2.1, 2.9, .95), 36, 2.2)), ((0, (4.8, -4.2, 2.6), (.2, 1.9, .7), 33, 2.8), (1, (3.0, -5.8, 3.6), (0, 2.2, .7), 31, 3))][a])


def price(D, food, pay=None, a=0, look="gold", was=(1, 1), rs=9):
    """One basket of food beside its price. One coin = the price before the gift. pay: the same count for a month of wages."""
    s = Set(D, look, CELL, "meadow", 10, 5000, 26, rs); houses(s, .3, False); Lp = []
    def stack(x, n0, n1, seed):
        k = int(round(n1)); col = 10; P, r = [], np.random.default_rng(seed); nc = (k + col - 1) // col; z = s.z(x, 0) + .775
        for i in range(k): c, h = divmod(i, col); P.append((x + (c % 3 - (min(nc, 3) - 1) / 2) * .36 + r.normal(0, .012), .0 + (c // 3) * .36 - .12 + r.normal(0, .012), z + h * .052))
        S = C.Scatter("coins", np.array(P), 0, C.asset_collection("cn", [coin()]), 1, r.uniform(0, 6, k)); Lp.append((S, n0, n1, k))
    if pay is None:
        s.item(table(2.6), 0, 0); s.item(A.basket(0, FR[0]), -.72, .0, 0, 1.15, .775); stack(.55, was[0], food, 1)
        s.person(-.9, 1.25, -1.5, "talk", 44, True); s.person(.95, 1.3, -1.75, "idle", 31, False, stern=food > 5); s.person(2.3, 1.7, -2.3, "idle", 26, True, stern=food > 5); s.person(-2.3, 1.9, -.9, "idle", 58, False, stern=food > 5); cs = [((0, (-1.9, -3.1, 1.75), (0, .1, 1.02), 40, 2.0), (1, (-.6, -2.8, 1.6), (.1, .1, 1.05), 42, 2.0)), ((0, (2.4, -2.2, 1.5), (.35, .1, 1.05), 42, 1.9), (1, (1.6, -2.0, 1.45), (.45, .05, 1.05), 46, 1.9))]
    else:
        s.item(table(2.2), -1.5, 0); s.item(table(2.2), 1.5, 0); s.item(A.basket(0, FR[0]), -2.25, 0, 0, 1.0, .775); s.item(A.axe(), 2.3, 0, .5, 1.0, .80).rotation_euler = (1.57, 0, .6); stack(-1.25, was[0], food, 1); stack(1.25, was[1], pay, 2)
        s.person(-1.6, 1.25, -1.5, "talk", 44, True); s.person(1.5, 1.25, -1.6, "idle", 31, False); s.person(0, 1.9, -1.57, "idle", 36, True); cs = [((0, (-1.3, -5.3, 1.95), (0, .1, 1.0), 36, 2.4), (1, (.6, -4.9, 1.8), (0, .1, 1.0), 36, 2.4)), ((0, (0, -4.6, 1.5), (0, .1, 1.05), 32, 2.3), (1, (0, -5.4, 2.1), (0, .1, 1.0), 34, 2.4))]
    def f(t):
        u = float(smooth(0, 1, (t - .35) / max(min(D - .9, 2.6), .2)))
        for S, n0, n1, k in Lp: S.set("scl", np.clip(lerp(n0, k, u) - np.arange(k), 0, 1))
    s.fn.append(f); f(0); return s.cam(*cs[a])


def columns(D, m0, m1, a=0, look="gold", twin=False, rs=13, mark=None):
    """The town lined up from poorest to richest. Every person stands for five percent of it; ten coins = the average wealth."""
    R = json.loads((RUN / "parts.json").read_text()); s = Set(D, look, CELL, "meadow", 10, 3500, 40, rs); houses(s, .3 if look != "night" else 1.2, True); J = []
    for g, (name, x0) in enumerate((("town", -5.3), ("control", .75)) if twin else (("town", -6.65),)):
        X = [x0 + i * (.30 if twin else .70) + (0 if not twin else 0) for i in range(20)]; q = R[name]; y = 2.2
        if twin: X = [x0 + i * .24 for i in range(20)]
        for i, x in enumerate(X):
            if not twin or i % 2 == 0: s.person(x, y + (.72 if not twin else .62), -1.57, "idle", 25 + (i * 7) % 40, bool(i % 2), stern=i < 5 and max(m0, m1) > 60)
        N = 70; r = np.random.default_rng(3 + g); P = np.array([(x + r.normal(0, .006), y + r.normal(0, .006), s.z(x, y) + k * (.06 if twin else .085)) for x in X for k in range(N)]); S = C.Scatter("col", P, 0, C.asset_collection("cn", [coin(.112, .06) if twin else coin(.28, .085)]), 0, 0); J.append((S, q, N))
    def val(q, m): v = np.array(q[0 if m < 0 else min(int(m // 12), len(q) - 1)]); v2 = np.array(q[min(int(max(m, 0) // 12) + 1, len(q) - 1)]); v = lerp(v, v2, max(m, 0) / 12 % 1); return np.maximum(v, 0) / max(v.mean(), 1) * 10
    def f(t):
        u = float(np.clip((t - .25) / max(D - .9, .1), 0, 1)); m = lerp(m0, m1, u)
        for S, q, N in J: h = val(R["control"], 0) if m0 == -2 else val(q, m) if m0 >= 0 else lerp(val(R["control"], 0), val(q, 0), float(smooth(.35, .6, t / D))); S.set("scl", np.clip(h[:, None] - np.arange(N)[None], 0, 1).ravel())
    s.fn.append(f); f(0)
    if twin: return s.cam((0, (-2.2, -7.0, 2.5), (-.2, 2.2, 1.25), 28, 3.2), (1, (.6, -6.6, 2.3), (.0, 2.2, 1.25), 28, 3.2))
    return s.cam(*[((0, (-4.6, -6.4, 2.4), (-.2, 2.0, 1.3), 28, 3), (1, (-1.2, -7.4, 2.7), (.2, 2.0, 1.5), 28, 3)), ((0, (8.6, -2.6, 1.9), (2.6, 2.1, 1.0), 31, 2.6), (1, (9.2, -4.2, 2.6), (1.8, 2.1, 1.1), 31, 2.6)), ((0, (-8.8, -1.6, 1.4), (-4.2, 2.0, .7), 33, 2.4), (1, (-8.0, -3.0, 1.7), (-2.6, 2.0, .8), 32, 2.4))][a])


def ratio(D, r0, r1, a=0, look="gold", rs=17):
    """Lottery town: what the typical winner owns (gold clothes) against the typical person who got nothing (grey). Right column = one coin."""
    s = Set(D, look, CELL, "meadow", 10, 4500, 34, rs); houses(s, .3); Q = []
    for x, k, c in ((-1.3, 30, "#e0a52c"), (1.3, 1, "#6d7f92")):
        z = s.z(x, 1.0); S = C.Scatter("r", np.array([(x, 1.0, z + i * .105) for i in range(k)]), 0, C.asset_collection("cn", [coin(.42, .1)]), 1, 0); Q.append((S, k))
        for i in range(7):
            p = s.person(x + (-1 if x < 0 else 1) * (.95 + .62 * (i % 4)) , 1.3 + .8 * (i // 4) + .1 * (i % 2), -1.57 + (.35 if x < 0 else -.35), "idle", 24 + i * 6, bool(i % 2), stern=x > 0 and r1 > 3); m = A.mat(c)
            for o in (p.body, *p.arm): o.material_slots[2].link = "OBJECT"; o.material_slots[2].material = m
    def f(t): u = float(smooth(0, 1, (t - .3) / max(D - 1.1, .2))); Q[0][0].set("scl", np.clip(lerp(r0, r1, u) - np.arange(30), 0, 1))
    s.fn.append(f); f(0); return s.cam(*[((0, (-2.4, -6.4, 1.9), (0, 1.2, 1.25), 32, 2.8), (1, (-.4, -6.0, 1.8), (0, 1.2, 1.25), 32, 2.8)), ((0, (2.6, -6.4, 1.4), (.1, 1.2, 1.15), 30, 2.7), (1, (1.2, -6.8, 1.6), (0, 1.2, 1.15), 30, 2.7))][a])


def bed(D, n0, n1, a=0, look="night", rs=37):
    """A chest nobody touches, and the food it could buy: 57 baskets on the day of the gift, one basket ten years later."""
    s = Set(D, look, CELL, "meadow", 10, 4000, 34, rs); houses(s, 1.0, False); c = s.item(chest(), -1.9, -1.6, .2, 1.5); N = 57; P = []
    for i in range(N): x, y = -3.9 + .6 * (i % 14) + .3 * (i // 14 % 2), .1 + .62 * (i // 14); P.append((x, y, s.z(x, y)))
    o = np.argsort(np.argsort(np.hypot(np.array(P)[:, 0], np.array(P)[:, 1] + 1) + np.random.default_rng(2).uniform(0, .5, N))); B = C.Scatter("bk", np.array(P), np.arange(N) % 4, C.asset_collection("bk", [A.basket(i, q) for i, q in enumerate(FR)]), .9, np.random.default_rng(1).uniform(0, 6, N)); C.point((-1.5, -4, s.z(0, 0) + 3), (1, .8, .55), 520, .8)
    def f(t): u = float(np.clip((t - .3) / max(D - .9, .1), 0, 1)); B.set("scl", np.clip(lerp(n0, n1, u) - o, 0, 1) * .9)
    s.fn.append(f); f(0); return s.cam(*[((0, (-1.6, -6.6, 3.6), (0, .0, .3), 30, 3), (1, (-.2, -6.3, 3.4), (0, .0, .3), 30, 3)), ((0, (.2, -5.2, 1.9), (-1.2, -.9, .5), 34, 2.3), (1, (-.7, -5.0, 1.7), (-1.2, -.9, .5), 35, 2.3))][a])


def hungry(D, a=0, rs=19, rich=True, n=9):
    """Night, a fire, empty baskets, and chests of gold nobody can eat."""
    s = Set(D, "dusk", CELL, "meadow", 10, 5000, 28, rs); houses(s, 1.0, False); e = empty_basket(); s.fire(0, 3.4, .9, 110); s.ring(0, 3.4, n, 2.1, gap=-1.57, stern=True); c = chest()
    for i in range(6): s.item(e, -2.3 + i * .9 + s.r.normal(0, .1), .3 + .25 * (i % 2), i, 1.05)
    if rich: [s.item(c, x, y, q, 1.0) for x, y, q in ((-3.0, 2.0, .5), (3.0, 2.2, -.5), (-1.3, 1.25, .1), (1.5, 1.2, -.2))]
    return s.cam(*[((0, (-3.0, -3.6, 1.4), (0, 2.4, .7), 34, 2.4), (1, (-.9, -3.3, 1.2), (0, 2.4, .7), 36, 2.4)), ((0, (2.6, -2.2, .95), (-.6, 1.8, .6), 36, 2.0), (1, (1.4, -2.8, 1.1), (-.4, 2.0, .6), 36, 2.0))][a])


def heirs(D, a=0, look="mist", rs=23):
    """One fortune, one heir; the same fortune, four heirs. Twelve coins each time."""
    s = Set(D, look, CELL, "meadow", 12, 6000, 26, rs); houses(s, 0, False); m = A.mound(1); cn = C.asset_collection("cn", [coin(.27, .09)]); P = []
    s.item(m, -2.6, 2.6, 1.57, .95); s.item(m, 2.0, 2.6, 1.57, .95)
    for x, k in ((-2.6, 12), (.65, 3), (1.55, 3), (2.45, 3), (3.35, 3)):
        s.person(x, .8, -1.57, "idle", 24 + int(k) + int(x * 3), x > 1, stern=True); P += [(x + .0, .15, s.z(x, .15) + i * .092) for i in range(k)]
    S = C.Scatter("h", np.array(P), 0, cn, 1, 0); od = np.r_[np.arange(12), np.tile(np.arange(3) * 4, 4)]
    def f(t): u = smooth(0, 1, (t - .2) / max(D * .55, .3)); S.set("scl", np.clip(u * 13 - od, 0, 1))
    s.fn.append(f); f(0); return s.cam(*[((0, (-.9, -6.0, 1.9), (.3, .9, .85), 31, 2.6), (1, (.8, -5.6, 1.8), (.35, .9, .85), 31, 2.6)), ((0, (4.6, -2.8, 1.3), (1.6, .6, .7), 38, 2.1), (1, (3.4, -3.2, 1.3), (1.4, .6, .7), 38, 2.1))][a])


def rent(D, a=0, look="day", rs=29, n=2):
    """Somebody else's door: the landlord, the tenants and the monthly coins."""
    s = Set(D, look, CELL, "meadow", 10, 4200, 30, rs); s.town([(-5.6, 6.2), (0, 6.6), (5.6, 6.2), (-9.5, 13), (-2.5, 14), (4.5, 14), (11, 12)], [2, 2, 2, 1, 2, 1, 2], 5.6, .9 if look in ("dusk", "night") else 0, lambda x, y: 0); cn = C.asset_collection("cn", [coin(.13, .045)]); s.item(table(1.3), 0, 1.5)
    k = 14; S = C.Scatter("r", np.array([(-.3 + .3 * (i // 5), 1.45, s.z(0, 1.5) + .775 + (i % 5) * .047) for i in range(k)]), 0, cn, 1, 0); s.fn.append(lambda t: S.set("scl", np.clip(t / D * 1.5 * k - np.arange(k), 0, 1)))
    s.person(1.35, 1.6, 3.14, "idle", 57, False); s.person(-1.35, 1.6, .05, "talk", 29, True, stern=True); s.person(-1.9, 2.2, -.1, "idle", 31, False, stern=True); s.person(-2.2, 1.3, .2, "idle", 7)
    for i in range(6): s.person(-7 + i * 2.7, 3.6 + .5 * (i % 2), .05 + 3.1 * (i % 2), "walk", v=.9)
    return s.cam(*[((0, (-3.0, -3.3, 1.7), (0, 1.9, 1.0), 34, 2.4), (1, (-1.0, -3.6, 1.6), (0, 1.9, 1.0), 34, 2.4)), ((0, (1.7, -.9, 1.5), (-.5, 1.6, .95), 38, 1.9), (1, (.7, -1.2, 1.4), (-.3, 1.6, .9), 40, 1.9))][a])


def old(D, a=0, look="dusk", rs=31):
    """Three generations by the fire: what the next experiment takes away."""
    s = Set(D, look, CELL, "meadow", 10, 5000, 28, rs); houses(s, 1.0, False); s.fire(0, 3.0, .9, 90); s.ring(0, 3.0, 8, 2.0, gap=-1.57, age=72)
    for i, (x, ag) in enumerate(((-1.5, 78), (-.75, 52), (0, 30), (.7, 14), (1.3, 6))): s.person(x, .1, -1.57, "idle", ag, bool(i % 2))
    return s.cam(*[((0, (-2.6, -3.4, 1.4), (-.1, .6, .95), 36, 2.2), (1, (-.6, -3.7, 1.3), (-.1, .6, .95), 36, 2.2)), ((0, (-2.2, -2.0, 1.45), (-1.3, .1, 1.3), 46, 1.8), (1, (-1.5, -2.2, 1.4), (-1.1, .1, 1.25), 46, 1.8))][a])


def isles(D, mode="one", a=0):
    """Sixteen real islands. Gold light = the town that got the million, blue light = its twin that got nothing. End heights: real inequality after a century."""
    from worldlab.sim.terrain import make_island
    R = json.loads((RUN / "ensemble.json").read_text()); G, N = [r for r in R if r["equal"]], [r for r in R if not r["equal"]]; K.light((("2c4570", .0016, .6), (24, 238, .95, 4.4, (1, .80, .62), 1.5, "1a2f5c", "5a78ac")))(); sp, L = 21, 18; lin = lambda h: np.array(hexc(h)[:3]); g = np.linspace(-.5, .5, 192) * L; X, Y = np.meshgrid(g, -g); m = C.M("isl"); mt = m.done(m.bsdf(m.attr("col").outputs["Color"], .9, m.bump(m.noise(6, 3), .4, .08))); BL = []
    GL = (C.glow("gift", "ff9a0a", 1.7), C.glow("twin", "0a5cff", 2.2)); hs = [A.house(k, i) for k in (1, 2) for i in range(4)]; P, r = [], np.random.default_rng(1)
    for i, e in enumerate(G):
        w = make_island(e["seed"]); z = w.height[::2, ::2]; px, py = (i % 4 - 1.5) * sp, (1.5 - i // 4) * sp; Z = np.where(z > 0, z / 100 * 1.5 * L / 160 * 1.6, -.25); c = lin("35552b") * np.ones(z.shape + (3,)); c = lerp(c, lin("857c70"), smooth(420, 700, z)[..., None]); c = lerp(c, lin("e9edf2"), smooth(900, 1020, z)[..., None]); c = lerp(c, lin("e3cd9b"), (1 - smooth(4, 26, z))[..., None])
        me = I.grid_mesh(X + px, Y + py, Z, "w"); I.add_attr(me, "col", c.reshape(-1, 3)); me.materials.append(mt); C.obj(me, "w"); ok = np.argwhere((z > 14) & (z < 160)); o = ok[np.argsort(np.hypot(*(ok - np.array([130, 96])).T))]; t = o[0]; near = o[np.argsort(np.hypot(*(o - t).T))[:260]]
        for y, x in near[r.choice(len(near), min(16, len(near)), False)]: P.append((X[y, x] + px, Y[y, x] + py, Z[y, x]))
        for j, (rr, dx) in enumerate(((e, -.55), (N[i], .55))):
            if mode == "one" and j: continue
            h = 4.0 if mode != "end" else rr["last"]["gini"] * 10; b = C.Build(i); b.tube([(0, 0, 0), (0, 0, h)], [.20, .16], 0, 10); b.ico((0, 0, h), .42, 0, 2); ob = C.obj(b.mesh("beam", [GL[j]]), "beam", (X[t[0], t[1]] + px + dx, Y[t[0], t[1]] + py, Z[t[0], t[1]])); ob.visible_shadow = False; BL.append((ob, .06 + i * .03 + j * .12))
    C.Scatter("hs", np.array(P), r.integers(0, 8, len(P)), C.asset_collection("hh", hs), .62, r.uniform(0, 6, len(P))); S = C.M("sea16"); C.obj(C.mesh_from([(-400, -400, 0), (400, -400, 0), (400, 400, 0), (-400, 400, 0)], [(0, 1, 2, 3)], "sea", [S.done(S.bsdf(hexc("0b2c44"), .16, S.bump(S.noise(.8, 3), .25, .1), spec=.5))]))
    k0, k1 = [((-28, -36, 11), (-28, 20, 0)), ((-14, -74, 42), (0, 0, 0))] if mode == "one" else [[((34, -64, 34), (0, -2, 0)), ((14, -74, 42), (0, -2, 0))], [((-30, -50, 22), (-8, -6, 1)), ((-42, -46, 24), (-6, -4, 1))], [((10, -40, 16), (8, 0, 1)), ((20, -52, 24), (4, -2, 1))], [((0, -84, 52), (0, -2, 0)), ((0, -100, 72), (0, 0, 0))]][a]; cam = Cam([(0, *k0, 34, 5), (D, *k1, 34, 5)], dof_scale=30)
    def up(t):
        for o, at in BL: q = float(smooth(0, .4, t - at * D)) if a == 0 or mode == "one" else 1.0; o.scale = (1, 1, max(q, .001)); o.hide_render = bool(q < .01)
        cam.apply(t)
    return up


_ = lambda f, *p, **k: (lambda D: f(D, *p, **k)); P_ = lambda n: K.SHOTS[n]; air = lambda *p, **k: (lambda D: K.air(D, 50, 50, *p, **k))
near, near2 = ((-9, -20, 9), (0, 3, .2)), ((-4, -15, 6.5), (0, 3, .3)); wide, wide2 = ((-60, -100, 44), (-4, 0, 0)), ((-34, -112, 50), (0, 0, 0)); side, side2 = ((16, -24, 11), (1, 3, .2)), ((9, -28, 14), (0, 4, 0)); far, far2 = ((30, -62, 26), (2, 4, 0)), ((14, -72, 32), (0, 4, 0))


def _bind(k, f):
    def g(D): K.W, K.H, K.EV = W, H, EV; FLIP[0] = -1 if k in MIRROR else 1; return f(D)
    return g


MIRROR = set("a06a a08c a10b a14c a19a a20a a22b a24b a25b a29b a09b a16b a18c a23c a26b a31b".split())
SHOTS = {
 "a01a": _(gift, 0), "a01b": _(market, 1, "mist", .05, 9, "queue", True), "a01c": _(bakery, 0, False, "mist", 0, 5), "a01d": _(hungry, 1), "a01e": _(columns, 12, 1200, 0, "dusk"),
 "a02a": air("day", wide, wide2), "a02b": _(market, 0, "day", 1.0, 18), "a02c": _(bakery, 0), "a02d": _(market, 1, "gold", 1.0, 12, rs=4), "a03a": _(columns, -2, -2, 1, "day"), "a03b": _(columns, -2, -2, 2, "day"),
 "a04a": air("dawn", near, near2, c=0, n=0, sun=14), "a04b": _(gift, 1), "a04c": _(gift, 2, "gold", 1, 6), "a05a": _(market, 2, "day", 1.0, 14, rs=8), "a05b": _(market, 1, "day", (1.0, .25), 12, rs=9), "a05c": P_("f15a"), "a05d": air("grey", far, far2, c=0),
 "a06a": _(market, 0, "gold", .95, 17, "cheer", True, rs=6), "a06b": _(gift, 1, "day", 1, 8, "idle"), "a06c": _(bakery, 3, True, "day", 3, 6), "a06d": _(bakery, 1, True, "mist", 2, 0, rs=12),
 "a07a": air("grey", side, side2, c=0, n=0), "a07b": _(bakery, 2, False, "mist", 0), "a07c": _(market, 0, "day", (.9, .45), 14, rs=11), "a07d": _(market, 1, "mist", (.3, .0), 9, "queue", rs=12),
 "a08a": _(market, 3, "mist", .03, 24, "queue", True, rs=13), "a08b": _(market, 2, "mist", .03, 21, "queue", True, rs=14), "a08c": _(market, 1, "dusk", 0, 9, "queue", True, rs=15), "a08d": _(hungry, 0),
 "a09a": _(price, 2, 2, 0, "mist"), "a09b": _(hungry, 1, 21, True, 6), "a09c": _(bakery, 2, True, "gold", 1, 0, True), "a09d": P_("f15a"), "a09e": _(market, 0, "day", .7, 16, rs=16),
 "a10a": _(market, 2, "gold", 1.0, 16, rs=17), "a10b": _(market, 1, "gold", 1.0, 10, rs=18, rich=True), "a11a": _(price, 3, None, 0, "day"), "a11b": _(price, 9, None, 1, "gold", (3, 1)), "a11c": _(price, 25, None, 0, "gold", (9, 1), 10), "a11d": _(price, 57, None, 1, "dusk", (25, 1), 11),
 "a12a": _(market, 3, "gold", 1.0, 22, rs=19), "a12b": _(price, 57, 56, 1, "gold", (57, 1), 12), "a12c": _(price, 57, 56, 0, "day", (57, 56), 14), "a11e": _(market, 2, "day", .8, 18, rs=40), "a11f": P_("f15a"), "a12e": _(bed, 57, 57, 1), "a12f": _(bed, 57, 1, 0), "a12g": _(bed, 1, 1, 1, "dusk"), "a16c": _(columns, 300, 312, 2, "gold", rs=41), "a28f": _(hungry, 1, 42, True, 7), "a12d": _(bakery, 1, True, "gold", 5, rs=15),
 "a13a": air("gold", far, far2, c=0), "a13b": _(columns, -2, -2, 0, "gold"), "a13c": _(columns, -1, -1, 0, "gold", rs=14), "a14a": air("dawn", side, side2, c=0, n=2), "a14b": _(rent, 0), "a14c": _(market, 1, "day", 1.0, 12, rs=20), "a14d": _(columns, 11, 11, 1, "gold"),
 "a15a": _(columns, 12, 60, 0, "gold"), "a15b": _(columns, 60, 120, 1, "gold"), "a15c": _(columns, 120, 240, 0, "dusk", rs=15), "a15d": _(columns, 240, 240, 2, "dusk"), "a16a": _(hungry, 0, 25, False, 8), "a16b": _(old, 1, "dusk", 33),
 "a17a": _(columns, 120, 120, 1, "day", rs=16), "a17b": P_("f28a"), "a17c": P_("f28b"), "a17d": _(market, 0, "gold", 1.0, 18, rs=22), "a18a": _(market, 1, "gold", 1.0, 11, rs=23), "a18b": _(bakery, 1, True, "day", 6, rs=18), "a18c": P_("f06b"),
 "a19a": _(bakery, 0, True, "mist", 3, 6, rs=19), "a19b": _(bakery, 2, True, "gold", 3, rs=20), "a19c": _(rent, 1, "gold"), "a19d": air("gold", near, near2, c=0, n=0), "a20a": P_("f19a"), "a20b": P_("f21b"), "a20c": P_("f05a"),
 "a21a": P_("f05b"), "a21b": _(heirs, 0), "a21c": _(heirs, 1), "a22a": air("dusk", far, far2, c=0, lights=1.0), "a22b": _(rent, 0, "dusk", 30), "a22c": _(rent, 1, "dusk", 31), "a23a": air("day", wide2, wide), "a23b": _(columns, 360, 840, 0, "day", rs=17), "a23c": _(market, 3, "day", 1.0, 20, rs=24),
 "a24a": P_("f27b"), "a24b": _(market, 2, "gold", 1.0, 18, rs=25), "a24c": _(columns, 1200, 1200, 1, "gold", rs=18), "a24d": _(columns, 1200, 1200, 2, "day", rs=19), "a25a": _(gift, 2, "day", 1, 12, "idle", 7), "a25b": _(price, 1, None, 0, "gold", (1, 1), 21), "a25c": _(price, 38, None, 1, "mist", (1, 1), 22),
 "a26a": air("grey", near2, near, c=0, n=0), "a26b": _(market, 0, "mist", 1.0, 16, rs=26), "a26c": _(bakery, 0, True, "day", 6, rs=27), "a27a": _(columns, 0, 1200, 0, "gold", True), "a27b": _(columns, 1200, 1200, 0, "day", True, 24), "a27c": air("dusk", wide, wide2, lights=.8),
 "a28a": _(isles, "one"), "a28b": _(isles, "two", 1), "a28c": _(isles, "end", 0), "a28d": _(isles, "end", 2), "a28e": _(isles, "end", 3), "a29a": _(market, 3, "gold", 1.0, 20, rs=28), "a29b": _(gift, 0, "gold", .5, 16), "a29c": _(ratio, 1, 24.3), "a29d": _(gift, 2, "dusk", .5, 17, "idle"),
 "a30a": _(bakery, 3, True, "day", 3, 6, rs=29), "a30b": _(bakery, 1, True, "gold", 5, rs=30), "a30c": _(ratio, 24.3, 5.1, 1), "a30d": _(ratio, 5.1, 1.9, 0, "day", 18), "a30e": _(rent, 1, "day", 32), "a31a": air("day", side2, side, c=0), "a31b": P_("f25b"), "a31c": _(market, 0, "gold", 1.0, 15, rs=33),
 "a32a": _(gift, 1, "gold", 1, 18, "idle", 6), "a32b": _(price, 1, 1, 1, "gold", (1, 1), 23), "a32c": _(hungry, 0, 27), "a33a": _(bakery, 2, True, "dusk", 1, 0, True, 35), "a34a": _(old, 0), "a34b": P_("f24a")}
SHOTS = {k: _bind(k, f) for k, f in SHOTS.items()}
