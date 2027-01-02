"""Every prop on the channel, modelled by code. Units: 1.0 = one metre (scatter scale adapts per scene)."""
import math
import numpy as np
from mathutils import Vector, Matrix, noise
import bpy
from .core import M, Build, plain, glow, hexc, obj

_c = {}


def mat(name):
    if name in _c:
        try: _c[name].name; return _c[name]
        except ReferenceError: _c.clear()
    P = {"bark": ("5b4330", .9, .2, .6), "bark_pale": ("8d7455", .9, .2, .5), "thatch": ("b08d4f", .95, .25, .9), "thatch_old": ("8a7350", .95, .25, .9),
         "timber": ("7a5636", .85, .25, .5), "timber_dark": ("4a3423", .85, .2, .4), "stone": ("a39a8b", .9, .18, .6), "stone_warm": ("c2ad8a", .88, .15, .4),
         "plaster": ("ddd0b8", .9, .1, .2), "tile": ("a8512f", .8, .3, .6), "tile_dark": ("7c3b27", .8, .3, .6), "slate": ("56606b", .7, .2, .4),
         "rope": ("b59a68", .95, .1, .3), "basket": ("a67a42", .95, .2, 1.0), "leather": ("6b4427", .7, .15, .2), "cloth": ("d9cbb0", .95, .1, .2),
         "fruit_r": ("c23b22", .35, .25, 0), "fruit_o": ("e08a1e", .45, .25, .1), "fruit_y": ("dcc13a", .4, .2, .1), "fruit_g": ("7ea336", .4, .2, .1), "fruit_p": ("5c2b52", .35, .2, 0),
         "fish": ("9fb0b8", .3, .15, .2), "rock": ("7d766b", .92, .2, .8), "char": ("1d1a18", .95, .1, .4), "bread": ("b97b3c", .85, .15, .4), "endgrain": ("c79b63", .9, .15, .3)}
    if name in P:
        c, r, v, b = P[name]; m = plain(name, c, r, v, b, 14)
    elif name.startswith("leaf"):
        base = {"leaf": "4c7a2c", "leaf_dark": "2f5a2c", "leaf_warm": "7d8a2e", "leaf_palm": "5f8f35", "leaf_dry": "9c8a45"}[name]
        g = M(name); c = g.n("ShaderNodeHueSaturation", {"Color": hexc(base), "Hue": g.math("ADD", .47, g.math("MULTIPLY", g.rand(), .06)), "Value": g.math("ADD", .65, g.math("MULTIPLY", g.rand(), .7))}).outputs[0]
        c = g.mix(g.ramp(g.noise(3, 2, g.obj()), .35, .7), c, hexc("8aa83c"), "SOFT_LIGHT"); m = g.done(g.bsdf(c, .6, transl=.25, spec=.25))
    elif name == "canopy":                        # aerial foliage: per-tree colour + burning state
        g = M(name); r = g.rand(); fire = g.attr("fire", "INSTANCER").outputs["Fac"]
        c = g.mix(r, hexc("2f5226"), hexc("6d8b34")); n = g.noise(9, 1, g.obj())
        c = g.mix(g.ramp(n, .3, .75), g.mix(.55, c, (0, 0, 0, 1)), c)
        c = g.mix(g.ramp(r, .93, .97), c, hexc("a8862f"))
        m = g.done(g.bsdf(c, .85, g.bump(n, .8, .12), spec=.15, transl=.12, emit=hexc("ff7d0a"), emit_s=g.math("MULTIPLY", fire, g.math("MULTIPLY", g.ramp(n, .35, .7), 4.5))))
    elif name == "window":                        # lit per house through the instancer
        g = M(name); lit = g.attr("lit", "INSTANCER").outputs["Fac"]
        m = g.done(g.bsdf(hexc("2a2620"), .3, emit=hexc("ffb35a"), emit_s=g.math("MULTIPLY", lit, 9)))
    elif name == "flame":
        g = M(name); z = g.n("ShaderNodeSeparateXYZ", {0: g.obj()}).outputs[2]
        c = g.mix(g.ramp(z, .05, .75), hexc("ffb01c"), hexc("ff7a00")); fac = g.n("ShaderNodeLayerWeight", {"Blend": .35}).outputs["Facing"]
        em = g.n("ShaderNodeEmission", {"Color": c, "Strength": 2.6}).outputs[0]; tr = g.n("ShaderNodeBsdfTransparent").outputs[0]
        a = g.math("MULTIPLY", g.math("SUBTRACT", 1, g.ramp(fac, .25, .95)), g.math("SUBTRACT", 1, g.math("MULTIPLY", g.ramp(z, .5, 1.0), .7)))
        m = g.done(g.n("ShaderNodeMixShader", {0: a, 1: tr, 2: em}).outputs[0], False)
    elif name == "ember": m = glow(name, "ff8a1c", 3)
    elif name == "eye": m = plain(name, "0d0a09", .15, 0)
    elif name == "cloud":
        g = M(name); n = g.noise(1.6, 3, g.obj()); m = g.done(g.bsdf((.93, .94, .97, 1), 1, g.bump(n, .7, .35), spec=0, transl=.45))
    elif name.startswith("#"): m = plain(name, name[1:7], .85 if len(name) == 7 else .55, .06, .15, 60)
    elif name.startswith("skin"):
        g = M(name); m = g.done(g.bsdf(hexc(name[4:]), .55, spec=.35, sss=.12))
    _c[name] = m; return m


# ------------------------------------------------------------------ vegetation
def tree_broad(seed, leaves=1100, h=7.0):
    b = Build(seed); r = b.rng; lean = r.normal(0, .3, 2)
    top = (lean[0], lean[1], h * .55); b.tube([(0, 0, -.3), (lean[0] * .3, lean[1] * .3, h * .3), top], [h * .045, h * .032, h * .02], 0, 8)
    blobs = []
    for i in range(7):
        a = i * 2.4 + r.uniform(0, 1); d = h * r.uniform(.1, .26) * (i > 0)
        c = np.array([top[0] + math.cos(a) * d, top[1] + math.sin(a) * d, h * r.uniform(.58, .85)]); R = h * r.uniform(.15, .22); blobs.append((c, R))
        b.tube([top, tuple(c)], [h * .016, h * .007], 0, 5); b.ico(c, R * .86, 1, 2, (1, 1, .8), .28, 2.2, seed=seed + i)
    for _ in range(leaves):
        c, R = blobs[r.integers(len(blobs))]; v = r.normal(size=3); v[2] = abs(v[2]) * .9 - .25; v /= np.linalg.norm(v)
        p = c + v * R * r.uniform(.8, 1.12) * [1, 1, .85]; s = h * r.uniform(.018, .034); t = np.cross(v, r.normal(size=3)); t /= np.linalg.norm(t) + 1e-6; u = np.cross(v, t) + v * r.uniform(-.7, .7)
        b.poly([p - t * s, p + u * s * .55, p + t * s, p - u * s * .55], [(0, 1, 2, 3)], 1)
    return b.mesh("broad", [mat("bark"), mat(["leaf", "leaf_dark", "leaf_warm"][seed % 3])])


