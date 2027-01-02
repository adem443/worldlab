"""V2 edit: counters, map marks, comparison wipe, captions, titles, mastering.   python -m worldlab.v2.edit v2_demo demo [--stills 3,20 --out x]"""
import argparse, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from . import clock
from ..edit.assemble import font, shadow_text, srt, loudnorm

ROOT = Path(__file__).resolve().parents[2]
WHITE, DIM = (255, 255, 255, 255), (232, 234, 236, 215)
ease = lambda u: (lambda x: x * x * (3 - 2 * x))(float(np.clip(u, 0, 1)))


def put(im, xy, s, size, w, wd, col, a, anchor="ls", track=0.0):
    f = font(size, w, wd)
    if not track: shadow_text(im, xy, s, f, col, anchor, alpha=a); return f.getlength(s)
    x = xy[0] - (sum(f.getlength(c) + track for c in s) - track) * {"l": 0, "m": .5, "r": 1}[anchor[0]]; x0 = x
    for c in s: shadow_text(im, (x, xy[1]), c, f, col, "ls", alpha=a); x += f.getlength(c) + track
    return x - x0


def hud(im, yr, st, sp, a, ac, home):
    """Year on the left, then two or three figures on one base line, and a hairline that shows where we are in the thousand years."""
    k = im.size[1] / 1080 * 1.12; yr = int(round(yr)); s = st[min(yr, len(st) - 1)]; x, y = 88 * k, 150 * k; d = ImageDraw.Draw(im)
    put(im, (x + 2 * k, y - 78 * k), "YEAR", 21 * k, 620, 108, DIM, a, track=3.2 * k); w = max(put(im, (x - 3 * k, y), str(yr), 92 * k, 560, 92, WHITE, a), 128 * k); cx = x + w + 34 * k; d.line((cx, y - 92 * k, cx, y + 2 * k), fill=(255, 255, 255, int(120 * a)), width=max(1, round(1.6 * k))); cx += 32 * k
    rows = [("PEOPLE", f"{s['pop']:,}"), ("VILLAGES", str(s["settlements"])), ("FOREST", f"{s['forest'] * 100:.0f}%")][:sp.get("rows", 3)]
    if sp.get("home"): rows = [("THIS TOWN" if yr >= 600 else "THIS VILLAGE", f"{int(round(np.interp(yr, *home))):,}"), ("WHOLE ISLAND", f"{s['pop']:,}")]
    for lab, v in rows: w1 = put(im, (cx, y - 46 * k), lab, 21 * k, 640, 104, DIM, a, track=2.4 * k); w2 = put(im, (cx - 1 * k, y), v, 46 * k, 620, 98, WHITE, a); cx += max(w1, w2, 96 * k) + 40 * k
    W = 560 * k; yy = y + 34 * k; d.line((x, yy, x + W, yy), fill=(255, 255, 255, int(85 * a)), width=max(1, round(2 * k))); p = x + W * yr / 1000; d.line((x, yy, p, yy), fill=ac + (int(255 * a),), width=max(2, round(4 * k))); r = 6 * k; d.ellipse((p - r, yy - r, p + r, yy + r), fill=ac + (int(255 * a),))
    for v in (0, 250, 500, 750, 1000): d.line((x + W * v / 1000, yy, x + W * v / 1000, yy + 7 * k), fill=(255, 255, 255, int(110 * a)), width=max(1, round(1.6 * k)))


