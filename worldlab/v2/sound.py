"""Voice, timeline and score of a V2 cut.   python -m worldlab.v2.sound v2_demo demo"""
import json, sys
from pathlib import Path
from ..audio import score, voice

ROOT = Path(__file__).resolve().parents[2]


def main(ep, cut): d = ROOT / "experiments" / ep; spec = json.loads((d / f"{cut}.json").read_text()); A = ROOT / "runs" / ep / "audio"; voice.synth(spec, A); tl = score.mix(A, spec, json.loads((d / "sounds.json").read_text())); print(tl["duration"], "s")


if __name__ == "__main__": main(*sys.argv[1:3])