def tree_palm(seed, h=8.0):
    b = Build(seed); r = b.rng; k = r.uniform(.6, 2.0); a = r.uniform(0, 6.28)
    pts = [(math.cos(a) * k * t * t, math.sin(a) * k * t * t, h * t - .3) for t in np.linspace(0, 1, 9)]
    b.tube(pts, [.2 - .09 * t + .02 * (i % 2) for i, t in enumerate(np.linspace(0, 1, 9))], 0, 9); top = Vector(pts[-1])
    for i in range(13):
        az = i * 2.399 + r.uniform(-.2, .2); up = r.uniform(.1, .95); L = r.uniform(2.6, 3.4); d = Vector((math.cos(az), math.sin(az), 0)); side = Vector((-d.y, d.x, 0))
        spine = [top + d * L * t + Vector((0, 0, L * (up * t - (.75 + up * .55) * t * t))) for t in np.linspace(0, 1, 15)]
        for j in range(1, 14):
            w = .62 * math.sin(math.pi * min(1, j / 14 + .12)) + .08; q0, q1 = spine[j], spine[j + 1] if j < 14 else spine[j]
            for s in (-1, 1):
                tip = q0 + side * s * w + d * .28 + Vector((0, 0, -.30 * w - .05)); m_ = q0.lerp(q1, .62)
                b.poly([q0, m_, tip], [(0, 1, 2)], 1)
    for i in range(5):
        az = i * 1.3; b.ico(top + Vector((math.cos(az) * .22, math.sin(az) * .22, -.2)), .13, 2, 1)
    return b.mesh("palm", [mat("bark_pale"), mat("leaf_palm"), mat("leather")])


def bush(seed, fruit=None):
    b = Build(seed); r = b.rng
    for i in range(4):
        b.ico((r.normal(0, .3), r.normal(0, .3), r.uniform(.2, .45)), r.uniform(.28, .4), 0, 2, (1, 1, .8), .3, 2.5, seed=seed + i)
    for _ in range(420):
        v = r.normal(size=3); v[2] = abs(v[2]); v /= np.linalg.norm(v); p = v * r.uniform(.5, .78) * [1, 1, .95] + [0, 0, .1]; s = r.uniform(.04, .085)
        t = np.cross(v, r.normal(size=3)); t /= np.linalg.norm(t) + 1e-6; u = np.cross(v, t) + v * r.uniform(-.5, .9)
        b.poly([p - t * s * .5, p + u * s, p + t * s * .5, p - u * s], [(0, 1, 2, 3)], 0)
    if fruit:
        for _ in range(34):
            v = r.normal(size=3); v[2] = abs(v[2]); v /= np.linalg.norm(v); b.ico(v * .74 * [1, 1, .95] + [0, 0, .1], r.uniform(.035, .055), 1, 2)
    return b.mesh("bush", [mat(["leaf", "leaf_dark", "leaf_palm"][seed % 3]), mat(fruit or "fruit_r")])


def grass(seed):
    b = Build(seed); r = b.rng
    for _ in range(26):
        p = r.normal(0, .16, 2); a = r.uniform(0, 6.28); h = r.uniform(.12, .42); w = .012; d = np.array([math.cos(a), math.sin(a)]); s = np.array([-d[1], d[0]]) * w; k = r.uniform(.05, .22)
        b.poly([(*(p - s), 0), (*(p + s), 0), (*(p + d * k * .4 + s * .7), h * .6), (*(p + d * k * .4 - s * .7), h * .6), (*(p + d * k), h)], [(0, 1, 2, 3), (3, 2, 4)], 0)
    return b.mesh("grass", [mat(["leaf_warm", "leaf_palm", "leaf_dry"][seed % 3])])


def stump(seed):
    b = Build(seed); r = b.rng; h = r.uniform(.3, .6); R = r.uniform(.2, .34)
    b.tube([(0, 0, -.2), (0, 0, .06), (0, 0, h)], [R * 1.6, R * 1.1, R], 0, 11); b.tube([(0, 0, h), (0, 0, h + .012)], [R * .92, R * .9], 1, 11)
    for i in range(4):
        a = i * 1.57 + r.uniform(0, .8); b.tube([(0, 0, .1), (math.cos(a) * R * 2.4, math.sin(a) * R * 2.4, -.1)], [R * .4, R * .1], 0, 6)
    return b.mesh("stump", [mat("bark"), mat("endgrain")])


def rock(seed):
    b = Build(seed); b.ico((0, 0, .1), .5, 0, 3, (1.2, 1, .7), .45, 1.3, seed=seed); return b.mesh("rock", [mat("rock")])


# aerial (few faces, thousands of instances) ------------------------------------
def mini_tree(seed):
    b = Build(seed); r = b.rng; k = seed % 3
    if k == 0:
        for i, (z, R) in enumerate([(.32, .34), (.55, .27), (.78, .18)]):
            v = b.tube([(0, 0, z - .16), (0, 0, z + .26)], [R, .02], 0, 9)
            for p in v: p.co.x += r.normal(0, .02); p.co.y += r.normal(0, .02)
    else:
        for i in range(3 + k):
            a = i * 2.2; d = .15 * (i > 0); b.ico((math.cos(a) * d, math.sin(a) * d, .45 + r.uniform(-.1, .18)), r.uniform(.2, .27), 0, 2, (1, 1, .85), .35, 2.4, seed=seed * 5 + i)
    b.tube([(0, 0, -.1), (0, 0, .35)], [.045, .035], 1, 5)
    return b.mesh("mini_tree", [mat("canopy"), mat("bark")])


