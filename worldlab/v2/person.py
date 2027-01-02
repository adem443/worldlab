"""People in Blender: meshes from body.py, strands of hair, and a skeleton that is solved for every frame."""
import math
import bpy
import numpy as np
from mathutils import Matrix
from . import body as B
from .body import BI, BONES, rotx, roty, rotz, joints
from .mats import mat
from ..render import core as C

unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v) + 1e-9); mix = lambda a, b, t: a + (b - a) * t; sm = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, (x - a) / (b - a))))


def frame(u, s): u = unit(u); s = np.asarray(s, float); s = unit(s - u * (s @ u)); return np.stack([u, s, np.cross(u, s)], 1)


def strands(P, radius, name, key):
    """P: (n, k, 3) -> hair curves object."""
    n, k = P.shape[:2]; c = bpy.data.hair_curves.new(name); c.add_curves([k] * n); c.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel()) if "position" in c.attributes else c.position_data.foreach_set("vector", P.astype(np.float32).ravel()); a = c.attributes.get("radius") or c.attributes.new("radius", "FLOAT", "POINT"); t = np.linspace(0, 1, k); a.data.foreach_set("value", np.tile(radius * (1 - .75 * t ** 2), n).astype(np.float32)); c.materials.append(mat(key)); return C.obj(c, name)


def hairline(p):
    """Height of the hair border by direction (0 = forehead, pi = nape)."""
    a = np.abs(np.arctan2(p[:, 0], -(p[:, 1] - .01))); return np.interp(a, [0, .45, .85, 1.15, 1.42, 1.62, 1.9, 2.4, 3.15], [.0790, .0800, .0660, .0560, -.004, .016, .010, -.035, -.055])


