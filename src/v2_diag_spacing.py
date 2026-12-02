#!/usr/bin/env python3
"""
Diagnostic for protocol v2 (no label read): how far apart are Gaussian
centres compared with the COLMAP spacing the link radius is built from?
Uses the v1 T1 columns knn_mean / knn_max (8 nearest Gaussian centres) and
the median COLMAP points3D spacing. Also: the share of Gaussians whose
nearest-neighbour edge would survive each link radius in the protocol.

Usage:
    python src/v2_diag_spacing.py --config configs/T1_<scene>.yaml
"""

import argparse
import os
import sys
import numpy as np
import pandas as pd
import yaml
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from colmap_io import read_sparse  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config))
    K = yaml.safe_load(open("configs/protocol_v2.yaml"))["clustering"]
    _, _, (pts, _, _) = read_sparse(cfg["colmap"])
    pts = pts.astype(np.float32)
    spacing = float(np.median(cKDTree(pts).query(pts, k=2, workers=-1)[0][:, 1]))
    df = pd.read_parquet(cfg["out"], columns=["x", "y", "z", "knn_mean", "knn_max"])
    xyz = df[["x", "y", "z"]].to_numpy(np.float32)
    nn1 = cKDTree(xyz).query(xyz, k=2, workers=-1)[0][:, 1]
    print(f"[{cfg['scene']}] N = {len(df):,}; COLMAP points {len(pts):,}; median spacing {spacing:.6g}")
    q = [10, 25, 50, 75, 90]
    for name, v in (("1st-NN Gaussian distance", nn1), ("mean of 8-NN (knn_mean)", df.knn_mean),
                    ("8th-NN (knn_max)", df.knn_max)):
        p = np.percentile(v / spacing, q)
        print(f"  {name:<26} in spacing units p{q}: " + ", ".join(f"{x:.3f}" for x in p))
    for m in [K["link_spacing_mult"]] + list(K["sensitivity_link_mults"]):
        print(f"  link {m:g} x spacing: share with 1st-NN within radius "
              f"{(nn1 <= m * spacing).mean() * 100:.2f}%")


if __name__ == "__main__":
    main()