def _gable(b, w, d, h, rise, wall, roof, ov=.12, floors=1, z0=0.0):
    b.box((0, 0, z0 + h / 2 - .15), (w, d, h + .3), wall); H = z0 + h; W, D = w / 2 + ov, d / 2 + ov; drop = rise * ov / (w / 2); t = .07
    b.poly([(-W, -D, H - drop), (0, -D, H + rise), (W, -D, H - drop), (-W, D, H - drop), (0, D, H + rise), (W, D, H - drop),
            (-W, -D, H - drop + t), (0, -D, H + rise + t), (W, -D, H - drop + t), (-W, D, H - drop + t), (0, D, H + rise + t), (W, D, H - drop + t)],
           [(6, 7, 10, 9), (7, 8, 11, 10), (0, 3, 4, 1), (1, 4, 5, 2), (0, 1, 7, 6), (1, 2, 8, 7), (3, 9, 10, 4), (4, 10, 11, 5), (0, 6, 9, 3), (2, 5, 11, 8)], roof)
    b.poly([(-w / 2, -d / 2, H), (w / 2, -d / 2, H), (0, -d / 2, H + rise)], [(0, 1, 2)], wall); b.poly([(-w / 2, d / 2, H), (w / 2, d / 2, H), (0, d / 2, H + rise)], [(0, 1, 2)], wall)


def house(kind, seed):
    """kind 0 hut, 1 timber hall, 2 stone house, 3 tower house, 4 civic hall. Footprint ~1 unit."""
    b = Build(seed); r = b.rng; mats = [mat(m) for m in [("timber", "thatch"), ("timber", "thatch_old"), (["stone_warm", "plaster", "stone"][seed % 3], ["tile", "tile_dark", "slate"][seed % 3]), (["plaster", "stone_warm"][seed % 2], ["tile", "slate"][seed % 2]), ("stone", "tile")][kind]] + [mat("window"), mat("timber_dark"), mat("stone")]
    def win(x, y, z, side, s=.075):
        b.box((x, y, z), (.02, s, s * 1.5) if side else (s, .02, s * 1.5), 2)
    if kind == 0:
        b.tube([(0, 0, -.1), (0, 0, .3)], [.36, .36], 0, 12, False); v = b.tube([(0, 0, .24), (0, 0, .5), (0, 0, .82)], [.52, .3, .03], 1, 14)
        for p in v: p.co.z += r.normal(0, .012)
        b.box((.36, 0, .14), (.03, .16, .26), 2)
    elif kind == 1:
        _gable(b, .62, .95, .32, .36, 0, 1); b.box((0, -.485, .14), (.16, .02, .26), 3); win(.315, .2, .2, 1); win(.315, -.2, .2, 1); win(-.315, .1, .2, 1)
    elif kind == 2:
        _gable(b, .6, .85, .46, .28, 0, 1); b.box((.2, .2, .72), (.1, .1, .34), 4); b.box((0, -.435, .14), (.14, .02, .26), 3)
        for y in (-.25, 0, .25): win(.305, y, .3, 1); win(-.305, y, .3, 1)
        for x in (-.19, .19): win(x, -.43, .33, 0)
    elif kind == 3:
        h = r.uniform(.85, 1.35); _gable(b, .56, .7, h, .3, 0, 1); b.box((-.15, .2, h + .22), (.1, .1, .36), 4)
        for z in np.arange(.22, h - .05, .26):
            for y in (-.2, 0, .2): win(.285, y, z, 1); win(-.285, y, z, 1)
            for x in (-.15, .15): win(x, -.355, z, 0); win(x, .355, z, 0)
    else:
        _gable(b, 1.0, 1.7, .8, .5, 0, 1); b.box((0, -.95, .75), (.5, .5, 1.6), 0); b.tube([(0, -.95, 1.5), (0, -.95, 2.35)], [.42, .02], 1, 4, False)
        for y in np.linspace(-.6, .6, 5): win(.505, y, .45, 1, .12); win(-.505, y, .45, 1, .12)
        for z in (.6, 1.15): win(0, -1.205, z, 0, .12); win(.255, -.95, z, 1, .12); win(-.255, -.95, z, 1, .12)
    return b.mesh(f"house{kind}", mats)


def cloud(seed):
    b = Build(seed); r = b.rng
    for i in range(9):
        x = (i - 4) * .42; R = r.uniform(.4, .8) * (1.15 - abs(x) / 2.4); b.ico((x, r.normal(0, .3), R * .35), R, 0, 4, (1.15, 1, .62), .32, 1.8, seed=seed * 3 + i)
    return b.mesh("cloud", [mat("cloud")])


def boat(seed=0):
    b = Build(seed); n = 11; L = []
    for i in range(n):
        t = i / (n - 1) * 2 - 1; w = .42 * (1 - abs(t) ** 2.6); z = .28 * abs(t) ** 2.4
        L.append([(t * 2.1, -w, .42 + z), (t * 2.0, -w * .72, .1 + z), (t * 1.9, 0, z - .02), (t * 2.0, w * .72, .1 + z), (t * 2.1, w, .42 + z)])
    b.poly([p for s in L for p in s], [(i * 5 + j, i * 5 + j + 1, i * 5 + j + 6, i * 5 + j + 5) for i in range(n - 1) for j in range(4)], 0, True)
    for x in (-.8, 0, .8): b.box((x, 0, .36), (.2, .72, .04), 1)
    return b.mesh("boat", [mat("timber"), mat("timber_dark")])


# ------------------------------------------------------------------ ground props
def hut_real(seed):
    """Close-up hut (metres): layered thatch, log frame, doorway."""
    b = Build(seed); r = b.rng; R = 2.3
    for i in range(30):
        a = i / 30 * 2 * math.pi
        if abs(((a + math.pi) % (2 * math.pi)) - math.pi) < .28: continue
        x, y = math.cos(a) * R, math.sin(a) * R; b.tube([(x, y, -.3), (x * .99, y * .99, 1.75 + r.uniform(-.08, .08))], [.13, .11], 0, 7)
    b.tube([(0, 0, -.2), (0, 0, 1.7)], [R * .93] * 2, 3, 24)
    for k, (z0, z1, r0, r1) in enumerate([(1.35, 2.35, 3.1, 2.1), (2.05, 3.0, 2.35, 1.35), (2.75, 3.75, 1.6, .25)]):
        b.tube([(0, 0, z0 + .1), (0, 0, z1)], [r0 * .97, r1], 1, 28)
        for i in range(150):
            a = r.uniform(0, 6.283); w = .1; rr = r0 * 1.02; q = r.uniform(-.14, .05); c, s = math.cos(a), math.sin(a); c2, s2 = math.cos(a + w / rr), math.sin(a + w / rr); m = lambda t: r0 + (r1 - r0) * t
            b.poly([(c * rr, s * rr, z0 + q), (c2 * rr, s2 * rr, z0 + q + r.uniform(-.06, .06)), (c2 * (m(.55) + .06), s2 * (m(.55) + .06), z0 + .1 + (z1 - z0) * .55), (c * (m(.55) + .06), s * (m(.55) + .06), z0 + .1 + (z1 - z0) * .55)], [(0, 1, 2, 3)], 1 + (i % 4 == 0))
    b.tube([(0, 0, 3.6), (0, 0, 4.0)], [.16, .1], 0, 7)
    return b.mesh("hut_real", [mat("timber"), mat("thatch"), mat("thatch_old"), mat("timber_dark")])


