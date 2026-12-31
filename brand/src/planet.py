"""Miniature planet for the channel banner. One real 3D scene, rendered by code.

python -m brand.src.planet OUT.png [--scale .5 --spp 32]
"""
import argparse, math, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from worldlab.render import assets as A, core as C
from worldlab.render.core import hexc

R, D = 10.0, 17.0                                                     # planet radius, camera distance
LIMB = math.acos(R / D)                                              # angle from the camera axis to the visible edge


def nz(p, f, o=4, s=0.0): return sum(noise.noise(Vector(p) * f * 2 ** k + Vector((s, 3.1 * k, 7.7))) * .5 ** k for k in range(o))
def dirn(a, t): return Vector((math.sin(t) * math.sin(a), -math.cos(t), math.sin(t) * math.cos(a)))
def smooth(x, a, b): x = max(0, min(1, (x - a) / (b - a))); return x * x * (3 - 2 * x)
ISLE, FUT = dirn(-.02, LIMB - .27), dirn(.37, LIMB - .13)


def lift(d):
    """Land value and height: a continent on each side, open sea with one island in the middle."""
    a = math.atan2(d.x, d.z); h = nz(d, 2.6, 5, 4.2) * .55 - .16 + .42 * smooth(abs(a + .03), .13, .36) + .5 * (1 - smooth((d - ISLE).length, .03, .12)); m = max(0, nz(d, 5.0, 4, 9.0) + .1)
    return h, max(0, min(h * 1.3, .10)) + min(.62, max(0, h - .16) * m * 3.0) * smooth((d - FUT).length, .10, .22) * smooth((d - ISLE).length, .14, .25)


def terrain():
    na, nt = 700, 440; A_, T_ = np.linspace(-.80, .80, na), np.linspace(.20, LIMB + .30, nt); v = np.empty((nt * na, 3)); col = np.ones((nt * na, 4), np.float32); L = lambda h: np.array(hexc(h)[:3]); sand, grass, dry, rock, snow = map(L, ("a88a58", "3a6a33", "6f7a3a", "6f6a66", "e9eef4"))
    for j, t in enumerate(T_):
        for i, a in enumerate(A_):
            d = dirn(a, t); h, z = lift(d); k = j * na + i; q = nz(d, 14, 2, 1); v[k] = d * (R + (z if h > 0 else max(h, -.3) * .5) + (q * .03 if h > .05 else 0)); g = grass + (dry - grass) * smooth(nz(d, 5, 3, 2), -.05, .4); c = sand if h < .016 else g * (1 - .35 * q) if z + q * .07 < .27 else rock * (1 + .3 * q) if z + q * .05 < .47 else snow; col[k, :3] = np.clip(c, 0, 1)
    f = np.arange(nt * na).reshape(nt, na); f = np.stack([f[:-1, :-1], f[1:, :-1], f[1:, 1:], f[:-1, 1:]], -1).reshape(-1, 4); me = bpy.data.meshes.new("land"); me.from_pydata(v.tolist(), [], f.tolist())
    a = me.attributes.new("col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", col.ravel()); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.update()
    m = C.M("land"); me.materials.append(m.done(m.bsdf(m.attr("col").outputs["Color"], .95, m.bump(m.noise(9, 4), .3, .03)))); C.obj(me, "land")
    b = C.Build(2); b.ico((0, 0, 0), R - .01, 0, 7); m = C.M("ocean"); C.obj(b.mesh("ocean", [m.done(m.bsdf(m.mix(m.ramp(m.noise(.7, 3), .35, .65), hexc("052038"), hexc("0b5272")), .20, m.bump(m.noise(7, 3), .30, .03), spec=.5))]), "ocean")


