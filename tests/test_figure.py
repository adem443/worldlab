"""The figures must look alive and whole: legs stay inside the clothes, feet stay on the ground and do not slide."""
import math, sys
from pathlib import Path
import numpy as np, pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
bpy = pytest.importorskip("bpy")
from mathutils import Matrix, Vector
from worldlab.render import assets as A, core as C

ACTS = ("walk", "carry", "run", "charge", "sit", "cheer", "tend", "spear", "chop", "plant", "talk", "idle")


def fig(act, fem, v=0.0):
    C.reset(64, 36, 1, fps=30); p = A.Person(np.random.default_rng(3), (0, 0, 0), 0.0, fem, 25, act); p.v = v; p.k = 1.0; p.root.scale = (1, 1, 1); return p


def mat(o): return Matrix.LocRotScale(o.location, o.rotation_euler, o.scale)


@pytest.mark.parametrize("fem", (False, True))
@pytest.mark.parametrize("act", ACTS)
def test_legs_stay_inside_the_clothes(act, fem):
    p = fig(act, fem, dict(walk=.9, carry=.9, run=1.9, charge=1.5).get(act, 0)); hem, rb = A.HEM[int(fem)]; worst = 0.0
    for t in np.arange(0, 6, .05):
        p.loc = Vector((p.v * t, 0, 0)); p.pose(t); inv = mat(p.skirt).inverted()
        if act == "sit": continue                                                   # the seated cloth covers the thighs itself
        for bone, r0, r1 in [(b, .086, .063) for b in p.th] + [(b, .062, .060) for b in p.sh]:
            M = mat(bone)
            for u in np.linspace(.3, 1, 8):
                for a in np.linspace(0, 2 * math.pi, 12, False):
                    R = r0 + (r1 - r0) * u; q = inv @ (M @ Vector((R * math.cos(a), R * math.sin(a), -A.LEG * u)))
                    if hem - A.HIP + .01 < q.z < -.08: lim = rb + (.20 - rb) * (q.z + A.HIP - hem) / (.84 - hem); worst = max(worst, math.hypot(q.x, q.y) - lim)
    assert worst < .02, worst


@pytest.mark.parametrize("act", ACTS)
def test_feet_reach_the_ground_and_bones_connect(act):
    p = fig(act, False, dict(walk=.9, carry=.9, run=1.9).get(act, 0)); last = None
    for t in np.arange(0, 4, 1 / 30):
        p.loc = Vector((p.v * t, 0, 0)); p.pose(t); z = [f.location.z for f in p.ft]
        assert min(z) > A.ANKLE - .03 and (act in ("run", "charge") or min(z) < A.ANKLE + .05), (t, z)
        now = [Vector(o.location) for o in (*p.fo, *p.sh, *p.ft)]
        if last: assert max((a - b).length for a, b in zip(now, last)) < .16, t     # no joint ever jumps
        last = now


def test_feet_do_not_slide():
    p = fig("walk", False, .9); D = []
    for t in np.arange(0, 6, 1 / 30):
        p.loc = Vector((p.v * t, 0, 0)); p.pose(t); D.append([(p.loc.x + f.location.x, f.location.z) for f in p.ft])
    D = np.array(D); still = [abs(D[i + 1, j, 0] - D[i, j, 0]) for i in range(len(D) - 1) for j in (0, 1) if D[i, j, 1] < A.ANKLE + .002 and D[i + 1, j, 1] < A.ANKLE + .002]
    assert len(still) > 60 and np.percentile(still, 95) < .006