def basket(seed, content):
    b = Build(seed); r = b.rng
    b.tube([(0, 0, 0), (0, 0, .12), (0, 0, .3), (0, 0, .34)], [.2, .27, .31, .33], 0, 18)
    for z, R in ((.08, .25), (.16, .29), (.24, .31), (.33, .34)):
        b.tube([(math.cos(a) * R, math.sin(a) * R, z + .008 * (i % 2)) for i, a in enumerate(np.linspace(0, 6.283, 25))], [.018] * 25, 0, 5)
    for i in range(42):
        a = r.uniform(0, 6.283); d = .27 * math.sqrt(r.uniform(0, 1)); z = .36 + .17 * (1 - (d / .27) ** 2) * r.uniform(.5, 1); R = r.uniform(.045, .062); b.ico((math.cos(a) * d, math.sin(a) * d, z), R, 1 + int(r.integers(len(content))), 2, (1, 1, r.uniform(.85, 1.15)))
    return b.mesh("basket", [mat("basket")] + [mat(c) for c in content])


def fish_rack(seed=0):
    b = Build(seed); r = b.rng
    for x in (-1.1, 1.1):
        b.tube([(x, -.35, -.1), (x, .02, 1.55)], [.04, .03], 0, 6); b.tube([(x, .35, -.1), (x, -.02, 1.55)], [.04, .03], 0, 6)
    for z in (1.48, .95):
        b.tube([(-1.3, 0, z), (1.3, 0, z)], [.028] * 2, 0, 6)
        for x in np.linspace(-.95, .95, 10):
            x += r.normal(0, .02); L = r.uniform(.14, .19); b.ico((x, 0, z - .05 - L), .05, 1, 2, (.45, 1.0, L / .05))
            b.poly([(x, -.07, z - 2.3 * L - .06), (x, .07, z - 2.3 * L - .06), (x, 0, z - 2 * L)], [(0, 1, 2)], 1)
    return b.mesh("rack", [mat("timber"), mat("fish")])


def firepit(seed=0):
    b = Build(seed); r = b.rng
    for i in range(11):
        a = i / 11 * 6.283; b.ico((math.cos(a) * .62, math.sin(a) * .62, .05), r.uniform(.12, .17), 0, 2, (1.1, 1, .8), .3, 1.5, seed=i)
    for i in range(6):
        a = i * 1.05; b.tube([(math.cos(a) * .48, math.sin(a) * .48, .04), (-math.cos(a) * .06, -math.sin(a) * .06, .42)], [.055, .045], 1, 7)
    b.ico((0, 0, .04), .34, 2, 2, (1, 1, .22), .4, 3)
    return b.mesh("firepit", [mat("rock"), mat("char"), mat("ember")])


SCENE = dict(flames=[], people=[], look=None, aerial=False, mode=None)                 # what the current shot holds; the sound is made from this


class Flame:
    """Flickering flame tongues, re-shaped every frame (no volumes, no cached sim)."""
    def __init__(self, loc, size=1.0, energy=60, seed=0):
        self.t, self.s, self.seed = [], size, seed; SCENE["flames"].append(self)
        b = Build(1); v = b.ico((0, 0, .5), .5, 0, 3, (.42, .42, 1))
        for p in v: k = max(0, 1 - p.co.z) ** .55; p.co.x *= k * 1.5; p.co.y *= k * 1.5
        me = b.mesh("flame", [mat("flame")])
        for i in range(11):
            o = obj(me, "flame"); o.visible_shadow = False; a = i * 2.4; o.location = Vector(loc) + Vector((math.cos(a), math.sin(a), 0)) * (.10 + .016 * i) * size * (i > 0); self.t.append(o)
        from .core import point
        self.e = energy; self.l = point(Vector(loc) + Vector((0, 0, .7 * size)), (1, .48, .16), energy, .3 * size)

    def move(self, loc):
        d = Vector(loc) - self.t[0].location
        for o in self.t: o.location += d

    def update(self, t):
        for i, o in enumerate(self.t):
            n = noise.noise(Vector((t * 5.5, i * 3.7, self.seed))); h = (1.0 if i == 0 else .82 - .05 * i) * (1 + .75 * n) * self.s; w = (.55 if i == 0 else .40) * self.s * (1 - .2 * n)
            o.scale = (w, w, h * .95)
            o.rotation_euler = (.32 * noise.noise(Vector((t * 4, i, 3 + self.seed))), .32 * noise.noise(Vector((t * 4, i, 9 + self.seed))), i)
        self.l.data.energy = self.e * (1 + .35 * noise.noise(Vector((t * 6, self.seed, 1))))


# ------------------------------------------------------------------ people
SKIN = ["skin8d5a3b", "skina86f48", "skin6f4229", "skinc08a5e", "skin7d4c30"]
HAIR = ["#1c1410", "#2b1b12", "#3b2415", "#141010"]
TUNIC = ["#b5532f", "#c98b2e", "#3f6b6a", "#e0cfa8", "#7b3b3f", "#5d7a45", "#d9a566", "#4c5a7d"]
_pm = {}


HIP, LEG, ARM, ANKLE = .80, .35, (.27, .30), .075      # pivot of the torso, thigh = shin length, upper arm / forearm, ankle height (metres, adult)
HEM = ((.60, .235), (.43, .285))                       # hem height and radius: short tunic, long dress


def _ik(dx, dz, a, b, knee):
    """Two bones in the x-z plane from a joint to a point. Angles about y, 0 = hanging down, negative = forward. knee +1 bends forward (leg), -1 backward (arm)."""
    d = min(max(math.hypot(dx, dz), abs(a - b) + .05), (a + b) * .9995); t = math.atan2(-dx, -dz); q = t - knee * math.acos(max(-1, min(1, (a * a + d * d - b * b) / (2 * a * d)))); ex, ez = -math.sin(t) * d + a * math.sin(q), -math.cos(t) * d + a * math.cos(q); return q, math.atan2(-ex, -ez)


