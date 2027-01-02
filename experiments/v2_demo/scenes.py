"""Eye-level scenes of the V2 demo. Each builder returns go(t); t in seconds from the start of the shot."""
import math, sys
from pathlib import Path
import numpy as np
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from worldlab.render import core as C
from worldlab.cover import kit as T, land as G, shoot as S
from worldlab.v2 import sets as E, props as P, acts as X, build as A
from worldlab.v2.body import Who
from worldlab.v2.person import Person

V = C.Vector; lerp = lambda a, b, t: tuple(x + (y - x) * t for x, y in zip(a, b)); ease = lambda u: u * u * (3 - 2 * u)


def glide(a, b, look0, look1, D, mm=35, f=None, hand=.004):
    """Camera on a rail from a to b with a trace of a human operator."""
    cam = S.lens(a, look0, mm, f)
    def go(t):
        u = min(1, max(0, t / D)); p = V(lerp(a, b, u)) + V((math.sin(t * .9) * hand, math.cos(t * .7) * hand, math.sin(t * 1.3) * hand * .8)); l = V(lerp(look0, look1, u)); cam.location = p; cam.rotation_euler = (l - p).to_track_quat("-Z", "Y").to_euler()
        if f: cam.data.dof.focus_distance = (l - p).length
    return go


DYE = [("a89878", "5a4636"), ("8a5a44", "4a3a30"), ("6f7468", "54463a"), ("c0b294", "6b4434"), ("94794c", "4d4038"), ("6a6e78", "4e4038"), ("b09a84", "5c4a3c"), ("7c6a50", "463c34")]                # undyed wool, madder, weld, woad, walnut
CAST = [Who(11, "m", 34, .5, beard=1.0, hair="short"), Who(14, "f", 33, .1, hair="bun", band=True), Who(13, "m", 29, .8, beard=.6, hair="curly"), Who(12, "f", 24, -.2, hair="tail"), Who(15, "m", 63, .2, beard=1.3, hair="mid", cloak=True), Who(16, "m", 9), Who(17, "f", 48, .3, hair="bun", cloak=True), Who(18, "f", 11, hair="tail"), Who(21, "m", 41, .3, beard=.8, hair="curly"), Who(22, "f", 29, 0, hair="bun", band=True), Who(23, "m", 23, 0, beard=.35, hair="short"), Who(24, "m", 52, .6, beard=1.2, hair="short")]
def who(i, hi=True, **k): import copy; w = CAST[i]; return Who(**{q: getattr(w, q) for q in ("seed", "sex", "age", "build", "hair", "beard", "cloak", "band")} | dict(hi=hi, cloth=DYE[(i * 3 + 1) % 8]) | k)


