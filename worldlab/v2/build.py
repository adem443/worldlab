"""Architecture of the three ages the run really reached: brushwood huts, timber houses (carpentry), stone houses with clay tiles (masonry + ceramics), and the works of a town. One unit is 20 m."""
import math
import numpy as np
from ..cover.kit import B, gable, windows, house

STONE = dict(roof=["8c5b42", "9c6c50", "7c4d39", "a67f62"], wall=["cdbf9f", "bfae8c", "d8ccb0", "b5a78a"], steep=.40, kind="stone"); TIMBER = dict(roof=["8d7a52", "7c6a46", "9a865c"], wall=["a08258", "8d7049", "b0946a"], steep=.85)


def thatch(b, L, d, z, rise, r, ov=.05, col="straw:a89262", rows=9, fine=1):
    """Roof of real bundles: short blades in overlapping courses, ragged at the eaves."""
    for sd in (-1, 1):
        gable_ = d / 2 + ov
        for i in range(rows):
            u = i / rows; n = int(L / .0085 * fine); x = r.uniform(-L / 2 - ov, L / 2 + ov, n); uu = u + r.uniform(-.03, .03, n); y = gable_ * (1 - uu); zz = z - rise * ov / (d / 2) + (rise * gable_ / (d / 2)) * uu; l = r.uniform(.12, .17, n) * gable_ / .2; w = r.uniform(.004, .008, n) / fine ** .8; k = math.hypot(gable_, rise * gable_ / (d / 2)); dy, dz = gable_ / k, -(rise * gable_ / (d / 2)) / k; j = r.normal(0, .010, n) / fine ** .3; up = .014 + r.uniform(0, .010, n); V = np.stack([np.stack([x - w, sd * (y - dy * l * .35), zz - dz * l * .35 + up * .6], 1), np.stack([x + w, sd * (y - dy * l * .35), zz - dz * l * .35 + up * .6], 1), np.stack([x + w + j, sd * (y + dy * l * .65), zz + dz * l * .65 + up], 1), np.stack([x - w + j, sd * (y + dy * l * .65), zz + dz * l * .65 + up], 1)], 1).reshape(-1, 3); b.add(V, [(4 * q, 4 * q + 1, 4 * q + 2, 4 * q + 3) for q in range(n)], col)
        b.add([(-L / 2 - ov, sd * gable_, z - rise * ov / (d / 2)), (L / 2 + ov, sd * gable_, z - rise * ov / (d / 2)), (L / 2 + ov, 0, z + rise), (-L / 2 - ov, 0, z + rise)], [(0, 1, 2, 3)], "wood:5f5033")
    n = int(L / .01 * fine); x = r.uniform(-L / 2 - ov, L / 2 + ov, n); b.add(np.stack([np.stack([x - .01 / fine, np.full(n, -.05), np.full(n, z + rise - .01)], 1), np.stack([x + .01 / fine, np.full(n, -.05), np.full(n, z + rise - .01)], 1), np.stack([x + .01 / fine, np.zeros(n), np.full(n, z + rise + .030)], 1), np.stack([x - .01 / fine, np.full(n, .05), np.full(n, z + rise + .0)], 1)], 1).reshape(-1, 3), [(4 * q, 4 * q + 1, 4 * q + 2, 4 * q + 3) for q in range(n)], col)


def hut(seed, fine=1):
    """Low brushwood hut: posts, woven wall, thatch. Footprint about 7 x 4.5 m."""
    b = B(seed); r = b.r; L, d, h, rise = r.uniform(.30, .40), r.uniform(.21, .25), .078, r.uniform(.13, .16); b.box((0, 0, h / 2 - .02), (L, d, h + .04), "wall:8f7448"); b.add([(-L / 2, -d / 2, h), (-L / 2, d / 2, h), (-L / 2, 0, h + rise), (L / 2, -d / 2, h), (L / 2, d / 2, h), (L / 2, 0, h + rise)], [(2, 1, 0), (3, 4, 5)], "wall:7d6540")
    for x in np.arange(-L / 2, L / 2 + .01, .034): [b.box((x + r.normal(0, .003), s * (d / 2 + .003), h / 2), (.007, .009, h + .02), "wood:4f3a26") for s in (-1, 1)]
    for z in (.02, .045, .066): [b.box((0, s * (d / 2 + .004), z), (L, .006, .006), "wood:6b5034") for s in (-1, 1)]
    b.box((r.uniform(-.06, .06), -d / 2 - .004, .04), (.045, .012, .075), "plain:15100b"); thatch(b, L, d, h, rise, r, fine=fine); [b.box((r.uniform(-.25, .25), -d / 2 - r.uniform(.05, .12), .01), (.06, .012, .012), "wood:5d4530", r.uniform(0, 3)) for _ in range(4)]; return b.mesh("hut")