def _parts():
    try:
        if _pm and _pm["body00"].name: return _pm
    except ReferenceError: pass
    _pm.clear(); ph = [mat("skina86f48"), mat("#1c1410"), mat("#b5532f"), mat("eye"), mat("leather")]
    for g, stern in ((0, 0), (1, 0), (0, 1), (1, 1)):    # male / female silhouettes, calm / stern faces
        b = Build(g); w = .20 if g == 0 else .175
        b.tube([(0, 0, z) for z in (.70, .74, .82, .95, 1.14, 1.26, 1.315, 1.355, 1.385)], [.07, .135, .170, .175 if g == 0 else .155, w, w * 1.0, w * .90, w * .66, .068], 2, 24)
        b.tube([(0, 0, .925), (0, 0, .975)], [.187, .187] if g == 0 else [.172, .172], 4, 20)
        b.tube([(0, 0, 1.33), (0, 0, 1.47)], [.062, .06], 0, 12)
        b.ico((0, 0, 1.62), .175, 0, 4, (.95, .92, 1.08)); b.ico((.168, 0, 1.60), .026, 0, 2, (1, .9, 1))
        for s in (-1, 1):
            b.ico((.151, s * .064, 1.645), .0215, 3, 3, (.6, 1, 1.25)); b.ico((-.0, s * .165, 1.61), .034, 0, 2, (.8, .5, 1.1))
            b.tube([(.161, s * .034, 1.700 - .016 * stern), (.157, s * .066, 1.709 - .012 * stern), (.143, s * .098, 1.698 + .006 * stern)], [.006, .008, .005], 1, 6)
        b.tube([(.155, -.045, 1.556 - .020 * stern), (.164, -.022, 1.545 - .003 * stern), (.166, 0, 1.541 + .003 * stern), (.164, .022, 1.545 - .003 * stern), (.155, .045, 1.556 - .020 * stern)], [.003, .006, .007, .006, .003], 4, 5)
        v = b.ico((-.018, 0, 1.655), .196, 1, 4, (.97, .96, 1.05), .07, 6, seed=g)      # hair cap, cut open for the face
        kill = [p for p in v if p.co.x > .055 and p.co.z < 1.735 + .10 * (abs(p.co.y) / .19) ** 2 * -1 or p.co.z < (1.52 if g == 0 else 1.44)]
        import bmesh; bmesh.ops.delete(b.bm, geom=kill, context="VERTS")
        if g: b.tube([(-.13, 0, 1.70), (-.215, 0, 1.55), (-.20, 0, 1.30), (-.185, 0, 1.12)], [.12, .115, .075, .02], 1, 12)
        for q in b.bm.verts: q.co.z -= HIP
        _pm[f"body{g}{stern}"] = b.mesh("body", ph)
    for g, (hem, rb) in enumerate(HEM): b = Build(7); b.tube([(0, 0, z - HIP) for z in ((hem, hem + .015, .72, .84, .955))], [rb - .012, rb, .228 if g == 0 else .225, .200 if g == 0 else .185, .178 if g == 0 else .158], 2, 24); _pm[f"skirt{g}"] = b.mesh("skirt", ph)
    b = Build(2); b.ico((0, 0, -.005), .060, 2, 3); b.tube([(0, 0, 0), (0, 0, -.10), (0, 0, -.20)], [.060, .063, .064], 2, 12); b.tube([(0, 0, -.18), (0, 0, -ARM[0])], [.046, .043], 0, 12); b.ico((0, 0, -ARM[0]), .043, 0, 3); _pm["upper"] = b.mesh("upper", ph)
    b = Build(3); b.tube([(0, 0, 0), (0, 0, -.25)], [.043, .034], 0, 12); b.ico((.004, 0, -ARM[1]), .050, 0, 3, (1, .72, 1.2)); _pm["fore"] = b.mesh("fore", ph)
    b = Build(4); b.ico((0, 0, 0), .086, 0, 3); b.tube([(0, 0, 0), (0, 0, -LEG)], [.086, .063], 0, 14); b.ico((0, 0, -LEG), .063, 0, 3); _pm["thigh0"] = b.mesh("thigh", ph)
    b = Build(4); b.ico((0, 0, 0), .125, 2, 3); b.tube([(0, 0, 0), (0, 0, -LEG * .5), (0, 0, -LEG + .01)], [.125, .112, .092], 2, 16); b.ico((0, 0, -LEG), .063, 0, 3); _pm["thigh1"] = b.mesh("thighc", ph)          # seated: the cloth lies over the legs
    b = Build(5); b.tube([(0, 0, 0), (0, 0, -LEG * .45), (0, 0, -LEG)], [.062, .060, .044], 0, 14); b.tube([(0, 0, -LEG + .085), (0, 0, -LEG - .01)], [.054, .056], 4, 14); _pm["shin"] = b.mesh("shin", ph)
    b = Build(6); b.ico((.045, 0, -.040), .068, 4, 3, (1.6, .88, .62)); b.ico((0, 0, -.005), .056, 4, 3); _pm["foot"] = b.mesh("foot", ph)
    b = Build(4); b.ico((0, 0, 1.40 - HIP), .13, 1, 3, (.8, 1, 1.3), .2, 4); _pm["beard"] = b.mesh("beard", ph)
    return _pm


