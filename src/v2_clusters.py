#!/usr/bin/env python3
"""
Protocol v2 (configs/protocol_v2.yaml, FROZEN 2026-12-02): cluster Gaussians
and compute label-free cluster evidence for one scene. Labels are not read.

  1. per-view visibility as a uint64 bitmask per Gaussian (the T1 "sees" test,
     asserted equal to T1 view_count); cached in out/features/<scene>_viewmask.npy
  2. kNN graph on Gaussian centres (k = clustering.knn_k), computed once
  3. for each link multiplier (primary + sensitivity): edges with length
     <= mult x median COLMAP spacing, symmetric; connected components;
     main component = largest
  4. cluster features (protocol `definitions`), inherited by every member

Writes out/features/<scene>_v2_link<mult>.parquet (per Gaussian, gitignored)
and out/reports/protocol_v2/<scene>_clusters_link<mult>.csv (cluster summary).

Usage:
    python src/v2_clusters.py --config configs/T1_<scene>.yaml
"""

import argparse
import os
import sys
import time
import numpy as np
import pandas as pd
import yaml
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from tqdm import tqdm

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_features import (  # noqa: E402
    load_gaussians, covariance_3d, evidential_features_cpu, load_colmap, select_views,
)

PROTOCOL = "configs/protocol_v2.yaml"


def cam_center(cam):
    return -cam["R"].T @ cam["t"]


# ---------------------------------------------------------------- 1. visibility
def view_mask(cfg, g, cams, t1_view_count):
    path = cfg["out"].replace(".parquet", "_viewmask.npy")
    if os.path.exists(path):
        mask = np.load(path)
        assert np.array_equal(np.bitwise_count(mask).astype(np.int32), t1_view_count)
        print(f"view mask: cached {path} (consistent with T1 view_count)")
        return mask
    N = len(g["xyz"])
    cov3d = covariance_3d(g)
    ones = dict(g, opacity=np.ones(N, np.float32))
    mask = np.zeros(N, np.uint64)
    for k, cam in enumerate(tqdm(cams, desc="visibility")):
        ev = evidential_features_cpu(ones, cov3d, [cam], cfg["projection"])
        mask[ev.view_count.to_numpy() > 0] |= np.uint64(1) << np.uint64(k)
    assert np.array_equal(np.bitwise_count(mask).astype(np.int32), t1_view_count), \
        "seeing set differs from T1 view_count"
    np.save(path, mask)
    print(f"view mask: computed, identical to T1 view_count; saved {path}")
    return mask


# ---------------------------------------------------------------- 2. kNN graph
def knn(xyz, k, chunk=500_000):
    """k nearest neighbours of every centre, self excluded. float32 / int32."""
    tree = cKDTree(xyz)
    N = len(xyz)
    dist = np.empty((N, k), np.float32)
    idx = np.empty((N, k), np.int32)
    for a in tqdm(range(0, N, chunk), desc="kNN"):
        b = min(a + chunk, N)
        d, j = tree.query(xyz[a:b], k=k + 1, workers=-1)
        is_self = j == np.arange(a, b)[:, None]
        order = np.argsort(is_self, axis=1, kind="stable")[:, :k]   # non-self first
        dist[a:b] = np.take_along_axis(d, order, 1)
        idx[a:b] = np.take_along_axis(j, order, 1)
    return dist, idx


def components(dist, idx, radius):
    N, k = idx.shape
    keep = dist <= radius
    rows = np.repeat(np.arange(N, dtype=np.int32), k)[keep.ravel()]
    cols = idx.ravel()[keep.ravel()]
    G = csr_matrix((np.ones(len(rows), np.int8), (rows, cols)), shape=(N, N))
    n, labels = connected_components(G, directed=False)
    return n, labels.astype(np.int64), int(keep.sum())


