"""V2 materials. Everything that moves uses its rest coordinates, so texture never swims. Air is part of every material: distance fades into haze."""
import bpy
from ..cover.kit import N, lin, rgba, AIR, fresh as kit_fresh

_m = {}


def fresh(): _m.clear(); kit_fresh()


def pbr(q, col, rough=.8, nor=None, **k):
    I = {"Base Color": col, "Roughness": rough, "Specular IOR Level": k.get("spec", .35), "Metallic": k.get("metal", 0.0)}
    if nor is not None: I["Normal"] = nor
    if "sss" in k: I |= {"Subsurface Weight": k["sss"], "Subsurface Radius": k.get("rad", (.010, .004, .002)), "Subsurface Scale": 1.0}
    if "sheen" in k: I |= {"Sheen Weight": k["sheen"], "Sheen Roughness": .6}
    if "emit" in k: I |= {"Emission Color": k["emit"], "Emission Strength": k.get("es", 1.0)}
    return q.surface(q.n("ShaderNodeBsdfPrincipled", I).outputs[0])


def dark(h, f): return tuple(min(1, x * f) for x in lin(h)) + (1,)


def mat(key):
    """'kind:hex' for body parts: skin, cloth, wool, leather, hair, eye."""
    if key in _m: return _m[key]
    kind, _, hx = key.partition(":"); q = N(key); R = q.attr("rest").outputs["Vector"]
    if kind == "skin":
        t = q.attr("tint").outputs["Color"]; sp = q.n("ShaderNodeSeparateColor", {0: t}); a = q.noise(38, 5, .6, R); b = q.noise(420, 3, .6, R); c = q.mix(q.ramp(a, .3, .7), dark(hx, .84), dark(hx, 1.10)); c = q.mix(q.math("MULTIPLY", sp.outputs[0], .55), c, tuple(x * y for x, y in zip(dark(hx, 1.0), (1.0, .62, .56, 1)))); c = q.mix(sp.outputs[1], c, dark(hx, .30)); c = q.mix(q.math("MULTIPLY", q.ramp(b, .50, .78), .16), c, dark(hx, .55)); pores = q.n("ShaderNodeTexVoronoi", {"Vector": R, "Scale": 900}).outputs[0]
        h = q.math("ADD", q.math("MULTIPLY", pores, .35), q.math("MULTIPLY", q.noise(160, 4, .6, R), .8)); m = pbr(q, c, q.ramp(a, .3, .7, .46, .62), q.bump(h, .28, .0012), spec=.42, sss=.16)
    elif kind in ("cloth", "wool"):
        sp = q.n("ShaderNodeSeparateXYZ", {0: R}); s = 3600 if kind == "cloth" else 1300; wob = q.math("MULTIPLY", q.noise(30, 3, .5, R), 5.0); th = q.math("ADD", sp.outputs[0], sp.outputs[1]); wv = q.math("ADD", q.math("SINE", q.math("ADD", q.math("MULTIPLY", th, s * 1.0), wob)), q.math("SINE", q.math("ADD", q.math("MULTIPLY", sp.outputs[2], s * 1.15), wob)))
        big = q.noise(5, 5, .6, R); mid = q.noise(45, 5, .65, R); c = q.mix(q.ramp(big, .3, .7), dark(hx, .70), dark(hx, 1.16)); c = q.mix(q.ramp(mid, .45, .8, 0, .45), c, dark(hx, .55)); c = q.mix(q.ramp(wv, -1.4, 1.6, .10, 0), c, dark(hx, .45)); dirt = q.math("MULTIPLY", q.attr("dirt").outputs["Fac"], q.ramp(q.noise(14, 6, .65, R), .35, .65, .25, 1)); c = q.mix(dirt, c, dark("5b4630", .8))
        m = pbr(q, c, .93, q.bump(q.math("ADD", q.math("MULTIPLY", wv, .035), q.math("MULTIPLY", q.noise(24, 5, .6, R), 2.2)), .55, .0016 if kind == "cloth" else .003), spec=.15, sheen=.25)
    elif kind == "leather": a = q.noise(26, 6, .65, R); m = pbr(q, q.mix(q.ramp(a, .3, .72), dark(hx, .55), dark(hx, 1.3)), q.ramp(a, .3, .7, .48, .75), q.bump(q.noise(130, 5, .65, R), .5, .002), spec=.4)
    elif kind == "hair":
        i = q.n("ShaderNodeHairInfo"); c = q.mix(i.outputs["Random"], dark(hx, .65), dark(hx, 1.7)); c = q.mix(q.ramp(i.outputs["Intercept"], .55, 1, 0, .5), c, dark(hx, 2.4)); m = pbr(q, c, .42, spec=.55)
    elif kind == "eye":
        u = q.n("ShaderNodeSeparateXYZ", {0: R}); r = q.math("SQRT", q.math("ADD", q.math("POWER", u.outputs[0], 2), q.math("POWER", u.outputs[2], 2))); ang = q.math("ARCTAN2", u.outputs[0], u.outputs[2]); fib = q.noise(7, 3, .6, q.n("ShaderNodeCombineXYZ", {0: q.math("MULTIPLY", ang, 3.0), 1: q.math("MULTIPLY", r, 2.0)}).outputs[0]); ir = q.mix(q.ramp(fib, .3, .7), dark(hx, .45), dark(hx, 2.0)); ir = q.mix(q.ramp(r, .36, .47), ir, dark(hx, .12)); c = q.mix(q.ramp(r, .45, .50), ir, q.mix(q.ramp(r, .6, 1.0), (.62, .57, .52, 1), (.45, .26, .22, 1))); c = q.mix(q.ramp(r, .165, .20), (.004, .004, .004, 1), c); m = pbr(q, c, .06, spec=.7)
    else: a = q.noise(30, 5, .6, R); m = pbr(q, q.mix(q.ramp(a, .3, .7), dark(hx, .6), dark(hx, 1.2)), .8, q.bump(a, .4, .003))
    _m[key] = m; return m