class Person:
    """Toy-figurine human. pose(t) drives procedural walk / idle / sit / cheer / fight cycles."""
    def __init__(self, rng, loc, face, fem=False, age=25, act="idle", carry=None, stern=False):
        SCENE["people"].append(self); P = _parts(); self.loc, self.face, self.act, self.ph = Vector(loc), face, act, rng.uniform(0, 6.28)
        k = np.interp(age, [0, 3, 10, 16, 60, 80], [.42, .55, .78, .98, 1, .95]) * rng.uniform(.95, 1.05); self.k = k; self.sp = rng.uniform(.85, 1.15)
        grey = age > 48; ms = [mat(SKIN[rng.integers(5)]), mat("#8b8580" if grey else HAIR[rng.integers(4)]), mat(TUNIC[rng.integers(8)]), mat("eye"), mat("leather")]
        self.root = obj(None, "person"); self.root.scale = (k,) * 3
        def part(me, at):
            o = obj(me, "part", at); o.parent = self.root
            for s, m in zip(o.material_slots, ms): s.link = "OBJECT"; s.material = m
            return o
        self.fem, self.lift, self.v, self.dist, self.w = int(fem), 0.0, 0.0, None, .198 if not fem else .174; self.body = part(P[f"body{self.fem}{int(stern)}"], (0, 0, HIP)); self.skirt = part(P[f"skirt{self.fem}"], (0, 0, HIP)); c = int(act == "sit")
        self.up, self.fo = [part(P["upper"], (0, 0, 1.27)) for _ in (0, 1)], [part(P["fore"], (0, 0, 1)) for _ in (0, 1)]; self.th, self.sh, self.ft = [part(P[f"thigh{c}"], (0, 0, .76)) for _ in (0, 1)], [part(P["shin"], (0, 0, .4)) for _ in (0, 1)], [part(P["foot"], (0, 0, ANKLE)) for _ in (0, 1)]
        self.arm = [*self.up, *self.fo, self.skirt] + (self.th if c else []); self.leg = ([] if c else self.th) + [*self.sh, *self.ft]          # everything that wears the tunic colour / the rest
        if not fem and age > 22 and rng.random() < .55:
            bd = part(P["beard"], (.085, 0, .12)); bd.parent = self.body
        self.item = None
        if carry is not None: self.item = obj(carry, "item"); self.item.parent = self.root

    def tip(self):                       # world position of a carried torch head
        rm = Matrix.Translation(self.root.location) @ Matrix.Rotation(self.root.rotation_euler.z, 4, "Z") @ Matrix.Scale(self.k, 4)
        return rm @ (self.item.location + self.item.rotation_euler.to_matrix() @ Vector((0, 0, .50)))

    def gait(self, u, S, du, lift):
        """Ankle of one foot during a step: on the ground it moves back exactly as fast as the body moves forward."""
        u %= 1.0; f = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(max(0., min(1., (x - a) / (b - a))))
        if u < du: q = u / du; h = f(.66, 1, q); return S * (.5 - q), .055 * h, .55 * h - .22 * (1 - f(0, .16, q))
        q = (u - du) / (1 - du); return S * (f(0, 1, q) - .5), .055 * (1 - q) ** 2 + lift * math.sin(math.pi * q) ** 1.2, .55 * (1 - f(0, .5, q)) - .22 * f(.55, 1, q)

    def pose(self, t, speed=1.0):
        w = t * 6.2 * self.sp + self.ph; s, x, k = math.sin, self.act, self.k; z = lean = hx = tw = 0.0; hz = .762; feet = [(.02, 0, 0), (-.02, 0, 0)]; wide = .098; out = (-.09, .09)
        ang, hand = [(.04 * s(w * .18), .16), (-.04 * s(w * .18), .16)], [None, None]                                 # arm: (shoulder angle, elbow bend) or a point for the hand
        if x in ("walk", "carry", "run", "charge"):
            fast = x in ("run", "charge"); du, S, up = (.36, .48 - .08 * self.fem, .15 - .05 * self.fem) if fast else (.60, min(.60, .34 + .26 * (self.v or .8)), .085)
            u = (self.loc.x * math.cos(self.face) + self.loc.y * s(self.face) if self.dist is None else self.dist) / k * du / S + self.ph / 6.283 if self.v else w / 6.283      # steps follow the ground covered: no sliding feet
            feet = [self.gait(u, S, du, up), self.gait(u + .5, S, du, up)]; c = .5 + .5 * math.cos(4 * math.pi * u); hz = .758 - .055 * (S / .6) ** 2 * c if not fast else .715; z = .05 * (1 - c) if fast else 0; lean = .24 if fast else .05; q = [2 * f[0] / S for f in feet]; tw = .07 * (q[0] - q[1]) / 2
            ang = [(-.42 * q[1 - i] * (1.7 if fast else 1), 1.35 if fast else .32) for i in (0, 1)]
            if x == "carry": lean = -.05; tw = 0; hand = [(.36, .95), (.36, .95)]
            elif self.item: hand = [(.33, 1.14 + .015 * math.cos(4 * math.pi * u)), None]; ang[1] = (ang[1][0] * .6, .5)
        elif x == "sit":
            h = self.lift / k; hx, hz = -.06, .165 + h + .04 * (h > 0); feet = [(.40 - .10 * min(h, .5), 0, 0), (.44 - .10 * min(h, .5), 0, 0)]; wide = .125; lean = .07 + .03 * s(w * .15); tw = .10 * s(w * .11); hand = ["knee", "knee"]
            if self.ph < 1.6: hand[0] = None; ang[0] = (-.55 + .10 * s(w * .3), 1.1 + .25 * s(w * .45))
        elif x == "cheer": out = (-.24, .24); j = abs(s(w * .65)); z = .10 * j; hz = .762 - .07 * (1 - j) ** 2; ang = [(-2.55 + .25 * s(w * 1.3), .35), (-2.65 + .25 * s(w * 1.3 + 1), .35)]
        elif x == "tend": hx, hz = .05, .735; lean = .34 + .04 * s(w * .25); feet = [(.17, 0, 0), (-.09, .02, .18)]; hand = [(.60 + .05 * s(w * .5), .93 + .035 * s(w * .5 + 1)), (.58 + .05 * s(w * .5 + 2), .93 + .035 * s(w * .5 + 3))]
        elif x == "spear": hx, hz = .02, .735; lean = .08 + .03 * s(w * .3); feet = [(-.17, 0, 0), (.19, 0, 0)]; hand = [(.33, 1.12 + .03 * s(w * .45)), None]; ang[1] = (-.25, .5)
        elif x == "chop":
            u = (w * .16) % 1; v = 1 - (1 - u / .7) ** 2 if u < .7 else 1 - ((u - .7) / .3) ** 2; hx, hz = .04, .70 + .04 * v; lean = .36 - .40 * v; feet = [(-.15, 0, 0), (.20, 0, 0)]; wide = .13; out = (.28, -.28); ang = [(-.55 - 1.75 * v, .18 + .55 * v)] * 2
        elif x == "plant": hx, hz = .26, .425; lean = .88 + .03 * s(w * .2); feet = [(-.06, .03, 1.15), (-.03, .03, 1.15)]; hand = [(.84 + .04 * s(w * .3), .20 + .04 * s(w * .3 + 1)), (.80 + .04 * s(w * .3 + 2), .20 + .04 * s(w * .3 + 3))]
        elif x == "talk": lean = .03 * s(w * .3); tw = .10 * s(w * .13); ang = [(-.35 + .12 * s(w * .45), 1.0 + .38 * s(w * .45 + .6)), (-.08, .45 + .2 * s(w * .3 + 2))]
        else: lean = .012 * s(w * .2); tw = .10 * s(w * .11); hx = .008 * s(w * .13)
        self.root.location = self.loc + Vector((0, 0, z * k)); self.root.rotation_euler = (0, 0, self.face); self.body.location = (hx, 0, hz + HIP - .762); self.body.rotation_euler = (0, lean, tw); knee = []; hem, rb = HEM[self.fem]; D = .762 - hem; far = [0.0]
        for i, sd in enumerate((-1, 1)):                                          # legs reach the ground from the hip, knees bend forward
            fx, fz, pt = feet[i]; a, b = _ik(fx - hx, ANKLE + fz - hz, LEG, LEG, 1); kx, kz = hx - LEG * s(a), hz - LEG * math.cos(a); y0, y1 = sd * .088, sd * wide; self.th[i].location = (hx, y0, hz); self.th[i].rotation_euler = (math.asin((y1 - y0) / 2 / LEG), a, 0); self.sh[i].location = (kx, (y0 + y1) / 2, kz); self.sh[i].rotation_euler = (math.asin((y1 - y0) / 2 / LEG), b, 0)
            self.ft[i].location = (kx - LEG * s(b), y1, kz - LEG * math.cos(b)); self.ft[i].rotation_euler = (0, pt, sd * .10); knee.append((kx + .03, kz + .085)); far += [(kx - hx) * min(1, D / max(hz - kz, .01))] + ([(kx - hx) - s(b) * max(0, D - hz + kz) / max(math.cos(b), .5)] if hz - kz < D else [])
        fo, ba = max(far), min(far); mid, half = (fo + ba) / 2, (fo - ba) / 2 + .09; q = min(1.0, (.13 if x == "sit" else .245 if x == "plant" else hz - .035) / (HIP - hem)); self.skirt.location = (hx, 0, hz + HIP - .762); self.skirt.rotation_euler = (0, -math.atan2(mid, D) * .9 if x != "sit" else 0, tw * .5); self.skirt.scale = (.80, .74, q) if x == "sit" else (min(max(1.0, half / (rb - .01)), 1.25), 1.0, q)
        H = []; cl, sl, ct, st = math.cos(lean), s(lean), math.cos(tw), s(tw)
        for i, sd in enumerate((-1, 1)):
            y = sd * self.w; X = .47 * sl; S0 = Vector((hx + X * ct - y * st, X * st + y * ct, hz + HIP - .762 + .47 * cl)); h = knee[i] if hand[i] == "knee" else hand[i]
            if h: a, b = _ik(h[0] - S0.x, h[1] - S0.z, *ARM, -1)
            else: a = ang[i][0] + lean; b = a - ang[i][1]
            o = out[i] if h is None else 0.0; M = lambda q_: Matrix.Rotation(q_, 4, "Y") @ Matrix.Rotation(o, 4, "X"); E = S0 + M(a) @ Vector((0, 0, -ARM[0])); self.up[i].location = S0; self.up[i].rotation_euler = (o, a, 0); self.fo[i].location = E; self.fo[i].rotation_euler = (o, b, 0); H.append((E + M(b) @ Vector((.02, 0, -ARM[1])), b))
        if self.item:
            if x == "carry": self.item.location = (.44, 0, .92); self.item.rotation_euler = (0, 0, 0)
            else: self.item.location = H[0][0]; self.item.rotation_euler = (0, .10 if x == "spear" else H[0][1] + 2.0 if x == "chop" else .45, 0)


