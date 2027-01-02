"""Cover engine, part 1: realistic miniature building blocks (separate from the figures and props of the videos).
Everything is modelled in code. One unit is about twelve metres; a town house is .35 units wide."""
import math
import bpy, bmesh
import numpy as np
from mathutils import Vector, noise
from ..render import core as C

lin = lambda h: np.array([(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))])
rgba = lambda h: (*lin(h), 1)
_m = {}


AIR = dict(on=False, col="c3d2de", near=100.0, far=4000.0, amount=.8, low=None, power=1.0); UNIT = [1.0]          # haze of the scene; scene units per cover unit (20 m)


def fresh(): _m.clear(); AIR.update(on=False, low=None, power=1.0); UNIT[0] = 1.0


class N:
    """Small node helper: every material gets dirt, edge wear and a colour that varies from instance to instance."""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new("ShaderNodeOutputMaterial")
    def n(s, k, inp=None, **a):
        q = s.t.nodes.new(k)
        for i, v in a.items(): setattr(q, i, v)
        for i, v in (inp or {}).items():
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, q.inputs[i])
            else: q.inputs[i].default_value = v
        return q
    def pos(s):
        p = s.n("ShaderNodeNewGeometry").outputs["Position"]; return p if UNIT[0] == 1 else s.n("ShaderNodeVectorMath", {0: p, 1: (1 / UNIT[0],) * 3}, operation="MULTIPLY").outputs[0]
    def surface(s, sh):
        """Connects the shader; distance fades into haze for camera rays when the scene has air."""
        if AIR["on"]:
            s.m.cycles.emission_sampling = "NONE"                                                 # haze is no lamp: otherwise every leaf becomes a light source
            d = s.n("ShaderNodeCameraData").outputs["View Distance"]; f = s.math("SUBTRACT", 1, s.math("EXPONENT", s.math("MULTIPLY", s.math("MAXIMUM", s.math("SUBTRACT", d, AIR["near"]), 0), -1.0 / AIR["far"]))); f = s.math("MULTIPLY", f, AIR["amount"])
            if AIR["low"]: f = s.math("MULTIPLY", f, s.ramp(s.n("ShaderNodeSeparateXYZ", {0: s.n("ShaderNodeNewGeometry").outputs["Position"]}).outputs[2], AIR["low"][0], AIR["low"][1], 1.0, .4))
            f = s.math("MULTIPLY", f, s.n("ShaderNodeLightPath").outputs["Is Camera Ray"]); e = s.n("ShaderNodeEmission", {0: rgba(AIR["col"]), 1: AIR["power"]}); sh = s.n("ShaderNodeMixShader", {0: f, 1: sh, 2: e.outputs[0]}).outputs[0]
        s.t.links.new(sh, s.out.inputs[0]); return s.m
    def math(s, op, a, b=0.0, c=None, clamp=False):
        q = s.n("ShaderNodeMath", {0: a, 1: b} | ({2: c} if c is not None else {}), operation=op); q.use_clamp = clamp; return q.outputs[0]
    def mix(s, f, a, b, kind="MIX"):
        q = s.n("ShaderNodeMix", data_type="RGBA", blend_type=kind); I = [i for i in q.inputs if i.enabled]
        for i, v in zip(I, (f, a, b)):
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
            else: i.default_value = v
        return next(o for o in q.outputs if o.enabled)
    def noise(s, scale, det=4, rough=.55, vec=None, dist=0.0):
        vec = vec or s.pos(); return s.n("ShaderNodeTexNoise", {"Vector": vec, "Scale": scale, "Detail": det, "Roughness": rough, "Distortion": dist}).outputs[0]
    def ramp(s, f, a, b, lo=0.0, hi=1.0): return s.n("ShaderNodeMapRange", {0: f, 1: a, 2: b, 3: lo, 4: hi}, clamp=True).outputs[0]
    def rand(s): return s.n("ShaderNodeObjectInfo").outputs["Random"]
    def attr(s, k, kind="GEOMETRY"): return s.n("ShaderNodeAttribute", attribute_name=k, attribute_type=kind)
    def bump(s, h, st=.4, d=.02): return s.n("ShaderNodeBump", {"Height": h, "Strength": st, "Distance": d * UNIT[0]}).outputs[0]
    def done(s, col, rough=.8, nor=None, metal=0.0, emit=None, es=0.0, spec=.4, sss=0.0):
        b = s.n("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": rough, "Metallic": metal, "Specular IOR Level": spec} | ({"Normal": nor} if nor else {}) | ({"Emission Color": emit, "Emission Strength": es} if emit is not None else {}) | ({"Subsurface Weight": sss, "Subsurface Radius": (.03, .03, .01)} if sss else {})); return s.surface(b.outputs[0])


