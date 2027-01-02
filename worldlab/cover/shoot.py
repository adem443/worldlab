"""Cover engine, part 3: light, camera, and a photographic finish (fog by distance, bloom, grade, type)."""
import math, os
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage as nd
from ..render import core as C
from . import kit as T

ROOT = Path(__file__).resolve().parents[2]


def start(w=1920, h=1080, spp=160):
    T.fresh(); s = C.reset(w, h, spp, "None", 0.0); c = s.cycles; c.adaptive_threshold = .015; c.max_bounces = 8; c.diffuse_bounces = 4; c.glossy_bounces = 3; c.transmission_bounces = 4; c.transparent_max_bounces = 12; c.volume_bounces = 1; c.sample_clamp_indirect = 8; c.sample_clamp_direct = 0; c.use_light_tree = True
    try: c.denoising_prefilter = "ACCURATE"; c.denoising_quality = "HIGH"
    except Exception: pass
    s.view_settings.view_transform = "Raw" if "Raw" in [i.identifier for i in s.view_settings.bl_rna.properties["view_transform"].enum_items] else "Standard"; return s


def sun(elev, az, power=5.0, col="ffd9a8", sky=1.0, soft=1.2, zenith="3f78c4", horizon="f4d9b8", clouds=.0, cloud="fff1de"):
    """Sun lamp plus a graded sky that lights the shadows."""
    C.sky(elev, az, sky, power, tuple(T.lin(col)), soft, T.rgba(zenith), T.rgba(horizon))
    if clouds:
        t = bpy.context.scene.world.node_tree; n, l = t.nodes.new, t.links.new; bg = next(x for x in t.nodes if x.type == "BACKGROUND"); src = bg.inputs[0].links[0].from_socket; tc = n("ShaderNodeTexCoord"); sp = n("ShaderNodeSeparateXYZ"); l(tc.outputs["Generated"], sp.inputs[0]); h = n("ShaderNodeMath"); h.operation = "ADD"; l(sp.outputs[2], h.inputs[0]); h.inputs[1].default_value = .10; dv = n("ShaderNodeVectorMath"); dv.operation = "DIVIDE"; cb = n("ShaderNodeCombineXYZ"); [l(h.outputs[0], cb.inputs[i]) for i in range(3)]; l(tc.outputs["Generated"], dv.inputs[0]); l(cb.outputs[0], dv.inputs[1]); no = n("ShaderNodeTexNoise"); l(dv.outputs[0], no.inputs["Vector"]); no.inputs["Scale"].default_value = .9; no.inputs["Detail"].default_value = 9; no.inputs["Roughness"].default_value = .58; no.inputs["Distortion"].default_value = .5; mr = n("ShaderNodeMapRange"); l(no.outputs[0], mr.inputs[0]); mr.inputs[1].default_value = .46; mr.inputs[2].default_value = .70; mr.inputs[4].default_value = clouds; mx = n("ShaderNodeMix"); mx.data_type = "RGBA"; I = [i for i in mx.inputs if i.enabled]; l(mr.outputs[0], I[0]); l(src, I[1]); I[2].default_value = T.rgba(cloud); l(next(o for o in mx.outputs if o.enabled), bg.inputs[0])


def lens(pos, look, mm=50, f=None, shift=0.0):
    d = bpy.data.cameras.new("c"); o = C.obj(d, "c", pos); o.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); d.lens = mm; d.clip_end = 2000; d.shift_y = shift; bpy.context.scene.camera = o
    if f: d.dof.use_dof = True; d.dof.focus_distance = (Vector(look) - Vector(pos)).length; d.dof.aperture_fstop = f
    return o


def _exr(path):
    s = bpy.context.scene; f = s.render.image_settings; f.file_format = "OPEN_EXR"; f.color_depth = "32"; s.render.filepath = str(path); bpy.ops.render.render(write_still=True); im = bpy.data.images.load(str(path)); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)[::-1, :, :3].copy()


def shoot(tmp):
    """-> beauty (linear), distance from camera, height above the sea."""
    tmp = Path(tmp); tmp.mkdir(parents=True, exist_ok=True); s = bpy.context.scene; A = _exr(tmp / "beauty.exr"); q = T.N("depth"); g = q.n("ShaderNodeCameraData").outputs["View Distance"]; z = q.n("ShaderNodeSeparateXYZ", {0: q.n("ShaderNodeNewGeometry").outputs["Position"]}).outputs[2]; e = q.n("ShaderNodeEmission", {0: q.n("ShaderNodeCombineXYZ", {0: g, 1: z, 2: 1.0}).outputs[0]}); q.t.links.new(e.outputs[0], q.out.inputs[0])
    air = [o for o in bpy.data.objects if o.name.startswith(("smoke", "fire"))]
    for o in air: o.hide_render = True
    vl = s.view_layers[0]; vl.material_override = q.m; c = s.cycles; n, dn = c.samples, c.use_denoising; c.samples = 12; c.use_denoising = False; w = s.world; s.world = None; c.sample_clamp_indirect = 0; D = _exr(tmp / "depth.exr"); s.world = w; vl.material_override = None; c.samples, c.use_denoising = n, dn
    for o in air: o.hide_render = False
    far = D[..., 2] < .5; return A, np.where(far, 1e3, D[..., 0] / np.maximum(D[..., 2], .01)), np.where(far, 0, D[..., 1])