def shell(r, col, s, p):                                             # atmosphere: bright only at the limb
    b = C.Build(3); b.ico((0, 0, 0), r, 0, 6); m = C.M("air"); f = m.n("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]; k = m.math("POWER", m.math("SUBTRACT", 1, f), p); em = m.n("ShaderNodeEmission", {"Color": hexc(col), "Strength": s}).outputs[0]
    lim = m.math("MULTIPLY", k, 1.0, True); o = C.obj(b.mesh("air", [m.done(m.n("ShaderNodeMixShader", {0: lim, 1: m.n("ShaderNodeBsdfTransparent").outputs[0], 2: em}).outputs[0], False)]), "air"); o.visible_shadow = False


def tower(seed):
    b = C.Build(seed); r = b.rng; h = r.uniform(1.6, 3.4); w = r.uniform(.30, .42)
    b.tube([(0, 0, 0), (0, 0, h * .55), (0, 0, h * .93), (0, 0, h)], [w * .62, w * .5, w * .30, .02], 0, 6 if seed % 2 else 20, seed % 2 == 0)
    for z in np.arange(.25, h * .9, .22): q = np.interp(z, [0, h * .55, h * .93], [w * .62, w * .5, w * .30]) + .012; b.tube([(0, 0, z), (0, 0, z + .035)], [q, q], 1, 6 if seed % 2 else 20, False)
    b.tube([(0, 0, h), (0, 0, h + .5)], [.02, .008], 2, 6); return b.mesh("tower", [A.mat("#c9d8e6"), C.glow("cyan", "35d6e8", 2.6), C.glow("gold", "ffbf5a", 5)])


def cloud(seed):
    b = C.Build(seed); r = b.rng
    for i in range(16): x = r.uniform(-1, 1); b.ico((x, r.uniform(-.35, .35), .10 * r.random()), r.uniform(.18, .34) * (1.15 - .6 * abs(x)), 0, 3)
    m = C.M("cloud"); return b.mesh("cloud", [m.done(m.bsdf(hexc("f4f7ff"), 1.0))])


def scene(w, h, spp):
    s = C.reset(w, h, spp, exposure=.15); s.render.film_transparent = True; s.render.image_settings.color_mode = "RGBA"; C.Haze.density = 0; s.cycles.max_bounces = 4
    C.sky(24, 205, .30, 0, (1, .8, .56), 1.0, hexc("1c3d78"), hexc("3f86c6"))
    top = dirn(0, LIMB)                                              # local "up" at the horizon
    for v, e, c in ((Vector((-.75, -.25, .62)), 5.2, (1, .74, .48)), (Vector((.8, .55, .75)), 3.2, (.30, .62, 1)), (Vector((.1, -.6, .9)), .7, (.55, .75, 1))):
        d = bpy.data.lights.new("sun", "SUN"); d.energy, d.color, d.angle = e, c, .03; o = C.obj(d, "sun"); o.rotation_euler = v.normalized().to_track_quat("Z", "Y").to_euler()
    terrain(); shell(R * 1.012, "49b8ff", .8, 6.0)
    win = C.glow("win", "ffb45e", 5.0); houses = [A.house(k, i) for k in (1, 2, 3) for i in range(4)]
    for me in houses:
        for i, m in enumerate(me.materials):
            if m.name.startswith("window"): me.materials[i] = win
    trees = [A.mini_tree(i) for i in range(9)]; tw = [tower(i) for i in range(6)]; clouds = [cloud(i) for i in range(4)]; r = np.random.default_rng(8); n = 0
    # towns: (angle, distance before the horizon, radius, future?)
    towns = [(-.40, .10, .085, 0), (-.29, .22, .075, 0), (-.47, .33, .09, 0), (-.02, .27, .05, 0), (.33, .09, .10, 1), (.44, .22, .10, 1), (.27, .30, .07, 0), (.42, .43, .09, 0), (-.30, .45, .08, 0)]; towns = [(dirn(a, LIMB - b), q, f) for a, b, q, f in towns]; used = []
    def put(me, d, s, z):
        nonlocal n; o = C.obj(me, "i"); o.matrix_world = Matrix.Translation(d * (R + z - .015)) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(r.uniform(0, 6.28), 4, "Z") @ Matrix.Scale(s, 4); n += 1
    def free(d, gap):
        if any((d - e).length < gap + g for e, g in used): return False
        used.append((d, gap)); return True
    for c, rad, f in towns:
        for i in range(700):
            k = math.sqrt(r.random()); d = (c + Vector(r.normal(0, 1, 3)).cross(c).normalized() * rad * k).normalized(); h, z = lift(d)
            if h < .03 or z > .20: continue
            if f and k < .8:
                if free(d, .0092): put(tw[int(r.integers(6))], d, r.uniform(.10, .25) * (1.5 - 1.0 * k), z)
            elif free(d, .0072): put(houses[int(r.integers(12))], d, r.uniform(.115, .15), z)
    for _ in range(26000):
        d = dirn(r.uniform(-.75, .75), r.uniform(.3, LIMB + .12)); h, z = lift(d)
        if h < .03 or z > .6 or nz(d, 7, 3, 6) < -.06 or any((d - c).length < q * .98 for c, q, _ in towns): continue
        put(trees[n % 9], d, r.uniform(.10, .19), z)
    for a, b, s_ in ((-.24, .36, .17), (.17, .36, .15), (-.36, .40, .24), (.07, .44, .22), (.36, .36, .22)): put(clouds[n % 4], dirn(a, LIMB - b), s_, .75)
    print("instances", n)
    d = bpy.data.cameras.new("c"); o = C.obj(d, "c"); bpy.context.scene.camera = o; p = Vector((0, -D, 0)); o.location = p
    v = Vector((0, math.cos(ang := math.asin(R / D)), math.sin(ang))); o.rotation_euler = v.to_track_quat("-Z", "Y").to_euler(); d.lens = 56; d.sensor_width = 36; d.shift_y = .030; d.clip_end = 500   # horizon at y = 797 of 1440


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("out"); a.add_argument("--scale", type=float, default=1); a.add_argument("--spp", type=int, default=64); a = a.parse_args()
    scene(int(2560 * a.scale), int(1440 * a.scale), a.spp); bpy.context.scene.render.filepath = a.out; bpy.ops.render.render(write_still=True)