def mat(k):
    """k: 'kind:hex' -> material"""
    if k in _m: return _m[k]
    kind, _, hx = k.partition(":"); q = N(k); P = q.pos(); col = rgba(hx) if hx else (1, 1, 1, 1); r = q.rand()
    dark = lambda c, f: tuple(x * f for x in c[:3]) + (1,)
    if kind == "roof":                                                  # clay or slate, weathered, no two alike
        c = q.mix(q.ramp(r, 0, 1), dark(col, .62), tuple(min(1, x * 1.45) for x in col[:3]) + (1,)); c = q.mix(q.ramp(q.noise(9, 5), .45, .75, 0, .55), c, dark(col, .32)); c = q.mix(q.ramp(q.noise(30, 4), .55, .8, 0, .22), c, rgba("b9ab92")); m = q.done(c, .78, q.bump(q.noise(120, 3), .5, .006))
    elif kind == "wall":
        c = q.mix(q.ramp(q.math("FRACT", q.math("MULTIPLY", r, 7.3)), 0, 1), dark(col, .72), col); c = q.mix(q.ramp(q.noise(6, 6, .65), .48, .78, 0, .5), c, dark(col, .42)); m = q.done(c, .9, q.bump(q.noise(60, 4), .35, .006))
    elif kind == "stone":
        v = q.n("ShaderNodeTexVoronoi", {"Vector": P, "Scale": 62}, feature="DISTANCE_TO_EDGE").outputs[0]; e = q.ramp(v, 0, .10); c = q.mix(q.ramp(q.noise(5, 6), .3, .7), dark(col, .6), col); c = q.mix(e, dark(col, .62), c); c = q.mix(q.ramp(q.noise(2.2, 5), .5, .8, 0, .5), c, dark(col, .4)); m = q.done(c, .88, q.bump(e, .4, .006))
    elif kind == "window": m = q.done(rgba("14181d"), .25, emit=rgba("ffb455"), es=q.math("MULTIPLY", q.math("GREATER_THAN", q.math("FRACT", q.math("MULTIPLY", r, 31.7)), .35), q.attr("lit", "INSTANCER").outputs["Fac"]), spec=.6)
    elif kind == "leaf":
        c = q.mix(r, dark(col, .55), tuple(min(1, x * 1.5) for x in col[:3]) + (1,)); c = q.mix(q.ramp(q.noise(3, 3), .35, .7), c, q.mix(.5, c, rgba("8a8f3a"))); b = q.n("ShaderNodeBsdfDiffuse", {"Color": c}); t = q.n("ShaderNodeBsdfTranslucent", {"Color": q.mix(.5, c, rgba("b6c24a"))}); x = q.n("ShaderNodeMixShader", {0: .32, 1: b.outputs[0], 2: t.outputs[0]}); m = q.surface(x.outputs[0])
    elif kind == "clay": h = q.n("ShaderNodeSeparateXYZ", {0: q.n("ShaderNodeTexCoord").outputs["Object"]}).outputs[2]; l = q.math("SINE", q.math("ADD", q.math("MULTIPLY", h, 520.0), q.math("MULTIPLY", q.noise(4 * UNIT[0], 3), 6.0))); c = q.mix(q.ramp(q.noise(7 * UNIT[0], 5, .6), .3, .7), dark(col, .62), dark(col, 1.25)); m = q.done(c, .72, q.bump(q.math("ADD", q.math("MULTIPLY", l, .5), q.noise(60 * UNIT[0], 4)), .35, .0015 / UNIT[0]), spec=.3)
    elif kind == "straw": c = q.mix(r, dark(col, .62), dark(col, 1.22)); c = q.mix(q.ramp(q.noise(2.5, 5, .6), .35, .7), c, dark(col, .62)); c = q.mix(q.ramp(q.noise(60, 3), .4, .75, 0, .5), c, dark(col, .5)); b = q.n("ShaderNodeBsdfDiffuse", {"Color": c}); t = q.n("ShaderNodeBsdfTranslucent", {"Color": c}); m = q.surface(q.n("ShaderNodeMixShader", {0: .22, 1: b.outputs[0], 2: t.outputs[0]}).outputs[0])
    elif kind == "gold": m = q.done(q.mix(q.noise(40, 3), dark(col, .6), col), .55, q.bump(q.noise(90, 3), .6, .01), sss=.0)
    elif kind == "metal": m = q.done(col, .3, metal=1.0)
    elif kind == "glow": m = q.done((0, 0, 0, 1), emit=col, es=float(6))
    elif kind == "rock":
        h = q.noise(1.6, 9, .62, dist=.4); w = q.n("ShaderNodeSeparateXYZ", {0: P}).outputs[2]; st = q.noise(1.0, 6, .6, vec=q.n("ShaderNodeCombineXYZ", {0: 0.0, 1: 0.0, 2: q.math("ADD", q.math("MULTIPLY", w, 5.0), q.math("MULTIPLY", h, 2.2))}).outputs[0]); c = q.mix(q.ramp(st, .35, .65), dark(col, .38), col); c = q.mix(q.ramp(h, .45, .7, 0, .5), c, dark(col, .25)); m = q.done(c, .92, q.bump(q.math("ADD", h, q.math("MULTIPLY", st, .6)), .9, .16))
    elif kind in ("wood", "bark", "cutwood") and UNIT[0] > 1:
        O = q.n("ShaderNodeTexCoord").outputs["Object"]; sp = q.n("ShaderNodeSeparateXYZ", {0: O}); sq = {"wood": (60, 60, 5), "bark": (38, 38, 9), "cutwood": (70, 70, 70)}[kind]; v = q.n("ShaderNodeCombineXYZ", {i: q.math("MULTIPLY", sp.outputs[i], float(sq[i])) for i in range(3)}).outputs[0]; g = q.noise(1.0, 5, .65, v, .6); c = q.mix(q.ramp(g, .30, .68), dark(col, .45), dark(col, 1.3)); m = q.done(c, .78, q.bump(g, .7, (.006 if kind == "bark" else .0016) / UNIT[0] * 1.0), spec=.25)
    else: m = q.done(q.mix(q.ramp(q.noise(20, 4), .3, .75), dark(col, .6), col), .85, q.bump(q.noise(80, 3), .3, .005))
    _m[k] = m; return m


