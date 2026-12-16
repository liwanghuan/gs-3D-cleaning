"""PSNR and SSIM for held-out verification (docs/agent_design.md §2c, P3).

Same definitions as the Inria evaluation: images [H, W, 3] in [0, 1]; PSNR over
all pixels and channels; SSIM with an 11 x 11 Gaussian window (sigma 1.5), zero
padding, averaged over pixels and channels.
"""

import numpy as np
from scipy.ndimage import correlate1d

C1, C2 = 0.01 ** 2, 0.03 ** 2
_x = np.arange(11) - 5
WINDOW = np.exp(-_x ** 2 / (2 * 1.5 ** 2))
WINDOW /= WINDOW.sum()


def _pair(a, b):
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    if a.shape != b.shape or a.ndim != 3 or a.shape[2] != 3:
        raise ValueError(f"need two [H, W, 3] images of equal size, got {a.shape} and {b.shape}")
    for im in (a, b):
        if not np.isfinite(im).all() or im.min() < 0 or im.max() > 1:
            raise ValueError("image values must be finite and in [0, 1]")
    return a, b


def psnr(a, b):
    a, b = _pair(a, b)
    mse = ((a - b) ** 2).mean()
    return float("inf") if mse == 0 else float(-10 * np.log10(mse))


def _blur(x):
    for axis in (0, 1):
        x = correlate1d(x, WINDOW, axis=axis, mode="constant", cval=0.0)
    return x


def ssim(a, b):
    a, b = _pair(a, b)
    ma, mb = _blur(a), _blur(b)
    va, vb, cab = _blur(a * a) - ma ** 2, _blur(b * b) - mb ** 2, _blur(a * b) - ma * mb
    s = ((2 * ma * mb + C1) * (2 * cab + C2)) / ((ma ** 2 + mb ** 2 + C1) * (va + vb + C2))
    return float(s.mean())
