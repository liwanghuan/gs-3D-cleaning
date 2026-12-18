#!/usr/bin/env python3
"""
PRIMU maximum coverage per Gaussian (configs/paper_v1_addendum.yaml), CPU.
Writes out/features/<scene>_primu.parquet, or _primu_allviews.parquet with --all-views.

Usage: python src/primu_coverage.py --config configs/T1_<scene>.yaml [--all-views]
"""
import argparse
import os
import sys
import time

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_features import covariance_3d, load_colmap, load_gaussians, select_views  # noqa: E402
from occlusion import composite  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--all-views", action="store_true")
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config))
    R = yaml.safe_load(open("configs/paper_v1_addendum.yaml"))["rasterisation"]
    g = load_gaussians(cfg["ply"])
    pr = cfg["projection"]
    cams, _ = load_colmap(cfg["colmap"], pr["train_max_width"], cfg["eval_holdout"], pr.get("train_height"))
    cams = cams if a.all_views else select_views(cams, cfg["max_views"])
    cov, N = covariance_3d(g), len(g["xyz"])
    bt, bat, t0 = np.zeros(N), np.zeros(N), time.time()
    for cam in cams:
        composite(g["xyz"], cov, g["opacity"], cam, R["visible_alpha_min"], R["visible_transmittance_min"], bt, bat)
    out = cfg["out"].replace(".parquet", "_primu_allviews.parquet" if a.all_views else "_primu.parquet")
    pd.DataFrame({"gaussian_id": np.arange(N), "primu_coverage_max": bt, "primu_coverage_max_opacity": bat}).to_parquet(out, index=False)
    print(f"[{cfg['scene']}] {N:,} Gaussians, {len(cams)} views {cams[0]['width']}x{cams[0]['height']}, {time.time() - t0:.0f} s; "
          f"never visible {int((bt == 0).sum()):,} ({(bt == 0).mean() * 100:.2f} %); T = 1 exactly {(bt == 1).mean() * 100:.2f} %")
    q = [0, .05, .25, .5, .75, .95, 1]
    print(pd.DataFrame({"coverage_max": bt, "coverage_max_opacity": bat}).quantile(q).T.to_string(float_format="{:.4f}".format))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