def log_pile(seed=0):
    b = Build(seed); r = b.rng
    for row, n in enumerate((6, 5, 4, 3)):
        for i in range(n):
            y = (i - (n - 1) / 2) * .46; z = .22 + row * .39; R = r.uniform(.19, .23); L = r.uniform(1.5, 1.8); b.tube([(-L, y, z), (L, y, z)], [R, R * .92], 0, 11); b.tube([(-L - .01, y, z), (L + .01, y, z)], [R * .86, R * .8], 1, 11)
    return b.mesh("logs", [mat("bark"), mat("endgrain")])


def spear():
    b = Build(0); b.tube([(0, 0, -.95), (0, 0, 1.25)], [.017, .015], 0, 7); b.tube([(0, 0, 1.22), (0, 0, 1.31), (0, 0, 1.52)], [.02, .042, .003], 1, 4, False); return b.mesh("spear", [mat("timber"), mat("stone")])


def torch_mesh():
    b = Build(0); b.tube([(0, 0, -.35), (0, 0, .45)], [.02, .03], 0, 7); b.ico((0, 0, .50), .065, 1, 2, (1, 1, 1.2), .3); return b.mesh("torch", [mat("timber"), mat("ember")])


# ------------------------------------------------------------------ full-episode props
def axe():
    b = Build(0); b.tube([(0, 0, -.18), (0, 0, .62)], [.02, .017], 0, 7); b.poly([(-.03, -.03, .5), (-.03, .03, .5), (-.03, .03, .62), (-.03, -.03, .62), (.17, 0, .43), (.17, 0, .68)], [(0, 1, 2, 3), (0, 4, 1), (2, 5, 3), (0, 3, 5, 4), (1, 4, 5, 2)], 1); return b.mesh("axe", [mat("timber"), mat("stone")])


def pot(seed):
    b = Build(seed); r = b.rng; k = r.uniform(.8, 1.2); w = r.uniform(.8, 1.15); pr = [(0, .10), (.05, .15), (.16, .21 * w), (.28, .20 * w), (.36, .12), (.41, .10), (.44, .135)]
    b.tube([(0, 0, z * k) for z, _ in pr], [q * k for _, q in pr], 0, 28); b.tube([(0, 0, .435 * k), (0, 0, .445 * k)], [.105 * k] * 2, 1, 24); z = .22 * k
    b.tube([(math.cos(a) * .213 * w * k, math.sin(a) * .213 * w * k, z) for a in np.linspace(0, 6.283, 29)], [.008] * 29, 2, 5); return b.mesh("pot", [mat(["#b0623a", "#8f4a2c", "#c58a5a"][seed % 3]), mat("char"), mat("cloth")])


def kiln():
    b = Build(4); v = b.ico((0, 0, .1), 1.0, 0, 4, (1, 1, 1.15), .10, 2.5); b.tube([(0, 0, 1.0), (0, 0, 1.55)], [.30, .24], 0, 14); b.box((0, -.96, .28), (.62, .30, .56), 1); b.box((0, -1.115, .26), (.44, .02, .42), 2)
    for i in range(13): a = i / 13 * 6.283; b.ico((math.cos(a) * 1.05, math.sin(a) * 1.05, .05), .17, 3, 2, (1, 1, .8), .3, seed=i)
    return b.mesh("kiln", [mat("#a5734c"), mat("rock"), mat("ember"), mat("rock")])


def mound(seed=0):
    b = Build(seed); b.ico((0, 0, 0), 1, 0, 3, (.95, .48, .32), .10, 2, seed=seed)
    for i in range(12): a = i / 12 * 6.283; b.ico((math.cos(a) * 1.0, math.sin(a) * .54, .04), .12, 1, 2, (1, 1, .75), .3, seed=i + seed)
    b.box((-1.02, 0, .32), (.14, .34, .75), 1); return b.mesh("mound", [mat("#6d5a3c"), mat("rock")])


