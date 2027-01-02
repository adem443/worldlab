"""Pilot cold-open shot list. Each shot returns update(t) with t in seconds; all numbers come from the run."""
import math
import numpy as np
from mathutils import Vector
from worldlab.render import assets as A, core as C, ground as G, island as I
from worldlab.render.core import Cam, hexc, lerp, smooth, sky
from worldlab.sim.engine import Rules, Simulation

W = None; H = None; EV = None


def _aerial(y0, y1, **k): return I.Island(W, H, y0, y1, **k)


def _haze(col, dens, s=1.0): C.Haze.color, C.Haze.density, C.Haze.strength = hexc(col), dens, s


def s1_hundred(D):
    """Year 0. Exactly the 100 founders of the run (their real ages and sexes) on their beach."""
    _haze("efc79a", .00022, .9); f = Simulation(Rules(seed=1), W); r = np.random.default_rng(11)
    g = G.Ground(W, (74, 35), "beach"); sky(17, 205, .95, 5.6, (1, .68, .38), 1.2, hexc("3f7fd0"), hexc("ffc489"))
    P = []; ages = list(zip(f.age.tolist(), f.fem.tolist())); r.shuffle(ages)
    kids = [a for a in ages if a[0] < 12]; ad = [a for a in ages if a[0] >= 12]
    fires = [(0, 0), (-7.5, 7.5), (8.0, 8.5), (.5, 16)]; fl = []
    def add(x, y, face, act, who, **k): p = A.Person(r, (x, y, g.z(x, y)), face, who[1], who[0], act, **k); P.append(p); return p
    for i, (x, y) in enumerate(fires):
        g.put(A.firepit(i), x, y); fl.append(A.Flame((x, y, g.z(x, y) + .12), 1.0, 90, i)); n = 9 if i == 0 else 8
        for k in range(n):
            a = k / n * 6.283 + (.9 if i == 0 else r.uniform(0, 1))
            if i == 0 and (abs(math.sin((a + 1.571) / 2)) < .36 or abs(math.sin((a - 1.571) / 2)) < .17): continue                # leave the camera a gap to look through
            who = ad.pop() if (k % 4 or not kids) else kids.pop(); R = 1.95 + r.uniform(0, .35); add(x + math.cos(a) * R, y + math.sin(a) * R, a + math.pi, "sit", who)
    fruit = [["fruit_r", "fruit_o"], ["fruit_y", "fruit_g"], ["fruit_o", "fruit_p"], ["fruit_r", "fruit_y"]]; bas = [A.basket(i, c) for i, c in enumerate(fruit)]
    for i in range(16):
        a = r.uniform(0, 6.28); c = fires[i % 4]; R = r.uniform(2.9, 4.2); g.put(bas[i % 4], c[0] + math.cos(a) * R, c[1] + math.sin(a) * R, a, r.uniform(1, 1.35))
    for x, y, s, k in ((-1.05, -2.75, 1.0, 0), (-.35, -2.95, .9, 1), (.95, -2.7, 1.05, 2), (1.7, -2.9, .9, 3), (-1.8, -2.9, .95, 2)): g.put(bas[k], x, y, k, s)
    for x, y, q in ((-5, 1.6, .5), (5.2, 2.6, -.4), (12.5, 3, .2)): g.put(A.fish_rack(int(x) % 7), x, y, q)
    for i, (x, y) in enumerate([(-13, 13), (-6.5, 21), (3, 25), (11, 20), (16.5, 13), (-16, 4), (-14, 23), (19, 24)]): g.put(A.hut_real(i % 4), x, y, math.atan2(4 - y, -x), r.uniform(.95, 1.1))
    for i, x in enumerate((-15, -9, 10, 17)): b = g.put(A.boat(i), x, -19 + i % 2, 1.3 + i * .2, 1.35)
    movers = []
    while ad or kids:
        who = kids.pop() if (kids and r.random() < .4) or not ad else ad.pop(); a = r.uniform(0, 6.28); R = r.uniform(5, 15); x, y = math.cos(a) * R, 6 + math.sin(a) * R * .8
        if abs(x) < 4.6 and y < 3 or min(math.hypot(x - u, y - v) for u, v in fires) < 3: ad.append(who) if who[0] >= 12 else kids.append(who); continue
        if who[0] < 12: movers.append((add(x, y, a, "run", who), r.uniform(.9, 1.6), 1.9))
        elif r.random() < .45: movers.append((add(x, y, r.uniform(0, 6.28), "carry", who, carry=bas[len(P) % 4]), 0, 1.05))
        elif r.random() < .35: movers.append((add(x, y, r.uniform(0, 6.28), "walk", who), 0, 1.15))
        else: add(x, y, math.atan2(6 - y, -x) + r.normal(0, .5), r.choice(["idle", "cheer", "tend"], p=[.6, .15, .25]), who)
    assert len(P) == 100, len(P); base = [(m, m[0].loc.copy(), m[0].face) for m in movers]; z = g.z(0, 0)
    cam = Cam([(0, (.25, -4.0, z + .86), (.1, 1.6, z + .86), 45, 1.6), (D * .42, (-.1, -5.0, z + 1.35), (0, 2, z + 1.0), 37, 2.2), (D, (-3.4, -16.5, z + 6.4), (.5, 9, z + 1.2), 29, 5)], .05)
    def up(t):
        for (p, R, v), l, fc in base:
            p.v, p.dist = v, v * (t if R else t - D / 2)
            if R: a = fc + v * t / R; q = l + Vector((math.cos(a) * R, math.sin(a) * R, 0)); p.face = a + math.pi / 2
            else:
                q = l + Vector((math.cos(fc), math.sin(fc), 0)) * v * (t - D / 2)
            q.z = g.z(q.x, q.y); p.loc = q
        for p in P: p.pose(t)
        for x in fl: x.update(t)
        g.smat.node_tree.nodes["wt"].outputs[0].default_value = t * .35; cam.apply(t)
    return up


def s2_reveal(D):
    """Whole untouched island, year 0."""
    _haze("cdd6e2", .0008, .85); isl = _aerial(0, 0); sky(22, 215, .6, 7.0, (1, .76, .5), .7, hexc("356fb5"), hexc("ffdcb4")); cl = I.clouds(12, isl.L, 25, 4, (6, 11), (0, -30, 105)); isl.update(0, 0)
    x, y, z = isl.cent[0]; cam = Cam([(0, (x - 3, y - 17, 5.5), (x + 1, y + 4, 1.2), 34, 2.8), (D * .5, (x + 2, y - 52, 24), (x + 12, y + 28, 2), 34, 4), (D, (14, -150, 72), (2, -4, 0), 40, 6)], dof_scale=60)
    def up(t): isl.smat.node_tree.nodes["wt"].outputs[0].default_value = t * .35; cl(t); cam.apply(t)
    return up


def s3_growth(D):
    """Year 1 -> 200, villages of the south-west coast appear where agents founded them."""
    _haze("cfdbe6", .0013, .8); isl = _aerial(0, 200); s = sky(38, 215, .55, 5.6, (1, .88, .7), .6, hexc("2f6fbb"), hexc("e6e4dc")); cl = I.clouds(9, isl.L, 26, 8, (7, 11), (-30, -45, 55))
    x, y, z = isl.cent[0]; cam = Cam([(0, (x - 13, y - 19, 9), (x + 1, y + 4, .8), 38, 3.5), (D * .5, (x - 8, y - 30, 17), (x + 4, y + 7, .5), 37, 4), (D, (x + 3, y - 40, 27), (x + 4, y + 11, 0), 37, 5)], dof_scale=60)
    def up(t): yr = float(np.clip((t - .3) / (D - 2.1), 0, 1)) * 200; isl.update(yr, t, yr / 200); cl(t * 3); s.rotation_euler.z = math.radians(-18 + 36 * t / D) + s0; cam.apply(t)
    s0 = s.rotation_euler.z
    return up


