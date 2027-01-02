"""Places at eye level (metres): ground with real grass, a shore, huts, a field, a workshop, a street of stone houses."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
from ..render import core as C
from ..cover import kit as T, land as G
from ..cover.kit import N, lin, rgba
from . import build as A, props as P, mats
from .body import BI


def begin(): mats.fresh(); T.UNIT[0] = 20.0


def air(col="c9d6e0", near=25, far=900, amount=.85, power=.9): T.AIR.update(on=True, col=col, near=near, far=far, amount=amount, power=power)


class Ground:
    """Field of earth: h(x, y) gives the relief, paint(x, y) the colour. Dense near the camera, coarse far away."""
    def __init__(s, size=60, n=700, px=2048, relief=.05, seed=0, shape=None, paint=None, rough=.95, center=(0, 0)):
        L = G.Land(np.zeros((n, n)), size, px); X, Y = L.xy(n); s.c = center; X, Y = X + center[0], Y + center[1]; H = relief * G.fbm(n, seed + 1, 5, 7, .55) + .012 * G.fbm(n, seed + 2, 60, 4, .6); H = H + (shape(X, Y) if shape else 0); L.H = H; s.L = L; XX, YY = L.xy(px); XX, YY = XX + center[0], YY + center[1]; a, b, c = G.fbm(px, seed + 3, 8, 7, .6), G.fbm(px, seed + 4, 50, 6, .65), G.fbm(px, seed + 5, 220, 4, .7); L.paint = np.clip(paint(XX, YY, a, b, c), .003, .95).astype(np.float32); u = T.UNIT[0]; o = L.build(relief=.0035 / 1.0 * .05 * 20 / u * 1.0, rough=rough); o.location = (*center, 0)
        m = o.data.materials[0].node_tree                                                       # the painting was made for 20 m units: rescale its lookup and grain
        for q in m.nodes:
            if q.type == "TEX_NOISE" and abs(q.inputs["Scale"].default_value - 28) < 1e-3: q.inputs["Scale"].default_value = 28 * u * .6
    def z(s, x, y): return s.L.z(np.asarray(x) - s.c[0], np.asarray(y) - s.c[1])
    def grow(s, name, meshes, pts, scale=(.8, 1.2), seed=0, sink=0.0): r = np.random.default_rng(seed); n = len(pts); return C.Scatter(name, np.c_[pts, s.z(pts[:, 0], pts[:, 1]) - sink], r.integers(0, len(meshes), n), C.asset_collection(name + "_c", meshes), r.uniform(*scale, n), r.uniform(0, 6.28, n))


def sprinkle(n, box, dens, seed=0): r = np.random.default_rng(seed); p = r.uniform((box[0], box[1]), (box[2], box[3]), (n, 2)); return p[r.random(n) < dens(p[:, 0], p[:, 1])]


def forest(g, pts, scale=(.7, 1.15), seed=0, pines=False):
    me = [T.broad(i + 3, c, 3.0) for i, c in enumerate(("4a6228", "5f7433", "3d5522", "55692c"))] + ([T.pine(i, c) for i, c in enumerate(("2f4a2a", "3a5630"))] if pines else []); r = np.random.default_rng(seed); n = len(pts); return C.Scatter("forest", np.c_[pts, g.z(pts[:, 0], pts[:, 1]) - .3], r.integers(0, len(me), n), C.asset_collection("forest_c", me), r.uniform(*scale, n) * 20, r.uniform(0, 6.28, n))


def hills(seed=0, y0=260, y1=2600, top=230, width=4200, col=("4c5c34", "66703f")):
    """Real relief in the distance, wooded, fading into the air."""
    n = 420; L = G.Land(np.zeros((n, n)), width, 1024); X, Y = L.xy(n); YY = Y + width / 2; pk = G.peaks(n, seed + 70, 5, 60000); L.H = G.ss(y0, y1, YY) * top * np.clip(.18 + 1.25 * pk + .55 * G.fbm(n, seed + 75, 5, 6), .05, None) + 6 * G.fbm(n, seed, 20, 5) - 2; a, b = G.fbm(1024, seed + 1, 20, 6, .6), G.fbm(1024, seed + 2, 90, 4, .7); L.paint = np.clip(G.mixc(lin(col[0]), lin(col[1]), G.ss(-.3, .3, a)) * (1 + .7 * b)[..., None], .004, 1); o = L.build(relief=.2, cliff=("5a5040", "9a8e74")); o.location = (0, width / 2, 0); return o


def prop(me, x=0, y=0, z=0, rot=0, s=1.0, name="prop"): o = C.obj(me, name, (x, y, z)); o.rotation_euler = (0, 0, rot); o.scale = (s, s, s); return o


def held(o, p, sd, rot=None, along=0.0):
    """Keeps a tool in the fist: local z of the tool runs through the hand, local -y points where the knuckles point."""
    i = BI["ha" + sd]; M = p.T[i][:, :3]; J = p.J; q = -1 if sd == "R" else 1; d = M @ ((J["ha" + sd] - J["fa" + sd]) / np.linalg.norm(J["ha" + sd] - J["fa" + sd])); k = M @ np.array([0, -1.0, 0]); k = k - d * (k @ d); k /= np.linalg.norm(k); z = k; y = -d; x = np.cross(y, z); R = np.stack([x, y, z], 1)
    if rot is not None: R = R @ rot
    c = M @ p.palm[sd] + p.T[i][:, 3] + R[:, 2] * along; m = Matrix.Identity(4)
    for a in range(3):
        for b in range(3): m[a][b] = float(R[a, b])
        m[a][3] = float(c[a])
    o.matrix_world = m; return o


def earth(kind):
    """Paint functions."""
    c = {k: lin(v) for k, v in dict(grass="68773a", dry="9a8f58", dirt="86704f", dark="5f4c35", sand="d8c49c", wet="8d7a5c", stone="b3a68a", joint="6d6049").items()}
    def dirt(x, y, a, b, q): return G.mixc(c["dirt"], c["dark"], G.ss(-.2, .5, a + .5 * b)) * (1 + .55 * q)[..., None]
    def meadow(x, y, a, b, q): return G.mixc(G.mixc(c["grass"], c["dry"], G.ss(-.3, .3, a)), c["dirt"], G.ss(.15, .5, b)) * (1 + .5 * q)[..., None]
    def sand(x, y, a, b, q): return c["sand"] * (1 + .28 * a + .16 * b + .22 * q)[..., None]
    def paving(x, y, a, b, q):
        w = .62; r = np.floor(y / w); u = x + (r % 2) * .35 + .12 * np.sin(r * 7.1); k = np.floor(u / .70); e = np.minimum(np.minimum((u / .70) % 1, 1 - (u / .70) % 1) * .70, np.minimum((y / w) % 1, 1 - (y / w) % 1) * w) + .028 * b; h = np.sin(k * 127.1 + r * 311.7) * 43758.5; h = h - np.floor(h); return G.mixc(c["joint"], c["stone"] * (.72 + .5 * h + .25 * a + .3 * q)[..., None], G.ss(.012, .035, e))
    return dict(dirt=dirt, meadow=meadow, sand=sand, paving=paving)[kind]


def water(x0, x1, y0, y1, ground, z=0.0):
    """Shallow sea at the beach: swell, clear water over sand, and a moving foam line."""
    n = 420; X, Y = np.meshgrid(np.linspace(x0, x1, n), np.linspace(y0, y1, n)); me = bpy.data.meshes.new("water"); i = np.arange(n * n).reshape(n, n); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); me.vertices.add(n * n); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); h = ground.z(X.ravel(), Y.ravel()).reshape(n, n); me.update(); d = me.attributes.new("deep", "FLOAT", "POINT"); q = N("water"); O = q.n("ShaderNodeNewGeometry").outputs["Position"]; tv = q.n("ShaderNodeValue"); mv = q.n("ShaderNodeVectorMath", {0: O, 1: q.n("ShaderNodeCombineXYZ", {0: q.math("MULTIPLY", tv.outputs[0], .12), 1: q.math("MULTIPLY", tv.outputs[0], .22), 2: q.math("MULTIPLY", tv.outputs[0], .15)}).outputs[0]}, operation="ADD").outputs[0]; dp = q.attr("deep").outputs["Fac"]
    w1, w2 = q.noise(.8, 5, .6, mv, .5), q.noise(4.5, 4, .6, mv, .7); nor = q.n("ShaderNodeBump", {"Height": q.math("ADD", w1, q.math("MULTIPLY", w2, .22)), "Strength": .8, "Distance": .22}).outputs[0]; fo = q.math("MULTIPLY", q.ramp(dp, .015, .16, 1, 0), q.ramp(q.noise(2.6, 6, .72, mv, 1.4), .40, .58)); fo = q.math("MAXIMUM", fo, q.ramp(dp, .0, .035, 1, 0)); c = q.mix(q.ramp(dp, .1, 2.2), rgba("3a8f92"), rgba("0c4157")); b = q.n("ShaderNodeBsdfPrincipled", {"Base Color": q.mix(fo, c, (.86, .90, .90, 1)), "Roughness": q.ramp(fo, 0, 1, .07, .7), "Normal": nor, "IOR": 1.33}); t = q.n("ShaderNodeBsdfTransparent", {0: (.80, .95, .93, 1)}); x = q.n("ShaderNodeMixShader", {0: q.math("MAXIMUM", q.ramp(dp, 0, 1.3, .25, 1), fo), 1: t.outputs[0], 2: b.outputs[0]}); me.materials.append(q.surface(x.outputs[0])); C.obj(me, "water")
    def go(t):
        s = .035 * math.sin(t * .9) + .02 * math.sin(t * 1.7 + 1); u = Y * .9 + X * .15; dd = np.clip(z - h, 0, 3); Z = z + s * np.clip(1 - dd, .2, 1) + .05 * np.clip(dd, 0, 1) * np.sin(u * 1.1 + t * 1.5 + .8 * np.sin(X * .2)) + .03 * np.sin(u * 2.3 + t * 2.1 + X * .5); me.vertices.foreach_set("co", np.stack([X, Y, Z], -1).astype(np.float32).ravel()); d.data.foreach_set("value", (Z - h).astype(np.float32).ravel()); me.update(); tv.outputs[0].default_value = t
    go(0); return go


def hut(seed, x, y, rot, g): return prop(A.hut(seed, 14), x, y, float(g.z(x, y)[0]) - .02, rot, 20, "hut")
