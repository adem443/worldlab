"""The island of a finished run as a real landscape: relief, rivers, forest, fields and houses all read from the simulation, for any year.

Units: 20 m. x east, y north, z up, sea at 0. The near patch is modelled at two metres, the rest of the island in one coarser sheet.
"""
import json, math
from pathlib import Path
import bpy
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from ..render import core as C
from ..cover import kit as T, land as G
from ..cover.kit import N, lin, rgba
from . import build as A

ss = G.ss; HOUSE = 5.0                          # people per house


class Run:
    def __init__(s, sim):
        sim = Path(sim); w = np.load(sim / "world.npz"); s.H = w["height"][::-1] / 20.0; s.river = w["river"][::-1].astype(bool); s.flow = w["flow"][::-1]; s.size = float(w["size_km"]) * 50; s.sn = np.load(sim / "snaps.npz"); s.years = s.sn["years"]; s.ev = json.loads((sim / "events.json").read_text()); s.st = json.loads((sim / "stats.json").read_text()); s.tech = {e["tech"]: e["year"] for e in s.ev if e["kind"] == "discovery"}; s.n = len(s.H)
    def at(s, A_, x, y, order=1): n = len(A_); k = lambda q: (np.asarray(q, float) + s.size / 2) / s.size * n - .5; return nd.map_coordinates(A_, [np.atleast_1d(k(y)), np.atleast_1d(k(x))], order=order, mode="nearest")
    def snap(s, y): i = np.searchsorted(s.years, y, "right") - 1; a = int(s.years[i]); b = int(s.years[min(i + 1, len(s.years) - 1)]); return a, b, 0 if b == a else (y - a) / (b - a)
    def forest(s, y): a, b, t = s.snap(y); return (s.sn[f"F{a}"] * (1 - t) + s.sn[f"F{b}"] * t)[::-1]
    def towns(s, y):
        a, b, t = s.snap(y); A_ = {int(r[0]): r for r in s.sn[f"S{a}"]}; out = {}
        for r in s.sn[f"S{b}"]:
            k = int(r[0]); p0 = A_[k][3] if k in A_ else 0; p = p0 + (r[3] - p0) * t; out[k] = ((r[2] + .5) / 96 * s.size - s.size / 2, s.size / 2 - (r[1] + .5) / 96 * s.size, float(p))
        return out
    def pop(s, k, y): return s.towns(y).get(k, (0, 0, 0))[2]


def rivers(run, box, step=.35):
    """Smoothed river lines inside the box: [(x, y, catchment)], following the steepest way down."""
    n = run.n; c = run.size / n; H = run.H; out = []
    for i, j in zip(*np.nonzero(run.river)):
        best = None
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                if (a or b) and 0 <= i + a < n and 0 <= j + b < n and run.flow[i + a, j + b] > run.flow[i, j] and H[i + a, j + b] <= H[i, j] + 1e-3 and (best is None or run.flow[i + a, j + b] > best[0]): best = (run.flow[i + a, j + b], i + a, j + b)
        if best is None: a, b = min(((a, b) for a in (-1, 0, 1) for b in (-1, 0, 1)), key=lambda q: H[min(max(i + q[0], 0), n - 1), min(max(j + q[1], 0), n - 1)]); best = (0, i + a, j + b)
        x0, y0, x1, y1 = [(q + .5) * c - run.size / 2 for q in (j, i, best[2], best[1])]
        if box[0] < x0 < box[2] and box[1] < y0 < box[3]: out.append((x0, y0, x1, y1, run.flow[i, j], 1.0))
        up = lambda i, j: [(run.flow[a, b], a, b) for a in range(max(i - 1, 0), min(i + 2, n)) for b in range(max(j - 1, 0), min(j + 2, n)) if (a, b) != (i, j) and run.flow[a, b] < run.flow[i, j] and H[a, b] > H[i, j] - 1e-3]
        if any(run.river[a, b] for _, a, b in up(i, j)): continue
        p = (i, j); m = 14                                                                       # no river begins at full width: follow the water uphill as a brook that gets thinner
        for q in range(m):
            u = [v for v in up(*p) if v[0] >= 2]
            if not u: break
            _, a, b = max(u); x0, y0, x1, y1 = [(v + .5) * c - run.size / 2 for v in (b, a, p[1], p[0])]; p = (a, b)
            if box[0] < x0 < box[2] and box[1] < y0 < box[3]: out.append((x0, y0, x1, y1, run.flow[a, b], 1 - (q + 1) / m))
    return out


