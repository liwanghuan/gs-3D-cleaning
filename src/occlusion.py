"""Occlusion on the CPU: exact front-to-back compositing (src/composite.c).

Same projection rules as src/render.py and the 3DGS reference rasteriser. The C file is
compiled with the system compiler (cc) when the module is first used; no package is added.
"""
import ctypes
import os
import subprocess
import tempfile

import numpy as np

NEAR, LOWPASS, FOV_CLAMP, ALPHA_MAX = 0.2, 0.3, 1.3, 0.999
T_STOP = 1e-4            # the reference rasteriser stops a pixel below this transmittance
_lib = None


def lib():
    global _lib
    if _lib is None:
        src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "composite.c")
        d = tempfile.mkdtemp(prefix="composite_")
        so = os.path.join(d, "composite.so")
        subprocess.run(["cc", "-O3", "-shared", "-fPIC", "-o", so, src, "-lm"], check=True)
        _lib = ctypes.CDLL(so)
        _lib.composite.restype = None
    return _lib


def project(xyz, cov3d, cam, chunk=500_000):
    """Image position, 2D covariance (low-pass included) and depth; indices with z > NEAR."""
    R, t = np.asarray(cam["R"], np.float64), np.asarray(cam["t"], np.float64)
    fx, fy = cam["fx"], cam["fy"]
    lx, ly = FOV_CLAMP * 0.5 * cam["width"] / fx, FOV_CLAMP * 0.5 * cam["height"] / fy
    parts = []
    for i in range(0, len(xyz), chunk):
        p = xyz[i:i + chunk].astype(np.float64) @ R.T + t
        j = np.nonzero(p[:, 2] > NEAR)[0]
        x, y, z = p[j].T
        J = np.zeros((len(j), 2, 3))
        J[:, 0, 0], J[:, 0, 2] = fx / z, -fx * np.clip(x / z, -lx, lx) / z
        J[:, 1, 1], J[:, 1, 2] = fy / z, -fy * np.clip(y / z, -ly, ly) / z
        M = J @ R
        C = np.einsum("nij,njk,nlk->nil", M, cov3d[i:i + chunk][j].astype(np.float64), M)
        parts.append((i + j, fx * x / z + cam["cx"], fy * y / z + cam["cy"],
                      C[:, 0, 0] + LOWPASS, C[:, 0, 1], C[:, 1, 1] + LOWPASS, z))
    return [np.concatenate(q) for q in zip(*parts)]


def composite(xyz, cov3d, opacity, cam, alpha_min, t_min, best_t, best_at, rgb=None):
    """Update best_t and best_at (float64 [N]) with one view. -> (image or None, final T)."""
    idx, u, v, a, b, c, z = project(xyz, cov3d, cam)
    W, H = cam["width"], cam["height"]
    order = np.argsort(z, kind="stable").astype(np.int64)
    op = opacity[idx].astype(np.float64)
    bt, bat = best_t[idx], best_at[idx]
    T = np.ones(W * H)
    image = None if rgb is None else np.zeros(W * H * 3)
    col = None if rgb is None else np.ascontiguousarray(rgb[idx], np.float64)
    P = lambda x: None if x is None else x.ctypes.data_as(ctypes.c_void_p)
    L, D = ctypes.c_long, ctypes.c_double
    lib().composite(L(len(idx)), P(order), P(u), P(v), P(a), P(b), P(c), P(op), P(col), L(W), L(H),
                    D(alpha_min), D(ALPHA_MAX), D(t_min), D(T_STOP), P(T), P(bt), P(bat), P(image))
    best_t[idx], best_at[idx] = bt, bat
    return (None if image is None else image.reshape(H, W, 3)), T.reshape(H, W)