def well():
    b = Build(1)
    for k in range(4):
        for i in range(14): a = (i + .5 * (k % 2)) / 14 * 6.283; b.ico((math.cos(a) * .8, math.sin(a) * .8, .1 + k * .2), .17, 0, 2, (1.05, 1.05, .72), .25, seed=i + k * 14)
    b.tube([(0, 0, .55), (0, 0, .56)], [.7, .7], 3, 24)
    for x in (-.95, .95): b.tube([(x, 0, -.1), (x, 0, 2.0)], [.07, .06], 1, 8)
    b.tube([(-1.05, 0, 1.55), (1.05, 0, 1.55)], [.05, .05], 1, 8); b.tube([(0, 0, 1.55), (0, 0, .95)], [.012] * 2, 1, 5); b.tube([(0, 0, .75), (0, 0, .98)], [.11, .14], 1, 12)
    b.poly([(-1.3, -.85, 1.85), (1.3, -.85, 1.85), (1.3, 0, 2.55), (-1.3, 0, 2.55), (-1.3, .85, 1.85), (1.3, .85, 1.85)], [(0, 1, 2, 3), (3, 2, 5, 4)], 2); return b.mesh("well", [mat("stone"), mat("timber"), mat("thatch"), mat("#1b3a44")])


def wall_part(seed, w=3.0, h=1.5):
    """Dry-stone wall, blocks laid in courses."""
    b = Build(seed); r = b.rng; z = 0
    while z < h:
        x = -w / 2; dz = r.uniform(.20, .28)
        while x < w / 2:
            dx = min(r.uniform(.28, .55), w / 2 - x + .1); v = b.box((x + dx / 2, 0, z + dz / 2), (dx - .02, .42 + r.uniform(-.03, .05), dz - .02), int(r.integers(2)))
            for p in v: p.co += Vector(r.normal(0, .008, 3))
            x += dx
        z += dz
    return b.mesh("wall", [mat("stone"), mat("stone_warm")])


def tally_wall():
    b = Build(6); r = b.rng; b.box((0, .12, 1.3), (5.2, .24, 2.9), 0)
    for row in range(5):
        x = -1.9 + r.uniform(-.1, .1)
        for g in range(int(r.integers(5, 8))):
            z = 1.95 - row * .30
            for k in range(4): b.box((x + k * .065, -.004, z + r.normal(0, .008)), (.016, .014, .20 + r.normal(0, .015)), 1, 0)
            q = b.box((0, 0, 0), (.30, .015, .016), 1); M_ = Matrix.Translation((x + .10, -.005, z)) @ Matrix.Rotation(-.55, 4, "Y")
            for p in q: p.co = M_ @ p.co
            x += .52
    return b.mesh("tally", [mat("stone_warm"), mat("char")])


def seedling():
    b = Build(3); b.tube([(0, 0, -.02), (.01, 0, .10), (0, .01, .22)], [.008, .007, .004], 0, 7)
    for i, (z, a, L) in enumerate(((.10, .3, .10), (.13, 3.4, .11), (.18, 1.7, .10), (.20, 4.9, .10), (.22, .9, .075), (.225, 3.9, .07))):
        c, s = math.cos(a), math.sin(a); q = lambda u, v, w: (c * u - s * v, s * u + c * v, z + w); b.poly([q(0, 0, 0), q(L * .45, L * .27, L * .35), q(L, 0, L * .30), q(L * .45, -L * .27, L * .35), q(L * .45, 0, L * .27)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], 1, True)
    return b.mesh("seedling", [mat("leaf"), mat("leaf_warm")])


def soil():
    b = Build(5); r = b.rng; b.ico((0, 0, -.03), .34, 0, 5, (1.1, 1, .28), .16, 7)
    for i in range(130): a = r.uniform(0, 6.283); d = .5 * math.sqrt(r.random()); b.ico((math.cos(a) * d, math.sin(a) * d, max(0, .065 - .22 * d)), r.uniform(.008, .024), 0, 1, (1, 1, .8), .3, seed=i)
    return b.mesh("soil", [mat("#3a2817")])


def sailboat(seed=0):
    b = Build(seed); n = 13; L = []
    for i in range(n):
        t = i / (n - 1) * 2 - 1; w = .85 * (1 - abs(t) ** 2.6); z = .55 * abs(t) ** 2.4; L.append([(t * 3.6, -w, .75 + z), (t * 3.4, -w * .72, .1 + z), (t * 3.2, 0, z - .12), (t * 3.4, w * .72, .1 + z), (t * 3.6, w, .75 + z)])
    b.poly([p for s in L for p in s], [(i * 5 + j, i * 5 + j + 1, i * 5 + j + 6, i * 5 + j + 5) for i in range(n - 1) for j in range(4)], 0, True); b.box((0, 0, .5), (4.6, 1.2, .06), 1); b.tube([(.2, 0, .3), (.2, 0, 5.2)], [.08, .05], 1, 8); b.tube([(.2, -1.75, 4.6), (.2, 1.75, 4.6)], [.045] * 2, 1, 6)
    m = 9; P = [(.2 + .55 * math.sin(math.pi * v / (m - 1)) * math.sin(math.pi * (u + .6) / (m + .2)), (u / (m - 1) - .5) * (3.3 - .5 * v / (m - 1)), 4.55 - 3.3 * v / (m - 1)) for v in range(m) for u in range(m)]
    b.poly(P, [(v * m + u, v * m + u + 1, (v + 1) * m + u + 1, (v + 1) * m + u) for v in range(m - 1) for u in range(m - 1)], 2, True); return b.mesh("sailboat", [mat("timber"), mat("timber_dark"), mat(["cloth", "#b5532f", "#d9a566"][seed % 3])])


def raft():
    b = Build(2); r = b.rng
    for i in range(9): y = (i - 4) * .27; q = r.uniform(1.9, 2.15); b.tube([(-q, y, .12), (q, y, .12)], [.135, .125], 0, 9)
    for x in (-1.3, 0, 1.3): b.tube([(x, -1.2, .27), (x, 1.2, .27)], [.05] * 2, 1, 6)
    return b.mesh("raft", [mat("bark_pale"), mat("rope")])


def blade():
    b = Build(1); b.poly([(-.035, 0, 0), (0, -.008, 0), (.035, 0, 0), (0, .008, 0), (-.03, 0, .62), (0, -.007, .62), (.03, 0, .62), (0, .007, .62), (0, 0, .80)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 8), (5, 6, 8), (6, 7, 8), (7, 4, 8)], 0); b.box((0, 0, -.01), (.16, .035, .03), 1); b.tube([(0, 0, -.16), (0, 0, 0)], [.018, .018], 1, 8); return b.mesh("blade", [glow("hotiron", "ff6a1a", 2.2), mat("timber_dark")])


def anvil():
    b = Build(1); b.tube([(0, 0, -.1), (0, 0, .55)], [.30, .27], 0, 14); b.box((0, 0, .66), (.62, .26, .22), 1); return b.mesh("anvil", [mat("bark"), mat("#4a4a4e")])
