#!/usr/bin/env python3
"""
Feasibility estimate for CPU rendering (agent repair stage, evaluation on
held-out views). NO image is rendered: this measures the two quantities a
tile rasteriser's cost is made of, and multiplies them.

  1. Work per view: Gaussian-pixel pairs. Using the T1 projection code
     (EWA + 0.3 px low-pass, 3-sigma footprint), per view:
       - ellipse pairs  = sum of 3-sigma ellipse areas (pixels), capped at the image
       - square pairs   = sum of (2 r)^2 bounding squares, r = 3 sqrt(lambda_max),
                          capped at the image (what tile binning touches)
     The reference rasteriser stops a pixel once transmittance < 1e-4, so
     these are upper bounds on per-pixel evaluations.
  2. Cost per pair on this CPU: numpy micro-benchmark on SYNTHETIC arrays of
     the per-pair arithmetic (2-D Gaussian weight, alpha clamp, front-to-back
     transmittance with cumprod, colour accumulation).

Estimate = projection time + pairs x cost per pair, single process.

Usage:
    python src/render_cost_estimate.py --config configs/T1_<scene>.yaml [--views 5]
"""

import argparse
import os
import sys
import time
import numpy as np
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_features import (  # noqa: E402
    load_gaussians, covariance_3d, evidential_features_cpu, load_colmap, select_views,
)


def per_pair_cost_ns(n_pix=20_000, k=256, reps=5, seed=0):
    """ns per Gaussian-pixel pair for vectorised alpha compositing (synthetic)."""
    rng = np.random.default_rng(seed)
    dx = rng.normal(0, 2, (n_pix, k)).astype(np.float32)
    dy = rng.normal(0, 2, (n_pix, k)).astype(np.float32)
    a, b, c = (rng.uniform(0.1, 1, k).astype(np.float32) for _ in range(3))
    op = rng.uniform(0, 1, k).astype(np.float32)
    rgb = rng.uniform(0, 1, (k, 3)).astype(np.float32)
    best = np.inf
    for _ in range(reps):
        t = time.perf_counter()
        q = a * dx * dx + 2 * b * dx * dy + c * dy * dy
        alpha = np.minimum(0.99, op * np.exp(-0.5 * q))
        alpha[alpha < 1 / 255] = 0
        T = np.cumprod(1 - alpha, axis=1)
        T = np.concatenate([np.ones((n_pix, 1), np.float32), T[:, :-1]], axis=1)
        w = alpha * T
        img = w @ rgb
        best = min(best, time.perf_counter() - t)
    assert img.shape == (n_pix, 3)
    return best / (n_pix * k) * 1e9


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--views", type=int, default=5)
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config))
    proj = cfg["projection"]
    g = load_gaussians(cfg["ply"])
    N = len(g["xyz"])
    cams, _ = load_colmap(cfg["colmap"], proj["train_max_width"], cfg["eval_holdout"],
                          proj.get("train_height"))
    cams = select_views(cams, cfg["max_views"])
    cams = [cams[i] for i in np.linspace(0, len(cams) - 1, args.views).astype(int)]
    cov3d = covariance_3d(g)
    ones = dict(g, opacity=np.ones(N, np.float32))

    ns = per_pair_cost_ns()
    print(f"[{cfg['scene']}] N = {N:,}; views measured {len(cams)}; "
          f"image {cams[0]['width']}x{cams[0]['height']} px")
    print(f"per-pair compositing cost (numpy, synthetic, best of 5): {ns:.2f} ns")
    rows = []
    for cam in cams:
        t = time.perf_counter()
        ev = evidential_features_cpu(ones, cov3d, [cam], proj)
        t_proj = time.perf_counter() - t
        seen = ev.view_count.to_numpy() > 0
        WH = cam["width"] * cam["height"]
        ell = ev.cov_sum.to_numpy()[seen].sum()                       # opacity 1 -> area
        r = ev.radius_max_px.to_numpy()[seen].astype(np.float64)
        sq = np.minimum((2 * r) ** 2, WH).sum()
        rows.append((t_proj, int(seen.sum()), ell, sq, WH))
        print(f"  view: in frame {seen.sum():,}; pairs ellipse {ell:.3g} "
              f"({ell / WH:.0f} per pixel), square {sq:.3g} ({sq / WH:.0f} per pixel); "
              f"projection {t_proj:.2f} s")
    tp = np.median([r[0] for r in rows])
    pe = np.median([r[2] for r in rows])
    ps = np.median([r[3] for r in rows])
    lo = tp + pe * ns * 1e-9
    hi = tp + ps * ns * 1e-9
    print(f"\nmedian per view: projection {tp:.2f} s; pairs ellipse {pe:.3g}, square {ps:.3g}")
    print(f"estimated single-process time per view: {lo / 60:.1f} min (ellipse) to "
          f"{hi / 60:.1f} min (square), before early termination")


if __name__ == "__main__":
    main()