def timber(seed):
    """Framed house on a stone sill, daubed panels, thatched."""
    b = B(seed); r = b.r; L, d, h, rise = r.uniform(.38, .52), r.uniform(.25, .29), r.choice([.13, .13, .22]), r.uniform(.15, .19); wall = "wall:" + str(r.choice(TIMBER["wall"])); b.box((0, 0, -.13), (L + .02, d + .02, .30), "stone:8f8672"); b.box((0, 0, h / 2), (L, d, h), wall); b.add([(-L / 2, -d / 2, h), (-L / 2, d / 2, h), (-L / 2, 0, h + rise), (L / 2, -d / 2, h), (L / 2, d / 2, h), (L / 2, 0, h + rise)], [(2, 1, 0), (3, 4, 5)], wall); w = "wood:453120"
    for x in np.linspace(-L / 2, L / 2, 6): [b.box((x, s * d / 2, h / 2), (.014, .014, h), w) for s in (-1, 1)]
    for z in (.02, h * .5, h): b.box((0, 0, z), (L + .012, d + .012, .012), w)
    b.box((r.uniform(-.1, .1), -d / 2 - .003, .05), (.05, .012, .09), "plain:1a120b"); windows(b, L, d, 0, max(1, int(h / .1)), .105, r, .4); thatch(b, L, d, h, rise, r, col="straw:98845a"); return b.mesh("timber")


def stone(seed):
    """Limestone house under clay tiles, one to three floors, often with a lower wing and an outside stair."""
    b = B(seed); r = b.r; w, d = r.uniform(.34, .48), r.uniform(.25, .32); fl = int(r.choice([1, 2, 2, 2, 3])); h = fl * .125 + .02; W = "stone:" + str(r.choice(STONE["wall"])); R = "roof:" + str(r.choice(STONE["roof"])); rise = d * .20
    b.box((0, 0, h / 2 - .2), (w, d, h + .4), W); b.add([(-w / 2, -d / 2, h), (-w / 2, d / 2, h), (-w / 2, 0, h + rise), (w / 2, -d / 2, h), (w / 2, d / 2, h), (w / 2, 0, h + rise)], [(2, 1, 0), (3, 4, 5)], W); windows(b, w, d, .02, fl, .125, r, .55); gable(b, -w / 2, w / 2, d, h, rise, R, 11, .030); b.box((r.uniform(-.1, .1), -d / 2 - .002, .052), (.055, .012, .10), "wood:3a2818")
    if r.random() < .7: w2, d2, h2 = w * r.uniform(.5, .7), d * .8, .125 * r.integers(1, fl + 1); sx = r.choice([-1, 1]) * (w - w2) / 2; b.box((sx, d / 2 + d2 / 2, h2 / 2 - .2), (w2, d2, h2 + .42), W); q = B(seed + 1); gable(q, -d2 / 2 - .05, d2 / 2, w2, 0, w2 * .2, R, 8, .026); b.add([(sx - p[1], d / 2 + d2 / 2 + p[0], h2 + .01 + p[2]) for p in q.v], q.f, R); b.add([(sx - w2 / 2, d / 2 + d2, h2), (sx + w2 / 2, d / 2 + d2, h2), (sx, d / 2 + d2, h2 + w2 * .2)], [(2, 1, 0)], W)
    if fl > 1 and r.random() < .5: [b.box((w / 2 + .03, -d / 2 + .05 + .022 * i, .0105 * i), (.06, .024, .021 * (i + 1)), W) for i in range(9)]
    if r.random() < .5: x = r.uniform(-.12, .12); [b.box((x + s * .075, -d / 2 - .13, .05), (.0045, .0045, .13), "wood:5a4230") for s in (-1, 1)]; c = str(r.choice(["a5573f", "c4a878", "b98c4f", "8c7a5a"])); b.add([(x - .09, -d / 2, .15), (x + .09, -d / 2, .15), (x + .09, -d / 2 - .15, .112), (x - .09, -d / 2 - .15, .112)], [(0, 1, 2, 3)], "plain:" + c)
    if r.random() < .6: b.box((r.uniform(-.1, .1), .05, h + rise + .01), (.045, .045, .07), W)
    return b.mesh("stone")


def hall():
    """Council hall: a broad stone house with a porch of plain posts, on a stepped base."""
    b = B(5); W = "stone:d6caad"; [b.box((0, 0, -.12 + .03 * i), (1.30 - .07 * i, .84 - .07 * i, .30), "stone:b8ab8e") for i in range(4)]; z = .12; b.box((0, .06, z + .17), (.94, .50, .34), W); [b.box((x, -.26, z + .15), (.045, .045, .30), W) for x in np.linspace(-.44, .44, 7)]; b.box((0, -.26, z + .315), (.98, .07, .05), W); b.add([(-.49, -.30, z + .34), (-.49, .32, z + .34), (-.49, .01, z + .47), (.49, -.30, z + .34), (.49, .32, z + .34), (.49, .01, z + .47)], [(2, 1, 0), (3, 4, 5)], W); b.v = b.v; q = B(6); gable(q, -.49, .49, .62, 0, .13, "roof:9a5a3a", 14, .03); b.add([(p[0], p[1] + .01, z + .34 + p[2]) for p in q.v], q.f, "roof:9a5a3a"); windows(b, .94, .5, z + .05, 1, .2, b.r, .0); [b.box((x, -.192, z + .10), (.07, .01, .18), "wood:33231a") for x in (-.25, 0, .25)]; return b.mesh("hall")


