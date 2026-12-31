"""Thumbnail engine: rendered 3D scene -> graded, titled, checked thumbnail.

    python -m worldlab.render.still <episode> && python -m brand.src.thumb <episode>
Reads experiments/<episode>/thumb.json: {"text": ["ZERO", "HUNGER"], "accent": 1, "place": "top|left|right", "truth": "why the picture is honest"}
Writes runs/<episode>/thumbnail.jpg and refuses (exit 1) when a rule in RULES is broken.
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]; W, H = 3840, 2160; U = W // 1920
RULES = dict(max_words=4, min_cap=.095, max_bytes=8_000_000, min_contrast=4.5, min_hash=12)


def font(px, w=800): f = ImageFont.truetype(str(ROOT / "brand/fonts/Sora.ttf"), int(px)); f.set_variation_by_axes([w]); return f
def lum(c): c = np.asarray(c, float) / 255; c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); return c @ np.array([.2126, .7152, .0722])
def dhash(im): a = np.asarray(im.convert("L").resize((9, 8), Image.LANCZOS), int); return (a[:, 1:] > a[:, :-1]).ravel()


def look(im, place):
    """Deep, high-contrast grade: cool shadows, warm subject, dark field behind the words."""
    a = np.asarray(im.convert("RGB").resize((W, H), Image.LANCZOS), np.float32) / 255; l = (a @ np.array([.2126, .7152, .0722], np.float32))[..., None]; a = l + (a - l) * 1.20; a = np.clip(a, 0, 1); a = a * a * (3 - 2 * a) * .55 + a * .45
    y, x = np.mgrid[0:1:H * 1j, 0:1:W * 1j].astype(np.float32); t = dict(top=1 - y / .46, left=1 - x / .52, right=(x - .48) / .52)[place]; k = np.clip(t, 0, 1)[..., None] ** .75 * .90; a = a * (1 - k) + np.array([.020, .048, .125], np.float32) * k
    r = np.hypot((x - .5) * 1.05, (y - .68) * 1.15); a = a * (1 - .62 * np.clip((r - .30) / .5, 0, 1))[..., None] + np.array([.075, .05, .02], np.float32) * np.exp(-(r / .20) ** 2)[..., None]
    out = Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8)); g = out.filter(ImageFilter.GaussianBlur(26 * U)); return Image.blend(out, Image.fromarray(np.maximum(np.asarray(out), (np.asarray(g) * .95).astype(np.uint8))), .30).filter(ImageFilter.UnsharpMask(3 * U, 60, 2))


def compose(scene, spec):
    im = look(scene, spec["place"]); words = spec["text"]; top = spec["place"] == "top"; box = .90 * W if top else .44 * W; lines = [" ".join(words)] if top else words
    px = next(p for p in range(400 * U, 60 * U, -4) if all(ImageDraw.Draw(im).textlength(s, font(p)) <= box for s in lines) and p * .73 * len(lines) * (1.0 if top else 1.25) < H * (.25 if top else .7)); f = font(px); cap = f.getbbox("H")[3] - f.getbbox("H")[1]
    mask = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(mask); gold, ice = (255, 190, 64, 255), (246, 250, 255, 255); boxes = []; i = 0
    for n, s in enumerate(lines):
        x = (W - d.textlength(s, f)) / 2 if top else W * .045 if spec["place"] == "left" else W * .515; y = H * .075 + cap if top else H * .5 + cap * (1 + n * 1.35 - len(lines) * .62)
        for w in s.split(" "): d.text((x, y), w, font=f, fill=gold if i == spec["accent"] else ice, anchor="ls"); boxes.append(((x, y - cap, x + d.textlength(w, f), y), gold if i == spec["accent"] else ice)); x += d.textlength(w + " ", f); i += 1
    sh = Image.new("RGBA", (W, H), (2, 6, 18, 0)); sh.putalpha(mask.getchannel("A").filter(ImageFilter.GaussianBlur(14 * U)).point(lambda v: min(255, int(v * 1.5)))); bg = Image.alpha_composite(im.convert("RGBA"), sh); return Image.alpha_composite(bg, mask).convert("RGB"), bg.convert("RGB"), boxes, cap


def check(spec, bg, boxes, cap, size, im, others):
    n = sum(len(t.split()) for t in spec["text"]); con = min((lum(c[:3]) + .05) / (lum(np.percentile(np.asarray(bg.crop(tuple(map(int, b)))).reshape(-1, 3), 90, axis=0)) + .05) for b, c in boxes); near = min([int((dhash(im) != dhash(o)).sum()) for o in others] or [64])
    stamp = any(b[2] > W * .86 and b[3] > H * .86 for b, _ in boxes)
    return [("words", n <= RULES["max_words"], n), ("letter height", cap / H >= RULES["min_cap"], round(cap / H, 3)), ("text contrast", con >= RULES["min_contrast"], round(float(con), 1)), ("clear of the time stamp", not stamp, ""), ("differs from other thumbnails", near >= RULES["min_hash"], near), ("file size", size <= RULES["max_bytes"], size), ("honesty note written", bool(spec.get("truth")), "")]


if __name__ == "__main__":
    ep = sys.argv[1]; run = ROOT / "runs" / ep; spec = json.loads((ROOT / "experiments" / ep / "thumb.json").read_text()); im, bg, boxes, cap = compose(Image.open(run / "thumb_scene.png"), spec); out = run / "thumbnail.jpg"
    for q in (92, 88, 84, 78, 70):
        im.save(out, quality=q, subsampling=0, optimize=True)
        if out.stat().st_size <= RULES["max_bytes"]: break
    others = [Image.open(p) for p in (ROOT / "brand/thumbnails").glob("*.jpg") if p.stem != ep]; res = check(spec, bg, boxes, cap, out.stat().st_size, im, others)
    for n, ok, v in res: print("PASS" if ok else "FAIL", n, v)
    sys.exit(0 if all(r[1] for r in res) else 1)
