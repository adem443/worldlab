"""Banner: planet render + night sky + wordmark. python -m brand.src.banner PLANET.png OUT.png"""
import json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter as gf
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[2]; W, H = 2560, 1440


def sky(planet):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); u = np.clip(y / 860, 0, 1)[..., None]; a = np.array([4, 9, 24]) * (1 - u) + np.array([7, 20, 50]) * u
    for cx, cy, s, c in ((560, 300, 620, (5, 13, 34)), (2100, 420, 560, (3, 22, 32)), (1280, 860, 900, (5, 24, 54))): a = a + np.exp(-(((x - cx) / s) ** 2 + ((y - cy) / (s * .62)) ** 2))[..., None] * np.array(c)
    r = np.random.default_rng(4); n = 1500; st = np.zeros((H, W), np.float32); st[r.integers(0, H, n), r.integers(0, W, n)] = r.power(.28, n) * 255; big = np.zeros((H, W), np.float32); big[r.integers(0, 760, 60), r.integers(0, W, 60)] = 255
    s = gf(st, .7) * 2.0 + gf(big, 1.5) * 7; calm = 1 - .75 * np.exp(-(((x - 1280) / 700) ** 4 + ((y - 660) / 130) ** 4)); a = a + (s * calm)[..., None] * np.array([.86, .93, 1])
    al = planet.getchannel("A").resize((W, H), Image.LANCZOS)
    for rad, k, c in ((90, .34, (30, 105, 220)), (22, .42, (70, 190, 235))): g = np.asarray(al.filter(ImageFilter.GaussianBlur(rad)), np.float32) / 255; a = a + (g * k)[..., None] * np.array(c)
    a = a + r.normal(0, 1.1, (H, W, 1)); im = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA"); im.alpha_composite(planet.resize((W, H), Image.LANCZOS)); b = np.asarray(im.convert("RGB"), np.float32); fall = 1 - .45 * np.clip((y - 1000) / 440, 0, 1); return Image.fromarray((b * fall[..., None]).clip(0, 255).astype(np.uint8))


if __name__ == "__main__":
    c = json.loads((ROOT / "brand/channel.json").read_text()); d = Path(tempfile.mkdtemp()); sky(Image.open(sys.argv[1])).save(d / "bg.png"); f = (ROOT / "brand/fonts/Sora.ttf").as_uri(); name = c["name"].upper()
    (d / "b.html").write_text(f'''<style>@font-face{{font-family:Sora;src:url({f});font-weight:100 800}}body{{margin:0;width:{W}px;height:{H}px;background:url(bg.png);font-family:Sora;color:#F4F8FF;position:relative;text-align:center}}
.t{{position:absolute;left:0;right:0;top:546px;font-weight:700;font-size:{min(134, int(1180 / len(name) / .80))}px;line-height:1;letter-spacing:.085em;text-indent:.085em;text-shadow:0 4px 30px rgba(3,10,30,.65)}}.s{{position:absolute;left:0;right:0;top:698px;font-weight:500;font-size:34px;letter-spacing:.34em;text-indent:.34em;color:#F2B84B;text-shadow:0 2px 14px rgba(3,10,30,.9)}}</style><div class=t>{name}</div><div class=s>{c["slogan"].upper().rstrip(".")}</div>''')
    subprocess.run(["node", str(ROOT / "brand/src/shot.js"), str(d / "b.html"), sys.argv[2], str(W), str(H)], check=True)