class B:
    """Mesh accumulator with materials by name."""
    def __init__(s, seed=0): s.v, s.f, s.i, s.sm, s.k, s.r = [], [], [], [], [], np.random.default_rng(seed)
    def mi(s, k):
        if k not in s.k: s.k.append(k)
        return s.k.index(k)
    def add(s, V, F, k, smooth=False):
        n = len(s.v); s.v += [tuple(map(float, p)) for p in V]; m = s.mi(k)
        for f in F: s.f.append(tuple(n + j for j in f)); s.i.append(m); s.sm.append(smooth)
    def box(s, c, d, k, rot=0.0, taper=1.0):
        x, y, z = d[0] / 2, d[1] / 2, d[2] / 2; ca, sa = math.cos(rot), math.sin(rot); V = []
        for dz, t in ((-z, 1), (z, taper)):
            for a, b in ((-x, -y), (x, -y), (x, y), (-x, y)): a, b = a * t, b * t; V.append((c[0] + a * ca - b * sa, c[1] + a * sa + b * ca, c[2] + dz))
        s.add(V, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], k)
    def ring(s, P, k, seg=16, c=(0, 0), smooth=True, cap=True):
        """Surface of revolution through (radius, z)."""
        V = [(c[0] + r * math.cos(a * 2 * math.pi / seg), c[1] + r * math.sin(a * 2 * math.pi / seg), z) for r, z in P for a in range(seg)]; F = [(i * seg + a, i * seg + (a + 1) % seg, (i + 1) * seg + (a + 1) % seg, (i + 1) * seg + a) for i in range(len(P) - 1) for a in range(seg)]
        if cap: F += [tuple(range(seg))[::-1], tuple((len(P) - 1) * seg + a for a in range(seg))]
        s.add(V, F, k, smooth)
    def mesh(s, name="m"):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); me.polygons.foreach_set("material_index", s.i); me.polygons.foreach_set("use_smooth", s.sm)
        for k in s.k: me.materials.append(mat(k))
        me.validate(); me.update(); return me