# ---------------------------------------------------------------- 4. features
def cluster_features(labels, xyz, opacity, mask, centers, spacing, V):
    """Per-cluster evidence (protocol `definitions`). Returns (table, main id)."""
    xyz = xyz.astype(np.float64)
    C = int(labels.max()) + 1
    n = np.bincount(labels, minlength=C).astype(np.int64)
    main = int(np.argmax(n))

    mu = np.stack([np.bincount(labels, xyz[:, i], C) for i in range(3)], 1) / n[:, None]
    # covariance from member centres, centred per cluster for precision
    dxyz = xyz - mu[labels]
    cov = np.empty((C, 3, 3))
    for i in range(3):
        for j in range(i, 3):
            cov[:, i, j] = cov[:, j, i] = np.bincount(labels, dxyz[:, i] * dxyz[:, j], C) / n
    del dxyz
    ev = np.linalg.eigvalsh(cov)                    # ascending
    l1, l2 = ev[:, 2], ev[:, 1]
    extent = np.where(n >= 2, np.sqrt(np.maximum(l1, 0)) / spacing, np.nan)
    linearity = np.where((n >= 3) & (l1 > 0), (l1 - l2) / np.where(l1 > 0, l1, 1), np.nan)
    mass = np.bincount(labels, opacity.astype(np.float64), C)

    # union of seeing views per cluster
    order = np.argsort(labels, kind="stable")
    starts = np.concatenate([[0], np.cumsum(n)[:-1]])
    umask = np.bitwise_or.reduceat(mask[order], starts)
    nv = np.bitwise_count(umask).astype(np.int64)
    view_frac = nv / V

    # directions from centroid to seeing cameras (only [C] bool per view kept)
    def unit_to(v, sel):
        u = centers[v][None, :] - mu[sel]
        return u / (np.linalg.norm(u, axis=1, keepdims=True) + 1e-12)

    dsum = np.zeros((C, 3))
    has = []
    for v in range(V):
        h = ((umask >> np.uint64(v)) & np.uint64(1)) == 1
        dsum[h] += unit_to(v, h)
        has.append(h)
    spread = np.where(nv > 0, 1.0 - np.linalg.norm(dsum, axis=1) / np.maximum(nv, 1), np.nan)
    min_cos = np.ones(C)
    for a in tqdm(range(V - 1), desc="parallax", leave=False):
        for b in range(a + 1, V):
            both = has[a] & has[b]
            if both.any():
                c = np.einsum("ij,ij->i", unit_to(a, both), unit_to(b, both))
                min_cos[both] = np.minimum(min_cos[both], c)
    parallax = np.degrees(np.arccos(np.clip(min_cos, -1, 1)))
    parallax[nv < 2] = 0.0

    # detachment: min member distance to the nearest main-component centre
    is_main = labels == main
    d = np.zeros(len(labels))
    if (~is_main).any():
        d[~is_main] = cKDTree(xyz[is_main]).query(xyz[~is_main], k=1, workers=-1)[0]
    detach = np.full(C, np.inf)
    np.minimum.at(detach, labels[~is_main], d[~is_main])
    detach[main] = 0.0
    detach /= spacing

    t = pd.DataFrame(dict(cluster_id=np.arange(C), n_members=n, extent=extent,
                          opacity_mass=mass, union_view_frac=view_frac,
                          union_n_views=nv, union_max_parallax_deg=parallax,
                          union_angular_spread=spread, detachment=detach,
                          linearity=linearity))
    return t, main


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config))
    P = yaml.safe_load(open(PROTOCOL))
    K = P["clustering"]
    scene = cfg["scene"]
    proj = cfg["projection"]
    t0 = time.time()

    t1 = pd.read_parquet(cfg["out"], columns=["gaussian_id", "view_count"])
    g = load_gaussians(cfg["ply"])
    N = len(g["xyz"])
    cams, pts = load_colmap(cfg["colmap"], proj["train_max_width"], cfg["eval_holdout"],
                            proj.get("train_height"))
    cams = select_views(cams, cfg["max_views"])
    V = len(cams)
    assert V <= 64, "bitmask holds at most 64 views"
    spacing = float(np.median(cKDTree(pts).query(pts, k=2, workers=-1)[0][:, 1]))
    print(f"[{scene}] N = {N:,}; views {V}; median COLMAP spacing {spacing:.6g}")

    mask = view_mask(cfg, g, cams, t1.view_count.to_numpy())
    centers = [cam_center(c) for c in cams]
    dist, idx = knn(g["xyz"], K["knn_k"])

    os.makedirs("out/reports/protocol_v2", exist_ok=True)
    for mult in [K["link_spacing_mult"]] + list(K["sensitivity_link_mults"]):
        r = mult * spacing
        nC, labels, n_edges = components(dist, idx, r)
        t, main = cluster_features(labels, g["xyz"], g["opacity"], mask, centers, spacing, V)
        sizes = np.sort(t.n_members.to_numpy())[::-1]
        cand = t[t.cluster_id != main]
        print(f"\n[link {mult} x spacing = {r:.5g}] directed kNN edges kept {n_edges:,}; "
              f"components {nC:,}")
        print(f"  main component: {sizes[0]:,} Gaussians ({sizes[0] / N * 100:.2f}%); "
              f"next 4 sizes: {', '.join(f'{s:,}' for s in sizes[1:5])}")
        print(f"  candidate clusters: {len(cand):,} holding {int(cand.n_members.sum()):,} "
              f"Gaussians ({cand.n_members.sum() / N * 100:.2f}%); singletons "
              f"{int((cand.n_members == 1).sum()):,}; size p50/p90/p99/max "
              + "/".join(f"{np.percentile(cand.n_members, q):.0f}" for q in (50, 90, 99))
              + f"/{int(cand.n_members.max()) if len(cand) else 0}")
        with pd.option_context("display.width", 200, "display.max_columns", None,
                               "display.float_format", "{:.4g}".format):
            print(cand.drop(columns="cluster_id").describe(percentiles=[.1, .5, .9]).T)

        per_g = t.iloc[labels].reset_index(drop=True)
        per_g.insert(0, "gaussian_id", t1.gaussian_id.to_numpy())
        per_g.insert(2, "is_main", labels == main)
        tag = f"{mult:g}".replace(".", "p")
        per_g.to_parquet(cfg["out"].replace(".parquet", f"_v2_link{tag}.parquet"), index=False)
        pd.DataFrame([dict(scene=scene, link_mult=mult, radius=r, spacing=spacing, N=N,
                           n_components=nC, main_size=int(sizes[0]),
                           main_share=sizes[0] / N,
                           size_2=int(sizes[1]) if len(sizes) > 1 else 0,
                           size_3=int(sizes[2]) if len(sizes) > 2 else 0,
                           size_4=int(sizes[3]) if len(sizes) > 3 else 0,
                           size_5=int(sizes[4]) if len(sizes) > 4 else 0,
                           n_candidates=len(cand), n_singletons=int((cand.n_members == 1).sum()),
                           cand_gaussians=int(cand.n_members.sum()))]
                     ).to_csv(f"out/reports/protocol_v2/{scene}_clusters_link{tag}.csv", index=False)
    print(f"\ndone in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