def boat(seed, sail=False):
    """Open plank boat; with a square sail once the run knows sailing."""
    b = B(seed); n, m = 17, 9; L, W, H = (.55, .15, .075) if sail else (.34, .075, .038); V = []
    for o in (0, .006):
        for i in range(n): u = i / (n - 1) * 2 - 1; w = W * (1 - abs(u) ** 2.4) ** .8; h = H * (1 + .75 * abs(u) ** 3); V += [(u * L / 2, w / 2 * math.sin((j / (m - 1) - .5) * math.pi) * (1 - o / max(w, .02)), h * (1 - math.cos((j / (m - 1) - .5) * math.pi) * (1 - o * 4)) - H * .4) for j in range(m)]
    f = lambda k, flip: [(k + i * m + j, k + i * m + j + 1, k + (i + 1) * m + j + 1, k + (i + 1) * m + j)[:: -1 if flip else 1] for i in range(n - 1) for j in range(m - 1)]; b.add(V, f(0, 0) + f(n * m, 1), "wood:6a4a2e"); [b.box((x * L, 0, H * .35), (.012, W * .8, .006), "wood:8a6a45") for x in (-.22, .0, .22)]
    if sail:
        b.ring([(.008, 0), (.005, .50)], "wood:5a4028", 8); k = 9; S = [((.035 * math.sin(math.pi * (j / (k - 1))) * (1 - .5 * i / (k - 1)) + .006), (j / (k - 1) - .5) * .36 * (1 - .12 * i / (k - 1)), .13 + .31 * i / (k - 1)) for i in range(k) for j in range(k)]; b.add(S, [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(k - 1) for j in range(k - 1)], "leafless:d9ccb0", True); b.box((0, 0, .445), (.008, .36, .008), "wood:5a4028")
    return b.mesh("boat")


def rock(seed):
    from mathutils import Vector, noise
    import bmesh, bpy
    from ..cover.kit import mat
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1); r = np.random.default_rng(seed); s = r.uniform(.6, 1.2, 3) * (1, 1, .7); o = Vector(r.uniform(-50, 50, 3))
    for v in bm.verts: p = v.co.copy(); k = .75 + .55 * noise.noise(p * .9 + o) + .28 * abs(noise.noise(p * 2.3 + o)) + .08 * noise.noise(p * 7 + o); v.co = Vector((p.x * k * s[0], p.y * k * s[1], p.z * k * s[2]))
    me = bpy.data.meshes.new("rock"); bm.to_mesh(me); bm.free(); me.materials.append(mat("rock:a39a86")); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); return me


def cypress(seed):
    b = B(seed); r = b.r; H = r.uniform(.55, .80); b.ring([(.016, -.1), (.010, .12)], "wood:4a3a2a", 6); n = 1500; u = r.random(n) ** .8; R = .070 * np.sin(np.clip(u * .93 + .07, 0, 1) * math.pi) ** .6 * (1 - .35 * u); a = r.uniform(0, 6.28, n); P = np.stack([np.cos(a) * R, np.sin(a) * R, .05 + u * H], 1) + r.normal(0, .004, (n, 3)); t = np.stack([-np.sin(a), np.cos(a), np.zeros(n)], 1); up = np.stack([np.cos(a) * .25, np.sin(a) * .25, np.ones(n)], 1); s = .017 * r.uniform(.7, 1.3, n)[:, None]; b.add(np.stack([P - up * s, P + t * s * .5, P + up * s * 1.3, P - t * s * .5], 1).reshape(-1, 3), [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)], "leaf:2b3f22"); return b.mesh("cypress")


def clump(seed, cols=("3f5a24", "52702c", "33501f", "5f7a34"), size=3.0, n=46):
    """A patch of distant forest: many light crowns in one mesh."""
    b = B(seed); r = b.r; P = r.uniform(-size / 2, size / 2, (n, 2))
    for i, (x, y) in enumerate(P):
        h = r.uniform(.34, .62); R = r.uniform(.15, .25); m = 64; p = r.normal(size=(m, 3)); p /= np.linalg.norm(p, axis=1)[:, None]; p[:, 2] = np.abs(p[:, 2]) * 1.1 - .25; q = np.array([x, y, h]) + p * R * r.uniform(.8, 1.1, (m, 1)); u = np.cross(p, r.normal(size=(m, 3))); u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(p, u); s = r.uniform(.045, .085, (m, 1)); b.add(np.stack([q - u * s, q + v * s, q + u * s, q - v * s], 1).reshape(-1, 3), [(4 * j, 4 * j + 1, 4 * j + 2, 4 * j + 3) for j in range(m)], "leaf:" + cols[i % len(cols)])
    return b.mesh("clump")
