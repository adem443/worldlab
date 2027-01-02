"""Shot list of the V2 demo: every builder returns go(t) for one shot. Years and numbers come from the simulation run of episode 1."""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
import scenes as E
from worldlab.cover import shoot as S, kit as T
from worldlab.v2 import isle, mats
from worldlab.render.core import Vector as V

ROOT = Path(__file__).resolve().parents[2]
RUN = lambda: isle.Run(str(ROOT / "runs/v2_demo/sim"))
ease = lambda u: u * u * (3 - 2 * u)


def aerial(D, y0, y1, a, b, la, lb, mm, sun=(34, -142, 4.6, "ffe2bd"), sky=("2f6cb8", "c9dbe6"), air=("b9cede", 25, 420, .9), clouds=.45, hold=(.0, .0), marks=False, empty=False, **k):
    """Drone over the home village (coordinates relative to it); the years run while the camera moves."""
    mats.fresh(); T.UNIT[0] = 1.0; T.AIR.update(on=True, col=air[0], near=air[1], far=air[2], amount=air[3], power=.85); run = RUN(); I = isle.Isle(run, **k); S.sun(*sun, 1.0, .6, zenith=sky[0], horizon=sky[1], clouds=clouds); O = V((I.hx, I.hy, 0)); cam = S.lens(tuple(O + V(a)), tuple(O + V(la)), mm); last = [None]
    def go(t):
        u = min(1, max(0, t / D)); q = min(1, max(0, (t - hold[0]) / max(D - hold[0] - hold[1], .1))); y = y0 + (y1 - y0) * q
        if last[0] != y: I.set_year(y); last[0] = y; [x.set("scl", 0.0) for x in (I.hut, I.twn, I.wisps) if empty]
        p = O + V(a).lerp(V(b), u); l = O + V(la).lerp(V(lb), u); cam.location = p; cam.rotation_euler = (l - p).to_track_quat("-Z", "Y").to_euler(); I.face(tuple(p), t); go.year = y
        if marks: bpy.context.view_layer.update(); sc = bpy.context.scene; go.marks = [[round(c, 4) for c in (w.x, 1 - w.y)] + [int(n), int(kk)] for kk, (x, yy, n) in run.towns(y).items() for w in [world_to_camera_view(sc, cam, V((x - I.ox, yy - I.oy, float(max(0, run.at(run.H, x, yy)[0])))))]]
    go.isle = I; return go


DAY = dict(sun=(36, -142, 4.6, "ffe2bd"))
GOLD = dict(sun=(15, -158, 4.8, "ffbe82"), sky=("4a78b4", "f2cfa4"), air=("e6cdb2", 30, 460, .9), clouds=.7)
DAWN = dict(sun=(12, -28, 4.6, "ffc794"), sky=("4f7fb8", "f0cfb0"), air=("dcc9bd", 30, 460, .9), clouds=.7)

SHOTS = dict(
    v01=lambda D: aerial(D, 0, 0, (-4, -46, 7.5), (-1, -25, 4.6), (4, 14, 3.0), (4, 12, 2.0), 30, empty=True, **DAWN),
    v02=E.landing, v03=E.raising,
    v04=lambda D: aerial(D, 1, 40, (-11, -14, 5.2), (-4, -16.5, 6.4), (1.5, 2.5, .4), (2.5, 3, .4), 36, **DAY),
    v05=E.harvest, v06=E.potter,
    v07=lambda D: aerial(D, 100, 517, (40, -300, 250), (75, -330, 265), (105, 95, 0), (105, 95, 0), 34, air=("b4c8da", 260, 2600, .75), sun=(40, -142, 4.6, "fff0d8"), clouds=0, marks=True, wide=True),
    v08=lambda D: aerial(D, 240, 1000, (-9, -23, 12), (-5.5, -21, 10.5), (2.5, 3, .6), (2.8, 3, .6), 40, hold=(1.0, .6), **DAY),
    v09=E.street,
    v10=lambda D: aerial(D, 10, 10, (-5, -18, 5.2), (-4.2, -17.2, 5.0), (4, 10, 1.6), (4, 10, 1.6), 31, **DAY),
    v11=lambda D: aerial(D, 1000, 1000, (-5, -18, 5.2), (-4.2, -17.2, 5.0), (4, 10, 1.6), (4, 10, 1.6), 31, **DAY),
    v12=lambda D: aerial(D, 1000, 1000, (-7, -15, 3.4), (-13, -38, 12), (4, 6, 1.0), (6, 14, 2.4), 32, **GOLD))