def landing(D):
    """Year 0: the settlers come up the beach with everything they own."""
    E.begin(); E.air("e3cdb4", 20, 700, .9, .95); shape = lambda x, y: .9 * G.ss(-1, 16, y) + .055 * np.minimum(y + 1.5, 6) + .5 * G.ss(12, 40, y); g = E.Ground(90, 900, 2048, .07, 3, shape, lambda x, y, a, b, c: G.mixc(G.mixc(E.earth("sand")(x, y, a, b, c), T.lin("7c684a") * (1 + .3 * c)[..., None], G.ss(.10, -.12, y * .055 + .08 + .05 * a)), E.earth("meadow")(x, y, a, b, c), G.ss(11, 15, y + 2 * a)), center=(0, 12)); sea = E.water(-45, 45, -33, 3.5, g, 0.0); E.hills(2, 300, 2400, 320)
    r = np.random.default_rng(1); E.forest(g, E.sprinkle(900, (-45, 15, 45, 56), lambda x, y: (y > 16.5 + 1.5 * np.sin(x * .3)) * .42, 2), seed=2); g.grow("grass", [P.grass(i, 90, .18, .22) for i in range(5)], E.sprinkle(26000, (-26, 11, 26, 24), lambda x, y: G.ss(11.5, 15, y) * .8, 3), (.7, 1.5), 3); g.grow("peb", [P.pebbles(i) for i in range(5)], E.sprinkle(900, (-14, -2, 14, 14), lambda x, y: .35 + 0 * x, 4), (.3, .8), 4); g.grow("rocks", [A.rock(i) for i in range(4)], (lambda q: q[(np.abs(q[:, 0]) > 7) | (q[:, 1] < 1.5)])(r.uniform((-30, -2), (30, 8), (26, 2))), (.15, .9), 5, .1)
    for i, (x, y, a) in enumerate(((-5.2, .2, 1.35), (2.6, -.4, 1.75), (8.8, .4, 1.5))): o = E.prop(A.boat(i), x, y, float(g.z(x, y)[0]) + .32, a, 20, "boat"); o.rotation_euler = (.10 * (-1) ** i, .06, a)
    L = []; spec = [(0, -1.9, 2.0, "arms", "basket"), (1, -.5, .6, "arms", "sack"), (5, .45, 1.2, None, None), (2, 1.3, 2.9, "sho", "sack"), (4, 2.9, 1.4, None, None), (3, 3.7, 3.1, "arms", "basket"), (7, -3.1, 1.1, None, None), (6, -4.0, 2.6, None, None), (8, 5.3, .2, "sho", "sack"), (9, -6.0, .9, "arms", "basket"), (10, 1.0, -1.6, None, None), (11, -2.4, -1.9, "sho", "sack")]
    for i, x, y, kind, load in spec: p = Person(who(i, hi=y > .3)); p.yaw = math.pi + .05 * math.sin(i * 3); o = None if load is None else E.prop({"basket": lambda: P.basket(i), "jar": lambda: P.jar("jar", "9a6a48", i), "sack": lambda: P.sack(i)}[load](), name=load); L.append((p, x, y, kind, load, o, i * .37, .92 + .05 * (i % 4)))
    S.sun(17, 12, 5.2, "ffca94", 1.0, 2.3, zenith="5b86b8", horizon="f0c9a2", clouds=.6); cam = glide((-.5, 9.3, 1.35), (.5, 11.4, 1.5), (-.1, 1.0, 1.25), (.3, 2.8, 1.35), D, 32, 5.6)
    def go(t):
        sea(t)
        for p, x, y, kind, load, o, ph, v in L:
            d = v * t; p.x, p.y = x + .03 * math.sin(d), y + d; p.z = float(g.z(p.x, p.y)[0]); c = d + ph * 1.1
            if kind: X.carry(p, c, v, kind)
            else: p.walk(c, v)
            if o:
                T_ = p.T[2]; R = T_[:, :3]
                if load == "sack" and kind == "sho": q = R @ np.array([-.235 * p.w.k, .20, p.w.shz + .10 * p.w.k]) + T_[:, 3]; o.location = q; o.rotation_euler = (1.45, 0, p.yaw + .12)
                else: h = (p.hand("R")[0] + p.hand("L")[0]) / 2; fw = R @ np.array([0, -1.0, 0]); o.location = h + fw * .07 - np.array([0, 0, .14 if load == "basket" else .02]); o.rotation_euler = (0, 0, p.yaw) if load == "basket" else (1.5, 1.57, p.yaw)
        cam(t)
    return go