# ------------------------------------------------------------------ architecture
def gable(b, x0, x1, d, z, rise, k, rows=9, ov=.022, y=0.0):
    """Pitched roof along x made of overlapping courses, so the light catches every row of tiles."""
    h = d / 2 + ov
    for sd in (-1, 1):
        for i in range(rows):
            u0, u1 = i / rows, (i + 1) / rows; a, c = h * (1 - u0), h * (1 - u1) - .002; za, zc = z - rise * ov / (d / 2) + (rise * (1 + ov / (d / 2))) * u0, z - rise * ov / (d / 2) + (rise * (1 + ov / (d / 2))) * u1; t = .010
            V = [(x0 - ov, y + sd * a, za), (x1 + ov, y + sd * a, za), (x1 + ov, y + sd * c, zc), (x0 - ov, y + sd * c, zc)]; V += [(p, q, r + t * (1.25 if j < 2 else .35)) for j, (p, q, r) in enumerate(V)]; b.add(V, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7)] if sd < 0 else [(7, 6, 5, 4), (4, 5, 1, 0), (5, 6, 2, 1), (7, 4, 0, 3)], k)
    b.box(((x0 + x1) / 2, y, z + rise + .008), (x1 - x0 + 2 * ov, .022, .016), k)


def windows(b, w, d, z0, fl, fh, r, dens=.8):
    for f in range(fl):
        z = z0 + fh * (f + .55)
        for sd in (-1, 1):
            n = max(1, int(w / .085)); [(b.box((-w / 2 + w * (i + .5) / n, sd * d / 2, z), (.034, .012, .050), "window"), b.box((-w / 2 + w * (i + .5) / n, sd * (d / 2 + .004), z - .030), (.046, .012, .008), "wood:5a4632")) for i in range(n) if r.random() < dens]
            m = max(1, int(d / .10)); [b.box((sd * w / 2, -d / 2 + d * (i + .5) / m, z), (.012, .034, .050), "window") for i in range(m) if r.random() < dens]


