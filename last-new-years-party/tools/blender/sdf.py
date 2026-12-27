"""Signed-distance sculpting: numpy fields -> marching cubes -> decimated triangles."""
import numpy as np
from skimage.measure import marching_cubes
import fast_simplification
V = lambda *a: np.array(a, float)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
def cap(p, a, b, ra, rb=None):
    a, b = V(*a), V(*b); rb = ra if rb is None else rb; ba = b - a; t = np.clip(((p - a) @ ba) / max(ba @ ba, 1e-9), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * ba, axis=-1) - (ra + (rb - ra) * t)
def ell(p, c, r, R=None):
    q = p - V(*c); q = q @ R if R is not None else q; r = V(*r); k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
def box(p, c, h, r=0.0, R=None):
    q = p - V(*c); q = q @ R if R is not None else q; q = np.abs(q) - V(*h) + r; return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
def poly(p, pts, r):
    d = None; r = r if isinstance(r, (list, tuple)) else [r] * len(pts)
    for i in range(len(pts) - 1): e = cap(p, pts[i], pts[i + 1], r[i], r[i + 1]); d = e if d is None else smin(d, e, .004)
    return d
def rx(d): a = np.radians(d); return np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
def ry(d): a = np.radians(d); return np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
def rz(d): a = np.radians(d); return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
def n3(p, f, s=0):
    """cheap smooth pseudo-noise, about -1..1"""
    q = p * f + s * 7.13; return (np.sin(q[..., 0] * 1.7 + 1.3 * np.sin(q[..., 1] * 1.1 + s)) * np.sin(q[..., 1] * 1.9 + 1.7 * np.sin(q[..., 2] * .9)) + np.sin(q[..., 2] * 2.3 + 1.1 * np.sin(q[..., 0] * 1.3 - s))) * .5
def mesh(fn, lo, hi, step, keep=1.0):
    lo, hi = V(*lo), V(*hi); n = np.ceil((hi - lo) / step).astype(int) + 1
    g = np.stack(np.meshgrid(*[lo[i] + np.arange(n[i]) * step for i in range(3)], indexing='ij'), -1)
    d = fn(g.reshape(-1, 3)).reshape(n)
    for ax in range(3):                                          # keep the surface closed at the grid border
        e = np.moveaxis(d, ax, 0); e[[0, -1]] = np.maximum(e[[0, -1]], step)
    v, f, _, _ = marching_cubes(d, 0, spacing=(step,) * 3); v = v + lo; f = f[:, ::-1]
    # outward orientation check via signed volume
    if np.einsum('ij,ij->i', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum() < 0: f = f[:, ::-1]
    if keep < 1: v, f = fast_simplification.simplify(v.astype(np.float32), f.astype(np.int32), 1 - keep)
    return np.asarray(v, float), np.asarray(f, int)
