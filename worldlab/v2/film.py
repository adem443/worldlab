"""Renders a V2 cut.   python -m worldlab.v2.film v2_demo demo --shard 3/20      or  --still v01:2,v07:5 --scale .5 --out dir"""
import argparse, ctypes, gc, importlib.util, json, resource, time
from pathlib import Path
import bpy
from ..cover import shoot as S
from . import person

ROOT = Path(__file__).resolve().parents[2]
COST = dict(default=1.0)


def setup(w, h, spp):
    s = S.start(w, h, spp); c = s.cycles; c.adaptive_threshold = .04; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transparent_max_bounces = 10; c.use_light_tree = False; c.seed = 7; s.render.use_persistent_data = True; c.sample_clamp_indirect = 4


def slim(o):
    """Gives the painting arrays back to the system before the renderer needs the room."""
    for L in (getattr(o, "L", None), getattr(o, "far", None)):
        if L is not None: L.paint = None
    gc.collect(); ctypes.CDLL("libc.so.6").malloc_trim(0)


def rss(): return int(open("/proc/self/statm").read().split()[1]) * 4096 / 1e9


def main():
    a = argparse.ArgumentParser(); a.add_argument("episode"); a.add_argument("cut"); a.add_argument("--shard", default="0/1"); a.add_argument("--only"); a.add_argument("--step", type=int, default=1); a.add_argument("--scale", type=float, default=1); a.add_argument("--spp", type=int, default=12); a.add_argument("--still"); a.add_argument("--out"); a.add_argument("--span"); a = a.parse_args()
    d = ROOT / "experiments" / a.episode; spec = json.loads((d / f"{a.cut}.json").read_text()); q = importlib.util.spec_from_file_location("shots", d / "shots.py"); M = importlib.util.module_from_spec(q); q.loader.exec_module(M); run = ROOT / "runs" / a.episode; out = Path(a.out or run / "frames"); w, h = round(1920 * a.scale), round(1080 * a.scale); tl = run / "audio/timeline.json"
    L = {s["id"]: s["end"] - s["start"] for s in json.loads(tl.read_text())["shots"]} if tl.exists() else {}; L |= {b: L[x] for x, b in spec["edit"].get("wipe", {}).items() if x in L}
    if a.still: jobs = [(k, float(t)) for k, t in (x.split(":") for x in a.still.split(","))]
    else:                                                                                       # dissolves need a few frames past the cut
        i, n = map(int, a.shard.split("/")); F = [(k, f) for k in L if not a.only or k in a.only.split(",") for f in range(0, round(L[k] * 30) + 12, a.step)]; F = [x for x in F if not a.span or int(a.span.split("-")[0]) <= x[1] < int(a.span.split("-")[1])]; F = F[len(F) * i // n:len(F) * (i + 1) // n]; jobs = [(k, f / 30) for k, f in F]
    cur = None; log = []
    for k, t in jobs:
        p = out / k / f"{round(t * 30):05d}.jpg"
        if p.exists() and not a.still: continue
        if cur != k: b = time.time(); setup(w, h, a.spp); go = M.SHOTS[k](L.get(k, 6.0)); cur = k; slim(getattr(go, "isle", None)); print(k, "built in", round(time.time() - b), "s, holds", round(rss(), 1), "GB", flush=True)
        b = time.time(); person.CLOCK[0] = t; go(t); A = S._exr(f"/tmp/film_{a.shard.replace('/', '_')}_{k}.exr"); p.parent.mkdir(parents=True, exist_ok=True); im = S.develop(A, 1.0, .05, sat=1.0, vig=.16); im.convert("RGB").save(p.with_suffix(".tmp"), "JPEG", quality=95, subsampling=0); p.with_suffix(".tmp").rename(p)
        if getattr(go, "marks", None): p.with_suffix(".json").write_text(json.dumps(go.marks))
        log.append(time.time() - b); print(p.parent.name, p.name, round(log[-1], 1), "s", flush=True)
    if log: print("mean", round(sum(log) / len(log), 1), "s/frame, peak", round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 1), "GB"); (out / f"time_{a.shard.replace('/', '_')}.json").write_text(json.dumps(dict(frames=len(log), mean=sum(log) / len(log), gb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6)))


if __name__ == "__main__":
    main()