def raising(D):
    """Year 1: the first huts go up."""
    E.begin(); E.air("cfd8da", 20, 700, .85); g = E.Ground(80, 800, 2048, .12, 11, None, lambda x, y, a, b, c: G.mixc(E.earth("dirt")(x, y, a, b, c), E.earth("meadow")(x, y, a, b, c), G.ss(4, 9, np.hypot(x, y - 3) + 3 * a)), center=(0, 12)); E.hills(3, 200, 2000, 300); r = np.random.default_rng(3)
    for i, x, y, a in ((0, -7.5, 11, .3), (2, 8.6, 12.5, -.4), (4, 14, 20, .2), (1, -15, 19, -.2)): E.hut(i, x, y, a, g)
    E.forest(g, E.sprinkle(900, (-40, 16, 40, 52), lambda x, y: (np.hypot(x, y - 5) > 20) * .5, 4), seed=5); g.grow("grass", [P.grass(i, 90, .16, .15) for i in range(5)], E.sprinkle(30000, (-16, -4, 16, 20), lambda x, y: G.ss(5.0, 9.5, np.hypot(x, y - 3) + 1.5 * np.sin(x * 1.3 + y)) * .75 + .015, 5), (.5, 1.3), 6); g.grow("peb", [P.pebbles(i) for i in range(5)], E.sprinkle(900, (-9, -3, 9, 12), lambda x, y: .6 + 0 * x, 6), (.5, 1.5), 7)
    z = lambda x, y: float(g.z(x, y)[0]); x0, x1, y0, y1 = -2.7, 2.7, 3.2, 6.4
    for i, x in enumerate(np.linspace(x0, x1, 6)):                                                                          # frame of a hut: posts, wall plate, rafters, half a roof
        for j, y in enumerate((y0, y1)): E.prop(P.post(1.75, .055, i * 2 + j), x, y, z(x, y) - .15)
        for sd in (-1, 1): o = E.prop(P.post(2.35, .04, i + 20), x, 4.8 + sd * 1.85, z(0, 4.8) + 1.42); o.rotation_euler = (sd * .93, 0, 0)
    for y in (y0, y1): o = E.prop(P.post(5.9, .05, 40), x0 - .2, y, z(0, y) + 1.58); o.rotation_euler = (0, math.pi / 2, 0)
    o = E.prop(P.post(6.0, .05, 41), x0 - .3, 4.8, z(0, 4.8) + 2.82); o.rotation_euler = (0, math.pi / 2, 0)
    for k in range(7): u = .05 + k * .13; o = E.prop(P.post(5.7, .018, 50 + k), x0 - .15, y1 + .28 - u * 1.86, z(0, 5) + 1.50 + u * 1.36); o.rotation_euler = (0, math.pi / 2, 0)
    b = T.B(4); P_ = A.thatch; rr = b.r; n = 5200
    u = rr.random(n) * .62; x = rr.uniform(x0 - .2, x1 - .9, n); L_ = rr.uniform(.35, .55, n); sl = math.hypot(1.86, 1.36); dy, dz = 1.86 / sl, -1.36 / sl; yy = y1 + .30 - u * 1.86; zz = 1.54 + u * 1.36 + rr.uniform(.0, .07, n); w = rr.uniform(.006, .012, n); j = rr.normal(0, .03, n); Q = np.stack([np.stack([x - w, yy - dy * L_ * .5, zz - dz * L_ * .5], 1), np.stack([x + w, yy - dy * L_ * .5, zz - dz * L_ * .5], 1), np.stack([x + w + j, yy + dy * L_ * .5, zz + dz * L_ * .5 + .02], 1), np.stack([x - w + j, yy + dy * L_ * .5, zz + dz * L_ * .5 + .02], 1)], 1).reshape(-1, 3); b.add(Q, [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)], "straw:b39a5f"); E.prop(b.mesh("roof"), 0, 0, z(0, 5))
    st = [(-.2 + .9 * i, 1.55 + .0 * i) for i in range(1)]; [E.prop(P.post(1.15, .036, 70 + i), .95 + .62 * i, 1.42 + .02 * i, z(.95 + .62 * i, 1.42) - .28) for i in (1, 2, 3)]; [E.prop(P.post(2.3, .06, 60 + i), 3.6 + .16 * (i % 3), .6 + .14 * i, z(3.6, 1) + .07 + .11 * (i // 3)).__setattr__("rotation_euler", (math.pi / 2 * .99, 0, 1.2 + .1 * i)) for i in range(6)]
    peg = E.prop(P.post(1.30, .036, 70), .95, 1.42, z(.95, 1.42) - .28); M = P.mallet(); ham = C.obj(M, "mallet"); A1 = Person(who(2), grip=(1, .5)); A1.x, A1.y = .95 + .12, 2.02; A1.yaw = -.08; A2, A3 = Person(who(8), grip=(1, 1)), Person(who(10), grip=(1, 1)); beam = C.obj(P.post(3.4, .05, 80), "beam"); W1, W2, W3 = Person(who(1), grip=(0, 0)), Person(who(3, hi=False)), Person(who(5, hi=False)); bk = E.prop(P.basket(3))
    S.sun(36, 232, 4.8, "ffe0b6", .9, 1.0, zenith="4c86c8", horizon="dfe3df", clouds=.5); cam = glide((3.3, -3.4, 1.15), (1.7, -3.0, 1.45), (.2, 2.6, 1.15), (.1, 2.8, 1.25), D, 32, 6.3)
    def go(t):
        A1.z = z(A1.x, A1.y); X.strike(A1, t, (-.10, -.27, 1.12), .4); X.swing_tool(ham, A1)
        for p, x in ((A2, -2.1), (A3, -.6)): p.x, p.y, p.yaw = x, y0 - .50, math.pi; p.z = z(x, p.y); X.lift(p, t, .75, 1.80, D * .7)
        h = [(p.hand("R")[0] + p.hand("L")[0]) / 2 for p in (A2, A3)]; d = V(h[1] - h[0]).normalized(); beam.location = V(h[0]) - d * .9; beam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        W1.x, W1.y, W1.yaw = -6.2 + .95 * t, 1.0 + .05 * t, math.pi / 2; W1.z = z(W1.x, W1.y); X.carry(W1, .95 * t, .95); q = (W1.hand("R")[0] + W1.hand("L")[0]) / 2; bk.location = q + np.array([.06, 0, -.14])
        W2.x, W2.y, W2.yaw = 5.4, 6.2, -1.2; W2.z = z(5.4, 6.2); X.stand(W2, t, 1, 0, 1); W3.x, W3.y, W3.yaw = 4.6, 5.6, 1.3; W3.z = z(4.6, 5.6); X.stand(W3, t, 4); cam(t)
    return go


def harvest(D):
    """Food that never runs out: reapers in ripe wheat."""
    E.begin(); E.air("dfd6bd", 15, 600, .9); edge = lambda x: 1.2 + .35 * np.sin(x * .8); g = E.Ground(90, 800, 2048, .10, 21, None, lambda x, y, a, b, c: E.earth("dirt")(x, y, a, b, c) * np.array([1.15, 1.05, .9]), center=(0, 20)); E.hills(5, 220, 2000, 300); E.forest(g, E.sprinkle(700, (-45, 34, 45, 62), lambda x, y: .6 + 0 * x, 7), seed=8)
    for i, x, y, a in ((1, -11, 29, .2), (3, -4, 32, -.2), (5, 5, 30, .15), (0, 13, 31, -.3)): E.hut(i, x, y, a, g)
    g.grow("wheat", [P.wheat(i, 46, .24, .96, c) for i, c in enumerate(("cfa04a", "c49342", "d6aa58", "c99a48"))], E.sprinkle(16500, (-20, .6, 20, 27), lambda x, y: (y > edge(x)) * (1 - .55 * G.ss(10, 22, y)), 9), (.90, 1.10), 9); g.grow("stub", [P.stubble(i) for i in range(4)], E.sprinkle(2600, (-9, -4, 9, 2), lambda x, y: (y < edge(x) + .1) * 1.0, 10), (.8, 1.2), 10); z = lambda x, y: float(g.z(x, y)[0])
    for x, y in ((-.2, -2.2), (-.75, -2.5), (-5.4, -1.3), (-6.1, -1.5)): E.prop(P.shock(int(x * 9) % 7), x, y, z(x, y), x)
    R = [(Person(who(i), grip=(1, .7)), x, edge(x) - .78, a) for i, x, a in ((1, .95, math.pi - .35), (2, -1.25, math.pi + .25), (9, -3.9, math.pi - .1))]; R2 = [(Person(who(i, hi=False), grip=(1, .7)), x, y, a) for i, x, y, a in ((8, -6.3, edge(-6.3) - .6, math.pi), (3, -8.6, edge(-8.6) - .6, math.pi - .2))]; K = [C.obj(P.sickle(), "sickle") for _ in R + R2]; BN = [C.obj(P.shock(20 + i), "bunch") for i in range(5)]; W = Person(who(6)); bk = E.prop(P.shock(3))
    S.sun(26, -22, 5.6, "ffcf92", .85, 1.0, zenith="4c86c8", horizon="f1ddba", clouds=.5); cam = glide((4.1, -1.9, 1.30), (3.3, -2.3, 1.42), (-.4, 1.0, .92), (-.9, 1.2, .95), D, 33, 4.0)
    def go(t):
        for (p, x, y, a), o, i in zip(R + R2, K, range(9)): p.x, p.y, p.yaw = x, y, a; p.z = z(x, y); X.reap(p, t, i * .83, 2.1 + .17 * (i % 3)); E.held(o, p, "R"); u_ = ((t + i * .83 * .7) % (2.1 + .17 * (i % 3))) / (2.1 + .17 * (i % 3)); E.held(BN[i], p, "L", along=-.30); k_ = .58 * G.ss(.40, .52, u_) * (1 - G.ss(.90, .98, u_)) + 1e-4; BN[i].matrix_world = BN[i].matrix_world @ C.Matrix.Diagonal((k_ * .8, k_ * .8, k_, 1))
        W.x, W.y, W.yaw = -7.6 + .85 * t, -1.9, math.pi / 2; W.z = z(W.x, W.y); X.carry(W, .85 * t, .85); q = (W.hand("R")[0] + W.hand("L")[0]) / 2; bk.location = q + np.array([.04, .45, -.04]); bk.rotation_euler = (1.4, 0, 0); cam(t)
    return go


def potter(D):
    """Year 37: the first invention of this world, in the hands of somebody who had time to play."""
    E.begin(); E.air("d9d2c0", 12, 400, .85); g = E.Ground(50, 500, 1536, .05, 31, None, lambda x, y, a, b, c: G.mixc(E.earth("dirt")(x, y, a, b, c), E.earth("meadow")(x, y, a, b, c), G.ss(5, 8, np.hypot(x, y) + 2 * a)), center=(0, 8)); E.forest(g, E.sprinkle(500, (-24, 12, 24, 32), lambda x, y: .5 + 0 * x, 3), seed=12); E.hut(1, 5.5, 10.5, -.3, g); E.hut(3, -6.5, 12, .3, g); g.grow("grass", [P.grass(i) for i in range(5)], E.sprinkle(9000, (-12, 3, 12, 16), lambda x, y: G.ss(5, 8, np.hypot(x, y)) * .8, 5), (.7, 1.4), 6)
    z0 = float(g.z(0, 0)[0]); W = Person(Who(14, "f", 31, .05, hair="bun", band=True, apron=True, cloth=("b6a88c", "4b4238")), grip=(.35, .35)); W.x, W.y, W.z, W.yaw = 0, .62, z0, 0; E.prop(P.stool(.40), 0, .66, z0); base = C.obj(P.stump(.46, .16, 4), "base", (0, 0, z0)); wh = C.obj(P.wheel(), "wheel", (0, 0, z0 + .46)); pot = bpy.data.objects.new("pot", None); K = []; n, m = 64, 46
    me = P.jar("jar", "8a5f45", 1); cl = C.obj(me, "pot", (0, 0, z0 + .525)); cl.data.materials.clear(); cl.data.materials.append(T.mat("clay:7d5b47")); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3).copy()
    for i, (x, y) in enumerate(((-1.15, 1.35), (1.25, 1.35), (-1.15, 3.3), (1.4, 3.2))): E.prop(P.post(2.5, .06, i), x, y, z0 - .1)
    for i, y in enumerate((1.35, 3.25)): o = E.prop(P.post(3.2, .05, 9 + i), -1.5, y, z0 + 2.28); o.rotation_euler = (0, math.pi / 2, 0)
    b = T.B(3); A.thatch(b, .16, .125, 0, .03, b.r, .02, fine=12); sh = E.prop(b.mesh("awn"), 0, 2.3, z0 + 2.34, 0, 20); b = T.B(2)
    for z in (.55, 1.02): b.box((0, 0, z), (2.1, .30, .035), "wood:77634d")
    for x in (-1.0, 0, 1.0): b.box((x, 0, .55), (.05, .26, 1.15), "wood:5f4f3e")
    E.prop(b.mesh("shelf"), .1, 2.75, z0); r = np.random.default_rng(2)
    for z in (.57, 1.04):
        for x in ([.55] if z < 1 else [-.35]): k = str(r.choice(["jar", "bowl", "squat", "jar"])); E.prop(P.jar(k, str(r.choice(["96694f", "86604c", "a5826a"])), 2, r.uniform(.72, .95)), .1 + x, 2.75 + r.normal(0, .02), z0 + z)
    [E.prop(P.basket(i), .1 + x_, 2.75, z0 + .57) for i, x_ in enumerate((-.6, -.1))]; E.prop(P.sack(2), .6, 2.75, z0 + 1.06); E.prop(P.jar("bowl", "7d5b47"), .55, .25, z0 + .30); E.prop(P.stump(.30, .15, 3), .55, .25, z0)
    S.sun(33, -38, 4.6, "ffdcae", 1.0, 1.4, zenith="5a90cc", horizon="e6e0d0"); C.point((-.9, -1.1, z0 + 1.9), (1, .88, .72), 14, .5); cam = glide((-.98, -1.28, z0 + 1.14), (-.62, -1.20, z0 + 1.20), (.03, .22, z0 + .93), (.02, .22, z0 + .98), D, 46, 2.8, .002)
    def go(t):
        u = ease(min(1, t / D)); sz = .80 + .20 * u; fr = 1 + .0 * u; q = co.copy(); zz = q[:, 2] / .376; wob = 1 + .004 * np.sin(3 * np.arctan2(q[:, 1], q[:, 0])); rr = (1.12 - .12 * u) * (1 - .16 * (1 - u) * np.sin(np.clip(zz, 0, 1) * math.pi) * -1); q[:, 0] *= rr * wob; q[:, 1] *= rr * wob; q[:, 2] *= sz * .92; me.vertices.foreach_set("co", q.ravel()); me.update(); h = .376 * sz * .92; a = -t * 1.1; cl.rotation_euler = (0, 0, a); wh.rotation_euler = (0, 0, a); v = .5 - .5 * math.cos(t * .75); hz = .35 + .51 * v; R0 = float(np.interp(hz * .376, [0, .01, .09, .17, .25, .32, .345, .376], [.05, .085, .13, .145, .13, .075, .06, .078])) * (1.12 - .12 * u); X.throw(W, t, .40, (0, .62 * -1 + .0, .525), R0, h); cam(t)
    return go


def street(D):
    """Year 1000: the lane to the landing, between stone houses."""
    E.begin(); E.air("c6d3dc", 30, 1300, .85); g = E.Ground(90, 700, 3072, .05, 41, lambda x, y: .020 * np.maximum(y, 0) + .05 * np.abs(x) * (np.abs(x) < 4), lambda x, y, a, b, c: G.mixc(E.earth("paving")(x, y, a, b, c), E.earth("dirt")(x, y, a, b, c) * 1.25, G.ss(2.2, 2.9, np.abs(x) + .8 * b)), center=(0, 20)); E.hills(7, 300, 2200, 190); z = lambda x, y: float(g.z(x, y)[0]); r = np.random.default_rng(6); k = 0
    for sd in (-1, 1):
        y = -5.0 + (sd > 0) * 2
        while y < 52: w = [.40, .44, .37, .46][k % 4] * 20; o = E.prop(A.stone(20 + k % 14), sd * (3.55 + 3.0 + r.uniform(0, .7)), y + w / 2, z(sd * 5, y), -sd * math.pi / 2, 20, "house"); y += w + r.uniform(.3, 1.3); k += 1
    for x, y in ((-4.0, 9.5), (3.9, 17), (-3.9, 27)): C.obj(A.cypress(int(y)), "cyp", (x, y, z(x, y) - .2)).scale = (14,) * 3
    def stall(x, y, sd, col, seed):
        b = T.B(seed); [b.box((sx * 1.05, sy * .8, 1.05 + .15 * (sx * -sd < 0)), (.06, .06, 2.1 + .3 * (sx * -sd < 0)), "wood:6b4d33") for sx in (-1, 1) for sy in (-1, 1)]; n = 14; Q = [(-1.25 + 2.5 * i / (n - 1), -1.05 + 2.1 * j / (n - 1), 2.28 + sd * .19 * (-1.25 + 2.5 * i / (n - 1)) / 1.25 - .10 * math.sin(math.pi * j / (n - 1)) * math.sin(math.pi * i / (n - 1))) for i in range(n) for j in range(n)]; b.add(Q, [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n - 1) for j in range(n - 1)], "plain:" + col, True); b.box((0, 0, .80), (.95, 1.7, .05), "wood:8a6a48"); [b.box((sx * .4, sy * .75, .4), (.06, .06, .8), "wood:6b4d33") for sx in (-1, 1) for sy in (-1, 1)]; E.prop(b.mesh("stall"), x, y, z(x, y)); rr = np.random.default_rng(seed)
        for i in range(6): q = (x + rr.uniform(-.28, .28), y - .7 + .28 * i); k = i % 3; E.prop(P.basket(i, .15, .15, ["d2a24a", "93594a", "7c8a3a"][k]) if k < 2 else P.jar("squat", "96694f", i, .8), *q, z(x, y) + .825)
        for i in range(4): E.prop(P.jar(["amphora", "jar"][i % 2], "96694f", i), x + sd * .2 - .75 * sd * -1 * .0 + sd * rr.uniform(-.2, .5), y + 1.15 + .33 * i, z(x, y))
    stall(-2.95, 3.4, -1, "a5573f", 1); stall(3.2, 6.4, 1, "c9b184", 2); stall(-2.95, 12.2, -1, "b98c4f", 3); g.grow("grass", [P.grass(i, 60, .12, .12) for i in range(4)], E.sprinkle(5000, (-4, -3, 4, 30), lambda x, y: G.ss(2.6, 3.3, np.abs(x)) * .5, 5), (.5, 1.2), 6)
    L = []; c2 = [("8c4a3c", "3f4a4d"), ("5d6b70", "70543a"), ("b3a083", "6b5138"), ("a07a3e", "4f3d2c"), ("7a7f5c", "5b4630"), ("c0b294", "7a3f34")]
    for j, (i, x, y, d, v, kind) in enumerate(((3, -.75, 3.2, 1, .95, "arms"), (0, .95, 7.6, -1, 1.05, None), (6, .35, 2.9, 1, .85, None), (10, -.35, 11.0, -1, 1.1, "sho"), (9, 1.45, 13.5, -1, .95, "arms"), (4, -1.2, 16.5, -1, .75, None), (5, -.1, 9.4, -1, 1.15, None), (11, .9, 21, -1, 1.0, None), (1, -.6, 24, 1, .9, "arms"))): p = Person(who(i, hi=y < 9, cloth=c2[j % 6], cloak=i in (0, 4, 6))); o = None if not kind else E.prop(P.basket(j, .17, .2, ["d2a24a", "93594a"][j % 2]) if kind == "arms" else P.sack(j)); L.append((p, x, y, d, v, kind, o))
    s1 = [(Person(who(8, cloth=c2[3]), grip=(.3, .3)), -3.5, 3.5, math.pi / 2, .5), (Person(who(1, cloth=c2[0])), -2.05, 4.2, -1.35, .8), (Person(who(9, hi=False, cloth=c2[1])), 3.6, 6.3, -math.pi / 2, .4)]
    S.sun(50, -80, 5.0, "ffdfb8", 1.7, 1.0, zenith="4a82c4", horizon="dde0dc", clouds=.6); cam = glide((.55, -2.6, 1.55), (.25, .3, 1.75), (-.25, 8, 1.75), (-.1, 11, 2.0), D, 28, 5.6)
    def go(t):
        for p, x, y, d, v, kind, o in L:
            p.x, p.y, p.yaw = x, y + d * v * t, math.pi if d > 0 else 0; p.z = z(p.x, p.y); c = v * t + x
            if kind: X.carry(p, c, v, kind)
            else: p.walk(c, v)
            if o:
                T_ = p.T[2]; R = T_[:, :3]
                if kind == "sho": o.location = R @ np.array([-.235 * p.w.k, .20, p.w.shz + .10 * p.w.k]) + T_[:, 3]; o.rotation_euler = (1.45, 0, p.yaw + .12)
                else: o.location = (p.hand("R")[0] + p.hand("L")[0]) / 2 + R @ np.array([0, -.06, 0.0]) - np.array([0, 0, .11])
        for p, x, y, a, k in s1: p.x, p.y, p.yaw, p.z = x, y, a, z(x, y); X.stand(p, t, x, 0, k)
        cam(t)
    return go
