"""Thumbnail scene of the pilot: a full basket, and two villages that march anyway (first war of the run: year 219)."""


def scene(S):
    """S: the episode's shots module, world already loaded. Returns the update function of a still."""
    A, C, math = S.A, S.C, S.math; s = S.Set(1, "dusk", (75, 47), "stumps", 8, 5000, 26, 5); sp, to = A.spear(), A.torch_mesh(); L = []
    for sd in (-1, 1):
        for i in range(14):
            row, k = divmod(i, 5); x = sd * (1.55 + k * .62 + row * .25 + s.r.uniform(-.08, .08)); y = 1.9 + row * 1.15 + k * .22; t = i in (1, 8, 10)
            p = s.person(x, y, 0 if sd < 0 else math.pi, "spear", carry=to if t else sp, stern=True, fem=bool(i % 3 == 2))
            if t: L.append((A.Flame(p.loc, .42, 0, i), p, C.point((0, 0, 0), (1, .47, .16), 90, .1), sd))
    b = s.put(A.basket(3, ["fruit_r", "fruit_o", "fruit_y"]), 0, -.55, .4, 1.9); l = C.point((-.9, -2.2, s.z(0, 0) + 2.0), (1, .84, .60), 95, .5)
    def go(t):
        for f, p, q, sd in L: k = p.tip(); f.move(k); f.update(t); q.location = k + C.Vector((-sd * .12, -.25, .3))
    s.fn.append(go); z = s.z(0, 0); return s.cam((0, (0, -5.0, 1.02), (0, 2, 1.42), 33, 5), (1, (0, -5.0, 1.02), (0, 2, 1.42), 33, 5))