def s4_war(D):
    """Year 219: villages 2 and 5 on a felled clearing. Cuts before contact -- no gore."""
    _haze("4a6594", .0070, .62); g = G.Ground(W, (75, 47), "stumps", 8, 9000, 24); r = np.random.default_rng(5); sky(24, 75, .75, 1.9, (.50, .66, 1), 3, hexc("1b2f5c"), hexc("8194bf"))
    P = []; sp, to = A.spear(), A.torch_mesh(); lights = []
    for side, n in ((-1, 26), (1, 17)):
        for i in range(n):
            row = i // 9; x = side * (4.4 + row * 1.5 + r.uniform(-.35, .35)); y = 1.2 + (i % 9) * 1.25 + r.uniform(-.3, .3); torch = i % 4 == 1; fem = r.random() < .22
            p = A.Person(r, (x, y, g.z(x, y)), 0 if side < 0 else math.pi, fem, int(r.integers(17, 48)), "spear", carry=to if torch else sp, stern=True); p.side = side; p.v = 1.5; p.stop = 2.25 + row * .95 + r.uniform(-.2, .2); p.sp0 = r.uniform(.8, 1.15); P.append(p)
            if torch and len(lights) < 9: lights.append((C.point((0, 0, 0), (1, .47, .16), 75, .10), p))
    logs = A.log_pile(); g.put(logs, 0, 6.2, .12)
    fl = [A.Flame((l[1].loc.x, l[1].loc.y, -5), .30, 0, 20 + i) for i, l in enumerate(lights)]
    for q, (x, y) in enumerate(((-11.5, 15), (12.5, 13))): g.put(A.hut_real(q), x, y, math.atan2(-y, -x), 1); fl.append(A.Flame((x + (2.2 if q else -2.4), y - 2.8, g.z(x, y)), 1.3, 170, q))
    z = g.z(0, 0); cam = Cam([(0, (-6.6, -2.6, z + 1.25), (-2.6, 4.2, z + 1.35), 38, 1.6), (D * .55, (-1.2, -5.4, z + 1.25), (.4, 5, z + 1.25), 32, 2.5), (D, (.4, -6.6, z + 1.15), (0, 5, z + 1.2), 32, 2.8)], .05); T0 = D * .66
    def up(t):
        for p in P:
            room = max(0, abs(p.loc0.x) - p.stop); adv = room * (1 - math.exp(-(max(0, t - T0) ** 1.6) * 1.1 * p.sp0)); p.act = "charge" if t > T0 + .12 * p.sp0 else "spear"; q = p.loc0 - Vector((p.side * adv, 0, 0)); q.z = g.z(q.x, q.y); p.loc = q; p.pose(t)
        for (l, p), fm in zip(lights, fl): tip = p.tip(); fm.move(tip); l.location = tip + Vector((-p.side * .12, -.1, .22)); l.data.energy = 130 * (1 + .3 * math.sin(t * 17 + p.ph) * math.sin(t * 7.3 + p.ph * 2))
        for x in fl: x.update(t)
        cam.apply(t)
    for p in P: p.loc0 = p.loc.copy()
    return up


def s5_forest(D):
    """Year 219 -> 549: felling plus the two wildfires the run recorded (452, 497)."""
    _haze("d8c6b6", .0011, .8); isl = _aerial(219, 549); sky(24, 235, .5, 6.6, (1, .72, .46), .8, hexc("3f6fae"), hexc("f6cfa6")); cl = I.clouds(6, isl.L, 27, 3, (7, 11), (55, -50, 75))
    cam = Cam([(0, (86, -78, 24), (44, -22, 1), 38, 4.5), (D, (66, -104, 40), (34, -18, 1), 38, 5)], dof_scale=70); wf = [e for e in EV if e["kind"] == "wildfire" and 219 < e["year"] < 549]
    def up(t):
        yr = 219 + 330 * float(np.clip((t - .1) / (D - 1.5), 0, 1)); f = [(e["y"], e["x"], e["radius"], a) for e in wf if 0 < (a := (yr - e["year"] + 22) / 40) < 1]; isl.update(yr, t, (yr - 219) / 330, fires=f); cl(t * 3); cam.apply(t)
    return up


def s6_plague(D):
    """Year 906: night. One window in six goes dark -- the run lost 17.5 % of everyone alive."""
    e = next(e for e in EV if e["kind"] == "epidemic" and e["year"] == 906); frac = e["killed"] / e["before"]
    _haze("37528a", .0045, .5); isl = _aerial(905, 905); sky(34, 60, .55, 1.7, (.52, .68, 1), 1.5, hexc("12254f"), hexc("4a679c")); src = isl.cent[e["source"]]; d = np.hypot(isl.hp[:, 0] - src[0], isl.hp[:, 1] - src[1]); hit = np.random.default_rng(3).random(len(d)) < frac * 1.0
    cl = I.clouds(6, isl.L, 23, 14, (8, 12), (src[0], src[1], 45)); cam = Cam([(0, (src[0] + 5, src[1] - 23, 11), (src[0], src[1] + 1, .8), 40, 2.8), (D, (src[0] - 9, src[1] - 42, 24), (src[0], src[1] + 12, 0), 38, 4)], dof_scale=60)
    pl = [C.point((x, y, z + 1.3), (1, .62, .28), 60, 1.0) for x, y, z in isl.cent.values() if math.hypot(x - src[0], y - src[1]) < 60]
    def up(t): fr = smooth(.5, D * .8, t) * 75; k = np.where(hit, 1 - np.clip((fr - d) / 4, 0, 1), 1); isl.update(905, t, 0, lights=2.4, dark=lambda _: k); cl(t); cam.apply(t)
    return up


def s7_final(D):
    """Year 1000, first light over the finished world."""
    _haze("b9c6dc", .0006, .85); isl = _aerial(1000, 1000); sky(15, 40, .75, 6.6, (1, .66, .38), 1.0, hexc("2f6cc0"), hexc("ffc894")); big = max(H.S[-1], key=lambda r: r[3]); x, y, z = isl.cent[int(big[0])]
    cl = I.clouds(14, isl.L, 25, 21, (7, 13), (x, y, 50)); cx, cy = x / (math.hypot(x, y) + 1e-6), y / (math.hypot(x, y) + 1e-6); isl.update(1000, 0, 0, lights=.55)
    cam = Cam([(0, (x + cx * 9 - cy * 5, y + cy * 9 + cx * 5, z + 2.6), (x, y, z + .5), 32, 2.0), (D * .45, (x + cx * 30, y + cy * 30, z + 12), (x - cx * 4, y - cy * 4, z + .6), 34, 3.5), (D, (cx * 132, cy * 132, 52), (0, 0, 2), 36, 6)], dof_scale=60)
    def up(t): isl.smat.node_tree.nodes["wt"].outputs[0].default_value = t * .35; cl(t); cam.apply(t)
    return up


SHOTS = dict(s1=s1_hundred, s2=s2_reveal, s3=s3_growth, s4=s4_war, s5=s5_forest, s6=s6_plague, s7=s7_final)


# ================================================================== full episode: one scene, several camera angles
LIGHT = dict(day=(("cfdbe6", .00025, .85), (38, 215, .6, 5.4, (1, .9, .74), .7, "2f6fbb", "e3e6e2")), gold=(("efc79a", .00022, .9), (17, 205, .95, 5.6, (1, .68, .38), 1.2, "3f7fd0", "ffc489")),
             dusk=(("d39a86", .0004, .8), (13, 222, 1.15, 5.2, (1, .56, .32), 1.6, "3a56a0", "ffab78")), night=(("4a6594", .0030, .55), (28, 70, .60, 1.7, (.50, .66, 1), 3, "1b2f5c", "7288b8")),
             storm=(("76838f", .0060, .7), (42, 120, .50, 1.0, (.72, .82, 1), 9, "343f4c", "7d8a95")), mist=(("ecd6c0", .0026, .95), (17, 236, 1.15, 5.0, (1, .78, .56), 1.2, "5a83b8", "ffdcb6")))
AIR = dict(day=(("cfdbe6", .0012, .8), (38, 215, .55, 5.6, (1, .88, .7), .6, "2f6fbb", "e6e4dc")), gold=(("d8c6b6", .0010, .8), (22, 235, .55, 6.6, (1, .72, .46), .8, "3f6fae", "f6cfa6")), dawn=(("b9c6dc", .0008, .85), (15, 40, .75, 6.6, (1, .66, .38), 1.0, "2f6cc0", "ffc894")),
           dusk=(("b58f94", .0011, .65), (14, 232, .85, 5.2, (1, .58, .36), 1.2, "3a4f90", "f0a07a")), night=(("37528a", .0035, .45), (34, 60, .55, 1.7, (.52, .68, 1), 1.5, "12254f", "4a679c")), grey=(("aab4bd", .0016, .75), (30, 140, .60, 2.8, (1, .93, .84), 4, "667687", "c8ccce")))


def light(p): h, s = p; _haze(*h); return lambda: sky(*s[:6], hexc(s[6]), hexc(s[7]))


def air(D, y0, y1, look, k0, k1, c=(0, 0), n=8, lights=0.0, dark=None, fires=False, sun=0, lens=36, f=4, pause=(.3, .8), seed=4, extra=None):
    """Aerial move over the island. k = (offset, target) relative to c; the island runs from y0 to y1 during the shot."""
    A.SCENE.update(look=look, aerial=True); mk = light(AIR[look]); isl = _aerial(y0, y1); s = mk(); c = isl.cent[c][:2] if isinstance(c, int) else c; o = lambda q: (c[0] + q[0], c[1] + q[1], q[2])
    cl = I.clouds(n, isl.L, 27, seed, (6, 11), (o(k1[0])[0], o(k1[0])[1], 60)); cam = Cam([(0, o(k0[0]), o(k0[1]), lens, f), (D, o(k1[0]), o(k1[1]), lens, f)], dof_scale=60); wf = [e for e in EV if e["kind"] == "wildfire" and y0 < e["year"] < y1] if fires else []; z0 = s.rotation_euler.z
    if y0 == y1: isl.update(y0, 0, 0, lights=lights)
    if extra: extra(isl)
    def up(t):
        u = float(np.clip((t - pause[0]) / max(D - sum(pause), .1), 0, 1)); yr = lerp(y0, y1, u)
        if y0 != y1 or dark: isl.update(yr, t, u, lights=lights, dark=(lambda i: dark(i, t / D)) if dark else None, fires=[(e["y"], e["x"], e["radius"], a) for e in wf if 0 < (a := (yr - e["year"] + 10) / 20) < 1])
        else: isl.smat.node_tree.nodes["wt"].outputs[0].default_value = t * .35
        if sun: s.rotation_euler.z = z0 + math.radians(sun * (t / D - .5))
        cl(t * (2 if y0 != y1 else 1)); cam.apply(t)
    return up