def house(seed, pal):
    """pal: dict(roof=[hex], wall=[hex], timber=bool, steep=float)"""
    b = B(seed); r = b.r; w, d = r.uniform(.30, .46), r.uniform(.24, .32); fl = int(r.choice([1, 2, 2, 3, 3], p=[.14, .22, .28, .20, .16])); fh = .105; h = fl * fh + .02; wall = "wall:" + str(r.choice(pal["wall"])); roof = "roof:" + str(r.choice(pal["roof"])); rise = d * pal.get("steep", .62) * r.uniform(.85, 1.15)
    b.box((0, 0, -.25), (w + .012, d + .012, .56), "stone:8d8577"); b.box((0, 0, h / 2 + .01), (w, d, h), wall); b.add([(-w / 2, -d / 2, h), (-w / 2, d / 2, h), (-w / 2, 0, h + rise), (w / 2, -d / 2, h), (w / 2, d / 2, h), (w / 2, 0, h + rise)], [(0, 1, 2)[::-1], (3, 4, 5)], wall)
    windows(b, w, d, .02, fl, fh, r); gable(b, -w / 2, w / 2, d, h, rise, roof)
    if pal.get("timber"):
        for f in range(1, fl + 1): b.box((0, 0, .02 + f * fh), (w + .014, d + .014, .012), "wood:3f2c1c")
        for x in np.linspace(-w / 2, w / 2, 4): [b.box((x, sd * d / 2, h / 2 + .05), (.013, .014, h - .08), "wood:3f2c1c") for sd in (-1, 1)]
    for _ in range(int(r.integers(1, 3))): x, y = r.uniform(-w * .38, w * .38), r.uniform(-d * .22, d * .22); b.box((x, y, h + rise * .8 + .03), (.042, .042, .17), "stone:7a5a48"); b.box((x, y, h + rise * .8 + .12), (.054, .054, .012), "stone:5d4a3d")
    if r.random() < .5 and d > .27:                                                 # dormer
        x = r.uniform(-w * .2, w * .2); b.box((x, -d * .30, h + rise * .42), (.075, .10, .085), wall); b.box((x, -d * .30 - .051, h + rise * .44), (.036, .006, .045), "window"); q = B(1); gable(q, -.055, .055, .085, 0, .045, roof, 3, .012); b.add([(x + p[1], -d * .30 + p[0], h + rise * .42 + .042 + p[2]) for p in q.v], q.f, roof)
    if r.random() < .45:                                                            # wing with its own roof
        w2, d2, h2 = w * .5, d * r.uniform(.55, .85), h * r.choice([.6, .78]); sx = r.choice([-1, 1]) * (w - w2) / 2; b.box((sx, d / 2 + d2 / 2, h2 / 2), (w2, d2, h2 + .02), wall); b.box((sx, d / 2 + d2 / 2, -.25), (w2 + .01, d2 + .01, .5), "stone:8d8577"); q = B(2); gable(q, -d2 / 2 - .06, d2 / 2, w2, 0, w2 * .5, roof, 6); b.add([(sx + p[1], d / 2 + d2 / 2 + p[0], h2 + p[2]) for p in q.v], q.f, roof); b.add([(sx - w2 / 2, d / 2 + d2, h2), (sx + w2 / 2, d / 2 + d2, h2), (sx, d / 2 + d2, h2 + w2 * .5)], [(0, 1, 2)[::-1]], wall)
    return b.mesh("house")


def crown(b, x0, y0, w, d, z, k, t=.05):
    """Battlements around a rectangle."""
    for sx, sy, L, rot in ((0, -1, w, 0), (0, 1, w, 0), (-1, 0, d, 1), (1, 0, d, 1)):
        n = max(3, int(L / .075)); [b.box((x0 + (sx * w / 2 if rot else -L / 2 + L * (i + .5) / n), y0 + (-L / 2 + L * (i + .5) / n if rot else sy * d / 2), z + .03), (t if rot else L / n * .55, L / n * .55 if rot else t, .07), k) for i in range(n)]


def tower(seed, k="stone:a39a88", roof=None, h=1.0, R=.15):
    b = B(seed); b.ring([(R * 1.15, -.4), (R * 1.12, 0), (R, .12), (R * .97, h), (R * 1.16, h + .05), (R * 1.16, h + .13)], k, 20, smooth=False)
    for i in range(10): a = i * .6283; b.box((math.cos(a) * R * 1.10, math.sin(a) * R * 1.10, h + .16), (.05, .06, .07), k, a)
    for i in range(6): a = i * 1.047 + .3; b.box((math.cos(a) * R * .985, math.sin(a) * R * .985, h * (.35 + .1 * (i % 4))), (.02, .028, .075), "window", a)
    if roof: b.ring([(R * 1.22, h + .13), (R * .9, h + .30), (R * .42, h + .62), (.008, h + .98)], roof, 20); b.ring([(.006, h + .95), (.006, h + 1.15)], "metal:d8a83a", 6)
    return b.mesh("tower")