def captions(im, t, tl):
    W, H = im.size; k = H / 1080
    for l in tl["lines"]:
        if not (l["start"] - .08 <= t < l["end"] + .25): continue
        out, cur = [], []                                                                     # split at sentence ends and at about 44 letters
        for w in l["words"]:
            if cur and (len(" ".join(x[0] for x in cur)) + len(w[0]) > 44 or cur[-1][0][-1] == "," and len(" ".join(x[0] for x in cur)) > 26 or cur[-1][0][-1] in ".?!" and len(" ".join(x[0] for x in cur)) > 16): out.append(cur); cur = []
            cur.append(w)
        out.append(cur)
        if len(out) > 1 and len(out[-1]) < 3 and len(" ".join(x[0] for x in out[-2] + out[-1])) < 56: z = out.pop(); out[-1] = out[-1] + z
        c = next((c for i, c in enumerate(out) if i == len(out) - 1 or t < out[i + 1][0][1] - .04), out[-1]); s = " ".join(x[0] for x in c); a = ease((t - c[0][1] + .08) / .14); f = font(43 * k, 560, 100); tw = f.getlength(s); x, y = W / 2, H * .915
        g = Image.new("L", (int(tw + 160 * k), int(150 * k))); ImageDraw.Draw(g).text((g.size[0] / 2, 95 * k), s, font=f, fill=255, anchor="ms", stroke_width=int(8 * k)); g = g.filter(ImageFilter.GaussianBlur(14 * k)).point(lambda v: min(int(v * .75 * a), 190)); im.paste(Image.new("RGBA", g.size, (0, 0, 0, 255)), (int(x - g.size[0] / 2), int(y - 95 * k)), g); shadow_text(im, (x, y), s, f, WHITE, "ms", alpha=a)


def marks(im, M, a, ac, home=0):
    """One ring per village; its size follows the number of people."""
    W, H = im.size; k = H / 1080; d = ImageDraw.Draw(im)
    for x, y, n, i in M:
        if n < 1: continue
        r = (5 + 1.05 * n ** .5) * k; x, y = x * W, y * H; c = ac if i == home else (255, 255, 255); d.ellipse((x - r, y - r, x + r, y + r), fill=c + (int(46 * a),), outline=c + (int(235 * a),), width=max(2, round(2.6 * k))); q = 3.2 * k; d.ellipse((x - q, y - q, x + q, y + q), fill=c + (int(255 * a),))
        if i == home: d.line((x, y + r, x, y + r + 34 * k), fill=c + (int(220 * a),), width=max(1, round(2 * k))); put(im, (x, y + r + 58 * k), "FIRST VILLAGE", 20 * k, 640, 106, WHITE, a, "ms", track=2 * k)


