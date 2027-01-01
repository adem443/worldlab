"""Thumbnail of episode 2: two peoples face to face, the northern side thinning out; one child, in purple, belongs to both."""


def scene(S):
    S.K.W, S.K.H, S.K.EV = S.W, S.H, S.EV; math, C = S.math, S.C; s = S.Set(1, "dusk", (60, 24), "meadow", 14, 7000, 24, 5)
    for sd in (-1, 1):
        for i in range(5 if sd < 0 else 16):
            row, k = divmod(i, 5); s.folk("n" if sd < 0 else "s", sd * (1.35 + k * .66 + row * .25), 1.5 + row * 1.05 + k * .24, -.9 if sd < 0 else math.pi + .9, "idle", 30 + i, bool(i % 2), stern=True)
    c = s.person(0, -.75, -1.57, "idle", 7); S.dress(c, "m", 1); z = s.z(0, 0); C.point((-1.5, -2.6, z + 2.2), (1, .86, .66), 130, .5); C.point((-3.5, -.6, z + 2.4), (.45, .65, 1), 110, .5); C.point((3.5, -.6, z + 2.4), (1, .5, .3), 110, .5)
    return s.cam((0, (0, -4.6, 1.05), (0, 2, 1.36), 33, 5), (1, (0, -4.6, 1.05), (0, 2, 1.36), 33, 5))
