"""Thumbnail of episode 3: a hungry line of people holding an empty basket, each beside a full chest of gold."""


def scene(S):
    S.K.W, S.K.H, S.K.EV = S.W, S.H, S.EV; C, A = S.C, S.A; s = S.Set(1, "dusk", S.CELL, "meadow", 14, 7000, 24, 5); S.houses(s, 1.0, False); c, e = S.chest(), S.empty_basket()
    for i, (x, y, ag) in enumerate(((-2.1, 1.7, 40), (-1.1, 1.15, 62), (0, .85, 30), (1.1, 1.15, 48), (2.1, 1.7, 27))): s.person(x, y, -1.57, "idle", ag, bool(i % 2), stern=True)
    for x, y, q in ((-1.55, .25, .25), (1.55, .25, -.25), (-2.7, .9, .4), (2.7, .9, -.4)): s.item(c, x, y, q, 1.25)
    s.item(e, 0, -.35, .3, 1.5); z = s.z(0, 0); C.point((-1.2, -3.0, z + 2.2), (1, .84, .6), 170, .6); C.point((2.8, -1.8, z + 2.4), (.5, .68, 1), 80, .5)
    return s.cam((0, (0, -4.7, 1.55), (0, .9, 1.18), 34, 5), (1, (0, -4.7, 1.55), (0, .9, 1.18), 34, 5))