def wall_piece(L=.5, h=.34, k="stone:a39a88"):
    b = B(3); b.box((0, 0, h / 2 - .25), (L * 1.04, .13, h + .5), k); b.box((0, 0, h), (L * 1.04, .17, .03), k); n = 6
    for i in range(n): b.box((-L / 2 + L * (i + .5) / n, .07, h + .05), (L / n * .55, .025, .075), k)
    return b.mesh("wall")


def cathedral(stone="stone:cbbfa6", roof="roof:5d6f7c", gold="metal:e0aa3c"):
    """Twin towers, nave, crossing dome: the one big landmark of a town."""
    b = B(9); r = b.r; b.box((0, 0, .36), (1.9, .62, .72), stone); gable(b, -.95, .95, .62, .72, .42, roof, 14); b.add([(-.95, -.31, .72), (-.95, .31, .72), (-.95, 0, 1.14), (.95, -.31, .72), (.95, .31, .72), (.95, 0, 1.14)], [(2, 1, 0), (3, 4, 5)], stone); b.box((0, 0, -.3), (2.1, 1.1, .6), stone)
    for sd in (-1, 1): b.box((0, sd * .44, .20), (1.75, .28, .40), stone); [b.box((x, sd * .60, .30), (.05, .07, .62), stone, 0, .7) for x in np.linspace(-.85, .85, 9)]; [b.box((x, sd * .312, .56), (.07, .012, .20), "window") for x in np.linspace(-.78, .78, 10)]; [b.box((x, sd * .582, .22), (.06, .012, .16), "window") for x in np.linspace(-.72, .72, 8)]
    b.box((.25, 0, .40), (.56, 1.35, .80), stone); q = B(1); gable(q, -.675, .675, .56, 0, .36, roof, 12); b.add([(.25 + p[1], p[0], .80 + p[2]) for p in q.v], q.f, roof)
    b.ring([(.34, .95), (.34, 1.35), (.38, 1.37), (.38, 1.42), (.34, 1.44), (.33, 1.58), (.27, 1.76), (.16, 1.89), (.06, 1.95), (.06, 2.06), (.0, 2.28)], "roof:4f7f78", 24, (.25, 0)); [b.box((.25 + math.cos(a) * .345, math.sin(a) * .345, 1.16), (.02, .05, .24), "window", a) for a in np.arange(0, 6.28, .5236)]; b.ring([(.02, 2.2), (.02, 2.45)], gold, 8, (.25, 0))
    for sd in (-1, 1):
        x, y = -1.02, sd * .24; b.box((x, y, .70), (.34, .34, 1.9), stone); b.box((x, y, 1.66), (.38, .38, .04), stone); b.ring([(.20, 1.68), (.13, 2.0), (.0, 2.75)], roof, 8, (x, y), False); [b.box((x + dx * .172, y + dy * .172, z), (.012 if dx else .08, .012 if dy else .08, .22), "window") for z in (.75, 1.1, 1.42) for dx, dy in ((-1, 0), (1, 0), (0, 1), (0, -1))]; b.ring([(.012, 2.7), (.012, 2.95)], gold, 6, (x, y))
    b.ring([(.11, 0), (.11, .01)], "window", 20, (0, 0)) if False else None; return b.mesh("cathedral")


# ------------------------------------------------------------------ plants
def leaves(b, c, R, n, k, s=.035):
    r = b.r; p = r.normal(size=(n, 3)); p /= np.linalg.norm(p, axis=1)[:, None]; q = np.array(c) + p * np.array(R) * r.uniform(.82, 1.08, (n, 1)); u = r.normal(size=(n, 3)); u -= (u * p).sum(1)[:, None] * p * .6; u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(p, u); a = s * r.uniform(.6, 1.3, (n, 1)); V = np.stack([q - u * a, q + v * a * .6, q + u * a, q - v * a * .6], 1).reshape(-1, 3); b.add(V, [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)], k)


