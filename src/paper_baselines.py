#!/usr/bin/env python3
"""
Published artefact signals that can be computed without rendering or training,
re-implemented in numpy for the paper benchmark (configs/paper_v1.yaml,
`signals.published_geometric`). CPU only.

  splataudit_confidence   SplatAudit (KDD UC 2026) Eqs. 3-8. Edge rule,
                          planarity attribution and edge cases follow the
                          authors' released code (read, not run; see the
                          `changes` log of configs/paper_v1.yaml).
  refine_view_weight      REFINE (arXiv 2606.09074v4) weight, lambda^k omitted.
  knn_mean_k4 / _k16      mean distance to the k nearest centres. k = 16 is
                          TIDI-GS's isolation term; k = 4 / 16 are also the
                          isolation sensitivity variants (k = 8 is protocol v1).

Writes out/features/<scene>_paper_baselines.parquet (gaussian_id + columns).

Usage:
    python src/paper_baselines.py --config configs/T1_<scene>.yaml
"""

import argparse
import os
import sys
import time

import numpy as np
import pandas as pd
import yaml
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_features import load_gaussians, load_colmap, select_views, quats_to_R  # noqa: E402


# ---------------------------------------------------------------- SplatAudit
def _inv_cov(scales, quats):
    """Sigma^-1 = R diag(1/s^2) R^T, float64, in compact (xx, xy, xz, yy, yz, zz)."""
    R = quats_to_R(quats.astype(np.float32)).astype(np.float64)
    inv_s2 = 1.0 / np.square(scales.astype(np.float64))
    M = np.einsum("nij,nj,nkj->nik", R, inv_s2, R)
    return np.stack([M[:, 0, 0], M[:, 0, 1], M[:, 0, 2],
                     M[:, 1, 1], M[:, 1, 2], M[:, 2, 2]], 1)


def _quad(d, inv):
    x, y, z = d[:, 0], d[:, 1], d[:, 2]
    return (inv[:, 0] * x * x + 2 * inv[:, 1] * x * y + 2 * inv[:, 2] * x * z
            + inv[:, 3] * y * y + 2 * inv[:, 4] * y * z + inv[:, 5] * z * z)


def _edge_chunks(xyz, radii, inv, max_candidates=20_000_000, step=50_000):
    """
    Yield (covered i, covering j, reciprocal) for every directed edge with
    (mu_i - mu_j)^T Sigma_j^-1 (mu_i - mu_j) < 9, i != j.
    Candidates: centres within 3 x max scale of j (a superset of the 3-sigma
    ellipsoid). Chunks are sized by candidate count to bound memory.
    """
    tree = cKDTree(xyz)
    N = len(xyz)
    for a0 in range(0, N, step):
        b0 = min(a0 + step, N)
        lens = tree.query_ball_point(xyz[a0:b0], radii[a0:b0], return_length=True, workers=-1)
        a = a0
        while a < b0:
            cum = np.cumsum(lens[a - a0:])
            b = a + max(1, int(np.searchsorted(cum, max_candidates, side="right")))
            b = min(b, b0)
            res = tree.query_ball_point(xyz[a:b], radii[a:b], workers=-1)
            ln = np.fromiter((len(r) for r in res), np.int64, b - a)
            if ln.sum():
                j = np.repeat(np.arange(a, b, dtype=np.int64), ln)
                i = np.concatenate([np.asarray(r, np.int64) for r in res if len(r)])
                keep = i != j
                i, j = i[keep], j[keep]
                d = xyz[i] - xyz[j]
                fwd = _quad(d, inv[j]) < 9.0
                i, j, d = i[fwd], j[fwd], d[fwd]
                recip = _quad(d, inv[i]) < 9.0          # i covers j as well
                yield i, j, recip
            a = b


