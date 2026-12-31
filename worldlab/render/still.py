"""Thumbnail still: python -m worldlab.render.still <episode> [--w 3840 --spp 24]  -> runs/<episode>/thumb_scene.png"""
import argparse, importlib.util, json
from . import core as C, island as I
from .run_shot import ROOT
from ..sim.terrain import World


def load(p, n): sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


if __name__ == "__main__":
    import bpy
    a = argparse.ArgumentParser(); a.add_argument("episode"); a.add_argument("--w", type=int, default=3840); a.add_argument("--spp", type=int, default=24); a = a.parse_args(); run, ex = ROOT / "runs" / a.episode, ROOT / "experiments" / a.episode
    C.reset(a.w, a.w * 9 // 16, a.spp); S = load(ex / "shots.py", "shots"); S.W = World.load(run / "sim/world.npz"); S.H = I.History(run / "sim"); S.EV = json.loads((run / "sim/events.json").read_text())
    up = load(ex / "thumb.py", "thumb").scene(S); up(0); bpy.context.scene.render.filepath = str(run / "thumb_scene.png"); bpy.ops.render.render(write_still=True)