def broad(seed, col, fine=1):
    b = B(seed); r = b.r; h = r.uniform(.30, .42); b.ring([(.035, -.1), (.022, h * .5), (.014, h)], "wood:4a3626", 7); k = "leaf:" + col
    for i in range(9): a, q = r.uniform(0, 6.28), r.uniform(.02, .15); R = r.uniform(.09, .15); c = (math.cos(a) * q, math.sin(a) * q, h + r.uniform(-.08, .17)); leaves(b, c, (R, R, R * .8), int(420 * fine ** 1.7), k, .019 / fine)
    return b.mesh("broad")


def pine(seed, col):
    b = B(seed); r = b.r; H = r.uniform(.62, .95); b.ring([(.03, -.1), (.008, H)], "wood:3d2c20", 6); k = "leaf:" + col
    for i in range(13):
        u = i / 12; z = .10 + (H - .08) * u; R = (.19 * (1 - u) ** .85 + .012) * r.uniform(.9, 1.1); n = int(34 + 110 * (1 - u)); a = r.uniform(0, 6.28, n); q = R * r.uniform(.45, 1.05, n); d = np.stack([np.cos(a), np.sin(a), np.zeros(n)], 1); P = d * q[:, None]; P[:, 2] = z - q * .42; t = np.stack([-d[:, 1], d[:, 0], np.zeros(n)], 1); s = .020 * r.uniform(.7, 1.3, n)[:, None]; dn = d * .9 + np.array([0, 0, -.45]); V = np.stack([P - dn * s * 1.5, P + t * s * .8, P + dn * s * 1.3, P - t * s * .8], 1).reshape(-1, 3); b.add(V, [(4 * j, 4 * j + 1, 4 * j + 2, 4 * j + 3) for j in range(n)], k)
    return b.mesh("pine")


def sheaf(seed, col="d9a53a"):
    """A patch of standing wheat."""
    b = B(seed); r = b.r; n = 150; p = r.uniform(-.11, .11, (n, 2)); h = r.uniform(.085, .125, n); a = r.uniform(0, 3.14, n); w = .0055; l = r.normal(0, .014, (n, 2)); V = []
    for (x, y), z, q, (lx, ly) in zip(p, h, a, l): dx, dy = math.cos(q) * w, math.sin(q) * w; V += [(x - dx, y - dy, -.02), (x + dx, y + dy, -.02), (x + lx + dx * 1.7, y + ly + dy * 1.7, z), (x + lx - dx * 1.7, y + ly - dy * 1.7, z)]
    b.add(V, [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)], "leaf:" + col); return b.mesh("sheaf")


def bridge(L, h, arches=5, w=.62, k="stone:b3a68e"):
    """Stone viaduct along x, deck at z = 0, arches open below."""
    b = B(4); s = L / arches; m = 14
    for i in range(arches):
        x0 = -L / 2 + i * s; r = s * .40
        for j in range(m):
            a0, a1 = math.pi * j / m, math.pi * (j + 1) / m; p, q = x0 + s / 2 - r * math.cos(a0), x0 + s / 2 - r * math.cos(a1); u, v = -.22 - r + r * math.sin(a0), -.22 - r + r * math.sin(a1)
            V = [(p, -w / 2, u), (q, -w / 2, v), (q, -w / 2, 0), (p, -w / 2, 0), (p, w / 2, u), (q, w / 2, v), (q, w / 2, 0), (p, w / 2, 0)]; b.add(V, [(0, 1, 2, 3), (7, 6, 5, 4), (1, 0, 4, 5), (3, 2, 6, 7)], k)
    for i in range(arches + 1): x = -L / 2 + i * s; b.box((x, 0, -h / 2), (s * .2, w, h), k); b.box((x, 0, -h / 2 - .3), (s * .27, w * 1.3, h - .5), k); b.box((x, 0, -.2), (s * .24, w * 1.12, .05), k)
    b.box((0, 0, .02), (L, w + .06, .05), k); [b.box((0, sd * w / 2, .08), (L, .05, .12), k) for sd in (-1, 1)]; return b.mesh("bridge")
