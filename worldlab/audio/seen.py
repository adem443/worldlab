"""What is in the picture of every shot -> experiments/<episode>/sounds.json. The environment sound is built from this, so a fire
is heard only while a fire is seen.     python -m worldlab.audio.seen <episode> [--part 0/4]"""
import argparse, importlib.util, json, math, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def look_at(episode, ids):
    import bpy
    from bpy_extras.object_utils import world_to_camera_view as view
    from mathutils import Vector
    from ..render import assets as A, core as C, island as I
    from ..sim.terrain import World
    run = ROOT / "runs" / episode / "sim"; out = {}
    for k in ids:
        C.reset(64, 36, 1, fps=30); A.SCENE.update(flames=[], people=[], look=None, aerial=False, mode=None)
        sp = importlib.util.spec_from_file_location("shots", ROOT / "experiments" / episode / "shots.py"); S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
        S.W = World.load(run / "world.npz"); S.H = I.History(run); S.EV = json.loads((run / "events.json").read_text()); up = S.SHOTS[k](5.0); sc = bpy.context.scene; fire = people = chop = 0
        for t in (.3, 2.5, 4.7):
            up(t); bpy.context.view_layer.update(); cam = sc.camera; seen = lambda p, m=.08: (lambda q: q.z > 0 and -m < q.x < 1 + m and -m < q.y < 1 + m)(view(sc, cam, Vector(p))); far = lambda p: (Vector(p) - cam.location).length
            fl = [(f.t[0].location, f.s) for f in A.SCENE["flames"] if f.t[0].scale.x > .02]; fire = max([fire] + [min(1.0, max(0.0, 5.5 * min(s, 1.6) / max(far(p), 1))) for p, s in fl if seen(p)])
            P = [p for p in A.SCENE["people"] if p.root.scale.x > .05 and seen(p.loc + Vector((0, 0, 1)), .02) and far(p.loc) < 45]; people = max(people, len(P)); chop = max(chop, sum(p.act == "chop" and far(p.loc) < 30 for p in P))
        out[k] = dict(look=A.SCENE["look"], aerial=A.SCENE["aerial"], mode=A.SCENE["mode"], fire=round(fire, 2) if fire > .04 else 0, people=people, chop=chop)
    return out


def main():
    a = argparse.ArgumentParser(); a.add_argument("episode"); a.add_argument("--part", default="0/1"); a.add_argument("--out"); a = a.parse_args(); i, n = map(int, a.part.split("/")); d = ROOT / "experiments" / a.episode
    ids = [s["id"] for s in json.loads((d / "full.json").read_text())["shots"]][i::n]; out = look_at(a.episode, ids)
    Path(a.out or d / "sounds.json").write_text(json.dumps(out, indent=0))


if __name__ == "__main__":
    main()