def grow(w, v, f, info, r):
    """All strands of a head (head coordinates): [(points, radius)]."""
    a = v[f]; ar = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1); c = a.mean(1); nm = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]) / np.maximum(ar[:, None], 1e-12); hi = w.hi; out = []; cc, cr = np.array([0, .020, .040]), np.array([.0735 * info["w"], .094, .076])
    def pick(m, n): p = ar * m; p = p / p.sum(); i = r.choice(len(f), n, p=p); u = r.random((n, 2)); u = np.where(u.sum(1, keepdims=True) > 1, 1 - u, u); return a[i, 0] + (a[i, 1] - a[i, 0]) * u[:, :1] + (a[i, 2] - a[i, 0]) * u[:, 1:], nm[i]
    def out_of_skull(p, e): q = (p - cc) / (cr + e); l = np.linalg.norm(q, axis=-1, keepdims=True); top = p[..., 2:3] > -.02; return np.where((l < 1) & top, cc + q / np.maximum(l, 1e-6) * (cr + e), p)
    edge = c[:, 2] - hairline(c); ear = (np.abs(c[:, 0]) > .0715 * info["w"]) & (c[:, 2] < .028) & (c[:, 2] > -.040) & (np.abs(c[:, 1] - .012) < .024); m = np.clip((edge + .004 * np.sin(c[:, 0] * 400)) / .012, 0, 1) * ~ear; bald = w.old > .55 and not w.f
    if bald: m *= np.clip((np.abs(np.arctan2(c[:, 0], -(c[:, 1] - .01))) - .9) * 2, .06, 1)
    st = w.hair; n = (26000 if hi else 5200); rad = .00034 if hi else .00085; p, d = pick(m, n); K = 9; kind = dict(short=.030, curly=.046, mid=.085, long=.40, tail=0, bun=0).get(st, .04)
    if st in ("tail", "bun"):
        hub = np.array([0, .108, .030 if st == "bun" else .005]); P = []; lift = r.uniform(.002, .0085, (n, 1))
        for i in range(K): t = i / (K - 1); q = p * (1 - t) + hub * t; P.append(out_of_skull(q + d * 0, .003 + lift * math.sin(math.pi * min(1, t * 1.05)) ** .5 + .004 * t))
        out.append((np.stack(P, 1), rad)); nb = n // 4
        if st == "bun":
            a1, b1 = r.uniform(0, 6.28, nb), r.uniform(-1, 1, nb); R = .030 * r.uniform(.72, 1.05, nb); tt = np.linspace(0, 2.4, K)[None]; x = np.cos(a1[:, None] + tt); y = np.sin(a1[:, None] + tt); tw = b1[:, None] + .5 * np.sin(tt * 1.3 + a1[:, None]); s_ = np.sqrt(np.maximum(0, 1 - np.clip(tw, -.96, .96) ** 2)); Q = np.stack([x * s_ * R[:, None], np.clip(tw, -.96, .96) * R[:, None] * .85, y * s_ * R[:, None]], -1) + hub + (0, .016, 0); out.append((Q, rad))
        else: u = np.linspace(0, 1, K)[None, :, None]; o = r.normal(0, .010, (nb, 1, 3)); ln = r.uniform(.20, .32, (nb, 1, 1)); Q = hub + o * (1 + .5 * np.sin(u * 3)) + np.concatenate([.010 * np.sin(u * 7 + o[..., :1] * 200), .035 * np.sin(u * 2.2) + 0 * ln, -ln * u], -1); out.append((Q, rad))
        loose = pick(m * (edge < .03), n // 40); q = loose[0]; u = np.linspace(0, 1, K)[None, :, None]; s = np.sign(q[:, :1])[:, None]; None if w.band else out.append((q[:, None] + loose[1][:, None] * .012 * np.sin(u * 2) + np.concatenate([s * .010 * u, -.012 * u + 0 * s, -.075 * u * r.uniform(.3, 1, (len(q), 1, 1))], -1), rad))
    else:
        L = kind * r.uniform(.65, 1.1, n) * (1 - .6 * (w.old > .5) * (st == "long") * 0); P = [p]; q = p.copy(); cu = r.integers(0, 260 if hi else 90, n); g = r.normal(size=(300, 3))[cu]; side = np.sign(p[:, 0] + .008 * np.sin(p[:, 1] * 60)); dd = d.copy(); phase = r.uniform(0, 6.28, 300)[cu]; lay = .002 + .010 * (1 - r.random((n, 1)) ** .5) * (1 if st != "short" else .6)
        for i in range(1, K):
            t = i / (K - 1); el = (q - cc) / cr; nn = el / np.linalg.norm(el, axis=1)[:, None]
            if st == "long": comb = np.stack([side * .55 * np.clip((q[:, 2] - .03) * 14, 0, 1), .50 * np.clip((q[:, 2] - .0) * 12 + .35, 0, 1), -np.ones(n)], 1)
            elif st == "mid": comb = np.stack([side * .8 * np.clip(q[:, 2] * 12, 0, 1), .25 + 0 * q[:, 1], -np.ones(n) * .9], 1)
            else: comb = np.stack([nn[:, 0] * .5 + .25 * g[:, 0], -.55 * np.clip(q[:, 2] * 12, -.3, 1) + .25 * g[:, 1], -.35 - .6 * np.clip(.08 - q[:, 2], 0, .1) * 10], 1)
            tan = comb - nn * (comb * nn).sum(1)[:, None] * (q[:, 2] > -.02)[:, None]; free = .55 if st in ("short", "curly") else .0; dd = tan / (np.linalg.norm(tan, axis=1)[:, None] + 1e-6) + nn * free * (1.3 - t) + .22 * g * (.28 if st in ("long", "mid") else 1); dd /= np.linalg.norm(dd, axis=1)[:, None]; q = q + dd * (L / (K - 1))[:, None]; q = out_of_skull(q, lay); q = q + (np.stack([-q[:, 0], .045 - q[:, 1], 0 * L], 1) * .10 * (q[:, 2] < -.03)[:, None] if st == "long" else 0); P.append(q)
        P = np.stack(P, 1); t = np.linspace(0, 1, K)[None]
        if st == "curly": w1 = .0065 * t; P += np.stack([np.cos(phase[:, None] + t * 11) * w1, np.sin(phase[:, None] + t * 11) * w1, np.cos(phase[:, None] * 2 + t * 9) * w1], -1)
        elif st in ("long", "mid"): w1 = .006 * t; P += np.stack([np.sin(phase[:, None] + t * 8) * w1, np.cos(phase[:, None] + t * 7) * w1, 0 * t + 0 * phase[:, None]], -1)
        out.append((P, rad))
    def tuft(p, d, L, comb, rr): u = np.linspace(0, 1, 5)[None, :, None]; return p[:, None] + (d[:, None] * .55 * (1 - .5 * u) + comb[:, None]) * (u * L[:, None, None]), rr
    if w.beard > 0:
        x, y, z = np.abs(c[:, 0]), c[:, 1], c[:, 2]; top = np.interp(x, [0, .012, .030, .050, .066, .078], [info["mz"] + .019, info["mz"] + .019, info["mz"] + .004, -.040, -.022, .004]); lips = (x < .0225) & (z < info["mz"] + .0058 - .1 * x) & (z > info["mz"] - .0108 + .15 * x) & (y < -.06); bm = np.clip((top - z) / .010, 0, 1) * ~lips * (z > -.128) * (y < .004) * (1 - np.clip((-.105 - z) / .02, 0, 1) * .6); nb = int((11000 if hi else 2200) * min(1, .35 + w.beard)); p, d = pick(bm, nb); L = (.0035 + .0165 * w.beard ** 1.6) * r.uniform(.5, 1.15, nb) * (1 + 1.0 * np.clip((-.075 - p[:, 2]) / .03, 0, 1) * (w.beard > .6)); out.append(tuft(p, d, L, np.stack([-.15 * np.sign(p[:, 0]), -.05 + 0 * L, -.95 + 0 * L], 1) + r.normal(0, .18, (nb, 3)), rad * .95))
    nb = 420 if hi else 110
    for s in (-1, 1):                                                                                # brows follow the surface of the ridge
        t = r.random(nb); thick = .0052 * (1 - .75 * t ** 2) * (.72 if w.f else 1.1); tx = s * (.0125 + .034 * t); tz = .0175 + .0062 * np.sin(t * 2.3) - .002 * t + thick * r.uniform(-.5, .5, nb); near = np.argmin(((c[None, :, 0] - tx[:, None]) ** 2 + (c[None, :, 2] - tz[:, None]) ** 2) + 10. * (c[None, :, 1] > -.03), 1); q = c[near]; out.append(tuft(np.stack([tx, q[:, 1], tz], 1), nm[near], np.full(nb, .0078), np.stack([s * (.35 + .6 * t), .1 * t, .85 - 1.1 * t], 1), rad * 1.15))
        m_ = 60 if hi else 0
        if m_: t = np.linspace(-1, 1, m_); ex, ey, ez = info["eye"]; q = np.stack([s * ex + .0125 * t, ey - .0140 + .0045 * t ** 2, ez + .0050 * (1 - t ** 2) + .0006], 1); u = np.linspace(0, 1, 5)[None, :, None]; out.append((q[:, None] + np.stack([.0022 * t, -np.full(m_, .0062 if w.f else .0045), np.zeros(m_)], 1)[:, None] * u + np.array([0, 0, .0046 if w.f else .002]) * u ** 2, rad * .7))
    return out


# ------------------------------------------------------------------ the person
CLOCK = [0.0]                                                                                          # seconds; set by the scene, drives blinking


class Person:
    def __init__(s, w, grip=(0, 0), L=None, sleeve=None, boots=True):
        s.w = w; s.J = joints(w); s.parts = []; r = np.random.default_rng(w.seed); s.r = r; s.x = s.y = s.z = s.yaw = 0.0; main, second = w.cloth[:2]; f = w.f
        (v, fc), eyes, info = B.head(w); info["eye"] = (eyes[1][0][0], eyes[1][0][1], eyes[1][0][2]); o = np.array([0, .012, w.nz + .065 + .0]) if True else 0; s.ho = np.array([0, 0., w.H - .118 * w.head]); hv = v * w.head + s.ho
        x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]; g = lambda cx, cy, cz, q: np.exp(-((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2) / q ** 2); red = .75 * g(.044, -.066, -.026, .020) + .75 * g(0, -.103, -.034, .013) + .9 * ((np.abs(v[:, 0]) > .0745) & (np.abs(z) < .04)) + .35 * g(0, -.08, -.10, .02) + .35 * g(.032, -.083, .002, .012); mz, my = info["mz"], info["my"]; lipm = np.clip((.0235 - x) / .004, 0, 1) * np.clip((.0098 * (1 - (x / .027) ** 2) - np.abs(z - mz + .0010)) / .0022, 0, 1) * (y < -.068); red = np.maximum(red, lipm * (1.25 if f else .95)); shade = np.clip(.55 * np.exp(-(z - mz + .0006) ** 2 / .0011 ** 2) * (x < .024) * (y < -.07), 0, 1) + .22 * g(.020, -.082, -.010, .012) * (.4 + w.old)
        if not f and w.age > 19: shade = shade + .17 * np.clip((-.035 - z) / .02, 0, 1) * (y < 0) * (z > -.14)
        bones = ["head", "neck", "chest"]; W = np.zeros((len(hv), len(BONES)), np.float32); t = np.clip((z + .055) / -.075, 0, 1); t = t * t * (3 - 2 * t); W[:, BI["head"]] = 1 - t; W[:, BI["neck"]] = t; u = np.clip((-z - .155) / .07, 0, 1); W[:, BI["chest"]] = t * u; W[:, BI["neck"]] *= 1 - u; s.part("head", hv, fc, W, "skin:" + w.skin, tint=np.stack([red, shade, 0 * red], 1))
        irises = ["4a2f1a", "3a2415", "5b4a2a", "4f5a3c", "56707a"]; iris = irises[int(r.integers(0, 5))]
        for c, er in eyes:                                                                            # eyeballs
            u_, q_ = np.mgrid[0:25, 0:33]; a, b = u_ / 24 * math.pi, q_ / 32 * 2 * math.pi; n = np.stack([np.sin(a) * np.cos(b), -np.cos(a), np.sin(a) * np.sin(b)], -1).reshape(-1, 3); F = np.array([(i * 33 + j, (i + 1) * 33 + j, (i + 1) * 33 + j + 1, i * 33 + j + 1) for i in range(24) for j in range(32)]); W1 = np.zeros((len(n), len(BONES)), np.float32); W1[:, BI["head"]] = 1; co = (n * er + c) * w.head + s.ho; s.part("eye", co, F, W1, "eye:" + iris, rest=n * (1, 1, 1)); s.eyes = getattr(s, "eyes", []) + [(len(s.parts) - 1, n * er * w.head, np.asarray(c) * w.head + s.ho)]
        s.lids = []; s.bp = (r.uniform(2.6, 5.2), r.uniform(0, 5))
        for c, er in eyes:                                                                            # upper lids: a thin shell that turns down with the gaze and to blink
            u_, q_ = np.mgrid[0:17, 0:25]; a, b = (.03 + .94 * u_ / 16) * math.pi, math.radians(23) + q_ / 24 * math.radians(106); n = np.stack([np.cos(a), -np.sin(a) * np.cos(b), np.sin(a) * np.sin(b)], -1).reshape(-1, 3); F = np.array([(i * 25 + j, (i + 1) * 25 + j, (i + 1) * 25 + j + 1, i * 25 + j + 1) for i in range(16) for j in range(24)]); W1 = np.zeros((len(n), len(BONES)), np.float32); W1[:, BI["head"]] = 1; co = n * (er + .0007) * w.head; s.part("lid", co + np.asarray(c) * w.head + s.ho, F, W1, "skin:" + w.skin, tint=np.zeros((len(n), 3)) + np.array([.12, .10 + .5 * 0, 0])); s.lids.append((len(s.parts) - 1, co, np.asarray(c) * w.head + s.ho))
        s.hair = []; hi = w.hi; HR = np.random.default_rng(w.seed + 3)
        for P, rad in ([] if w.hood and False else grow(w, v, fc, info, HR)):
            if w.hood: P = P[(P[:, 0, 2] - hairline(P[:, 0]) < .03) | (P[:, 0, 1] < -.055)]; P = P[P.min(1)[:, 1] < .0]
            if len(P): h = strands(P * w.head, rad * w.head, "hair", "hair:" + w.haircol); s.hair.append(h)
        s.palm = {}
        for i, sd in enumerate("RL"): v1, f1, s.palm[sd] = B.arm(w, sd, grip[i]); WW = B.weights(w, v1, ["ua" + sd, "fa" + sd, "ha" + sd], .030); cut = (sleeve if sleeve is not None else (.62 if f else .5)) / .62 * w.ua - .035; f1 = f1[((v1 - s.J["ua" + sd]) @ unit(s.J["fa" + sd] - s.J["ua" + sd]))[f1].max(1) > min(cut, w.ua - .03)]; s.part("arm", v1, f1, WW, "skin:" + w.skin, tint=np.zeros((len(v1), 3)) + np.array([.10, 0, 0]))
        for sd in "RL":
            v1, f1 = B.leg(w, sd); WW = B.weights(w, v1, ["th" + sd, "sh" + sd, "fo" + sd], .045); hem = w.hipz * (1 - (L if L is not None else (.74 if f else .46 if not w.kid else .5))) + .13; s.part("leg", v1, f1[v1[:, 2][f1].min(1) < hem], WW, "skin:" + w.skin, tint=np.zeros((len(v1), 3)) + np.array([.12, .05, 0]))
            if boots: m = v1[:, 2] < (.105 if f or w.kid else .27) * w.k; s.shell(v1, f1, m, .0055, WW, "leather:5a4028")
        L = L if L is not None else (.74 if f else .46 if not w.kid else .5); sl = sleeve if sleeve is not None else (.62 if f else .5); v1, f1, tb = B.tunic(w, L, sl, 1.0); s.tb = tb; dirt = np.clip((w.hipz * (1 - L) + .22 - v1[:, 2]) / .25, 0, 1) * .55 + .06; s.part("tunic", v1, f1, B.skirt_weights(w, v1), "cloth:" + main, dirt=dirt)
        v1, f1 = B.belt(w, tb, .05); s.part("belt", v1, f1, B.skirt_weights(w, v1), "leather:4a3020")
        if w.apron:
            tv, tf, _ = B.tunic(w, L * .9, sl, 1.0); m = (tv[:, 1] < -.02) & (np.abs(tv[:, 0]) < .125 * w.k) & (tv[:, 2] < w.shz - .09 * w.k); s.shell(tv, tf, m, .0065, B.skirt_weights(w, tv), "leather:3d3126" if not f else "cloth:" + second)
        if w.cloak: v1, f1 = B.cloak(w); s.part("cloak", v1, f1, s.cloakw(v1), "wool:" + second, dirt=np.clip((.6 - v1[:, 2]) / .4, 0, 1) * .5, solid=.006)
        if w.band: s.headband(v, w, second)
        s.pose()

    def cloakw(s, v): W = B.weights(s.w, v, ["pelvis", "spine", "chest"], .09); return W
    def headband(s, v, w, col):
        n = 64; a = np.arange(n) * 2 * math.pi / n; V = []
        for u, o in ((-1, .0040), (-1, .0085), (0, .0105), (1, .0085), (1, .0040)): V += [((.0715 + o) * math.sin(q), -(.0855 + o) * math.cos(q) + .024, .099 + .0115 * u - .068 * (1 - math.cos(q)) / 2) for q in a]
        F = np.array([(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(4) for j in range(n)]); V = np.array(V, np.float32) * w.head + s.ho; W = np.zeros((len(V), len(BONES)), np.float32); W[:, BI["head"]] = 1; s.part("band", V, F, W, "cloth:" + col)
    def shell(s, v, f, m, d, W, key):
        k = m[f].all(1); ff = f[k]; idx = np.unique(ff); mp = np.full(len(v), -1); mp[idx] = np.arange(len(idx)); a = v[f]; n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); nn = np.zeros_like(v); [np.add.at(nn, f[:, i], n) for i in range(f.shape[1])]; nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-12; s.part("shell", (v + nn * d)[idx], mp[ff], W[idx], key, solid=-.004)
    def part(s, name, v, f, W, key, tint=None, dirt=None, rest=None, solid=0):
        me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); f = np.asarray(f, np.int32); k = f.shape[1]; me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, k, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); me.update(calc_edges=True); a = me.attributes.new("rest", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.asarray(v if rest is None else rest, np.float32).ravel())
        if tint is not None: a = me.attributes.new("tint", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.c_[np.clip(tint, 0, 1), np.ones(len(v))].astype(np.float32).ravel())
        if dirt is not None: a = me.attributes.new("dirt", "FLOAT", "POINT"); a.data.foreach_set("value", np.broadcast_to(dirt, len(v)).astype(np.float32))
        me.materials.append(mat(key)); o = C.obj(me, name)
        if solid: q = o.modifiers.new("s", "SOLIDIFY"); q.thickness = abs(solid); q.offset = 1
        i = np.argsort(-W, 1)[:, :4]; ww = np.take_along_axis(W, i, 1); ww /= ww.sum(1, keepdims=True); s.parts.append((me, np.c_[v, np.ones(len(v), np.float32)], i, ww))

    # -------------------------------------------------------------- skeleton solver
    def pose(s, hip=(0, 0, 0), pel=(0, 0, 0), bend=(0, 0, 0), head=(0, 0, 0), hands=None, feet=None, local=True, lift=0.0, elbows=(None, None), knees=(None, None), palms=(None, None), hang=(0.0, 0.0), gaze=(0.0, 0.0)):
        """hip: offset of the pelvis; pel, bend, head: (pitch forward, yaw left, roll) in radians; hands, feet: {R: target, L: target} (wrist, ankle; feet = (pos, pitch)) in body space (facing -y) unless local=False."""
        w, J = s.w, s.J; Rz = rotz(s.yaw); O = np.array([s.x, s.y, s.z]); rot = lambda p, y, r: rotz(y) @ rotx(p) @ roty(r); M = {}; Q = {}
        M["pelvis"] = rot(*pel); Q["pelvis"] = J["pelvis"] + np.asarray(hip, float); ch = lambda b, a, R: (M.__setitem__(b, M[a] @ R), Q.__setitem__(b, Q[a] + M[a] @ (J[b] - J[a])))
        b3 = [x / 2 for x in bend]; ch("spine", "pelvis", rot(*b3)); ch("chest", "spine", rot(*b3)); ch("neck", "chest", rot(head[0] * .4, head[1] * .4, head[2] * .4)); ch("head", "neck", rot(head[0] * .6, head[1] * .6, head[2] * .6)); inv = lambda p: Rz.T @ (np.asarray(p, float) - O)
        def limb(a, b, c, tgt, pole, la, lb, endR=None, sgn=1):
            A = Q[a]; v = tgt - A; D = np.linalg.norm(v); D2 = min(D, (la + lb) * .9985); u = v / max(D, 1e-6); tgt = A + u * D2; x = (la * la - lb * lb + D2 * D2) / (2 * D2); h = math.sqrt(max(la * la - x * x, 0)); p = np.asarray(pole, float); p = p - u * (p @ u); p = unit(p); E = A + u * x + p * h; return E, tgt, p
        for i, sd in enumerate("RL"):
            q = -1 if sd == "R" else 1; a, b, c = "ua" + sd, "fa" + sd, "ha" + sd; Q[a] = Q["chest"] + M["chest"] @ (J[a] - J["chest"]); d0 = unit(J[b] - J[a]); tg = None if hands is None else hands.get(sd)
            if tg is None: sw = hang[i]; up = rotx(-sw) @ np.array([q * .13, 0, -1.0]); E = Q[a] + M["chest"] @ (unit(up) * w.ua); lo = rotx(-sw - .22 - .35 * max(sw, 0)) @ np.array([q * .03, 0, -1.0]); H = E + M["chest"] @ (unit(lo) * w.fa); pole = M["chest"] @ np.array([0, 1.0, 0])
            else: pole = M["chest"] @ (np.array([q * .55, .55, -.75]) if elbows[i] is None else np.asarray(elbows[i], float)); E, H, _ = limb(a, b, c, np.asarray(tg, float) if local else inv(tg), pole, w.ua, w.fa)
            u1, u2 = unit(E - Q[a]), unit(H - E); fl = u2 - u1 * (u2 @ u1); fw = M["chest"] @ np.array([0, -1.0, 0]); s1 = fl if np.linalg.norm(fl) > .12 else fl + fw * .12; F0 = frame(d0, (0, -1, 0)); M[a] = frame(u1, s1) @ F0.T; s2 = s1 - u2 * (s1 @ u2); s2 = (-(u1 - u2 * (u1 @ u2))) if np.linalg.norm(fl) > .12 else s2; M[b] = frame(u2, s2) @ F0.T; Q[b] = E; Q[c] = H
            if palms[i] is not None: inn = np.array([-q, 0, 0.0]); R0 = frame(d0, inn); R1 = frame(u2, palms[i]); M[c] = R1 @ R0.T; half = frame(u2, unit(M[c] @ np.array([0, -1.0, 0]) + M[b] @ np.array([0, -1.0, 0]) + 1e-3)); M[b] = half @ F0.T
            else: M[c] = M[b]
            a, b, c = "th" + sd, "sh" + sd, "fo" + sd; Q[a] = Q["pelvis"] + M["pelvis"] @ (J[a] - J["pelvis"]); t = (feet or {}).get(sd); t = (J[c], 0.0) if t is None else t; tp = np.asarray(t[0], float) if local or feet is None else inv(t[0]); pole = M["pelvis"] @ (np.array([q * .10, -1.0, .05]) if knees[i] is None else np.asarray(knees[i], float)); E, H, p = limb(a, b, c, tp, pole, np.linalg.norm(J[b] - J[a]), np.linalg.norm(J[c] - J[b])); u1, u2 = unit(E - Q[a]), unit(H - E); M[a] = frame(u1, p) @ frame(J[b] - J[a], (0, -1, 0)).T; sh = p - u2 * (p @ u2); M[b] = frame(u2, sh) @ frame(J[c] - J[b], (0, -1, 0)).T; Q[b] = E; Q[c] = H; ty = t[2] if len(t) > 2 else 0.0; M[c] = rotz(ty + .10 * q) @ rotx(t[1])
        s.M, s.Q = M, Q; T = np.zeros((len(BONES), 3, 4), np.float32)
        for b, i in BI.items(): R = Rz @ M[b]; T[i, :, :3] = R; T[i, :, 3] = Rz @ Q[b] + O - R @ J[b]
        for k_, n_, c_ in s.eyes: s.parts[k_][1][:, :3] = n_ @ (rotz(gaze[1]) @ rotx(gaze[0])).T + c_
        bt = (CLOCK[0] + s.bp[1]) % s.bp[0]; bl = math.sin(math.pi * bt / .20) if bt < .20 else 0.0; la = gaze[0] * .9 + (1.02 - gaze[0] * .9) * bl
        for k_, n_, c_ in s.lids: s.parts[k_][1][:, :3] = n_ @ rotx(la).T + c_
        for me, v, i, ww in s.parts: X = np.einsum("nk,nkab,nb->na", ww, T[i], v, optimize=True); me.vertices.foreach_set("co", X.astype(np.float32).ravel()); me.update()
        h = BI["head"]; m = Matrix.Identity(4); off = T[h, :, :3] @ s.ho + T[h, :, 3]
        for a in range(3):
            for b in range(3): m[a][b] = float(T[h, a, b])
            m[a][3] = float(off[a])
        for o in s.hair: o.matrix_world = m
        s.T = T; return s
    def hand(s, sd):
        """World position of the closed fist and the direction of the forearm."""
        i = BI["ha" + sd]; T = s.T[i]; return T[:, :3] @ s.palm[sd] + T[:, 3], T[:, :3] @ unit(s.J["ha" + sd] - s.J["fa" + sd])
    def faces(s): return s.T[BI["head"]][:, :3] @ s.ho + s.T[BI["head"]][:, 3]

    # -------------------------------------------------------------- walking
    def walk(s, dist, v=1.25, hands=None, lean=.04, phase=0.0, head=(0, 0, 0), **k):
        """Feet stay where they were put down; everything else follows from that."""
        w = s.w; S = .80 * w.H * (.62 + .38 * min(v, 1.7) / 1.3); D = .62; an = .045 * w.H; feet = {}; c = dist / S + phase; ball = .105 * w.k
        for sd, o in (("R", 0.0), ("L", .5)):
            p = (c + o) % 1; x0 = s.J["fo" + sd][0] * .78
            if p < D: y = -S * D * .5 + S * p; pi = mix(-.30, 0, sm(0, .10, p)) + .62 * sm(.36, D, p) ** 1.4; z = an
            else:
                t = (p - D) / (1 - D); e = t * t * (3 - 2 * t); y = mix(S * D * .5, -S * D * .5, e); pi = mix(.62, -.10, sm(0, .50, t)) + mix(0, -.20, sm(.55, 1, t)); z = an + .075 * w.k * math.sin(math.pi * min(1, t * 1.05)) ** 1.5 * (1 - .35 * t)
            if pi > 0 and p < D: P = np.array([x0, y - ball, 0]) + rotx(pi) @ np.array([0, ball, an])
            elif pi > 0: P = np.array([x0, y - ball * (1 - math.cos(pi)) * 1.0, z + ball * math.sin(pi) * .9])
            else: P = np.array([x0, y, z + .03 * math.sin(-pi)])
            feet[sd] = (P, pi)
        a = 2 * math.pi * c; bob = -.030 * w.k + .017 * w.k * math.cos(2 * a - 1.35 + math.pi); amp = .30 * v / 1.25; h0, h1 = amp * math.cos(a) - .03, -amp * math.cos(a) - .03; tw = .085 * math.cos(a)
        return s.pose(hip=(.016 * w.k * math.sin(a - .5), 0, bob), pel=(lean, tw, .035 * math.sin(a - .4)), bend=(lean * .6, -1.7 * tw, -.04 * math.sin(a - .4)), head=(-lean * 1.2 + head[0], .7 * tw + head[1], head[2]), feet=feet, hands=hands, hang=(-h0, -h1), **k)
