"""Every 2D brand file from code: python -m brand.src.assets PLANET.png"""
import json, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw
from .mark import mark

ROOT = Path(__file__).resolve().parents[2]; O = ROOT / "brand/assets"; NAME = json.loads((ROOT / "brand/channel.json").read_text())["name"]; FONT = (ROOT / "brand/fonts/Sora.ttf").as_uri()


def shot(html, out, w, h, clear=False):
    d = Path(tempfile.mkdtemp()) / "x.html"; d.write_text("<style>@font-face{font-family:Sora;src:url(" + FONT + ");font-weight:100 800}body{margin:0}svg{display:block}</style>" + html); subprocess.run(["node", str(ROOT / "brand/src/shot.js"), str(d), str(out), str(w), str(h)] + (["t"] if clear else []), check=True)


def word(color): return f'<div style="display:flex;align-items:center;gap:34px;height:300px;padding:0 30px;font:700 128px Sora;letter-spacing:.075em;color:{color}"><div style="width:240px;flex:none">{mark(800, pad=.02).replace(chr(34) + "800" + chr(34) + " height=" + chr(34) + "800" + chr(34), chr(34) + "240" + chr(34) + " height=" + chr(34) + "240" + chr(34), 1)}</div>{NAME.upper()}</div>'


if __name__ == "__main__":
    (O / "symbol.svg").write_text(mark(800, pad=.04)); (O / "symbol_dark.svg").write_text(mark(800, 1)); (O / "symbol_white.svg").write_text(mark(800, mono="#FFFFFF", pad=.04))
    shot(mark(800, 1), O / "profile_800.png", 800, 800); shot(mark(800, pad=.04), O / "logo_transparent_800.png", 800, 800, True); shot(mark(300, mono="#FFFFFF", pad=.04), O / "watermark.png", 300, 300, True)
    shot(word("#F4F8FF"), O / "wordmark_for_dark.png", 1420, 300, True); shot(word("#0C1B3D"), O / "wordmark_for_light.png", 1420, 300, True)
    subprocess.run([sys.executable, "-m", "brand.src.banner", sys.argv[1], str(O / "banner.png")], check=True, cwd=ROOT); Image.open(O / "banner.png").convert("RGB").save(O / "banner.png", optimize=True)
    b = Image.open(O / "banner.png"); c = Image.new("RGB", (1600, 1510), (24, 26, 32)); d = ImageDraw.Draw(c); y = 30
    for t, box, w in (("TV", (0, 0, 2560, 1440), 1100), ("Desktop", (0, 508, 2560, 931), 1540), ("Phone", (507, 508, 2053, 931), 780)): im = b.crop(box); im = im.resize((w, round(w * im.height / im.width)), Image.LANCZOS); d.text((30, y), t, fill=(200, 210, 225)); c.paste(im, (30, y + 18)); y += im.height + 40
    p = Image.open(O / "profile_800.png").convert("RGB"); m = Image.new("L", (800, 800)); ImageDraw.Draw(m).ellipse((0, 0, 800, 800), fill=255); x = 860
    for s in (176, 98, 48, 28): c.paste(p.resize((s, s), Image.LANCZOS), (x, y - 235), m.resize((s, s), Image.LANCZOS)); x += s + 30
    c.crop((0, 0, 1600, y)).save(O / "preview_devices.png")