def fog(A, dist, z, col, near, far, low=None, amount=1.0, sky=.35):
    """Air: distance haze, thicker in the valleys when low = (bottom, top) is given."""
    f = 1 - np.exp(-np.clip((dist - near) / (far - near), 0, None) * 1.6)
    if low: f = f * (1 - .85 * np.clip((z - low[0]) / (low[1] - low[0]), 0, 1))
    f = np.clip(f * amount, 0, .97); f = np.where(dist > 900, sky * np.linspace(1, 0, len(f))[::-1, None] ** 2 + .0 * f, f)[..., None]; return A * (1 - f) + T.lin(col) * f


def film(x):                                        # ACES fitted curve (Hill): rich highlights, solid blacks
    a = np.array([[.59719, .35458, .04823], [.07600, .90834, .01566], [.02840, .13383, .83777]]); b = np.array([[1.60475, -.53108, -.07367], [-.10208, 1.10813, -.00605], [-.00327, -.07276, 1.07602]]); x = x @ a.T; x = (x * (x + .0245786) - .000090537) / (x * (.983729 * x + .4329510) + .238081); return np.clip(x @ b.T, 0, 1)


def develop(A, exposure=1.0, bloom=.10, sat=1.12, warm=(1, 1, 1), cool=(1, 1, 1), vig=.28, sharp=.45, contrast=1.06):
    A = np.maximum(A, 0) * exposure; h, w = A.shape[:2]; hot = np.maximum(A - 1.0, 0).clip(0, 12); g = sum(np.stack([nd.gaussian_filter(hot[..., c], h * k) for c in range(3)], -1) * q for k, q in ((.004, .5), (.014, .3), (.05, .2))); A = A + g * bloom * 10; X = film(A * 1.65); l = X.mean(-1, keepdims=True); X = X * (np.array(warm) * l + np.array(cool) * (1 - l)); l = X @ np.array([.2126, .7152, .0722]); X = l[..., None] + (X - l[..., None]) * sat; X = np.clip(X, 0, 1) ** (1 / 2.2); X = np.clip((X - .5) * contrast + .5, 0, 1)
    y, x = np.mgrid[0:h, 0:w]; r = np.hypot((x / w - .5) * 1.05, (y / h - .5) * .95) / .7; X *= (1 - vig * np.clip(r, 0, 1) ** 2.6)[..., None]; X = X + (X - np.stack([nd.gaussian_filter(X[..., c], h / 620) for c in range(3)], -1)) * sharp; return Image.fromarray((np.clip(X, 0, 1) * 255 + .5).astype(np.uint8))


def font(size, wdth=75, wght=900):
    f = ImageFont.truetype(str(ROOT / "assets/fonts/Archivo.ttf"), size); ax = f.get_variation_axes(); f.set_variation_by_axes([wght if b"eight" in (a["name"] if isinstance(a["name"], bytes) else a["name"].encode()) else wdth for a in ax]); return f


def title(im, lines, at=(.05, .08), size=.20, anchor="l", fill=((255, 255, 255), (255, 255, 255)), shade=.55, lead=.90, wdth=75, glow=None):
    """Two to four words, set tight, lifted from the picture by a soft local shade instead of an outline."""
    w, h = im.size; fs = int(h * size); f = font(fs, wdth); x0, y0 = at[0] * w, at[1] * h; L = Image.new("L", im.size, 0); d = ImageDraw.Draw(L); pos = []
    for i, t in enumerate(lines): tw = d.textlength(t, font=f); x = x0 if anchor == "l" else x0 - tw if anchor == "r" else x0 - tw / 2; y = y0 + i * fs * lead; pos.append((x, y)); d.text((x, y), t, font=f, fill=255)
    s1 = L.filter(ImageFilter.GaussianBlur(h * .035)).point(lambda v: min(255, int(v * 1.5))); s2 = L.filter(ImageFilter.GaussianBlur(h * .007)); B = Image.new("RGB", im.size, (6, 9, 14)); im = Image.composite(B, im, s1.point(lambda v: int(v * shade))); im = Image.composite(B, im, s2.point(lambda v: int(v * .65)))
    for i, (t, (x, y)) in enumerate(zip(lines, pos)):
        c = fill[min(i, len(fill) - 1)]; M = Image.new("L", im.size, 0); ImageDraw.Draw(M).text((x, y), t, font=f, fill=255); G = Image.fromarray(np.broadcast_to(np.linspace(1.0, .86, h)[:, None, None] * np.array(c)[None, None], (h, w, 3)).clip(0, 255).astype(np.uint8)); im = Image.composite(G, im, M)
    return im


def save(im, path, size=(1920, 1080), limit=1_950_000):
    im = im.resize(size, Image.LANCZOS) if im.size != size else im; path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    for q in range(95, 60, -3):
        im.save(path, quality=q, subsampling=0 if q > 85 else 1, optimize=True)
        if os.path.getsize(path) < limit: return q