class Isle:
    def __init__(s, run, home=0, size=130.0, n=1300, px=3584, off=(6, 4), seed=3, max_year=1000, trees=90000, far=True, wide=False):
        """wide: the whole island in one piece, for the highest views; the fine square around the home village is left out."""
        s.wide = wide
        if wide: n, px, trees = 400, 512, 300
        s.run = run; s.home = home; r = np.random.default_rng(seed); t = run.towns(1000)[home]; s.cx, s.cy = t[0], t[1]; s.ox, s.oy = t[0] + off[0], t[1] + off[1]; s.size = size; L = G.Land(np.zeros((n, n)), size, px); s.L = L; X, Y = L.xy(n); WX, WY = X + s.ox, Y + s.oy; wob = 2.0
        wx, wy = WX + wob * G.fbm(n, seed + 1, 12, 6, .55), WY + wob * G.fbm(n, seed + 2, 12, 6, .55); H = run.at(nd.gaussian_filter(run.H, .6), wx.ravel(), wy.ravel(), 3).reshape(n, n); gy, gx = np.gradient(nd.gaussian_filter(H, 6), size / n); sl = np.hypot(gx, gy); H = H + np.clip(np.abs(H) * .5, 0, 1) * (.10 + .9 * np.clip(sl, 0, .6)) * G.fbm(n, seed + 3, 14, 8, .52) * 1.1 + np.clip(H - 1, 0, 4) * .22 * G.fbm(n, seed + 4, 9, 7, .5, True) * np.clip(sl * 3, .2, 1); cliff = ss(.05, .35, G.fbm(n, seed + 7, 7, 4)) * (1 - ss(1.2, 3.5, np.abs(H - .1))); H = H + cliff * np.sign(H - .06) * .45 * (H > -1.5)
        R = np.zeros((n, n), np.float32); TP = np.ones((n, n), np.float32); D = np.full((n, n), 99.0); k = n / size; W = np.zeros((n, n)); hx, hy = run.size / run.n, 0
        for x0, y0, x1, y1, q, tp in rivers(run, (s.ox - size / 2 - 2, s.oy - size / 2 - 2, s.ox + size / 2 + 2, s.oy + size / 2 + 2)):
            m = 24; x, y = np.linspace(x0, x1, m), np.linspace(y0, y1, m); ix, iy = ((x - s.ox + size / 2) * k).astype(int), ((y - s.oy + size / 2) * k).astype(int); ok = (ix >= 0) & (iy >= 0) & (ix < n) & (iy < n); R[iy[ok], ix[ok]] = np.maximum(R[iy[ok], ix[ok]], min(1.0, .16 + .42 * math.sqrt(q / 3000)) * (.25 + .75 * tp)); TP[iy[ok], ix[ok]] = tp
        if R.max() > 0: d, (iy, ix) = nd.distance_transform_edt(R == 0, return_indices=True); W = nd.gaussian_filter(R[iy, ix], 10); D = nd.gaussian_filter(d / k, 7) - .18 + .22 * G.fbm(n, seed + 6, 40, 5); tq = nd.gaussian_filter(TP[iy, ix], 10); D = D + .30 * (1 - tq) + .10 * (1 - tq) * G.fbm(n, seed + 8, 20, 4)
        s.bed = np.clip(nd.minimum_filter(nd.gaussian_filter(H, 14), 9), .0, None); ban = 1 - ss(W * .55, W * .55 + .9 + W, D); H = np.where(H > -.1, H * (1 - ban) + np.minimum(H, s.bed - .10) * ban, H); wet = (D < W * .62 + .225) & (H > -.3); H = np.where(wet, np.minimum(H, s.bed - .16), H); s.wet = (D < W * .62 + .28); s.river_d = D - W * .6
        k_ = n / size; e, _ = G.erode(H * k_, 90000, 34, seed, dep=.12, ero=.18); H = np.where((H > .8) & (D > 1.5), e / k_, H); s.hx, s.hy = s.cx - s.ox, s.cy - s.oy; L.H = H; s._slots(r, max_year); G.level(L, [G.Town(s.hx, s.hy, 7.5)], .45); L.H = np.where(wet, np.minimum(L.H, s.bed - .14), L.H); s._paint(seed); s.ground = L.build(relief=.016, cliff=("4a4034", "a8997c")); s.ground.location = (0, 0, 0); s._water(); s._houses(r); s._trees(r, trees, seed); s._far(seed) if far else None; s.detail(r)
        if wide:
            for o in bpy.context.scene.objects:
                if o.type == "MESH" and o.name.split(".")[0] in ("land", "river", "huts", "town", "hall", "boats", "sails", "wisps", "trees", "shrubs", "rocks", "sea", "bridge") and o not in (s.fland, *s.fsea): o.location.z = -900; o.hide_render = True

    # ------------------------------------------------------------ where things stand, and since when
    def _slots(s, r, max_year):
        L = s.L; run = s.run; hx, hy = s.hx, s.hy; P = []; z = L.z; dry = lambda x, y: (L.z(x, y) > .16) & (L.z(x, y, s.river_d) > .30) & (L.z(x, y, L.slope()) < .5); i = 0                    # first village: loose, around an open place
        while len(P) < 48 and i < 4000:
            i += 1; R = 1.05 + 4.6 * math.sqrt(r.random()) * min(1, .45 + i / 1500); a = r.uniform(0, 6.283); x, y = hx + R * math.cos(a) * 1.15, hy + .6 + R * math.sin(a)
            if dry(x, y)[0] and all((x - p[0]) ** 2 + (y - p[1]) ** 2 > .66 ** 2 for p in P): P.append((x, y, math.atan2(hy - y, hx - x) + math.pi / 2 + r.normal(0, .25), r.uniform(.9, 1.1)))
        P.sort(key=lambda p: math.hypot(p[0] - hx, p[1] - hy)); s.huts = np.array(P); t = G.Town(hx, hy + .6, 11, 5, hole=1.25, rays=7); H, ST = G.place(L, [t], lambda x, y: dry(x, y) & (np.hypot(x - hx, y - hy) > 1.1), gap=.24, fill=.90); d = np.hypot(H[:, 0] - hx, (H[:, 1] - hy) * 1.1) + r.normal(0, .5, len(H)); o = np.argsort(d)[:190]; s.town = H[o]; s.streets = ST; s.hall = (hx + .1, hy + .5); yy = np.arange(0, max_year + 1, 5); p = np.array([run.pop(s.home, y) for y in yy]); s.pop_y = (yy, p)
        s.reach = lambda y: 2.0 + .62 * math.sqrt(max(float(np.interp(y, yy, p)), 1))                                          # radius of tilled land, units
        tc, tm = run.tech.get("carpentry", 1e9), run.tech.get("masonry", 1e9); s.y_timber, s.y_stone = tc, tm
    def _paint(s, seed):
        L = s.L; n = L.px; L.ground(seed=seed + 20, sand=.13, snow=None, grass=("5d6b33", "7d8142", "475a29"), rock=("8d8270", "5a5043")); wild = L.paint; X, Y = L.xy(n); d = np.hypot(X - s.hx, Y - s.hy); wb = .9 * L.up(G.fbm(400, seed + 30, 6, 5)); z = L.up(L.H); sl = L.up(L.slope()); rd = L.up(s.river_d)
        ca, sa = math.cos(.35), math.sin(.35); wc = L.up(G.fbm(400, seed + 33, 5, 4)); U, V = X * ca + Y * sa + 3.2 * wb + 1.5 * wc, -X * sa + Y * ca + 3.4 * wc; row = np.floor(V / 2.1); rj = np.sin(row * 91.7) * 4375.3; rj = rj - np.floor(rj); uu = U + row * 1.37; col = np.floor(uu / 3.4); h = np.sin(col * 127.1 + row * 311.7) * 43758.5; h = h - np.floor(h); eu, ev = np.abs((uu / 3.4) % 1 - .5) * 3.4, np.abs((V / 2.1) % 1 - .5) * 2.1; edge = np.minimum(1.7 - eu, 1.05 - ev); s.row, s.h = row, h
        pal = np.array([lin(c) for c in ("b9964a", "c9a75c", "a08a48", "78813f", "69763a", "86705a", "b39f68")]); f = pal[(h * 7).astype(int) % 7]; stripe = .5 + .5 * np.sin(np.where(h * 13 % 1 < .5, U, V) * 6.283 / .11); f = f * (.86 + .22 * stripe + .25 * G.fbm(n, seed + 31, 120, 5, .7))[..., None]; f = G.mixc(lin("5c6b34"), f, ss(.06, .16, edge + .10 * G.fbm(n, seed + 34, 60, 4))); ok = (sl < .42) & (z > .28) & (rd > .5) & (h > .10); far = d + 2.2 * wb
        yy = np.arange(0, 1001, 5); R = np.maximum.accumulate([s.reach(y) * (0 if y < 4 else 1) for y in yy]) + 1.0 * 0; R = np.array(R) + 1e-6 * yy; born = np.interp(far + 1.1 * (h - .5), R, yy, left=6, right=2000); born = np.where(ok, born, 3000); w1, w2 = 3.2 * wb + 1.5 * wc, 3.4 * wc; Uc, Vc = (col + .5) * 3.4 - row * 1.37 - w1, (row + .5) * 2.1 - w2; plot = np.hypot(ca * Uc - sa * Vc - s.hx, sa * Uc + ca * Vc - s.hy) + .8 * (h - .5); plot = np.where(ok, np.clip(plot, 0, 59), 60)        # whole plots are taken up and given up, not arcs of them
        pn = nd.gaussian_filter; s.born = born; s.till = (R, yy); gr = (1 + .35 * G.fbm(n, 77, 70, 5, .7))[..., None]
        k = n / L.size; q = lambda v: ((v + L.size / 2) * k).astype(int).clip(0, n - 1)
        def yard(P, s_, a): M = np.zeros((n, n), np.float32); np.add.at(M, (q(P[:, 1]), q(P[:, 0])), 1); return np.clip(nd.gaussian_filter(M, s_ * k) * (s_ * k) ** 2 * 6.28 * a, 0, 1)
        y1 = np.maximum(yard(s.huts[:26], .42, .8), np.clip(1.3 - d / 1.2, 0, 1)); y2 = yard(s.town, .36, .9); M = np.zeros((n, n), bool); [M.__setitem__((q(b), q(a)), True) for a, b, _ in s.streets]; st = np.clip(nd.gaussian_filter((nd.distance_transform_edt(~M) < .085 * k).astype(np.float32), 1.3), 0, 1) * ss(.3, .7, y2)
        early = G.mixc(wild, lin("8f7a55") * gr, np.clip(y1 * (1 + .6 * G.fbm(n, 78, 40, 5)), 0, 1)); late = G.mixc(wild, lin("94866a") * gr, y2 * .95); cob = .8 + .4 * (G.fbm(n, 79, 300, 3) > 0); late = G.mixc(late, lin("8c8066") * cob[..., None], st); road = np.abs(Y - s.hy - .35 * (X - s.hx) - .8 * np.sin(X * .25)); road = np.where(X < s.hx + 40, road, 9); rm = (1 - ss(.08, .15, road)) * (z > .15) * (rd > -.1); late = G.mixc(late, lin("b09a70") * gr, rm * (1 - y2)); f = G.mixc(f, lin("b09a70") * gr, rm); town = np.maximum(y2, 0)
        s.im = [L.image(a.astype(np.float32), nm, raw, raw) for a, nm, raw in ((wild, "wild", 0), (np.clip(f, .004, .95), "field", 0), (np.stack([plot / 60, y1, town], -1), "when", 1), (early, "early", 0), (late, "late", 0))]; s.yards = (y1, y2); L.paint = wild
        s.val = {}; real = N.n; L_image = L.image
        def build(relief, cliff): pass
        L.im = s.im
    def _water(s):
        L = s.L; n = L.n; me = s.ground.data; m = me.materials[0]; t = m.node_tree; N_, K = t.nodes.new, t.links.new; old = next(x for x in t.nodes if x.type == "TEX_IMAGE"); uv = old.inputs[0].links[0].from_socket; outs = [l.to_socket for l in old.outputs[0].links]
        def tex(im): q = N_("ShaderNodeTexImage"); q.image = im; q.interpolation = "Cubic" if im.name != "when" else "Linear"; q.extension = "EXTEND"; K(uv, q.inputs[0]); return q.outputs[0]
        def mx(f, a, b): q = N_("ShaderNodeMix"); q.data_type = "RGBA"; I = [i for i in q.inputs if i.enabled]; K(f, I[0]); K(a, I[1]); K(b, I[2]); return next(o for o in q.outputs if o.enabled)
        def val(k): q = N_("ShaderNodeValue"); s.val[k] = q.outputs[0]; return q.outputs[0]
        def mth(op, a, b): q = N_("ShaderNodeMath"); q.operation = op; q.use_clamp = op != "SUBTRACT"; [K(v, q.inputs[i]) if not isinstance(v, float) else setattr(q.inputs[i], "default_value", v) for i, v in enumerate((a, b))]; return q.outputs[0]
        sp = N_("ShaderNodeSeparateColor"); K(tex(s.im[2]), sp.inputs[0]); tilled = mth("MULTIPLY", mth("SUBTRACT", val("year"), sp.outputs[0]), 70.0); c = mx(tilled, old.outputs[0], tex(s.im[1])); c = mx(mth("MULTIPLY", sp.outputs[1], val("early")), c, tex(s.im[3])); P_ = N_("ShaderNodeNewGeometry").outputs["Position"]; vs = N_("ShaderNodeVectorMath"); vs.operation = "DISTANCE"; K(P_, vs.inputs[0]); vs.inputs[1].default_value = (s.hx, s.hy + .6, .5); rm = N_("ShaderNodeMapRange"); K(vs.outputs["Value"], rm.inputs[0]); K(val("edge0"), rm.inputs[1]); K(val("edge1"), rm.inputs[2]); rm.inputs[3].default_value = 1.0; rm.inputs[4].default_value = 0.0                    # paving reaches only as far as the houses of that year
        c = mx(mth("MULTIPLY", mth("MULTIPLY", sp.outputs[2], val("late")), rm.outputs[0]), c, tex(s.im[4])); [K(c, o) for o in outs]
        L.H0 = L.H; sea = G.sea(L, size=3, deep="06304a", mid="0d6f8c", shore="49b7b0", chop=.035, reach=1.6) if False else None
        b = s.bed - .035; b = np.where(b < .05, b * 1.6 - .03, b); b = b - .5 * np.clip(s.river_d - .20, 0, .3); Z = np.where(nd.binary_dilation(s.wet, iterations=6), b, -9); i = np.arange(n * n).reshape(n, n); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); ok = (Z.ravel()[F] > -5).all(1); F = F[ok]; X, Y = L.xy(n); u, inv = np.unique(F, return_inverse=True)
        if len(u):
            me = bpy.data.meshes.new("river"); V = np.stack([X, Y, nd.gaussian_filter(np.where(Z > -5, Z, s.bed), 2)], -1).reshape(-1, 3)[u]; me.from_pydata(V.tolist(), [], inv.reshape(-1, 4).tolist()); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); q = N("river"); w = q.noise(3.2, 5, .6, dist=1.0); b_ = q.n("ShaderNodeBsdfPrincipled", {"Base Color": q.mix(q.ramp(q.noise(.35, 3), .3, .7), rgba("0e4a55"), rgba("2b7c80")), "Roughness": .08, "Normal": q.bump(w, .5, .03), "IOR": 1.33}); me.materials.append(q.surface(b_.outputs[0])); C.obj(me, "river")

    # ------------------------------------------------------------ houses, trees, far country
    def _houses(s, r):
        L = s.L; H = s.huts; s.hut = C.Scatter("huts", np.c_[H[:, :2], L.z(H[:, 0], H[:, 1]) - .01], r.integers(0, 6, len(H)), C.asset_collection("huts_c", [A.hut(i) for i in range(6)]), 0, H[:, 2], ["lit"]); s.hut.set("lit", 0.0); T_ = s.town; s.tu = r.random(len(T_)); s.tk = r.integers(0, 14, len(T_)); s.twn = C.Scatter("town", np.c_[T_[:, :2], L.z(T_[:, 0], T_[:, 1]) - .01], 0, C.asset_collection("town_c", [A.timber(i) for i in range(6)] + [A.stone(i + 20) for i in range(14)]), 0, T_[:, 2], ["lit"]); s.twn.set("lit", 0.0); s.hl = C.obj(A.hall(), "hall", (*s.hall, float(L.z(*s.hall)[0]))); s.hl.rotation_euler = (0, 0, .15)
        s._works(r)
    def _works(s, r):
        """What only appears once the run has it: log boats at the landing, a plank bridge with carpentry, an arched one with masonry, sails."""
        L = s.L; hx, hy = s.hx, s.hy; best = None
        for a in np.linspace(-.9, .9, 13):
            for oy in np.linspace(-1.2, 3.2, 12):
                x = np.linspace(hx - 3.5, hx + 3.5, 141); y = hy + oy + (x - hx) * math.tan(a); d = L.z(x, y, s.river_d); w = d < .05
                if 3 < w.sum() < 60 and d[0] > .4 and d[-1] > .4 and (best is None or w.sum() < best[0]): i = np.nonzero(w)[0]; best = (w.sum(), (x[i[0]] + x[i[-1]]) / 2, (y[i[0]] + y[i[-1]]) / 2, a, w.sum() * .05 / math.cos(a) + .7)
        s.bridge = []; print("bridge", best, flush=True)
        if best:
            _, x, y, a, W = best; z = float(L.z(x, y, s.bed)[0]); b = T.B(1); b.box((0, 0, .09), (W, .16, .02), "wood:7a5c3c"); [b.box((q, sd * .07, .0), (.025, .025, .34), "wood:553d28") for q in np.linspace(-W / 2, W / 2, 7) for sd in (-1, 1)]; [b.box((0, sd * .075, .16), (W, .012, .012), "wood:6b4f34") for sd in (-1, 1)]; o = C.obj(b.mesh("plank"), "plank", (x, y, z)); o.rotation_euler = (0, 0, a); q = C.obj(T.bridge(W, .6, 3 if W > 1.6 else 1, .24, "stone:bfb292"), "arch", (x, y, z + .16)); q.rotation_euler = (0, 0, a); s.bridge = [o, q]
        xs = hx + np.linspace(-9, 9, 15) + r.normal(0, .3, 15); ys = []
        for x in xs: y = hy - np.linspace(0, 14, 400); h = L.z(np.full(400, x), y); ys.append(y[np.argmax(h < .02)])
        s.shore = np.c_[xs, ys]; Q = [(x + r.normal(0, .2), y + (.16 if i % 2 else -.35 - .3 * r.random()), .035 if i % 2 else .02, r.uniform(0, 6.28) if i % 3 else 1.5) for i, (x, y) in enumerate(s.shore[3:12])]; s.boats = C.Scatter("boats", np.array([(x, y, max(float(L.z(x, y)[0]), 0) + z) for x, y, z, _ in Q]), np.arange(len(Q)) % 3, C.asset_collection("boat_c", [A.boat(i) for i in range(3)]), 1.0, np.array([b[3] for b in Q])); P = np.array([(x + r.normal(0, .8), y - r.uniform(1.2, 6.5), .03) for x, y in s.shore]); s.sails = C.Scatter("sails", P, np.arange(len(P)) % 2, C.asset_collection("sail_c", [A.boat(i, True) for i in range(2)]), .62, r.uniform(-.6, .6, len(P)) + 1.2)
        m = N("smoke"); tc = m.n("ShaderNodeTexCoord").outputs["Object"]; sp = m.n("ShaderNodeSeparateXYZ", {0: tc}); tv = m.n("ShaderNodeValue"); s.val["t"] = tv.outputs[0]; rn = m.rand(); mv = m.n("ShaderNodeCombineXYZ", {0: m.math("ADD", sp.outputs[0], m.math("MULTIPLY", rn, 50.0)), 1: 0.0, 2: m.math("SUBTRACT", sp.outputs[2], m.math("MULTIPLY", tv.outputs[0], .10))}).outputs[0]; no = m.noise(5.0, 5, .6, mv, .8); zz = m.math("DIVIDE", sp.outputs[2], 2.2); wd = m.math("ADD", .035, m.math("MULTIPLY", zz, .26)); x_ = m.math("SUBTRACT", sp.outputs[0], m.math("ADD", m.math("MULTIPLY", m.math("POWER", zz, 1.4), .75), m.math("MULTIPLY", m.math("SUBTRACT", m.noise(1.6, 3, .5, mv), .5), m.math("MULTIPLY", zz, .9))))
        u = m.math("SUBTRACT", 1, m.math("DIVIDE", m.math("ABSOLUTE", x_), wd)); al = m.math("MULTIPLY", m.math("MULTIPLY", m.ramp(m.math("ADD", u, m.math("MULTIPLY", m.math("SUBTRACT", no, .5), 1.6)), 0, .9), m.ramp(zz, .15, 1, .55, 0)), m.ramp(zz, 0, .04)); df = m.n("ShaderNodeBsdfDiffuse", {"Color": (.80, .80, .82, 1)}); tl = m.n("ShaderNodeBsdfTranslucent", {"Color": (.80, .80, .82, 1)}); ad = m.n("ShaderNodeMixShader", {0: .5, 1: df.outputs[0], 2: tl.outputs[0]}); tr = m.n("ShaderNodeBsdfTransparent"); mx = m.n("ShaderNodeMixShader", {0: al, 1: tr.outputs[0], 2: ad.outputs[0]}); m.t.links.new(mx.outputs[0], m.out.inputs[0])
        c = T.B(0); c.add([(-.6, 0, 0), (1.6, 0, 0), (1.6, 0, 2.2), (-.6, 0, 2.2)], [(0, 1, 2, 3)], "plain:777777"); me = c.mesh("wisp"); me.materials.clear(); me.materials.append(m.m); i = np.arange(0, len(s.huts), 5); j = np.arange(3, len(s.town), 21); P = np.r_[s.huts[i, :2], s.town[j, :2]]; s.sm_h = np.r_[i, -j]; s.wsz = r.uniform(.45, 1.1, len(P)); s.wisps = C.Scatter("wisps", np.c_[P, L.z(P[:, 0], P[:, 1]) + np.r_[np.full(len(i), .20), np.full(len(j), .33)]], 0, C.asset_collection("wisp_c", [me]), 0, 0.0); s.wp = P; s.wisps.o.visible_shadow = False
    def face(s, cam, t=0.0):
        """Turns the smoke to the camera and lets it rise."""
        s.wisps.set("rotz", np.arctan2(s.wp[:, 1] - cam[1], s.wp[:, 0] - cam[0]) - math.pi / 2); s.val["t"].default_value = t
    def _trees(s, r, n, seed):
        L = s.L; p = r.uniform(-L.size / 2, L.size / 2, (n * 2, 2)); z = L.z(p[:, 0], p[:, 1]); F0 = s.run.at(s.run.sn["F0"][::-1], p[:, 0] + s.ox, p[:, 1] + s.oy); sl = L.z(p[:, 0], p[:, 1], L.slope()); rd = L.z(p[:, 0], p[:, 1], s.river_d); cl = L.z(p[:, 0], p[:, 1], G.fbm(500, seed + 40, 16, 4)); ok = (z > .24) & (sl < .95) & (rd > .25) & (F0 > .15) & (cl > -.42 + .25 * (F0 < .5)); p, z, F0, cl = p[ok][:n], z[ok][:n], F0[ok][:n], cl[ok][:n]; s.tp = p; s.F0 = F0; u = r.random(len(p)); s.ttu = np.clip(u * .75 + .25 * (.5 - cl), 0, 1); n = L.px; q = lambda v: ((v + L.size / 2) / L.size * n).astype(int).clip(0, n - 1); s.tborn = s.born[q(p[:, 1]), q(p[:, 0])]; s.thed = r.random(len(p)) < .055; s.tts = r.uniform(.55, 1.05, len(p))
        H = np.r_[s.huts[:30, :2], s.town[:, :2]]; f = G.free(s.huts, .30, L.size); g = G.free(s.town, .27, L.size); s.near1 = ~f(p[:, 0], p[:, 1]); s.near2 = ~g(p[:, 0], p[:, 1]); s.dh = np.hypot(p[:, 0] - s.hx, p[:, 1] - s.hy); me = [T.broad(i + 3, c) for i, c in enumerate(("4a6228", "5f7433", "3d5522", "6f8040", "55692c"))] + [T.broad(i + 30, "7f8a68") for i in range(2)] + [A.cypress(i) for i in range(2)] + [T.pine(i, c) for i, c in enumerate(("2f4a2a", "3a5630", "29422a"))]; hi = r.random(len(p)) < ss(4.0, 9.0, z); k = np.where(hi, r.integers(9, 12, len(p)), r.choice([0, 1, 2, 3, 4, 0, 1, 2, 5, 9], len(p))); k = np.where(s.thed & (r.random(len(p)) < .6), r.choice([5, 6, 7, 8], len(p)), k); s.tree = C.Scatter("trees", np.c_[p, z - .03], k, C.asset_collection("tree_c", me), 0, r.uniform(0, 6.28, len(p)))
    def _far(s, seed):
        run = s.run; n = 1300; F = G.Land(np.zeros((n, n)), run.size, 3072); X, Y = F.xy(n); H = run.at(run.H, X.ravel() + 2.5 * G.fbm(n, seed + 1, 60, 5).ravel(), Y.ravel() + 2.5 * G.fbm(n, seed + 2, 60, 5).ravel(), 3).reshape(n, n); H = H + np.clip(H * .5, 0, 6) * .85 * G.fbm(n, seed + 50, 26, 7, .55, True); k = n / run.size; e, _ = G.erode(H * k, 220000, 40, 5); H = np.where(H > .3, e / k, H); F.H = H; s.far = F; F.ground(seed=seed + 60, sand=.12, snow=44, grass=("5d6b33", "74793e", "4a5c2b"), rock=("7d7365", "4e463c")); hs = s.size / 2 - 1.5; ins = (np.abs(X - s.ox) < hs) & (np.abs(Y - s.oy) < hs) & (not s.wide); F.H = np.where(ins, H - 2.5, H); F.paint = G.mixc(F.paint, lin("7d7262") * (1 + .8 * G.fbm(F.px, seed + 61, 200, 4, .7))[..., None], .8 * G.ss(.42, .80, F.up(F.slope()) + .25 * G.fbm(F.px, seed + 62, 60, 5))); s._fields(F)
        s.cov = bpy.data.images.new("cov", 192, 192, float_buffer=True); s.cov.colorspace_settings.name = "Non-Color"; o = F.build(relief=.05, cliff=("4a4034", "a8997c")); o.location = (-s.ox, -s.oy, -.02); s.fland = o; F.H = H; s._wood(o, run.size)
        r = np.random.default_rng(seed); m = 60000; p = r.uniform(-run.size * .45, run.size * .45, (m, 2)); z = F.z(p[:, 0], p[:, 1]); f0 = run.at(run.sn["F0"][::-1], p[:, 0], p[:, 1]); out = (np.abs(p[:, 0] - s.ox) > hs + .5) | (np.abs(p[:, 1] - s.oy) > hs + .5) | s.wide; ok = out & (z > .3) & (z < 42) & (F.z(p[:, 0], p[:, 1], F.slope()) < .9) & (r.random(m) < f0 * 1.3); p, f0 = p[ok], f0[ok]; st = F.z(p[:, 0], p[:, 1], F.slope()) > .20; fl = ~st                # on slopes a wide flat patch would hang in the air: many small ones instead
        q = np.repeat(p[st], 7, 0); q = q + r.uniform(-1.5, 1.5, q.shape); p, f0, small = np.r_[p[fl], q], np.r_[f0[fl], np.repeat(f0[st], 7)], np.r_[np.zeros(fl.sum(), int), np.ones(len(q), int)]; z = F.z(p[:, 0], p[:, 1]); s.fp = p; s.fu = r.random(len(p)); s.ff = f0; s.fcl = C.Scatter("clumps", np.c_[p - (s.ox, s.oy), z - .12], r.integers(0, 6, len(p)) + 6 * small, C.asset_collection("clump_c", [A.clump(i, **(dict(cols=("2f4a2a", "3a5630", "29422a")) if i % 6 >= 4 else {}), **(dict(size=.9, n=6) if i >= 6 else {})) for i in range(12)]), 0, r.uniform(0, 6.28, len(p))); w = G.Land(np.zeros((700, 700)), run.size, 64); xx, yy = w.xy(700); hh = F.z(xx.ravel(), yy.ravel()).reshape(700, 700); near = G.Land(s.L.H, s.size, 64); w.H = hh; s._sea(F)
        T_ = {}; [T_.__setitem__(k, v) for y in range(0, 1001, 50) for k, v in run.towns(y).items()]; P, own, idx = [], [], []                                                     # the other towns
        for k, (x, y, _) in T_.items():
            if k == s.home and not s.wide: continue
            for i in range(230): R = .42 * math.sqrt(i + 1.5); a = i * 2.39996; q, w_ = x + R * math.cos(a) + r.normal(0, .08), y + R * math.sin(a) + r.normal(0, .08); P.append((q - s.ox, w_ - s.oy, float(F.z(q, w_)[0]) - .02)); own.append(k); idx.append(i)
        s.fh = np.array(P); s.fo, s.fi = np.array(own), np.array(idx); s.fh[:, 2] = np.where(s.fh[:, 2] < .1, -5, s.fh[:, 2]); s.fhs = C.Scatter("fartowns", s.fh, 6 + np.arange(len(P)) % 14, bpy.data.collections["town_c"], 0, r.uniform(0, 6.28, len(P)), ["lit"]); s.fhs.set("lit", 0.0)
    def _fields(s, F):
        """Rivers all over the island, painted where the simulation has them."""
        m = F.px; k = m / F.size; M = np.full((m, m), 0, np.float32); seg = rivers(s.run, (-F.size, -F.size, F.size, F.size)); im = Image.new("L", (m, m)); d = ImageDraw.Draw(im); w = 0
        r = np.random.default_rng(4); J = {}; j = lambda x, y: J.setdefault((round(x, 2), round(y, 2)), r.normal(0, .8, 2)) + (x, y)
        for x0, y0, x1, y1, q, tp in seg: a, b = (j(x0, y0) + F.size / 2) * k, (j(x1, y1) + F.size / 2) * k; w = max(2, int((.35 + .55 * math.sqrt(q / 3000)) * 2 * k * (.3 + .7 * tp))); d.line([tuple(a), tuple(b)], fill=255, width=w); d.ellipse((b[0] - w / 2, b[1] - w / 2, b[0] + w / 2, b[1] + w / 2), fill=255)
        M = nd.gaussian_filter(np.asarray(im, np.float32) / 255, 1.6); wob = G.fbm(m, 77, 90, 4); M = ss(.35, .6, nd.map_coordinates(M, np.mgrid[0:m, 0:m] + (wob * 7)[None], order=1)) * (F.up(F.H) > .02); B_ = nd.gaussian_filter(M, 5); F.paint = F.paint * (1 - .35 * np.clip(B_ * 2, 0, 1))[..., None]; F.paint = G.mixc(F.paint, lin("1d5f78"), M)
    def _wood(s, o, size):
        """Forest as colour and grain on far slopes, from the same cover map as the trees."""
        m = o.data.materials[0]; t = m.node_tree; b = next(x for x in t.nodes if x.type == "BSDF_PRINCIPLED"); l = b.inputs["Base Color"].links[0]; src = l.from_socket; q = N("tmp"); im = next(x for x in t.nodes if x.type == "TEX_IMAGE"); uv = im.inputs[0].links[0].from_socket; n, k = t.nodes.new, t.links.new; c = n("ShaderNodeTexImage"); c.image = s.cov; c.interpolation = "Cubic"; k(uv, c.inputs[0]); g = n("ShaderNodeNewGeometry"); v = n("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 2.1; k(g.outputs["Position"], v.inputs["Vector"]); no = n("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = .22; no.inputs["Detail"].default_value = 6; k(g.outputs["Position"], no.inputs["Vector"])
        a = n("ShaderNodeMath"); a.operation = "ADD"; k(c.outputs[0], a.inputs[0]); w = n("ShaderNodeMapRange"); k(no.outputs[0], w.inputs[0]); w.inputs[1].default_value = .3; w.inputs[2].default_value = .7; w.inputs[3].default_value = -.45; w.inputs[4].default_value = .35; k(w.outputs[0], a.inputs[1]); f = n("ShaderNodeMapRange"); k(a.outputs[0], f.inputs[0]); f.inputs[1].default_value = .32; f.inputs[2].default_value = .55; f.inputs[4].default_value = .92; r = n("ShaderNodeValToRGB"); k(v.outputs["Distance"], r.inputs[0]); r.color_ramp.elements[0].color = rgba("4d6430"); r.color_ramp.elements[1].color = rgba("1c2a14"); r.color_ramp.elements[1].position = .75; x = n("ShaderNodeMix"); x.data_type = "RGBA"; I = [i for i in x.inputs if i.enabled]; k(f.outputs[0], I[0]); k(src, I[1]); k(r.outputs[0], I[2]); k(next(z for z in x.outputs if z.enabled), b.inputs["Base Color"]); bpy.data.materials.remove(q.m)
    def _sea(s, F):
        """One sea around the whole island; near the home shore it follows the fine relief."""
        n = 600; S_ = s.size; L = s.L; o = G.sea(L, size=S_, deep="0a3f58", mid="11708a", shore="55b9ae", chop=.03, reach=1.5, foam=.9); m = o.data.materials[0]; q = G.Land(nd.zoom(F.H, .5, order=1), F.size, 64); o2 = G.sea(q, size=6000, deep="0a3f58", mid="11708a", shore="55b9ae", chop=.03, reach=1.5, foam=.9); o2.location = (-s.ox, -s.oy, -.004); me = o2.data; c = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", c); c = c.reshape(-1, 3); s.fsea = (o2,); ins = (not s.wide) & (np.abs(c[:, 0] - s.ox) < S_ / 2 - 1.0) & (np.abs(c[:, 1] - s.oy) < S_ / 2 - 1.0); c[ins, 2] = -3; me.vertices.foreach_set("co", c.ravel()); me.update()
    def detail(s, r):
        L = s.L; sh = r.uniform(-L.size / 2, L.size / 2, (26000, 2)); sz = L.z(sh[:, 0], sh[:, 1]); o = (sz > .2) & (L.z(sh[:, 0], sh[:, 1], s.river_d) > .2) & (L.z(sh[:, 0], sh[:, 1], G.fbm(500, 92, 30, 4)) > -.05) & (np.hypot(sh[:, 0] - s.hx, sh[:, 1] - s.hy) > 2); sh, sz = sh[o], sz[o]; qn = lambda v: ((v + L.size / 2) / L.size * L.px).astype(int).clip(0, L.px - 1); s.sb = s.born[qn(sh[:, 1]), qn(sh[:, 0])]; s.ssz = r.uniform(.10, .30, len(sh)); s.shrub = C.Scatter("shrubs", np.c_[sh, sz - .05], r.integers(0, 6, len(sh)), bpy.data.collections["tree_c"], 0, r.uniform(0, 6.28, len(sh))); n = 2600; p = r.uniform(-L.size / 2, L.size / 2, (60000, 2)); z = L.z(p[:, 0], p[:, 1]); sl = L.z(p[:, 0], p[:, 1], L.slope()); k = L.z(p[:, 0], p[:, 1], G.fbm(500, 91, 18, 4)); ok = ((z > -.25) & (z < .35) & (k > .18)) | ((sl > .7) & (z > .2) & (k > 0)); p, z = p[ok][:n], z[ok][:n]; C.Scatter("rocks", np.c_[p, z], r.integers(0, 5, len(p)), C.asset_collection("rock_c", [A.rock(i) for i in range(5)]), r.uniform(.04, .26, len(p)) * r.uniform(.5, 1, len(p)), r.uniform(0, 6.28, len(p)))

    # ------------------------------------------------------------ any year
    def set_year(s, y):
        run = s.run; pop = run.pop(s.home, y); F = run.forest(y); need = pop / HOUSE; late = ss(s.y_timber, s.y_timber + 120, y); nh = need * (1 - late); nt = need * late; g = lambda n, i: np.clip(n - i, 0, 1); sc = g(nh, np.arange(len(s.huts))); s.hut.set("scl", s.huts[:, 3] * sc ** .5 * 1.0); i = np.arange(len(s.town)); gt = g(nt, i); when = s.y_stone + 260 * s.tu; st = y > when; s.twn.set("kind", np.where(st, 6 + s.tk, s.tk % 6)); pulse = np.where(st, np.clip((y - when) / 12 + .55, 0, 1), 1); s.twn.set("scl", s.town[:, 3] * gt ** .5 * pulse); hy = run.tech.get("council", 1e9); k = float(np.clip((y - hy) / 15, 0, 1)); s.hl.scale = (k * .95 + 1e-4,) * 3; s.hl.hide_render = k <= 0
        R0, yy = s.till; rn = s.reach(y) if y >= 4 else 0.0; ye = float(y if rn >= np.interp(y, yy, R0) - .02 else np.interp(rn, R0, yy)); s.val["year"].default_value = (rn if y >= 1 else 0) / 60;             # fields shrink again when the village does
        s.val["early"].default_value = float(min(1, .35 + y / 8) * (1 - late)) if y > 0 else 0.0; s.val["late"].default_value = float(late); R_ = float(np.sort(np.hypot(s.town[:, 0] - s.hx, s.town[:, 1] - s.hy - .6)[:max(1, int(nt) + 1)])[-1]) if late > 0 else .1; R_ = .35 * R_ + .65 * (1.3 + .36 * math.sqrt(max(nt, 1))) ; s.val["edge0"].default_value = R_ * .74; s.val["edge1"].default_value = R_ * 1.04 + .1
        a = s.sm_h; s.wisps.set("scl", np.where(a >= 0, sc[np.clip(a, 0, len(sc) - 1)] > .5, gt[np.clip(-a, 0, len(gt) - 1)] > .5) * s.wsz * (y >= 1))
        if s.bridge: s.bridge[0].hide_render = not (run.tech.get("carpentry", 1e9) < y < s.y_stone + 90); s.bridge[1].hide_render = y < s.y_stone + 90
        s.boats.set("scl", (np.arange(s.boats.n) < (4 if y < 1 else 3 if y < 200 else 8)) * 1.0); s.sails.set("scl", (np.arange(s.sails.n) * 7 % s.sails.n < np.clip((y - run.tech.get("sail", 1e9)) / 40, 0, 1) * 9) * .62)
        f = run.at(F, s.tp[:, 0] + s.ox, s.tp[:, 1] + s.oy) / np.maximum(s.F0, .05); al = ss(-.05, .05, f - s.ttu * .96); fell = ss(0, 12, y - s.tborn) * ~s.thed; clear = 1.6 + .20 * math.sqrt(max(pop, 1)) * min(1, y / 12 + .25); al = al * (1 - fell) * ~(s.near1 & (late < .5)) * ~(s.near2 & (late > .2)) * (ss(clear - .4, clear + .5, s.dh + 1.5 * (s.ttu - .5)) + .0); al = np.where(s.thed & (s.dh > 1.6) & ~s.near2 & ~s.near1, np.maximum(al, .8 * (y > s.tborn)), al); s.tree.set("scl", s.tts * al)
        if hasattr(s, "fcl"):
            a = np.ones((192, 192, 4), np.float32); a[..., :3] = nd.zoom(F, 2, order=1)[..., None]; s.cov.pixels.foreach_set(a.ravel()); s.cov.update()
            f = run.at(F, s.fp[:, 0], s.fp[:, 1]) / np.maximum(s.ff, .05); s.fcl.set("scl", ss(-.08, .08, f - s.fu * .95) * 1.0); tw = run.towns(y); n = np.array([tw.get(int(k), (0, 0, 0))[2] / HOUSE for k in range(40)]); s.fhs.set("scl", np.clip(n[s.fo] - s.fi, 0, 1) * .95); s.fhs.set("kind", np.where(y > s.y_stone + 260 * ((s.fi * .618) % 1), 6 + np.arange(len(s.fi)) % 14, np.arange(len(s.fi)) % 6))
        s.shrub.set("scl", s.ssz * (ye < s.sb)); s.y = y; return s
