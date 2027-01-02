"""Cover engine, part 2: eroded land, painted ground, sea, towns and forests."""
import math
import bpy
import numpy as np
from scipy import ndimage as nd
from ..render import core as C
from . import kit as T
from .kit import lin, N, rgba

ss = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))
mixc = lambda a, b, f: a + (b - a) * f[..., None]


def fbm(n, seed, base=4, oct=7, gain=.5, ridged=False):
    r = np.random.default_rng(seed); out = np.zeros((n, n)); amp = 1.0; tot = 0
    for o in range(oct):
        k = base * 2 ** o + 3
        if k > n: break
        g = nd.zoom(r.normal(size=(k, k)), n / (k - 2), order=3)[:n, :n]; g = g / (np.abs(g).max() + 1e-9); out += amp * ((1 - 2 * np.abs(g)) if ridged else g); tot += amp; amp *= gain
    return out / tot


def erode(H, drops=160000, steps=46, seed=0, cap=5.0, dep=.18, ero=.32):
    """Hydraulic erosion: water drops carry rock downhill and leave gullies, fans and ridges. H in cells of height."""
    n = len(H); r = np.random.default_rng(seed); H = H.copy(); flow = np.zeros_like(H); bs = 16000
    for _ in range(drops // bs):
        p = r.uniform(2, n - 3, (bs, 2)); v = np.zeros((bs, 2)); w = np.ones(bs); sed = np.zeros(bs); sp = np.ones(bs)
        for _ in range(steps):
            i = p.astype(int); f = p - i; a, b = i[:, 0], i[:, 1]; h00, h10, h01, h11 = H[a, b], H[a + 1, b], H[a, b + 1], H[a + 1, b + 1]; g = np.stack([(h10 - h00) * (1 - f[:, 1]) + (h11 - h01) * f[:, 1], (h01 - h00) * (1 - f[:, 0]) + (h11 - h10) * f[:, 0]], 1); h = (h00 * (1 - f[:, 0]) + h10 * f[:, 0]) * (1 - f[:, 1]) + (h01 * (1 - f[:, 0]) + h11 * f[:, 0]) * f[:, 1]
            v = v * .25 - g * .75; L = np.linalg.norm(v, axis=1) + 1e-9; v /= L[:, None]; q = np.clip(p + v, 2, n - 3.001); j = q.astype(int); e = q - j; c, d = j[:, 0], j[:, 1]; h2 = (H[c, d] * (1 - e[:, 0]) + H[c + 1, d] * e[:, 0]) * (1 - e[:, 1]) + (H[c, d + 1] * (1 - e[:, 0]) + H[c + 1, d + 1] * e[:, 0]) * e[:, 1]
            dh = h2 - h; C_ = np.maximum(-dh, .01) * sp * w * cap; up = dh > 0; am = np.where(up, -np.minimum(dh, sed), np.where(sed > C_, -(sed - C_) * dep, np.minimum((C_ - sed) * ero, np.maximum(-dh, 0)))); sed += am
            for da, db, k in ((0, 0, (1 - f[:, 0]) * (1 - f[:, 1])), (1, 0, f[:, 0] * (1 - f[:, 1])), (0, 1, (1 - f[:, 0]) * f[:, 1]), (1, 1, f[:, 0] * f[:, 1])): np.add.at(H, (a + da, b + db), -am * k)
            np.add.at(flow, (a, b), w); sp = np.sqrt(np.maximum(sp * sp - dh * .6, .05)).clip(0, 4); w *= .975; p = q
    return nd.gaussian_filter(H, .6), flow


class Land:
    """Square of land, x right, y up. H is height in units on an n x n grid, paint is the ground colour (linear)."""
    def __init__(s, H, size, px=3072): s.H, s.size, s.n, s.px = H, size, len(H), px; s.paint = None
    def xy(s, n): g = (np.arange(n) + .5) / n * s.size - s.size / 2; return np.meshgrid(g, g)
    def z(s, x, y, A=None): A = s.H if A is None else A; n = len(A); k = lambda q: (np.asarray(q, float) + s.size / 2) / s.size * n - .5; return nd.map_coordinates(A, [np.atleast_1d(k(y)), np.atleast_1d(k(x))], order=1, mode="nearest")
    def slope(s): a, b = np.gradient(s.H, s.size / s.n); return np.hypot(a, b)
    def up(s, A, order=1): return nd.zoom(A, s.px / len(A), order=order)
    def ground(s, tone=None, seed=0, sand=.16, snow=None, rock=("6e6558", "3e3831"), grass=("56702f", "7d8a3f", "3c5426")):
        h = s.up(s.H); sl = s.up(s.slope()); a, b, c = fbm(s.px, seed + 1, 6, 8, .6), fbm(s.px, seed + 2, 24, 7, .65), fbm(s.px, seed + 3, 90, 5, .7); g = mixc(mixc(lin(grass[0]), lin(grass[1]), ss(-.25, .3, a + .4 * b)), lin(grass[2]), ss(.0, .4, b - .3 * a)); g *= (1 + .5 * c)[..., None]
        R = mixc(lin(rock[0]), lin(rock[1]), ss(-.3, .3, b + .5 * c)) * (1 + .6 * c)[..., None]; P = mixc(g, R, ss(.62, 1.0, sl + .35 * b)); P = mixc(P, mixc(lin("dcc79c"), lin("b99f74"), ss(-.2, .4, b)), 1 - ss(sand * .55, sand * 1.25, h + .05 * b))
        if snow is not None: P = mixc(P, lin("e8eef5"), ss(snow - .15, snow + .25, h + .5 * b) * (1 - ss(1.3, 2.0, sl)))
        s.paint = np.clip(P, .004, .95); return s
    def image(s, A, name, raw=False, deep=True):
        """deep = 32 bit; otherwise 8 bit sRGB, a quarter of the memory."""
        n = len(A); im = bpy.data.images.new(name, n, n, float_buffer=deep); im.colorspace_settings.name = "Non-Color" if raw else "Linear Rec.709" if deep else "sRGB"; A = A if deep else np.where(A <= .0031308, A * 12.92, 1.055 * np.maximum(A, 0) ** (1 / 2.4) - .055); q = np.ones((n, n, 4), np.float32); q[..., :3] = A if A.ndim == 3 else A[..., None]; im.pixels.foreach_set(q.ravel()); im.pack() if False else None; return im
    def build(s, edge=None, relief=.022, rough=.92, cliff=("3a322b", "9a8468")):
        """Ground mesh. edge = mask (n x n bool) of the part that exists; None = everything."""
        n = s.n; X, Y = s.xy(n); me = bpy.data.meshes.new("land"); co = np.stack([X, Y, s.H], -1).reshape(-1, 3).astype(np.float32); i = np.arange(n * n).reshape(n, n); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
        if edge is not None: e = edge.ravel(); F = F[e[F].all(1)]
        m = len(F); me.vertices.add(n * n); me.vertices.foreach_set("co", co.ravel()); me.loops.add(4 * m); me.loops.foreach_set("vertex_index", F.ravel().astype(np.int32)); me.polygons.add(m); me.polygons.foreach_set("loop_start", np.arange(0, 4 * m, 4, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(m, bool)); me.update()
        q = N("land"); P = q.n("ShaderNodeTexCoord").outputs["Object"]; uv = q.n("ShaderNodeVectorMath", {0: P, 1: (1 / s.size, 1 / s.size, 0)}, operation="MULTIPLY").outputs[0]; uv = q.n("ShaderNodeVectorMath", {0: uv, 1: (.5, .5, 0)}, operation="ADD").outputs[0]; im = q.n("ShaderNodeTexImage", {"Vector": uv}, interpolation="Cubic", extension="EXTEND"); im.image = s.image(s.paint, "paint", deep=False); d = q.noise(28, 6, .68); c = q.mix(q.ramp(d, .3, .7, .0, .55), im.outputs[0], q.mix(1.0, im.outputs[0], (.45, .45, .45, 1), "MULTIPLY")); nz = q.n("ShaderNodeSeparateXYZ", {0: q.n("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2]; pz = q.n("ShaderNodeSeparateXYZ", {0: P}).outputs[2]; st = q.noise(1.0, 7, .65, vec=q.n("ShaderNodeCombineXYZ", {0: q.n("ShaderNodeSeparateXYZ", {0: P}).outputs[0], 1: 3.0, 2: q.math("ADD", q.math("MULTIPLY", pz, 6.5), q.math("MULTIPLY", q.noise(.8, 5), 3.0))}).outputs[0]); rk = q.mix(q.ramp(st, .32, .66), rgba(cliff[0]), rgba(cliff[1])); rk = q.mix(q.ramp(d, .35, .7, .0, .6), rk, rgba(cliff[0])); c = q.mix(q.ramp(nz, .52, .74, 1, 0), c, rk); me.materials.append(q.done(c, rough, q.bump(d, .8, relief), spec=.2)); o = C.obj(me, "land"); return o


def sea(land, size=400, deep="05293f", mid="0b6a86", shore="39b6b4", chop=.05, foam=1.0, z=0.0, reach=1.9):
    """Sea with a visible bottom near the beach, colour by real depth, and breaking foam along the shore."""
    n = 700; S = land.size * 1.0; g = (np.arange(n) + .5) / n * S - S / 2; X, Y = np.meshgrid(g, g); h = nd.zoom(land.H, n / land.n, order=1)[:n, :n]; dry = h > z; dist = nd.distance_transform_edt(~dry) * S / n; me = bpy.data.meshes.new("sea")
    i = np.arange(n * n).reshape(n, n); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); m = len(F); co = np.stack([X, Y, np.full_like(X, z)], -1).astype(np.float32); k = size / 2
    for a in (0, -1): co[a, :, 1] = (-k if a == 0 else k); co[:, a, 0] = (-k if a == 0 else k)                       # the outer ring runs to the horizon
    me.vertices.add(n * n); me.vertices.foreach_set("co", co.ravel()); me.loops.add(4 * m); me.loops.foreach_set("vertex_index", F.ravel().astype(np.int32)); me.polygons.add(m); me.polygons.foreach_set("loop_start", np.arange(0, 4 * m, 4, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(m, bool)); me.update()
    a = me.attributes.new("far", "FLOAT", "POINT"); a.data.foreach_set("value", dist.ravel().astype(np.float32))
    q = N("sea"); P = q.n("ShaderNodeNewGeometry").outputs["Position"]; f = q.attr("far").outputs["Fac"]; w = q.noise(.9, 4, .6, dist=.6); u = q.math("ADD", f, q.math("MULTIPLY", q.math("SUBTRACT", w, .5), .9)); c = q.mix(q.ramp(u, .0, reach), rgba(shore), rgba(mid)); c = q.mix(q.ramp(u, reach * .8, reach * 4.5), c, rgba(deep)); r1 = q.noise(5.5, 5, .6, dist=1.2); r2 = q.noise(1.1, 4, .55, dist=.8); nor = q.bump(q.math("ADD", q.math("MULTIPLY", r1, .35), r2), .55, chop)
    l = q.math("SINE", q.math("ADD", q.math("MULTIPLY", f, 13.0), q.math("MULTIPLY", q.noise(1.4, 3), 9.0))); fo = q.math("MULTIPLY", q.ramp(l, .55, .98), q.ramp(f, .15, 1.15, 1, 0)); fo = q.math("MAXIMUM", fo, q.ramp(q.math("ADD", f, q.math("MULTIPLY", q.noise(7, 4), .22)), .12, .24, 1, 0)); fo = q.math("MULTIPLY", q.math("MULTIPLY", fo, q.ramp(q.noise(16, 4, .7), .32, .6)), foam, clamp=True)
    b = q.n("ShaderNodeBsdfPrincipled", {"Base Color": q.mix(fo, c, (.86, .92, .93, 1)), "Roughness": q.ramp(fo, 0, 1, .10, .8), "Normal": nor, "Specular IOR Level": .5, "IOR": 1.33}); t = q.n("ShaderNodeBsdfTransparent", {0: (.75, .96, .95, 1)}); x = q.n("ShaderNodeMixShader", {0: q.math("MAXIMUM", q.ramp(f, 0, .8, .35, 1), fo), 1: t.outputs[0], 2: b.outputs[0]}); me.materials.append(q.surface(x.outputs[0])); return C.obj(me, "sea")


# ------------------------------------------------------------------ towns
class Town:
    """Rows of houses along warped ring streets, cut by radial streets; towns share borders where they meet."""
    def __init__(s, x, y, R, seed=0, squash=1.0, rot=0.0, hole=.9, rays=7, grid=False): s.x, s.y, s.R, s.seed, s.sq, s.rot, s.hole, s.rays, s.grid = x, y, R, seed, squash, rot, hole, rays, grid


def place(land, towns, ok, gap=.18, dep=.30, fill=.97, dens=None):
    """-> houses (x, y, z, angle, scale, town) and the street polylines. ok(x, y) -> bool array."""
    H, ST = [], []; cx = np.array([t.x for t in towns]); cy = np.array([t.y for t in towns]); cr = np.array([t.R for t in towns])
    def keep(x, y, k): d = np.hypot(x[:, None] - cx, y[:, None] - cy) / cr; return (d.argmin(1) == k) & (d[:, k] < 1)
    for k, t in enumerate(towns):
        r = np.random.default_rng(t.seed + 50); step = 2 * dep + gap; ph = r.uniform(0, 6.28, 4); ca, sa = math.cos(t.rot), math.sin(t.rot); ray = np.sort((np.arange(t.rays) + r.uniform(-.22, .22, t.rays)) * 6.283 / t.rays)
        warp = lambda a: 1 + .07 * np.sin(2 * a + ph[0]) + .05 * np.sin(3 * a + ph[1]) + .03 * np.sin(5 * a + ph[2])
        for j in range(int(t.R / step) + 2):
            R = t.hole + j * step
            if t.grid: u = np.arange(-t.R, t.R, .01); lines = [(u, np.full_like(u, sg * (t.hole * .5 + j * step)), 1) for sg in (-1, 1)]
            else: a = np.arange(0, 6.283, .012 / max(R, .5) * .8); lines = [(R * warp(a) * np.cos(a), R * warp(a) * np.sin(a) * t.sq, 0)]
            for lx, ly, g in lines:
                X, Y = t.x + lx * ca - ly * sa, t.y + lx * sa + ly * ca; s_ = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]; ST.append((X, Y, k))
                for side in (-1, 1):
                    p = r.uniform(0, .2)
                    while p < s_[-1] - .3:
                        sc = r.uniform(.84, 1.12); w = .40 * sc; i = np.searchsorted(s_, p + w / 2); i = min(i, len(X) - 2); tx, ty = X[i + 1] - X[i], Y[i + 1] - Y[i]; l = math.hypot(tx, ty) + 1e-9; nx, ny = -ty / l, tx / l; x, y = X[i] + side * nx * (gap / 2 + dep / 2) + r.normal(0, .010), Y[i] + side * ny * (gap / 2 + dep / 2) + r.normal(0, .010); p += w * r.uniform(1.0, 1.08) + (r.random() < .07) * .22
                        if g: cut = abs((lx[i] + 50) % 3.0 - 1.5) < .13
                        else: q = math.atan2(ly[i], lx[i]) % 6.283; cut = (np.abs((q - ray + 3.1416) % 6.2832 - 3.1416) * max(R, .3)).min() < .20
                        if cut or r.random() > fill: continue
                        H.append((x, y, math.atan2(ty, tx) + (math.pi if side < 0 else 0) + r.normal(0, .03), sc, k))
            if not t.grid and R < t.R: [ST.append((np.linspace(t.x + (R - step) * math.cos(a + t.rot), t.x + R * math.cos(a + t.rot), 60), np.linspace(t.y + (R - step) * math.sin(a + t.rot), t.y + R * math.sin(a + t.rot), 60), k)) for a in ray]
    H = np.array(H); x, y = H[:, 0], H[:, 1]; kk = H[:, 4].astype(int); d = np.hypot(x[:, None] - cx, y[:, None] - cy) / cr; m = (d.argmin(1) == kk) & (d[np.arange(len(H)), kk] < 1) & ok(x, y)
    H = H[m]; seen = {}; out = []                                                                                          # no two houses in the same spot
    for i, (x, y, *_ ) in enumerate(H):
        c = (int(x // .22), int(y // .22))
        if any((x - u) ** 2 + (y - v) ** 2 < .225 ** 2 for a in (-1, 0, 1) for b in (-1, 0, 1) for u, v in seen.get((c[0] + a, c[1] + b), ())): continue
        seen.setdefault(c, []).append((x, y)); out.append(i)
    return H[out], ST


def thin(H, gap):
    """Fewer, larger houses: keeps one wherever two stand closer than gap."""
    out = []; P = np.zeros((0, 2))
    for i, h in enumerate(H):
        if len(P) == 0 or np.hypot(P[:, 0] - h[0], P[:, 1] - h[1]).min() > gap: out.append(i); P = np.r_[P, h[None, :2]]
    return H[out]


def streets(land, ST, H, col="b9a684", w=.11, yard="8a7a5c"):
    """Paint streets and trodden yards under the houses."""
    n = land.px; k = n / land.size; M = np.zeros((n, n), np.float32); Y = np.zeros((n, n), np.float32); f = lambda q: ((q + land.size / 2) * k).astype(int).clip(0, n - 1); np.add.at(Y, (f(H[:, 1]), f(H[:, 0])), 1); Y = np.clip(nd.gaussian_filter(Y, .30 * k) * (.30 * k) ** 2 * 6.28 * .75, 0, 1)
    for X, Z, _ in ST: M[f(Z), f(X)] = 1
    M = np.clip(nd.gaussian_filter((nd.distance_transform_edt(M == 0) < w * k).astype(np.float32), 1.2), 0, 1) * ss(.25, .6, Y); g = 1 + .35 * fbm(n, 77, 60, 5, .7)[..., None]; land.paint = mixc(mixc(land.paint, lin(yard) * g, Y * .92), lin(col) * g, M)


def scatter(name, me, P, kind, scale, rot, lit=0.0): return C.Scatter(name, P, kind, C.asset_collection(name + "_c", me), scale, rot, ["lit"]).set("lit", lit)


def woods(land, dens, n, seed=0, seed2=3, broad=("4f6b25", "6d7d2c", "3d5a24"), pine=("27452b", "345234"), high=1.4, scale=1.0):
    """dens(x, y) -> 0..1. Broad trees low, pines high."""
    r = np.random.default_rng(seed); p = r.uniform(-land.size / 2, land.size / 2, (n, 2)); p = p[r.random(n) < dens(p[:, 0], p[:, 1])]; z = land.z(p[:, 0], p[:, 1]); me = [T.broad(i + seed2, broad[i % len(broad)]) for i in range(6)] + [T.pine(i + seed2, pine[i % len(pine)]) for i in range(6)]; hi = r.random(len(p)) < ss(high - .7, high + .7, z + r.normal(0, .2, len(p))); scatter("wood", me, np.c_[p, z - .02], np.where(hi, 6, 0) + r.integers(0, 6, len(p)), r.uniform(.65, 1.25, len(p)) * scale, r.uniform(0, 6.28, len(p))); return len(p)


def peaks(n, seed, k=5, drops=200000, cells=1.0):
    """Eroded mountain relief, 0..1."""
    h = (fbm(n, seed, k, 9, .48, True) * .5 + .5) ** 1.7 * .7 + .3 * (fbm(n, seed + 1, 3, 5) * .5 + .5); e, f = erode(h * n * .16 * cells, drops, 55, seed); e -= e.min(); return e / e.max()


def level(land, towns, keep=.25):
    """Calm the ground under a town so that houses stand on terraces, not cliffs."""
    X, Y = land.xy(land.n); S = nd.gaussian_filter(land.H, land.n * .022); m = np.zeros_like(X)
    for t in towns: m = np.maximum(m, 1 - ss(.85, 1.3, np.hypot(X - t.x, Y - t.y) / t.R))
    land.H = land.H * (1 - m * (1 - keep)) + S * m * (1 - keep)


def homes(land, H, pals, kinds=14, lit=0.0, seed=0, name="town", size=1.0):
    """pals: one palette per town index (or a function (x, y, k) -> palette index)."""
    r = np.random.default_rng(seed); from ..v2 import build as A_; L = pals["list"]; me = [(A_.stone(i + 40 * j, p) if p.get("v2") else T.house(i + 40 * j, p)) for j, p in enumerate(L) for i in range(kinds)]; w = pals["pick"](H[:, 0], H[:, 1], H[:, 4].astype(int), r).astype(int); z = land.z(H[:, 0], H[:, 1]); scatter(name, me, np.c_[H[:, :2], z], w * kinds + r.integers(0, kinds, len(H)), H[:, 3] * size, H[:, 2], lit)


def rampart(land, t, R, k="stone:a39a88", roof="roof:8f3f28", gates=(0,), tow=14, h=1.0):
    """Town wall with towers that follows the ground."""
    n = int(6.283 * R / .5); a = np.arange(n) * 6.283 / n; x, y = t.x + R * np.cos(a), t.y + R * np.sin(a); ok = np.ones(n, bool)
    for g in gates: ok &= np.abs((a - g + 3.1416) % 6.2832 - 3.1416) * R > .35
    scatter("rampart", [T.wall_piece(k=k)], np.c_[x, y, land.z(x, y)][ok], np.zeros(ok.sum(), int), 1.0 * h, (a + 1.5708)[ok] + 3.1416); b = np.r_[np.arange(tow) * 6.283 / tow, [g + s * .5 / R for g in gates for s in (-1, 1)]]; x, y = t.x + R * np.cos(b), t.y + R * np.sin(b); scatter("towers", [T.tower(i, k, roof, .62 + .1 * i) for i in range(3)], np.c_[x, y, land.z(x, y)], np.arange(len(b)) % 3, 1.0 * h, b)


def free(H, pad=.34, size=60, n=1200):
    """-> f(x, y): True where no house stands."""
    M = np.ones((n, n), bool); f = lambda q: ((np.asarray(q) + size / 2) / size * n).astype(int).clip(0, n - 1); M[f(H[:, 1]), f(H[:, 0])] = False; D = nd.distance_transform_edt(M) * size / n; return lambda x, y: D[f(y), f(x)] > pad


def smoke(x, y, z, H=7.0, r0=.35, grow=.34, wind=(.55, .15), dens=5.0, col="2b2623", glow=None, seed=0):
    """A rising column of smoke as a real volume, lit by the sun (and by the fire under it)."""
    W = r0 + grow * H + .6; lx, ly = wind; b = T.B(0); x0, x1 = min(0, lx * H) - W, max(0, lx * H) + W; y0, y1 = min(0, ly * H) - W, max(0, ly * H) + W; b.box(((x0 + x1) / 2, (y0 + y1) / 2, H / 2), (x1 - x0, y1 - y0, H), "plain:000000"); q = N("smoke"); tc = q.n("ShaderNodeTexCoord").outputs["Object"]; s = q.n("ShaderNodeSeparateXYZ", {0: tc}); w = q.n("ShaderNodeVectorMath", {0: tc, 1: (seed * 3.1, 0, 0)}, operation="ADD").outputs[0]
    n1 = q.math("SUBTRACT", q.noise(.75, 6, .62, vec=w, dist=.8), .5); z_ = s.outputs[2]; cx = q.math("MULTIPLY", q.math("POWER", q.math("MAXIMUM", q.math("DIVIDE", z_, H), 0), 1.25), lx * H); cy = q.math("MULTIPLY", q.math("DIVIDE", z_, H), ly * H); rr = q.math("ADD", q.math("MULTIPLY", z_, grow), r0); d = q.math("SQRT", q.math("ADD", q.math("POWER", q.math("SUBTRACT", s.outputs[0], cx), 2), q.math("POWER", q.math("SUBTRACT", s.outputs[1], cy), 2))); u = q.math("SUBTRACT", 1, q.math("DIVIDE", d, rr)); u = q.math("ADD", u, q.math("MULTIPLY", n1, 2.6)); den = q.math("MULTIPLY", q.ramp(u, .12, .5), q.math("MULTIPLY", q.ramp(z_, H * .45, H * .98, 1, 0), dens)); den = q.math("MULTIPLY", den, q.math("DIVIDE", r0 + .5, q.math("ADD", rr, .4)))
    v = q.n("ShaderNodeVolumePrincipled", {"Color": rgba(col), "Density": den, "Anisotropy": .35}); q.t.links.new(v.outputs[0], q.out.inputs[1]); me = b.mesh("smoke"); me.materials.clear(); me.materials.append(q.m); o = C.obj(me, "smoke", (x, y, z)); return o


def blaze(land, P, size=1.0, seed=0, power=60):
    """Fire: many tongues of flame with a hot core, and the light they throw."""
    r = np.random.default_rng(seed); q = N("fire"); tc = q.n("ShaderNodeTexCoord").outputs["Object"]; z = q.n("ShaderNodeSeparateXYZ", {0: tc}).outputs[2]; c = q.n("ShaderNodeValToRGB", {0: q.math("DIVIDE", z, .5)}); e = c.color_ramp.elements; e[0].color = (1, .45, .09, 1); e[1].color = (1, .07, .005, 1); em = q.n("ShaderNodeEmission", {0: c.outputs[0], 1: q.ramp(z, 0, .5, 7, 2.2)}); tr = q.n("ShaderNodeBsdfTransparent"); mx = q.n("ShaderNodeMixShader", {0: q.ramp(z, .1, .55, .95, .25), 1: tr.outputs[0], 2: em.outputs[0]}); q.t.links.new(mx.outputs[0], q.out.inputs[0]); me = []
    for k in range(5):
        b = T.B(k)
        for _ in range(26):
            x, y = b.r.normal(0, .10, 2); h = b.r.uniform(.14, .55) * math.exp(-(x * x + y * y) * 14); w = .035 * b.r.uniform(.7, 1.5); lx, ly = b.r.normal(.06, .05), b.r.normal(0, .05); V = []; m = 6
            for i in range(m + 1): u = i / m; rr = w * (1 - u) ** .8 * (1 + .6 * math.sin(u * 3.14)); V += [(x + lx * u * u + rr * math.cos(a) + .02 * math.sin(7 * u + k), y + ly * u * u + rr * math.sin(a), h * u) for a in (0, 1.57, 3.14, 4.71)]
            b.add(V, [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for i in range(m) for j in range(4)], "plain:000000", True)
        a = b.mesh("fire"); a.materials.clear(); a.materials.append(q.m); me.append(a)
    P = np.asarray(P, float); scatter("fire", me, np.c_[P[:, :2], land.z(P[:, 0], P[:, 1]) + P[:, 2]], r.integers(0, 5, len(P)), r.uniform(.8, 1.5, len(P)) * size, r.uniform(0, 6.28, len(P)))
    for x, y, h in P[:: max(1, len(P) // 10)]: C.point((x, y, float(land.z(x, y)[0]) + h + .5), (1, .42, .12), power, .25)
