"""python3 -m worldlab.cover <episode> [a b c] [--draft] [--out DIR]: renders the cover alternatives of an episode (experiments/<ep>/covers.py)."""
import argparse, importlib.util, json, time
from . import shoot as S

p = argparse.ArgumentParser(); p.add_argument("episode"); p.add_argument("which", nargs="*", default=["a", "b", "c"]); p.add_argument("--draft", action="store_true"); p.add_argument("--spp", type=int, default=120); p.add_argument("--out"); a = p.parse_args()
ex = S.ROOT / "experiments" / a.episode; q = importlib.util.spec_from_file_location("covers", ex / "covers.py"); m = importlib.util.module_from_spec(q); q.loader.exec_module(m); out = S.Path(a.out) if a.out else S.ROOT / "runs" / a.episode / "covers"
for k in a.which:
    t = time.time(); S.start(*((960, 540) if a.draft else (1920, 1080)), 24 if a.draft else a.spp); finish = getattr(m, k)(); print(k, "scene", round(time.time() - t), flush=True); raw = S.shoot(out / ("tmp_" + k)); S.np.savez(out / f"{k}.npz", *[x.astype("float32") for x in raw]); im = finish(*raw); print(k, "done", round(time.time() - t), "quality", S.save(im, out / f"{k}.jpg", im.size if a.draft else (1920, 1080)), flush=True)
