"""Release gate. Any FAIL blocks publishing.  python -m worldlab.qc.check pilot_island teaser"""
import json, re, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def sh(*c): return subprocess.run(c, capture_output=True, text=True)


def flicker(mp4, cuts, w=320, h=180):
    """Frames where the whole picture jumps for one step: recoloured trees, popping light. Finer than the glitch check."""
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE); d = []; old = None
    while len(b := pr.stdout.read(w * h)) == w * h:
        x = np.frombuffer(b, np.uint8).reshape(h, w)[36:140].astype(np.int16)
        if old is not None: d.append(np.abs(x - old).mean())
        old = x
    d = np.array(d); return [i + 1 for i in range(len(d)) if d[i] > 2 * (m := np.median(d[max(0, i - 6):i + 7])) + .8 and min(abs(i + 1 - c) for c in cuts) > 12]


def main(ep, cut):
    run = ROOT / "runs" / ep; mp4 = run / f"{ep}_{cut}.mp4"; spec = json.loads((ROOT / "experiments" / ep / f"{cut}.json").read_text()); tl = json.loads((run / "audio/timeline.json").read_text()); R = []
    ok = lambda n, c, d="": R.append((n, bool(c), str(d)))
    from ..story import facts
    f, *_ = facts.load(run / "sim")
    for c in spec["claims"]: ok(f"claim: {c}", facts.holds(c, f))
    hook = facts.hook_problems(tl); ok("strong first 30 seconds", not hook, hook)
    j = json.loads(sh("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(mp4)).stdout); v = next(s for s in j["streams"] if s["codec_type"] == "video"); a = next(s for s in j["streams"] if s["codec_type"] == "audio")
    ok("1920x1080", (v["width"], v["height"]) == (1920, 1080), f"{v['width']}x{v['height']}"); ok("30 fps", v["avg_frame_rate"] == "30/1"); ok("A/V length", abs(float(v["duration"]) - float(a["duration"])) < .08, f"{v['duration']} / {a['duration']}")
    if cut == "full": ok("10-15 minutes", 600 <= tl["duration"] <= 900, tl["duration"])
    e = sh("ffmpeg", "-hide_banner", "-nostats", "-i", str(mp4), "-vf", "blackdetect=d=0.2:pix_th=0.06,freezedetect=n=0.0004:d=0.4", "-af", "ebur128=peak=true", "-f", "null", "-").stderr
    bl = [x for x in re.findall(r"black_start:([\d.]+)", e) if float(x) < tl["duration"] - .6]; ok("no black gaps", not bl, bl); fz = re.findall(r"freeze_start: ([\d.]+)", e); ok("no frozen video", not fz, fz)
    s = e[e.rindex("Summary:"):]; I = float(re.search(r"I:\s+(-[\d.]+)", s)[1]); P = float(re.search(r"Peak:\s+(-?[\d.]+)", s)[1]); ok("loudness -14 LUFS", abs(I + 14) < 1, I); ok("true peak < -0.5", P < -.5, P)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf", "scale=64:36", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout; x = np.frombuffer(raw, np.uint8).reshape(-1, 36, 64).astype(float); d = np.abs(np.diff(x, axis=0)).mean((1, 2)); cuts = {round(s["start"] * 30) for s in tl["shots"]}
    sp = [i + 1 for i in range(2, len(d) - 2) if d[i] > 5 and d[i] > 5 * np.median(d[max(0, i - 6):i + 7]) and min(abs(i + 1 - c) for c in cuts) > 12]; ok("no one-frame glitches", not sp, sp)
    fl = flicker(mp4, cuts); ok("no flicker", not fl, fl)
    try:                                                    # transcribe the finished file: is every word intelligible over the music?
        import sherpa_onnx
        D = next((Path.home() / ".cache/worldlab/asr").glob("*whisper*")); m = lambda k: str(next(D.glob(k))); r = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=m("*encoder.int8.onnx"), decoder=m("*decoder.int8.onnx"), tokens=m("*tokens.txt")); norm = lambda t: re.sub(r"[^a-z0-9 ]", "", t.lower()).split(); hear = []
        w = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
        for s in tl["shots"]:
            q = r.create_stream(); q.accept_waveform(16000, w[int(s["start"] * 16000):int(s["end"] * 16000)]); r.decode_stream(q); hear.append(q.result.text.strip())
        print("ASR:", *hear, sep="\n  "); want = norm(" ".join(l["text"] for l in tl["lines"])); got = set(norm(" ".join(hear))); num = set((" ".join(facts.W20 + facts.TENS) + " hundred thousand oh first years").split()); isnum = lambda k: k in num or any(k.startswith(t) and k[len(t):] in num for t in facts.TENS[2:]); miss = [k for k in want if k not in got and not isnum(k)]; ok("narration intelligible", len(miss) <= max(3, .015 * len(want)), miss)
    except (ImportError, StopIteration) as x: ok("narration intelligible (ASR unavailable)", False, x)
    for n, c, d in R: print("PASS" if c else "FAIL", n, d)
    (run / "qc.json").write_text(json.dumps([dict(check=n, ok=c, detail=d) for n, c, d in R], indent=1)); return all(c for _, c, _ in R)


if __name__ == "__main__":
    sys.exit(0 if main(*sys.argv[1:3]) else 1)