def _ground(*a):
    G.Ground.hole = (0, 0, 4.2)
    try: return G.Ground(*a)
    finally: G.Ground.hole = None


class Set:
    """Ground scene helper: people, props, fires and a camera that never dips under the terrain."""
    def __init__(self, D, look, cell=(74, 35), mode="beach", seed=5, grass=7000, clear=26, rs=11):
        A.SCENE.update(look=look, mode=mode); mk = light(LIGHT[look]); self.D, self.r, self.g = D, np.random.default_rng(rs), _ground(W, cell, mode, seed, grass, clear); self.sun = mk(); self.P, self.F, self.mv, self.fn = [], [], [], []
    def z(self, x, y): return self.g.z(x, y)
    def put(self, me, x, y, rot=0, s=1.0, dz=0): return self.g.put(me, x, y, rot, s, dz)
    def fire(self, x, y, s=1.0, e=90, pit=True):
        if pit: self.put(A.firepit(len(self.F)), x, y)
        self.F.append(A.Flame((x, y, self.z(x, y) + .12 * s), s, e, len(self.F)))
    def person(self, x, y, face, act="idle", age=None, fem=None, v=0, **k):
        r = self.r; p = A.Person(r, (x, y, self.z(x, y)), face, bool(r.random() < .5) if fem is None else fem, int(r.integers(18, 50)) if age is None else age, act, **k); self.P.append(p)
        if v: p.v = v; self.mv.append((p, p.loc.copy(), face, v))
        return p
    def ring(self, x, y, n, R=2.0, act="sit", gap=None, **k):
        for i in range(n):
            a = i / n * 6.283 + .2
            if gap is None or abs((a - gap + math.pi) % 6.283 - math.pi) > .62: self.person(x + math.cos(a) * R * self.r.uniform(.95, 1.1), y + math.sin(a) * R, a + math.pi, act, **k)
    def town(self, pts, kinds, scale=6.5, lit=0.0, face=None):
        """Full-size buildings: the same houses the aerial shots use."""
        r = np.random.default_rng(9); m = [A.house(k, i) for k in range(4) for i in range(6)] + [A.house(4, 0)]; p = np.array(pts, float); rot = np.array([face(x, y) if face else r.uniform(0, 6.28) for x, y in p]) + r.normal(0, .05, len(p)); kd = np.array([24 if k == 4 else k * 6 + r.integers(0, 6) for k in np.broadcast_to(kinds, len(p))])
        C.Scatter("town", np.c_[p, [self.z(x, y) - .15 for x, y in p]], kd, C.asset_collection("tw", m), scale * r.uniform(.92, 1.08, len(p)), rot, ["lit"]).set("lit", (r.random(len(p)) < .8) * lit)
    def huts(self, L, to=(0, 4)):
        for i, (x, y) in enumerate(L): self.put(A.hut_real(i % 4), x, y, math.atan2(to[1] - y, to[0] - x), self.r.uniform(.95, 1.1))
    def cam(self, *keys, hh=.035):
        q = lambda p: (p[0], p[1], self.z(p[0], p[1]) + p[2]); c = Cam([(k[0] * self.D, q(k[1]), q(k[2]), k[3], k[4]) for k in keys], hh)
        def up(t):
            for p, l, a, v in self.mv: s = v * (t - self.D / 2); p.loc = Vector((l.x + math.cos(a) * s, l.y + math.sin(a) * s, 0)); p.loc.z = self.z(p.loc.x, p.loc.y)
            for p in self.P: p.pose(t)
            for f in self.F: f.update(t)
            for f in self.fn: f(t)
            if self.g.mode == "beach": self.g.smat.node_tree.nodes["wt"].outputs[0].default_value = t * .35
            c.apply(t)
        return up


FR = [["fruit_r", "fruit_o"], ["fruit_y", "fruit_g"], ["fruit_o", "fruit_p"], ["fruit_r", "fruit_y"]]
HUTS = [(-13, 13), (-6.5, 21), (3, 25), (11, 20), (16.5, 13), (-14, 23), (19, 24)]