def _frame(job):
    n, (C, tl, st, home, src, (W, H), step) = job; t = n / 30; sh = next(s for s in tl["shots"][::-1] if t >= s["start"] - 1e-6); u = t - sh["start"]; i = tl["shots"].index(sh); L = sh["end"] - sh["start"]; I = sh["id"]; N = round(sh["start"] * 30); D = 11
    def load(s, k, ext=".jpg"): return Path(src) / s / f"{max(0, k) // step * step:05d}{ext}"
    def pic(s, k): im = Image.open(load(s, k)).convert("RGB"); im = im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS); return np.asarray(im, np.float32) / 255
    k = n - N; a = pic(I, k); two = C.get("wipe", {}).get(I); x = None
    if two: e = .5 * ease((u - 1.0) / 1.1) + .5 * ease((u - L + 1.3) / 1.0); x = round(W * (1 - e)); b = pic(two, k); a = a.copy(); a[:, x:] = b[:, x:]
    if i and k < D and C["transitions"].get(I) == "dissolve":
        p = tl["shots"][i - 1]; q = ease((k + 1) / (D + 1)); w = C.get("wipe", {}).get(p["id"]) or p["id"]; a = a * q + pic(w, round((p["end"] - p["start"]) * 30) + k) * (1 - q)
    end = tl["duration"]; fade = ease((end - t) / .7) if t > end - .7 else min(1, (n + 2) / 14); a = a * fade; sp = C["hud"].get(I); y_, x_ = np.ogrid[0:H, 0:W]
    if sp: a = a * (1 - .62 * np.clip(1.25 * (1 - ((x_ / (W * .50)) ** 2 + (y_ / (H * .34)) ** 2)), 0, 1))[..., None]
    a = a + np.random.default_rng(n).normal(0, .0045, (H // 2, W // 2)).astype(np.float32).repeat(2, 0).repeat(2, 1)[:H, :W, None]; im = Image.fromarray((a.clip(0, 1) * 255 + .5).astype(np.uint8)).convert("RGBA"); ov = Image.new("RGBA", (W, H)); ac = tuple(C["accent"]); kk = H / 1080
    if sp: al = ease(u / .45) * ease((L - u) / .25) * fade; hud(ov, clock.curve(sp, sh, tl["lines"])(u), st, sp, al, ac, home); j = load(I, k, ".json"); marks(ov, json.loads(j.read_text()), al, ac) if j.exists() else None
    if two:
        d = ImageDraw.Draw(ov); al = ease(u / .4) * ease((L - u) / .3)
        if 4 < x < W - 4: d.line((x, 0, x, H), fill=(255, 255, 255, 235), width=max(2, round(3 * kk)))
        for txt, cx, on in (("YEAR 10", x / 2, x > W * .2), ("YEAR 1000", (x + W) / 2, W - x > W * .2)):
            if on: put(ov, (cx, H * .105), txt, 46 * kk, 620, 104, WHITE, al, "ms", track=4 * kk)
    for o in C.get("cards", []):
        if o["shot"] == I and o["from"] <= u < o.get("to", 99): put(ov, (W * o["x"], H * o["y"]), o["text"], o["size"] * kk, o.get("w", 600), o.get("wd", 100), WHITE, ease((u - o["from"]) / .6) * ease((min(o.get("to", 99), L) - u) / .5), "ms", track=o.get("track", 0) * kk)
    captions(ov, t, tl); return np.asarray(Image.alpha_composite(im, ov).convert("RGB")).tobytes()


def main():
    a = argparse.ArgumentParser(); a.add_argument("episode"); a.add_argument("cut"); a.add_argument("--step", type=int, default=1); a.add_argument("--h", type=int, default=1080); a.add_argument("--frames"); a.add_argument("--out"); a.add_argument("--stills"); a.add_argument("--workers", type=int, default=4); a = a.parse_args(); run = ROOT / "runs" / a.episode
    C = json.loads((ROOT / "experiments" / a.episode / f"{a.cut}.json").read_text())["edit"]; tl = json.loads((run / "audio/timeline.json").read_text()); st = json.loads((run / "sim/stats.json").read_text()); sn = np.load(run / "sim/snaps.npz"); Y = [int(y) for y in sn["years"]]; home = (Y, [next((float(r[3]) for r in sn[f"S{y}"] if int(r[0]) == 0), 0) for y in Y]); W, H = a.h * 16 // 9, a.h; bad = clock.check(json.loads((ROOT / "experiments" / a.episode / f"{a.cut}.json").read_text()), tl); assert not bad, bad; cfg = (C, tl, st, home, str(a.frames or run / "frames"), (W, H), a.step)
    if a.stills:
        for x in a.stills.split(","): Image.frombytes("RGB", (W, H), _frame((round(float(x) * 30), cfg))).save(f"{a.out}_{x}.jpg", quality=93)
        return
    out = Path(a.out) if a.out else run / f"{a.episode}_{a.cut}.mp4"; loudnorm(str(run / "audio/mix_raw.wav"), str(run / "audio/master.wav")); srt(tl, out.with_suffix(".srt"))
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-i", str(run / "audio/master.wav"), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "slow" if a.step == 1 else "veryfast", "-crf", "17", "-maxrate", "24M", "-bufsize", "48M", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "320k", "-shortest", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    with ProcessPoolExecutor(a.workers) as ex:
        for b in ex.map(_frame, ((n, cfg) for n in range(round(tl["duration"] * 30))), chunksize=4): ff.stdin.write(b)
    ff.stdin.close(); assert ff.wait() == 0; print(out)


if __name__ == "__main__": main()
