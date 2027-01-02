"""Thumbnail of episode 4: settler 62 in gold beside her own daughter-of-daughters, all of one age, in front of the graves of the first hundred."""


def scene(S):
    S.K.W, S.K.H, S.K.EV = S.W, S.H, S.EV; C, A = S.C, S.A; S.OLD[0] = False; s = S.Set(1, "dusk", S.CELL, "meadow", 14, 7000, 24, 5); S.houses(s, 1.0, False)
    for i in range(15): s.item(A.mound(i), -5.6 + 1.9 * (i % 7), 3.0 + 1.9 * (i // 7), 1.57, .95)
    s.her(0, .2, -1.57); z = s.z(0, 0); C.point((-1.3, -3.0, z + 2.3), (1, .86, .62), 190, .6); C.point((2.6, -1.2, z + 2.6), (.5, .68, 1), 110, .5)
    return s.cam((0, (0, -3.3, 1.45), (0, .9, 1.20), 36, 5), (1, (0, -3.3, 1.45), (0, .9, 1.20), 36, 5))