def f01(D, a):                                    # abundance and ordinary life
    s = Set(D, "gold"); b = [A.basket(i, c) for i, c in enumerate(FR)]; s.huts(HUTS)
    for i in range(13): s.put(b[i % 4], (i % 5 - 2) * .85 + s.r.normal(0, .08), -1.2 + (i // 5) * .8 + s.r.normal(0, .06), i, s.r.uniform(.95, 1.3))
    for x, y, q in ((-4.6, 1.2, .5), (4.8, 1.6, -.4), (8, 4, .2)): s.put(A.fish_rack(int(x) % 7), x, y, q)
    s.person(-1.0, 4.2, .1, "talk", 30, False); s.person(.1, 4.3, 3.0, "talk", 28, True); s.person(-.35, 3.2, 1.5, "cheer", 5); s.person(.75, 3.7, 2.4, "idle", 9); s.person(1.9, 5.0, 3.4, "idle", 71, True); s.fire(-6, 8); s.ring(-6, 8, 7); s.fire(7, 10); s.ring(7, 10, 7)
    for i in range(6): s.person(s.r.uniform(-9, 9), s.r.uniform(7, 16), s.r.uniform(0, 6.28), "carry", v=1.0, carry=b[i % 4])
    return s.cam(*[((0, (-1.6, -4.4, .95), (0, 0, .45), 42, 2.0), (1, (1.0, -4.9, 1.35), (0, 2.5, .8), 38, 2.4)), ((0, (-1.9, -.2, 1.35), (-.1, 4.2, 1.05), 44, 2.0), (1, (.4, -.6, 1.4), (.1, 4.2, 1.05), 48, 2.0)), ((0, (2.8, -2.6, .8), (-.4, -.4, .45), 40, 2.0), (1, (-2.6, -5.8, 3.4), (.4, 4, .8), 32, 4))][a])


def f02(D, a):                                    # the limits
    if a == 2: return air(D, 0, 0, "day", ((-20, -60, 26), (6, 10, 1)), ((-46, -120, 60), (0, 0, 0)), n=11)
    s = Set(D, "day", (75, 47), "stumps", 8, 7000, 15); s.put(A.log_pile(), 3.2, 5.2, .25); s.put(A.log_pile(1), -4.2, 8, -.3); s.huts([(-11, 15), (10, 17)]); st = s.put(A.stump(1), 0, 0, 0, 1.5); ax = s.put(A.axe(), .12, -.02, .4, 1.35, .72); ax.rotation_euler = (0, 2.45, .5)
    for i in range(4): s.person(-3.0 + i * .5, 3.4 + .6 * (i % 2), -.1, ["talk", "idle"][i % 2], stern=True); s.person(1.6 + i * .5, 3.2 + .7 * (i % 2), 3.2, ["idle", "talk"][i % 2], stern=True)
    return s.cam(*[((0, (-2.0, -2.5, 1.0), (0, 0, .75), 45, 2.0), (1, (-1.2, -3.2, 1.25), (.3, 1.2, .8), 40, 2.2)), ((0, (-.9, -2.2, 1.5), (-.4, 3.4, 1.15), 36, 2.4), (1, (.4, -1.5, 1.5), (-.3, 3.4, 1.15), 38, 2.4))][a])


def workshop(D, a, look="day", kiln=True):        # f06 pottery, g09 learning
    s = Set(D, look, rs=21); s.huts(HUTS); r = s.r; s.put(A.kiln(), 2.2, 3.4, .25, 1.15) if kiln else s.fire(2.2, 3.4)
    if kiln: s.fire(2.45, 2.0, .45, 40, False)
    P = [A.pot(i) for i in range(6)]
    if kiln:
        for i in range(26): s.put(P[i % 6], -2.6 + (i % 9) * .52 + r.normal(0, .03), -.6 + (i // 9) * .55, i, r.uniform(.85, 1.15))
    else:
        for i in range(5): s.put([A.basket(i % 4, FR[i % 4]), A.stump(i)][i % 2], -2.5 + i * 1.2, -.4, i, .9)
    s.person(-.5, 1.9, -1.2, "plant", 34, True); s.person(.9, 2.2, -2.0, "tend", 41, False); s.person(-1.7, 2.3, -.8, "talk", 9); s.person(-2.4, 2.0, -.6, "idle", 6); s.person(3.9, 3.6, 3.2, "tend", 27, False)
    for i in range(7): s.person(r.uniform(-9, 9), r.uniform(7, 15), r.uniform(0, 6.28), "walk", v=1.0)
    if kiln: return s.cam(*[((0, (-3.4, -3.4, 1.7), (.4, 2.4, .8), 36, 2.4), (1, (-1.4, -4.0, 1.5), (.6, 2.4, .8), 38, 2.4)), ((0, (-2.6, -2.4, .75), (-.6, 0, .25), 46, 2.0), (1, (1.6, -2.7, .85), (.2, .2, .25), 46, 2.0))][a])
    return s.cam(*[((0, (3.6, -3.8, 1.6), (-.4, 2.0, .8), 40, 2.4), (1, (1.6, -3.4, 1.5), (-.6, 2.0, .8), 42, 2.4)), ((0, (-3.6, -1.0, 1.1), (-1.2, 2.1, .85), 50, 1.8), (1, (-3.0, -1.8, 1.2), (-1.1, 2.1, .85), 50, 1.8))][a])


def f03(D, a):
    if a == 1: return air(D, 0, 10, "gold", ((14, -46, 17), (0, 4, 0)), ((3, -20, 7), (0, 3, .5)), 0, 6)
    s = Set(D, "gold", rs=4); s.huts(HUTS); s.fire(6, 9); s.ring(6, 9, 7)
    for i in range(24): s.person(-7.5 + (i % 8) * 1.05 + s.r.normal(0, .2), 1.0 + (i // 8) * 1.5 + s.r.normal(0, .25), .15 + s.r.normal(0, .12), "run", int(s.r.integers(3, 12)), v=1.9)
    return s.cam((0, (-3.5, -5.2, .9), (-2.6, 2.2, .7), 34, 2.4), (1, (4.0, -5.0, 1.0), (1.4, 2.4, .7), 34, 2.4))


def f05(D, a):                                    # the dead on the hill
    s = Set(D, "dusk", (74, 36), "meadow", 14, 8000, 24, 5); m = [A.mound(i) for i in range(4)]
    for i in range(17): s.put(m[i % 4], -7.5 + (i % 6) * 3.0 + s.r.normal(0, .2), 1.0 + (i // 6) * 3.0, 1.57 + s.r.normal(0, .1), s.r.choice([.55, .85, .95]))
    s.fire(0, -3.2, .8, 80); s.ring(0, -3.2, 8, 1.9, gap=-1.57, age=66)
    s.person(1.4, 3.0, -2.3, "idle", 30, True); s.person(2.2, 2.7, -2.6, "idle", 7)
    return s.cam(*[((0, (-1.4, -9.0, 1.5), (0, -2, .8), 38, 2.2), (1, (1.2, -8.2, 1.35), (.1, -2, .8), 40, 2.2)), ((0, (5.6, -1.0, 1.7), (.4, 4.2, .4), 36, 2.4), (1, (4.6, -2.0, 2.2), (-.4, 4.4, .4), 36, 2.4))][a])


def felling(D, a, n=7, big=False):                # f07, f18
    s = Set(D, "day" if not big else "mist", (75, 47), "stumps", 8, 7500, 14 if not big else 26, 6); ax = A.axe(); T = [(2.6, 5.4, -.9), (-3.4, 7.0, .8), (7.0, 9.0, -.4)]; tr = []
    for i, (x, y, q) in enumerate(T): o = s.put(A.tree_broad(i), x, y, i, 1.15); tr.append((o, q, .25 + .5 * i / len(T)))
    for i, (x, y, q) in enumerate(T): s.person(x - .95, y - .5, .5, "chop", 30, False, carry=ax); s.person(x + .95, y - .6, 2.6, "chop", 26, False, carry=ax)
    for i in range(n): s.person(-8 + i * 2.6, 9.5 + (i % 3) * 1.2, .05 if i % 2 else 3.1, "walk", v=1.0)
    s.put(A.log_pile(), -5.2, 3.8, .3); s.put(A.log_pile(2), 5.8, 2.6, -.2)
    def fall(t):
        for i, (o, q, t0) in enumerate(tr):
            u = max(0, t / D - (t0 if a or big else 2)); k = min(1.50, 9 * u * u * D * .5); o.rotation_euler = (k * math.cos(q) * .3, k * (1 if q > 0 else -1), i * 1.0) if k else (0, 0, i)
    s.fn.append(fall); return s.cam(*[((0, (-.6, -.8, 1.5), (2.2, 5.2, 1.7), 34, 2.4), (1, (.6, -1.4, 1.35), (2.3, 5.2, 1.9), 34, 2.4)), ((0, (-2.0, -6.0, 1.7), (.6, 6, 2.4), 28, 3.5), (1, (-3.4, -8.5, 3.4), (.4, 6, 2.0), 28, 3.5))][min(a, 1)] if not big else ((0, (-7, -9, 3.0), (0, 8, 1.6), 28, 4), (1, (6, -10, 4.6), (0, 8, 1.2), 28, 4)))


def f09(D, a):                                    # exactly 43 settlers
    s = Set(D, "mist", (72, 32), "meadow", 12, 9000, 20, 3); b = [A.basket(i, c) for i, c in enumerate(FR)]; th = .06
    for i in range(43):
        x = 12 - i * .72; ch = i % 5 == 3; s.person(x, 3 + (i % 2) * .75 + s.r.normal(0, .12), th, "walk" if i % 3 or ch else "carry", int(s.r.integers(5, 11)) if ch else None, v=1.05, **({} if i % 3 or ch else dict(carry=b[i % 4])))
    return s.cam(*[((0, (4, -5.0, 1.1), (-3, 3.5, 1.1), 32, 2.8), (1, (6.5, -5.0, 1.3), (-1, 3.5, 1.1), 32, 2.8)), ((0, (13.5, 0, 1.7), (2, 3.6, 1.0), 40, 2.4), (1, (17.0, -2.5, 3.2), (3, 3.6, .8), 36, 3))][a])


def battle(D, a, late=False):                     # f12, f22b, f29a: distance, dusk and torches; never contact
    s = Set(D, "night", (75, 47), "stumps", 8, 6500, 26, 5); sp, to = A.spear(), A.torch_mesh(); L = []; n = 15 if not late else 26
    for sd in (-1, 1):
        for i in range(n):
            t = i % 4 == 1; x = sd * (5.5 + (i // 9) * 1.5 + s.r.uniform(-.3, .3)); p = s.person(x, 1 + (i % 9) * 1.3 + s.r.uniform(-.3, .3), 0 if sd < 0 else math.pi, "walk", carry=to if t else sp, stern=True, v=.62)
            if t: p.item.location = (.1, -.3, 1.1); f = A.Flame(p.loc, .30, 0, i); L.append((p, f, C.point((0, 0, 0), (1, .47, .16), 110, .1), sd))
    if late: s.town([(-24 - 7 * (i // 4), -3 + 8 * (i % 4)) for i in range(8)] + [(24 + 7 * (i // 4), -3 + 8 * (i % 4)) for i in range(8)], [2, 3, 2, 2, 3, 2, 2, 2] * 2, 6.5, 1.2)
    else: s.huts([(-15, 13), (-19, 5), (15, 12), (20, 5)])
    s.put(A.log_pile(), 0, 6.5, .1)
    def go(t):
        for p, f, l, sd in L: q = p.tip(); f.move(q); f.update(t); l.location = q + Vector((-sd * .12, -.1, .25)); l.data.energy = 150 * (1 + .3 * math.sin(t * 17 + p.ph) * math.sin(t * 7 + p.ph))
    s.fn.append(go); return s.cam(*[((0, (-3, -13, 8.5), (0, 6, .6), 30, 4), (1, (2, -16, 11), (0, 6, .4), 30, 4)), ((0, (-12, -2.6, 1.6), (-3, 5, 1.2), 34, 2.4), (1, (-10, -4.4, 1.7), (-1, 5, 1.2), 32, 2.4)), ((0, (0, -9, 1.3), (0, 5, 1.6), 27, 3), (1, (0, -7.4, 1.25), (0, 5, 1.6), 27, 3))][a])


def after(D, a):                                  # f12b, f13a: the empty field
    s = Set(D, "mist" if a else "dusk", (75, 47), "stumps", 8, 12000 if a else 6000, 24, 8); sp = A.spear(); s.put(A.log_pile(), 0 if a else 6.5, 6.2, .12)
    for i in range(9): o = s.put(sp, s.r.uniform(-4, 4), s.r.uniform(.5, 6), 0, 1, .12 if i % 3 else .75); o.rotation_euler = (1.5, 0, s.r.uniform(0, 6.28)) if i % 3 else (.25, .1, 0)
    if not a:
        for i in range(8): s.put(A.mound(i), -3.5 + i, 8.4 + (i % 2) * 1.8, 1.57, .8)
        for i in range(5): s.person(-2.2 + i * 1.1, 6.9, 1.6, "idle", stern=True)
        return s.cam((0, (-1.6, -2.6, 1.3), (0, 7.5, .9), 34, 2.4), (1, (1.2, -1.6, 1.2), (0, 7.5, .9), 36, 2.4))
    return s.cam((0, (-2.4, -4.4, .7), (.4, 4, .6), 32, 2.4), (1, (2.0, -4.8, 1.5), (0, 5, .8), 32, 2.6))


def afloat(s, o, x, y, v, k=1.0, az=0.0, ph=0.0):
    def f(t): o.location = (x + v[0] * t, y + v[1] * t, .02 + .07 * k * math.sin(t * 1.1 + ph)); o.rotation_euler = (.03 * k * math.sin(t * .9 + ph), .035 * k * math.sin(t * 1.2 + ph + 1), az)
    s.fn.append(f)


def f14(D, a):                                    # leaving by raft
    s = Set(D, "gold", rs=9); s.huts(HUTS)
    for i, (x, y) in enumerate(((-3, -38), (5, -45), (-13, -52), (14, -58))):
        o = s.put(A.raft(), x, y); ps = [s.person(x + dx, y + dy, -1.57, ac, ag) for dx, dy, ac, ag in ((-1.1, .3, "spear", 30), (.0, -.4, "sit", 28), (.9, .3, "sit", 8), (1.2, -.5, "idle", 40))]; b = s.put(A.basket(i, FR[i]), x, y); v = (.10 * (-1) ** i, -.75)
        afloat(s, o, x, y, v, 1, 0, i)
        def ride(t, ps=ps, b=b, x=x, y=y, v=v, i=i, P=((-1.1, .3), (.0, -.4), (.9, .3), (1.2, -.5))):
            zz = .27 + .07 * math.sin(t * 1.1 + i)
            for p, (dx, dy) in zip(ps, P): p.loc = Vector((x + dx + v[0] * t, y + dy + v[1] * t, zz)); p.pose(t)
            b.location = (x - .3 + v[0] * t, y + .6 + v[1] * t, zz)
        s.fn.append(ride)
    for i in range(12): s.person(-8 + i * 1.4, -20.5 + .5 * (i % 3), -1.57, "cheer" if i % 3 == 0 else "idle")
    z = lambda x, y, h: (x, y, h - s.z(x, y))
    return s.cam(*[((0, z(-7, -9, 5.0), z(1, -40, .4), 32, 3), (1, z(-3, -10, 4.4), z(1, -44, .4), 32, 3)), ((0, z(9, -62, 1.6), z(0, -44, .9), 36, 3), (1, z(12, -70, 3.6), z(0, -44, 1.2), 34, 3))][a])


def f15(D, a):
    if a: return air(D, 272, 300, "day", ((-50, -66, 26), (-6, -10, 1)), ((-14, -84, 32), (0, -4, 0)))
    s = Set(D, "day", (64, 37), "meadow", 10, 6000, 30, 12); s.town([(-9, 13), (0, 17), (9, 13), (-15, 5), (16, 6)], [2, 1, 1, 1, 2], 6.0, face=lambda x, y: 0)
    s.put(A.wall_part(1, 4, 1.7), 0, 5.6); s.put(A.wall_part(2, 3.4, 1.1), -2, 3.9, 1.57); s.put(A.wall_part(3, 3.4, .8), 2, 3.9, 1.57); rk = [A.rock(i) for i in range(4)]
    for i in range(16): s.put(rk[i % 4], 3.6 + s.r.normal(0, .7), 1.8 + s.r.normal(0, .6), i, s.r.uniform(.25, .45))
    for x, y, q, ac in ((-.6, 4.9, 1.5, "tend"), (.8, 4.9, 1.6, "tend"), (-1.5, 3.2, 3.0, "tend"), (3.0, 3.2, 3.1, "tend"), (4.2, 1.0, 1.8, "plant"), (-3.4, 2.4, .3, "talk")): s.person(x, y, q, ac)
    for i in range(8): s.person(-8 + i * 2.4, 8.6 + (i % 2), .1, "walk", v=1.0)
    s.put(A.raft(), -7, .8, .6); return s.cam((0, (-4.4, -4.6, 1.7), (.2, 4.6, .9), 32, 2.8), (1, (-.8, -5.4, 2.4), (.2, 5.2, 1.0), 32, 2.8))


def storm(D, a=0, late=False):                    # f16a, g04a
    s = Set(D, "storm", rs=8); r = s.r; (s.town([(-14 + 7 * i, 9 + 5 * (i % 2)) for i in range(5)], [2, 3, 2, 3, 2], 6.5, 1.4, lambda x, y: 0) if late else s.huts(HUTS)); n = 1500; P = np.c_[r.uniform(-13, 13, n), r.uniform(-19, 10, n), r.uniform(0, 12, n)]; m = C.M("rain"); mt = m.done(m.n("ShaderNodeMixShader", {0: .20, 1: m.n("ShaderNodeBsdfTransparent").outputs[0], 2: m.n("ShaderNodeEmission", {"Color": (.8, .88, 1, 1), "Strength": .8}).outputs[0]}).outputs[0], False)
    V = [q for x, y, z in P for q in ((x, y, z), (x + .012, y, z), (x + .15, y, z + .62), (x + .138, y, z + .62))]; me = C.mesh_from(V, [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)], "rain", [mt]); ob = C.obj(me, "rain"); ob.visible_shadow = False; base = np.array(V, np.float32); idx = np.repeat(np.arange(n), 4)
    def rain(t):                                  # a drop that falls within 1.6 m of the camera path fills the picture for one frame, so it is left out
        fall = ((P[:, 2] - 15 * t) % 12) - P[:, 2]; q = base.copy(); q[:, 2] += fall[idx]; q[:, 0] += (fall[idx] * .23); k = np.clip((q[::4, 0] + 6.5) * .910 + (q[::4, 1] + 12.5) * .414, 0, 3.63); near = np.hypot(q[::4, 0] + 6.5 - k * .910, q[::4, 1] + 12.5 - k * .414) < 1.6; q[near[idx]] = (0, 0, -9); me.vertices.foreach_set("co", q.ravel()); me.update()
    s.fn.append(rain); bs = [s.put(A.sailboat(i) if late else A.boat(i), 0, 0, 0, 1.0) for i in range(3)]
    for i, b in enumerate(bs): afloat(s, b, -10 + 9 * i, -31 - 4 * i, (.35, .2), 5 if late else 4, .5 + i, i * 2)
    for i in range(11): s.person(-8 + i * 1.6, 2 + (i % 4) * 1.4, 1.3 + r.normal(0, .3), "run", v=2.1)
    return s.cam((0, (-6.5, -12.5, 2.0), (1, 5, 1.4), 28, 3.2), (1, (-3.2, -11.0, 1.8), (.6, 5, 1.6), 30, 3.2), hh=.16)


def street(D, a, look="day", crowd=26, lit=0.0, late=False, seed=2):   # f19, f20, f25a, g05, f27b
    s = Set(D, look, (60, 24), "meadow", 10, 3500, 46, seed); r = s.r; pts = [(sx * (6.2 + r.uniform(-.4, .5)), -6 + 6.6 * i + r.uniform(-.4, .4)) for sx in (-1, 1) for i in range(6)] + [(sx * (14 + r.uniform(-1, 1)), -3 + 7.2 * i) for sx in (-1, 1) for i in range(5)] + [(0, 41)]
    s.town(pts, [2 if late else 1] * 12 + ([3, 2, 2, 3, 2] * 2 if late else [2, 1, 1, 2, 1] * 2) + [4 if late else 2], 6.4, lit, lambda x, y: math.pi / 2 if x > 0 else -math.pi / 2)
    b = [A.basket(i, c) for i, c in enumerate(FR)]; pt = [A.pot(i) for i in range(4)]
    for i in range(16): sx = (-1) ** i; s.put(b[i % 4] if i % 3 else pt[i % 4], sx * r.uniform(2.6, 3.2), -3 + i * 1.3, i, r.uniform(.9, 1.3))
    for i in range(crowd):
        q = r.random(); x = r.uniform(-2.3, 2.3); y = 2.5 + 18 * (i / crowd)
        if q < .6: s.person(x, y, 1.57 if x > 0 else -1.57, "walk" if i % 3 else "carry", v=.9, **({} if i % 3 else dict(carry=b[i % 4])))
        else: s.person((-1) ** i * 2.5, y, 1.57 + (-1) ** i * 1.6, "talk", age=int(r.integers(8, 70)))
    if look == "night": to = A.torch_mesh(); p = s.person(.3, 6.0, -1.57, "walk", v=.7, carry=to, stern=True); fl = A.Flame(p.loc, .28, 0, 2); lp = C.point((0, 0, 0), (1, .5, .2), 160, .1); s.fn.append(lambda t: (fl.move(p.tip()), fl.update(t), setattr(lp, "location", p.tip() + Vector((0, -.2, .2)))))
    return s.cam(*[((0, (-.4, -10.5, 2.2), (0, 6, 1.6), 30, 3), (1, (.3, -7.5, 1.9), (0, 8, 1.6), 30, 3)), ((0, (-2.3, -3.6, 1.5), (.4, 4.5, 1.1), 36, 2.4), (1, (-1.8, -1.8, 1.5), (.6, 6, 1.1), 36, 2.4)), ((0, (0, 2, 9.5), (0, 24, 1.5), 30, 4), (1, (0, -6, 12), (0, 24, 2), 30, 4))][a])


def f21(D, a):                                    # herbs, well, sewer trench
    s = Set(D, "day", (60, 24), "meadow", 10, 4500, 34, 7); s.town([(-12, 12), (-4, 15.5), (5, 15), (13, 11), (-17, 3), (18, 2)], [1, 2, 1, 2, 1, 1], 6.3, 0, lambda x, y: 0)
    if a == 0:
        pt = [A.pot(i) for i in range(6)]; bu = [A.bush(i, None) for i in range(3)]
        for i in range(9): s.put(pt[i % 6], -1.7 + i * .42, .9 + .1 * (i % 2), i, .65)
        for i in range(12): s.put(bu[i % 3], -2.4 + i * .43, -.1 + .2 * (i % 2), i, .22)
        s.person(0, 2.0, -1.57, "plant", 63, True); s.person(1.5, 2.2, -2.2, "tend", 24, True); s.person(-1.6, 2.4, -.9, "sit", 40, False); s.person(-2.4, 3.0, -.6, "idle", 8); return s.cam((0, (-2.0, -2.8, 1.2), (0, 1.8, .6), 42, 2.0), (1, (.8, -2.9, 1.2), (0, 1.8, .6), 44, 2.0))
    s.put(A.well(), 0, 2.4, .2, 1.1)
    for i, (x, y, q, ac) in enumerate(((-1.7, 2.2, 0, "tend"), (1.8, 1.8, 2.7, "talk"), (2.6, 2.6, 3.4, "idle"), (-2.8, 3.2, -.3, "idle"))): s.person(x, y, q, ac)
    for i in range(12): s.put(A.wall_part(i, 1.9, .35), -8.8 + i * 1.75, -1.4, 0); s.put(A.wall_part(20 + i, 1.9, .35), -8.8 + i * 1.75, -2.8, 0)
    w = C.M("ditch"); mt = w.done(w.bsdf(hexc("2c4a4a"), .08, spec=.5)); z = s.z(0, -2.1) + .07; C.obj(C.mesh_from([(-10, -2.6, z), (11, -2.6, z), (11, -1.6, z), (-10, -1.6, z)], [(0, 1, 2, 3)], "ditch", [mt]))
    for i in range(4): s.person(-5 + i * 3.1, -3.6 + (i % 2) * 2.9, 1.5 if i % 2 == 0 else -1.5, "chop" if i % 2 else "tend", carry=A.axe() if i % 2 else None)
    for i in range(6): s.person(-7 + i * 2.6, 6.5 + (i % 2) * 1.2, .05, "walk", v=1.0)
    return s.cam(*[((0, (-3.6, -5.8, 1.9), (0, 1.0, .8), 34, 2.6), (1, (-1.2, -6.4, 2.0), (0, .6, .7), 34, 2.6)), ((0, (-9, -6.6, 2.4), (0, -1.6, .4), 32, 2.8), (1, (-6, -7.6, 3.2), (.6, -1.2, .4), 32, 3))][a - 1])


def f24(D, a):                                    # one old tree
    s = Set(D, "dusk", (60, 24), "stumps", 8, 5000, 30, 10); o = s.put(A.tree_broad(3), 0, 9, .5, 1.7); p = s.person(*((-2.3, 7.4, .9) if a else (1.9, 6.9, 2.2)), "idle", 61, True)
    s.fn.append(lambda t: setattr(o, "rotation_euler", (.012 * math.sin(t * 1.3), .02 * math.sin(t * .9), .5))); return s.cam(*[((0, (-6, -7.5, 1.0), (0, 9, 4.5), 27, 3), (1, (-3, -8.5, 1.2), (0, 9, 4.8), 27, 3)), ((0, (-3.4, 2.4, 1.4), (-1.9, 7.8, 1.5), 34, 2.2), (1, (-4.6, -1.0, 1.8), (-1.2, 8, 2.8), 30, 2.6))][a])


def f25(D, a):                                    # the first planted tree
    if a == 0: return street(D, 0, "day", 24, 0, True, 3)
    s = Set(D, "mist", (60, 24), "stumps", 8, 7000, 18, 13); s.put(A.soil(), 0, 0, 0, 1.3, .02); sd = s.put(A.seedling(), 0, 0, .4, 1.6, .10); s.person(.0, 1.02, -1.57, "plant", 34, True); s.person(1.3, 1.5, -2.2, "sit", 7); s.town([(-14, 24), (-5, 28), (5, 27), (14, 23)], [2, 2, 3, 2], 6.4)
    s.fn.append(lambda t: setattr(sd, "rotation_euler", (.05 * math.sin(t * 1.7), .04 * math.sin(t * 1.3 + 1), .4))); return s.cam(*[((0, (-1.9, -2.6, 1.3), (.2, .8, .7), 40, 2.0), (1, (-1.0, -2.3, .9), (.15, .7, .6), 42, 2.0)), ((0, (-.75, -1.15, .42), (0, .05, .28), 50, 2.8), (1, (-.35, -1.0, .36), (0, .05, .30), 54, 2.8))][a - 1])


def f27(D, a):                                    # harbour town
    if a: return street(D, 2, "gold", 34, .3, True, 6)
    s = Set(D, "gold", rs=15); s.town([(-30 + 7.5 * i, 7 + 3 * (i % 2)) for i in range(9)] + [(-26 + 7.5 * i, 18 + 3 * (i % 2)) for i in range(8)] + [(0, 31)], [2, 3, 2, 2, 3, 2, 3, 2, 2, 3, 2, 3, 2, 3, 2, 3, 2, 4], 7, .5, lambda x, y: 0)
    for i, (x, y) in enumerate(((-13, -36), (3, -42), (15, -35), (34, -60), (24, -50), (-24, -48))): afloat(s, s.put(A.sailboat(i), x, y), x, y, (.45 * (-1) ** i, .12), 1, .25 * (-1) ** i + 1.2, i)
    for i in range(22): s.person(-16 + i * 1.5, -13 + (i % 5) * 1.6, .1 + 3.1 * (i % 2), "walk", v=1.0)
    z = lambda x, y, h: (x, y, h - s.z(x, y)); return s.cam((0, z(-17, -68, 5), z(0, -8, 4), 34, 4), (1, z(-6, -72, 7.5), z(1, -8, 4), 34, 4))


def f28(D, a):
    s = Set(D, "gold", (60, 24), "meadow", 10, 3500, 30, 5); s.put(A.tally_wall(), 0, 4.0); s.town([(-12, 9), (12, 9), (-6, 16), (6, 16)], [2, 3, 2, 2], 6.4)
    s.person(-1.5, 3.1, 1.4, "tend", 38, False); s.person(1.2, 2.2, 1.9, "idle", 8); s.person(1.8, 2.3, 1.7, "idle", 33, True); s.put(A.stump(1), 2.8, 3.2, 0, 1.2); s.put(A.pot(2), 2.8, 3.2, 0, .9, .55); s.put(A.basket(1, FR[1]), -2.7, 3.0)
    return s.cam(*[((0, (-2.6, -4.4, 1.7), (0, 3.6, 1.2), 34, 2.6), (1, (-.6, -3.4, 1.6), (0, 3.7, 1.3), 36, 2.6)), ((0, (-1.9, 1.2, 1.7), (-.6, 3.95, 1.55), 40, 2.4), (1, (.9, 1.2, 1.55), (.5, 3.95, 1.4), 40, 2.4))][a])


def rite(D, a):                                   # g03 ritual
    s = Set(D, "night", (74, 36), "meadow", 14, 6000, 26, 16); s.fire(0, 5, 2.4, 420); s.huts([(-13, 15), (0, 20), (13, 15)])
    for R, n in ((3.6, 14), (5.4, 20)):
        for i in range(n): q = i / n * 6.283 + R; s.person(math.cos(q) * R, 5 + math.sin(q) * R, q + math.pi, "cheer" if (i + int(R)) % 3 else "idle")
    return s.cam(*[((0, (-7.5, -7.5, 3.6), (0, 5, 1.0), 30, 3), (1, (-3, -9, 3.0), (0, 5, 1.2), 30, 3)), ((0, (-2.8, -3.4, 1.4), (0, 5, 1.6), 34, 2.2), (1, (1.4, -3.6, 1.4), (0, 5, 1.7), 34, 2.2))][a])


def f31(D, a):
    if a: return air(D, 1000, 1000, "dawn", ((56, 60, 24), (0, 0, 2)), ((74, 84, 36), (0, 0, 1)), lights=.4)
    s = Set(D, "dusk", (60, 24), "meadow", 10, 3000, 30, 5); s.put(A.kiln(), 2.0, 4.2, .15, 1.3); s.fire(2.3, 2.6, .8, 150, False); s.put(A.anvil(), 0, 2.2, .3, 1.15); p = s.person(-.95, 2.4, -.1, "spear", 42, False, carry=A.blade()); s.person(1.0, 3.0, 3.7, "tend", 25, False); s.town([(-11, 11), (-3, 16), (7, 15), (14, 9)], [2, 3, 2, 2], 6.4, 1.2, lambda x, y: 0)
    for i in range(5): s.person(-3.6 + i * .8, 5.2 + .3 * (i % 2), -1.2, "idle")
    s.P.remove(p); s.fn.append(lambda t: (p.pose(t), setattr(p.item, "location", (.42, -.24, 1.32)), setattr(p.item, "rotation_euler", (.1, .15, 1.2)))); return s.cam((0, (-2.6, -2.4, 1.4), (-.2, 2.5, 1.2), 40, 2.0), (1, (-1.2, -1.7, 1.4), (-.5, 2.5, 1.45), 44, 2.0))


def f33(D, a):                                    # the real founders; the 35 whose marker is lost really are those 35
    s = Set(D, "gold", rs=12); f = Simulation(Rules(seed=1), W); ages = f.age.tolist(); fem = f.fem.tolist(); g0 = f.gene.copy() // 2
    for t in range(1, 101): f.step(t)
    left = set(np.unique(f.gene // 2).tolist()); keep = [any(int(v) in left for v in np.ravel(q)) for q in g0]; assert sum(keep) == 65, sum(keep); od = np.random.default_rng(2).permutation(100); out = []
    for j, i in enumerate(od):
        p = s.person(-9 + (j % 20) * .95 + s.r.normal(0, .08), 2 + (j // 20) * 1.25, -1.57, "idle", ages[i], fem[i])
        if not keep[i]: out.append((p, p.k))
    s.r.shuffle(out)
    def go(t):
        for j, (p, k) in enumerate(out): u = (0 if a == 0 else 1.0) - 0; q = smooth(0, .5, t - (.10 + .62 * j / 35) * D) if a else 0; p.root.scale = (max(k * (1 - q), .001),) * 3
    s.fn.append(go); s.huts([(-13, 16), (-4, 20), (6, 20), (15, 16)]); return s.cam(*[((0, (-7.5, -3.2, 1.5), (-1, 4, .9), 30, 2.8), (1, (-3.5, -4.4, 1.6), (0, 4, .9), 30, 3)), ((0, (0, -9.5, 3.4), (0, 4, .7), 28, 4), (1, (0, -12.5, 5.2), (0, 4, .6), 28, 4))][a])


def worlds(D, a, mode):                           # f34-f36: sixteen real terrains, real population curves, real first-war years
    import json
    from pathlib import Path
    from worldlab.sim.terrain import make_island, World
    from scipy import ndimage as ndi
    en = [r for r in json.loads((Path(__file__).resolve().parents[2] / "runs/pilot_island/sim/ensemble.json").read_text()) if r["food"] == "inf"]; mk = light((("2c4570", .0016, .6), (24, 238, .95, 4.4, (1, .80, .62), 1.5, "1a2f5c", "5a78ac"))); mk(); r = np.random.default_rng(1); sp = 21; L = 18; pos = [((i % 4 - 1.5) * sp, (1.5 - i // 4) * sp) for i in range(16)]
    lin = lambda h: np.array(hexc(h)[:3]); g = np.linspace(-.5, .5, 192) * L; X, Y = np.meshgrid(g, -g); P, own, rk = [], [], []; m = C.M("isl"); mt = m.done(m.bsdf(m.attr("col").outputs["Color"], .9, m.bump(m.noise(6, 3), .4, .08))); K = 80; red = []
    for i, e in enumerate(en):
        w = make_island(e["seed"]); z = w.height[::2, ::2]; Z = np.where(z > 0, z / 100 * 1.5 * L / 160 * 1.6, -.25); c = lin("35552b") * np.ones(z.shape + (3,)); c = lerp(c, lin("6d8a45"), np.clip(1 - w.moisture[::2, ::2], 0, 1)[..., None] if w.moisture.shape[0] == 384 else .3); c = lerp(c, lin("857c70"), smooth(420, 700, z)[..., None]); c = lerp(c, lin("e9edf2"), smooth(900, 1020, z)[..., None]); c = lerp(c, lin("e3cd9b"), (1 - smooth(4, 26, z))[..., None])
        me = I.grid_mesh(X + pos[i][0], Y + pos[i][1], Z, "w"); I.add_attr(me, "col", c.reshape(-1, 3)); me.materials.append(mt); C.obj(me, "w"); ok = np.argwhere((z > 12) & (z < 330)); q = ok[r.choice(len(ok), K * 7, False)]; ctr = q[:7]; q = np.array([q[np.argsort(np.hypot(*(q - k).T))[:12]] for k in ctr]).reshape(-1, 2)[:K]
        for k, (y, x) in enumerate(q): P.append((X[y, x] + pos[i][0], Y[y, x] + pos[i][1], Z[y, x] + .02)); own.append(i); rk.append(k)
        t = np.unravel_index(z.argmax(), z.shape); b = C.Build(i); b.tube([(0, 0, 0), (0, 0, 6)], [.10, .02], 0, 8); o = C.obj(b.mesh("beam", [_red()]), "beam", (pos[i][0] + X[t], pos[i][1] + Y[t], Z[t])); o.visible_shadow = False; red.append((o, e["first_war"], C.point((pos[i][0], pos[i][1] - 3, 5), (1, .18, .08), 0, .5)))
    S = M_ = C.M("sea16"); n1 = S.noise(.8, 3); C.obj(C.mesh_from([(-400, -400, 0), (400, -400, 0), (400, 400, 0), (-400, 400, 0)], [(0, 1, 2, 3)], "sea", [S.done(S.bsdf(hexc("0b2c44"), .16, S.bump(n1, .25, .1), spec=.5))]))
    b = C.Build(0); b.ico((0, 0, .06), .10, 0, 2); dots = C.Scatter("dots", np.array(P), 0, C.asset_collection("dt", [b.mesh("dot", [C.glow("pop", "ffc070", 5)])]), 0, 0); own, rk = np.array(own), np.array(rk); pop = np.array([e["pop_by_century"] for e in en], float); span = dict(intro=(0, 60), grow=(0, 1000), war=(150, 560), all=(1000, 1000), tech=(1000, 1000), calm=(1000, 1000))[mode]
    ks = dict(intro=[((-28, -36, 9), (-31, 32, 0)), ((-14, -78, 46), (0, 0, 0))], grow=[((-52, -58, 34), (0, -4, 0)), ((-30, -72, 42), (0, -2, 0))], war=[((34, -64, 34), (0, -2, 0)), ((10, -72, 40), (0, -2, 0))], all=[((0, -66, 40), (0, -2, 0)), ((0, -84, 58), (0, 0, 0))], tech=[((52, -44, 20), (6, 2, 0)), ((40, -58, 26), (4, 2, 0))], calm=[((-44, -30, 13), (-6, 6, 0)), ((-54, -44, 20), (-4, 4, 0))])[mode]; cam = Cam([(0, *ks[0], 34, 5), (D, *ks[1], 34, 5)], dof_scale=30)
    def up(t):
        u = float(np.clip((t - .2) / (D - .9), 0, 1)); y = lerp(*span, u); n = np.array([np.interp(y, np.arange(pop.shape[1]) * 100, q) for q in pop]) / 39842 * K; n = np.maximum(n, 1); dots.set("scl", np.clip(n[own] - rk, 0, 1) * 1.35)
        for i, (o, fy, l) in enumerate(red): h = smooth(0, 1, (y - fy) / 12) if mode == "war" else smooth(0, .3, t - .2 - i * .055 * min(D, 3) / 3) if mode == "all" else 0; o.scale = (1, 1, max(h, .001)); o.hide_render = bool(h < .01); l.data.energy = 900 * h
        cam.apply(t)
    return up


def _red(): return C.glow("war", "ff3a18", 4)


def f37(D, a):                                    # evening, baskets still full
    s = Set(D, "dusk", rs=31); s.huts(HUTS); b = [A.basket(i, c) for i, c in enumerate(FR)]; s.fire(0, 6, .8, 80); s.ring(0, 6, 9, 2.1, gap=-1.57)
    for i in range(11): s.put(b[i % 4], -2.4 + (i % 6) * .95 + s.r.normal(0, .1), (i // 6) * .9, i, s.r.uniform(1, 1.3))
    if a: s.person(-2.6, 2.5, -1.4, "idle", 30, True)
    return s.cam(*[((0, (-3.4, -4.6, 1.2), (0, 2, .7), 36, 2.4), (1, (-.8, -4.2, 1.0), (0, 2, .7), 38, 2.4)), ((0, (3.6, -2.0, 1.0), (-1.6, 3.0, .8), 38, 2.2), (1, (2.2, -4.6, 2.2), (-.6, 3, .8), 32, 2.8))][a])


def f38(D, a):                                    # two children share fruit by the log pile
    s = Set(D, "gold", (75, 47), "stumps", 8, 8000, 18, 19); s.put(A.log_pile(), 0, 3.4, .06, 1.1); s.huts([(-13, 14), (13, 15)]); b = s.put(A.basket(0, FR[0]), 0, 1.55, 0, 1.2); s.person(-.75, 1.6, 0, "sit", 7, False); s.person(.78, 1.6, 3.14, "sit", 8, True)
    for sd in (-1, 1):
        for i in range(4): s.person(sd * (5.5 + i * .7), 6 + i % 2, 0 if sd < 0 else 3.14, "idle", stern=True)
    return s.cam(*[((0, (-2.4, -3.4, 1.0), (0, 1.8, .6), 40, 2.2), (1, (-.6, -3.0, .9), (0, 1.8, .6), 44, 2.2)), ((0, (0, -3.4, 1.1), (0, 1.9, .65), 42, 2.4), (1, (0, -8.4, 3.0), (0, 3, .8), 34, 3))][a])


def one_light(isl, u):
    k = np.ones(len(isl.hu)); o = np.argsort(np.random.default_rng(4).random(len(k))); r = np.empty(len(k)); r[o] = np.arange(len(k)) / len(k); k = np.clip((1 - u * 1.25 - r) * 30, 0, 1); j = np.flatnonzero(isl.own == 0)[:1]; k[j] = 2.5; return k


def spread(isl, u, year=518, sh=.17):
    e = next(e for e in EV if e["kind"] == "epidemic" and e["year"] == year); s = isl.cent[e["source"]]; d = np.hypot(isl.hp[:, 0] - s[0], isl.hp[:, 1] - s[1]); hit = np.random.default_rng(3).random(len(d)) < e["killed"] / e["before"]; return np.where(hit, 1 - np.clip((u * 80 - d) / 4, 0, 1), 1)


_a = lambda *p, **k: (lambda D: air(D, *p, **k))
_g = lambda f, *p, **k: (lambda D: f(D, *p, **k))
SHOTS.update({
 "f01a": _g(f01, 0), "f01b": _g(f01, 1), "f01c": _g(f01, 2), "f02a": _g(f02, 0), "f02b": _g(f02, 1), "f02c": _g(f02, 2), "g09a": _g(workshop, 0, "gold", False), "g09b": _g(workshop, 1, "gold", False), "f03a": _g(f03, 0), "f03b": _g(f03, 1),
 "f04a": _a(0, 10, "gold", ((-9, -13, 5), (0, 2, .6)), ((-4, -16, 6), (0, 2, .5)), 0, sun=30), "f04b": _a(10, 20, "day", ((20, -40, 20), (2, 6, 0)), ((34, -66, 34), (6, 10, 0)), 0, sun=30), "f04c": _a(20, 50, "dusk", ((8, -15, 6), (0, 2, .5)), ((3, -12, 4.6), (0, 2, .6)), 0, sun=40, lights=.8),
 "f05a": _g(f05, 0), "f05b": _g(f05, 1), "f06a": _g(workshop, 0), "f06b": _g(workshop, 1), "f07a": _g(felling, 0), "f07b": _g(felling, 1), "f08a": _a(100, 100, "day", ((-60, -110, 50), (-4, 0, 0)), ((-30, -118, 48), (0, 0, 0))), "f08b": _a(100, 100, "gold", ((12, -30, 19), (0, 3, 0)), ((-6, -17, 9), (0, 2, .3)), 0),
 "f09a": _g(f09, 0), "f09b": _g(f09, 1), "f10a": _a(109, 130, "day", ((-24, -40, 22), (2, 8, 0)), ((-10, -50, 28), (4, 10, 0)), 0), "f10b": _a(130, 200, "gold", ((16, -30, 14), (6, 8, 0)), ((34, -38, 20), (10, 10, 0)), 0), "f10c": _a(200, 205, "gold", ((-7, -12, 5), (0, 2, .3)), ((-10, -18, 8), (0, 3, .2)), 2),
 "f11a": _a(219, 219, "dusk", ((-7, -15, 6), (0, 2, .4)), ((-3, -12, 4.6), (0, 2, .5)), 5, lights=.9), "f11b": _a(219, 219, "night", ((14, -30, 13), (12, 2, 0)), ((13, -40, 20), (13, 2, 0)), 2, lights=2.4), "f12a": _g(battle, 0), "f12b": _g(after, 0), "f13a": _g(after, 1), "f13b": _a(222, 383, "day", ((-70, -90, 40), (-4, -4, 0)), ((-40, -108, 46), (0, 0, 0)), sun=30),
 "f14a": _g(f14, 0), "f14b": _g(f14, 1), "f15a": _g(f15, 0), "f15b": _g(f15, 1), "g01a": _a(100, 300, "gold", ((9, -16, 8), (0, 2, .3)), ((4, -13, 5.5), (0, 2, .3)), 0, sun=30), "g01b": _a(300, 300, "grey", ((-3, -11, 3.6), (0, 2, .6)), ((-10, -24, 12), (0, 4, .2)), 0),
 "f16a": _g(storm), "f16b": _a(391, 440, "day", ((60, -90, 34), (20, -10, 0)), ((82, -70, 36), (22, -4, 0))), "f17a": _a(440, 516, "gold", ((-80, 60, 40), (-6, 6, 0)), ((-60, 92, 48), (0, 4, 0)), fires=True), "f17b": _a(517, 517, "day", ((26, 26, 18), (0, 0, .4)), ((10, 14, 7), (0, 0, .5)), 32), "f18a": _g(felling, 0, 9, True), "f18b": _a(517, 517, "grey", ((-50, -76, 26), (-2, -6, 0)), ((-20, -92, 34), (0, -4, 0))),
 "g03a": _g(rite, 0), "g03b": _g(rite, 1), "f19a": _g(street, 0, "day", 40), "f19b": _g(street, 1, "day", 34), "f20a": _g(street, 0, "night", 5, 1.6), "f20b": _a(646, 646, "night", ((-30, -56, 24), (0, 4, 0)), ((-12, -66, 30), (0, 4, 0)), 17, lights=2.4, dark=lambda i, u: spread(i, u, 646)), "f21a": _g(f21, 0), "f21b": _g(f21, 1), "f21c": _g(f21, 2),
 "f22a": _a(500, 599, "dusk", ((70, -72, 34), (14, -4, 0)), ((92, -46, 38), (14, 0, 0)), lights=1.0), "f22b": _g(battle, 2, True), "g02a": _a(599, 599, "night", ((20, -34, 15), (3, 2, 0)), ((8, -38, 17), (2, 2, 0)), 17, lights=2.2), "g02b": _a(600, 609, "dusk", ((-24, 30, 14), (0, 0, .5)), ((-36, 48, 24), (0, -4, 0)), 12, lights=1.2), "g05a": _g(street, 0, "mist", 26, .4, True, 4), "g05b": _g(street, 1, "mist", 30, .4, True, 4),
 "f23a": _a(600, 674, "grey", ((-90, -60, 36), (-4, 0, 0)), ((-104, -20, 42), (0, 0, 0))), "f23b": _a(674, 674, "grey", ((30, -44, 16), (0, 6, 0)), ((44, -70, 30), (0, 10, 0)), 9), "f24a": _g(f24, 0), "f24b": _g(f24, 1), "f25a": _g(f25, 0), "f25b": _g(f25, 1), "f25c": _g(f25, 2),
 "f26a": _a(708, 740, "gold", ((-20, -34, 15), (0, 4, 0)), ((-6, -42, 20), (0, 6, 0)), 1), "f26b": _a(740, 780, "day", ((66, -84, 32), (10, -6, 0)), ((40, -100, 38), (6, -4, 0)), sun=20), "f26c": _a(780, 800, "gold", ((-96, -50, 38), (-4, 2, 0)), ((-84, -88, 46), (0, 0, 0))), "f27a": _g(f27, 0), "f27b": _g(f27, 1), "f28a": _g(f28, 0), "f28b": _g(f28, 1),
 "f29a": _g(battle, 1, True), "f29b": _a(997, 997, "night", ((60, -70, 28), (8, -4, 0)), ((36, -88, 36), (4, -2, 0)), lights=2.2), "f30a": _g(street, 1, "night", 3, 1.6, True, 8), "f30b": _a(905, 905, "night", ((-60, -84, 36), (-4, -4, 0)), ((-44, -104, 48), (0, 0, 0)), lights=2.6, dark=lambda i, u: spread(i, u, 906)), "g04a": _g(storm, 0, True), "g04b": _a(943, 985, "dawn", ((50, -64, 22), (10, -6, 0)), ((30, -80, 30), (6, -4, 0)), lights=.4),
 "f31a": _g(f31, 0), "f31b": _g(f31, 1), "f32a": _a(1000, 1000, "dawn", ((-22, 28, 12), (0, 0, .6)), ((-40, 56, 26), (0, -4, 0)), 29, lights=.3), "f32b": _a(1000, 1000, "gold", ((-60, -116, 48), (0, 0, 0)), ((40, -128, 56), (0, 0, 0)), n=12), "f33a": _g(f33, 0), "f33b": _g(f33, 1),
 "f34a": _a(1000, 1000, "dusk", ((20, -130, 60), (0, 0, 0)), ((30, -170, 96), (0, 0, 0)), lights=1.0), "f34b": _g(worlds, 0, "intro"), "f35a": _g(worlds, 0, "grow"), "f35b": _g(worlds, 0, "war"), "g06a": _g(worlds, 0, "tech"), "g06b": _g(worlds, 0, "calm"), "f36a": _g(worlds, 0, "all"),
 "f37a": _g(f37, 0), "f37b": _g(f37, 1), "f38a": _g(f38, 0), "f38b": _g(f38, 1), "f39a": _a(1000, 1000, "night", ((-6, -30, 12), (0, 4, 0)), ((-20, -90, 44), (0, 10, 0)), 0, lights=2.6, dark=one_light), "f40a": _a(0, 0, "dusk", ((-90, -90, 22), (0, 0, 2)), ((-60, -84, 16), (0, 0, 3)), n=5), "f40b": _a(0, 0, "dawn", ((-3, -26, 9), (0, 6, .8)), ((-1, -18, 6), (0, 6, .8)), 0, n=5)})