def splataudit_confidence(xyz, scales, quats, opacity, verbose=True, max_candidates=20_000_000, step=50_000):
    """
    C_i = (1 - clip(3 v_i, 0, 1)) * m_i / (d_i + 1); C_i = 0 if d_i < 4.
      N_i  = coverers of i (j whose 3-sigma ellipsoid contains mu_i), d_i = |N_i|
      m_i  = members of N_i that i also covers
      s_i  = lambda_min / trace of the opacity-weighted covariance of {mu_j : j in N_i}
             (only for d_i >= 4; trace <= 1e-12 -> 1/3)
      v_j  = mean of s_i over valid i with j in N_i; 1/3 if j covers no valid i
    Two streaming passes over the edges (edges are not stored).
    """
    xyz = xyz.astype(np.float64)
    w_all = opacity.astype(np.float64)
    N = len(xyz)
    inv = _inv_cov(scales, quats)
    radii = 3.0 * scales.astype(np.float64).max(axis=1)

    d_cnt = np.zeros(N, np.int64)
    m_cnt = np.zeros(N, np.int64)
    sw = np.zeros(N)
    s1 = np.zeros((N, 3))
    s2 = np.zeros((N, 6))
    t0 = time.time()
    n_edges = 0
    for i, j, recip in _edge_chunks(xyz, radii, inv, max_candidates, step):
        n_edges += len(i)
        d_cnt += np.bincount(i, minlength=N)
        m_cnt += np.bincount(i[recip], minlength=N)
        w = w_all[j]
        r = xyz[j] - xyz[i]                 # shift-invariant: centre on mu_i
        sw += np.bincount(i, w, minlength=N)
        for k in range(3):
            s1[:, k] += np.bincount(i, w * r[:, k], minlength=N)
        for c, (p, q) in enumerate([(0, 0), (0, 1), (0, 2), (1, 1), (1, 2), (2, 2)]):
            s2[:, c] += np.bincount(i, w * r[:, p] * r[:, q], minlength=N)
    if verbose:
        print(f"  splataudit pass 1: {n_edges:,} edges, {time.time() - t0:.0f} s")

    valid = d_cnt >= 4
    s = np.full(N, 1.0 / 3.0)
    idx = np.nonzero(valid)[0]
    for a in range(0, len(idx), 500_000):
        k = idx[a:a + 500_000]
        mu = s1[k] / sw[k, None]
        C = s2[k] / sw[k, None]
        M = np.empty((len(k), 3, 3))
        M[:, 0, 0] = C[:, 0] - mu[:, 0] * mu[:, 0]
        M[:, 0, 1] = M[:, 1, 0] = C[:, 1] - mu[:, 0] * mu[:, 1]
        M[:, 0, 2] = M[:, 2, 0] = C[:, 2] - mu[:, 0] * mu[:, 2]
        M[:, 1, 1] = C[:, 3] - mu[:, 1] * mu[:, 1]
        M[:, 1, 2] = M[:, 2, 1] = C[:, 4] - mu[:, 1] * mu[:, 2]
        M[:, 2, 2] = C[:, 5] - mu[:, 2] * mu[:, 2]
        ev = np.clip(np.linalg.eigvalsh(M), 0.0, None)
        tr = ev.sum(1)
        s[k] = np.divide(ev[:, 0], tr, out=np.full(len(k), 1.0 / 3.0), where=tr > 1e-12)
    del s1, s2, sw

    v_sum = np.zeros(N)
    v_cnt = np.zeros(N, np.int64)
    t0 = time.time()
    for i, j, _ in _edge_chunks(xyz, radii, inv, max_candidates, step):
        ok = valid[i]
        v_sum += np.bincount(j[ok], s[i[ok]], minlength=N)
        v_cnt += np.bincount(j[ok], minlength=N)
    if verbose:
        print(f"  splataudit pass 2: {time.time() - t0:.0f} s")
    v = np.where(v_cnt > 0, v_sum / np.maximum(v_cnt, 1), 1.0 / 3.0)
    v_hat = np.clip(3.0 * v, 0.0, 1.0)
    conf = (1.0 - v_hat) * m_cnt / (d_cnt + 1.0)
    conf[~valid] = 0.0
    return conf, d_cnt, m_cnt


# ---------------------------------------------------------------- REFINE
def refine_view_weight(xyz, opacity, cams, near, eta=0.05):
    """(1/|V|) sum_v opacity / (z_v^2 + eta); views with z <= near contribute 0."""
    acc = np.zeros(len(xyz))
    for cam in cams:
        z = xyz @ cam["R"][2].astype(np.float64) + float(cam["t"][2])
        acc += np.where(z > near, 1.0 / (z * z + eta), 0.0)
    return opacity.astype(np.float64) * acc / len(cams)


# ---------------------------------------------------------------- kNN
def knn_mean(xyz, k):
    d, _ = cKDTree(xyz).query(xyz, k=k + 1, workers=-1)
    return d[:, 1:].mean(axis=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config))
    P = yaml.safe_load(open("configs/paper_v1.yaml"))
    eta = 0.05
    assert "0.05" in P["signals"]["published_geometric"]["refine_view_weight"]["definition"]

    g = load_gaussians(cfg["ply"])
    N = len(g["xyz"])
    cams, _ = load_colmap(cfg["colmap"], cfg["projection"]["train_max_width"],
                          cfg["eval_holdout"], cfg["projection"].get("train_height"))
    cams = select_views(cams, cfg["max_views"])
    print(f"[{cfg['scene']}] {N:,} Gaussians, {len(cams)} evidence views")

    t0 = time.time()
    conf, d_cnt, m_cnt = splataudit_confidence(g["xyz"], g["scales"], g["quats"], g["opacity"])
    print(f"splataudit_confidence: {time.time() - t0:.0f} s; "
          f"zero-confidence (d < 4) = {(d_cnt < 4).mean() * 100:.2f}%")
    df = pd.DataFrame({
        "gaussian_id": np.arange(N),
        "splataudit_confidence": conf,
        "splataudit_n_cover": d_cnt.astype(np.int32),
        "splataudit_n_mutual": m_cnt.astype(np.int32),
        "refine_view_weight": refine_view_weight(g["xyz"], g["opacity"], cams,
                                                 cfg["projection"]["near_plane"], eta),
        "knn_mean_k4": knn_mean(g["xyz"], 4),
        "knn_mean_k16": knn_mean(g["xyz"], 16),
    })
    out = cfg["out"].replace(".parquet", "_paper_baselines.parquet")
    df.to_parquet(out, index=False)
    print(f"wrote {out}")
    with pd.option_context("display.width", 200, "display.float_format", "{:.4g}".format):
        print(df.drop(columns="gaussian_id").describe().T)


if __name__ == "__main__":
    main()
