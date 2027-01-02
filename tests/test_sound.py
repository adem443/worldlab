"""The environment sound belongs to the picture: a fire is heard only while a fire is seen."""
import json, sys
from pathlib import Path
import numpy as np, pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); ROOT = Path(__file__).resolve().parents[1]
score = pytest.importorskip("worldlab.audio.score")


def shot(**k): return dict(dict(look="night", aerial=False, mode="meadow", fire=0, people=0, chop=0), **k)


def test_fire_stops_with_its_shot():
    ids = ["a", "b", "c", "d"]; tl = dict(duration=12.0, shots=[dict(id=k, start=3.0 * i, end=3.0 * i + 3) for i, k in enumerate(ids)]); spec = dict(shots=[dict(id=k, amb="night") for k in ids])
    seen = dict(a=shot(), b=shot(fire=.8), c=shot(aerial=True), d=shot(look="day")); none = {k: dict(v, fire=0) for k, v in seen.items()}; A, B = score.Bus(12), score.Bus(12); score.bed(tl, spec, seen, A); score.bed(tl, spec, none, B)
    d = np.abs(A.b - B.b).max(1); t = np.arange(len(d)) / score.SR; on = (t > 2.94) & (t < 6.06); assert d[on].max() > .05 and d[~on].max() == 0


@pytest.mark.parametrize("p", sorted(ROOT.glob("experiments/*/sounds.json")), ids=lambda p: p.parent.name)
def test_every_shot_is_described(p):
    d = json.loads(p.read_text()); assert [s["id"] for s in json.loads((p.parent / "full.json").read_text())["shots"]] == list(d)
