"""Sculpting by distance fields: bodies, faces and cloth are blended from simple forms, then turned into a mesh."""
import numpy as np


class Field:
    """Distance samples on a box grid. add/cut blend smoothly (k = blend width in metres)."""
    def __init__(s, lo, hi, h):
        s.lo, s.h = np.array(lo, float), h; n = np.ceil((np.array(hi) - lo) / h).astype(int) + 1; s.ax = [s.lo[i] + np.arange(n[i]) * h for i in range(3)]; s.P = np.stack(np.meshgrid(*s.ax, indexing="ij"), -1).astype(np.float32); s.d = np.full(tuple(n), 1.0, np.float32)
    def add(s, e, k=.01): h = np.maximum(k - np.abs(s.d - e), 0) / max(k, 1e-6); s.d = np.minimum(s.d, e) - h * h * k * .25; return s
    def cut(s, e, k=.005): h = np.maximum(k - np.abs(s.d + e), 0) / max(k, 1e-6); s.d = np.maximum(s.d, -e) + h * h * k * .25; return s
    def ball(s, c, r):
        r = np.broadcast_to(np.asarray(r, np.float32), 3); q = (s.P - np.float32(c)) / r; a = np.sqrt((q * q).sum(-1)); return (a - 1) * (a / np.maximum(np.sqrt(((q / r) ** 2).sum(-1)), 1e-5))
    def rod(s, a, b, ra, rb=None):
        a, b = np.float32(a), np.float32(b); rb = ra if rb is None else rb; v = b - a; t = np.clip(((s.P - a) @ v) / max(float(v @ v), 1e-9), 0, 1); return np.sqrt((((s.P - a) - t[..., None] * v) ** 2).sum(-1)) - (ra + (rb - ra) * t)
    def turned(s, c, r, rot):
        """Ellipsoid with a 3x3 rotation."""
        q = ((s.P - np.float32(c)) @ np.float32(rot)) / np.float32(r); a = np.sqrt((q * q).sum(-1)); return (a - 1) * (a / np.maximum(np.sqrt(((q / np.float32(r)) ** 2).sum(-1)), 1e-5))
    def mesh(s):
        from skimage.measure import marching_cubes
        v, f, n, _ = marching_cubes(s.d, 0.0, spacing=(s.h,) * 3); v = v + s.lo; a = v[f]; flip = ((np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])) * sample(s.grad(), s, a.mean(1))).sum() < 0; return v.astype(np.float32), (f[:, ::-1] if flip else f).astype(np.int32)
    def grad(s): return np.stack(np.gradient(s.d, s.h), -1)


def sample(A, s, p):
    i = np.clip(np.rint((p - s.lo) / s.h).astype(int), 0, np.array(s.d.shape) - 1); return A[i[:, 0], i[:, 1], i[:, 2]]


def both(s, fn): return np.minimum(fn(1), fn(-1))


def relax(v, f, it=2, k=.5):
    """Light smoothing that takes the grid pattern out of the surface."""
    import scipy.sparse as sp
    n = len(v); i = np.r_[f[:, 0], f[:, 1], f[:, 2], f[:, 1], f[:, 2], f[:, 0]]; j = np.r_[f[:, 1], f[:, 2], f[:, 0], f[:, 0], f[:, 1], f[:, 2]]; A = sp.csr_matrix((np.ones(len(i)), (i, j)), (n, n)); A.data[:] = 1; D = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)); L = D @ A
    for q in range(it): v = v + k * (L @ v - v); v = v - k * .9 * (L @ v - v)
    return v.astype(np.float32)
