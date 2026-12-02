#!/usr/bin/env python3
"""
Protocol v2.1 development run (configs/protocol_v2_1_dev.yaml), truck only.
Option B: group Gaussians by position AND features, then score cluster
features. All four pre-registered variants are run and reported.

Edges: each Gaussian's k nearest centres (symmetric). An edge survives if
every condition of the variant holds:
  overlap     d_ij <= m (sigma_i(u) + sigma_j(u)), u = unit i -> j
  colour      |RGB_i - RGB_j| <= scene median over overlap edges
  visibility  Jaccard(view sets) >= jaccard_min

Writes out/reports/protocol_v2_1_dev/truck_<variant>_{structure,auc,strata}.csv.

Usage:
    python src/v21_dev.py --config configs/T1_truck.yaml
"""

import argparse
import os
import sys
import time
import numpy as np
import pandas as pd
import yaml
from scipy.spatial import cKDTree
from tqdm import tqdm

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_features import load_gaussians, covariance_3d, load_colmap, select_views  # noqa: E402
from v2_clusters import knn, cluster_features, cam_center, view_mask  # noqa: E402
from v2_evaluate import evaluate  # noqa: E402

DEV = "configs/protocol_v2_1_dev.yaml"
C0 = 0.28209479177387814
OUT = "out/reports/protocol_v2_1_dev"


def edge_attributes(xyz, cov, rgb, mask, idx, sigma_mult, chunk=200_000):
    N, k = idx.shape
    overlap = np.empty((N, k), bool)
    dcol = np.empty((N, k), np.float32)
    jac = np.empty((N, k), np.float32)
    for a in tqdm(range(0, N, chunk), desc="edges"):
        b = min(a + chunk, N)
        J = idx[a:b]
        dv = xyz[J].astype(np.float64) - xyz[a:b, None, :].astype(np.float64)   # (n,k,3)
        d = np.linalg.norm(dv, axis=2)
        u = dv / np.where(d > 0, d, 1)[:, :, None]
        si = np.sqrt(np.maximum(np.einsum("nkj,njl,nkl->nk", u, cov[a:b].astype(np.float64), u), 0))
        sj = np.sqrt(np.maximum(np.einsum("nkj,nkjl,nkl->nk", u, cov[J].astype(np.float64), u), 0))
        overlap[a:b] = (d <= sigma_mult * (si + sj)) | (d == 0)
        dcol[a:b] = np.linalg.norm(rgb[J] - rgb[a:b, None, :], axis=2)
        mi, mj = mask[a:b, None], mask[J]
        inter = np.bitwise_count(mi & mj).astype(np.float32)
        union = np.bitwise_count(mi | mj).astype(np.float32)
        jac[a:b] = np.where(union > 0, inter / np.maximum(union, 1), 1.0)
    return overlap, dcol, jac


def components_from(keep, idx):
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import connected_components
    N, k = idx.shape
    rows = np.repeat(np.arange(N, dtype=np.int32), k)[keep.ravel()]
    cols = idx.ravel()[keep.ravel()]
    G = csr_matrix((np.ones(len(rows), np.int8), (rows, cols)), shape=(N, N))
    n, labels = connected_components(G, directed=False)
    return n, labels.astype(np.int64)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config))
    D = yaml.safe_load(open(DEV))
    E1 = yaml.safe_load(open("configs/protocol_v1.yaml"))["evaluation"]
    G = D["grouping"]
    scene = cfg["scene"]
    assert scene == "truck", "v2.1 development run is truck only"
    proj = cfg["projection"]
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()

    t1 = pd.read_parquet(cfg["out"], columns=["gaussian_id", "view_count", "view_frac",
                                               "isolation", "unsupported"])
    ex = pd.read_parquet(cfg["out"].replace(".parquet", "_extra.parquet"), columns=["mean_depth"])
    base = pd.concat([t1, ex], axis=1)
    seen = base.view_count.to_numpy() > 0
    g = load_gaussians(cfg["ply"])
    N = len(g["xyz"])
    cams, pts = load_colmap(cfg["colmap"], proj["train_max_width"], cfg["eval_holdout"],
                            proj.get("train_height"))
    cams = select_views(cams, cfg["max_views"])
    V = len(cams)
    spacing = float(np.median(cKDTree(pts).query(pts, k=2, workers=-1)[0][:, 1]))
    mask = view_mask(cfg, g, cams, t1.view_count.to_numpy())
    centers = [cam_center(c) for c in cams]
    rgb = (0.5 + C0 * g["sh_dc"]).astype(np.float32)
    cov = covariance_3d(g)

    dist, idx = knn(g["xyz"], G["knn_k"])
    del dist
    overlap, dcol, jac = edge_attributes(g["xyz"], cov, rgb, mask, idx,
                                         G["conditions"]["overlap"]["sigma_mult"])
    del cov
    col_thr = float(np.median(dcol[overlap]))
    jmin = G["conditions"]["visibility"]["jaccard_min"]
    print(f"[{scene}] N = {N:,}; candidate directed edges {idx.size:,}")
    print(f"  overlap (3 sigma) edges: {int(overlap.sum()):,} ({overlap.mean() * 100:.2f}%)")
    print(f"  colour threshold = median |dRGB| over overlap edges = {col_thr:.5f}")
    print(f"  visibility: Jaccard >= {jmin}: {(jac >= jmin).mean() * 100:.2f}% of candidate edges")
    cond = {"overlap": overlap, "colour": dcol <= col_thr, "visibility": jac >= jmin}

    # labels for evaluation
    from layer_split import layer_wire_rest
    lab = pd.read_parquet(yaml.safe_load(open("configs/L2_scan_label.yaml"))["out"])
    wire_idx, _ = layer_wire_rest("configs/layer_split.yaml")
    wire = np.zeros(N, bool); wire[wire_idx] = True
    t4 = yaml.safe_load(open("configs/T4_floaters.yaml"))
    v1 = pd.read_csv("out/reports/protocol_v1/truck_auc.csv").set_index("feature")
    expect_l2 = {"L2_raw": {"view_frac": (0.8610, 0.7104), "isolation": (0.5718, 0.7801)},
                 "L2_wire_excluded": {"view_frac": (0.7596, 0.7050), "isolation": (0.7782, 0.8345)}}
    dirs = dict(D["features"], view_frac="low", isolation="high")
    sus = E1["suspicious_auc"]

    for name, conds in G["variants"].items():
        keep = np.logical_and.reduce([cond[c] for c in conds])
        nC, labels = components_from(keep, idx)
        t, _ = cluster_features(labels, g["xyz"], g["opacity"], mask, centers, spacing, V)
        n = t.n_members.to_numpy()
        sizes = np.sort(n)[::-1]
        member_size = n[labels]
        print(f"\n=========== {name}: conditions {conds}; kept directed edges {int(keep.sum()):,}")
        print(f"  clusters {nC:,}; singletons {int((n == 1).sum()):,} "
              f"({(n == 1).sum() / N * 100:.2f}% of Gaussians are alone)")
        print(f"  largest 5: {', '.join(f'{s:,}' for s in sizes[:5])} "
              f"(largest = {sizes[0] / N * 100:.2f}% of N)")
        print("  cluster size seen by a Gaussian, p10/p50/p90/p99: "
              + "/".join(f"{np.percentile(member_size, q):.0f}" for q in (10, 50, 90, 99)))
        pd.DataFrame([dict(scene=scene, variant=name, conditions="+".join(conds), N=N,
                           kept_edges=int(keep.sum()), n_clusters=nC,
                           n_singletons=int((n == 1).sum()), largest=int(sizes[0]),
                           size_2=int(sizes[1]), size_3=int(sizes[2]),
                           member_size_p50=float(np.percentile(member_size, 50)),
                           member_size_p90=float(np.percentile(member_size, 90)),
                           colour_threshold=col_thr)]
                     ).to_csv(f"{OUT}/{scene}_{name}_structure.csv", index=False)

        df = pd.concat([base, t.iloc[labels].reset_index(drop=True)], axis=1)
        rows, srows = [], []
        d = df[seen].reset_index(drop=True)
        r, s = evaluate(d, d.unsupported.to_numpy(), dirs, E1["depth_strata"]["n"],
                        E1["depth_strata"]["min_per_class"], "L1", sus)
        rows += r; srows += s
        for f in ("view_frac", "isolation"):
            got = next(x for x in r if x["feature"] == f)
            for col in ("auc_pooled", "auc_within_depth"):
                if abs(got[col] - v1.loc[f, col]) > 1e-9:
                    sys.exit(f"STOP: reproduction failed L1 {f} {col}")
        for lname, excl in (("L2_raw", False), ("L2_wire_excluded", True)):
            scope = lab.in_crop.to_numpy() & seen & (~wire if excl else True)
            d2 = df[scope].reset_index(drop=True)
            y2 = lab.unsupported_scan[scope].astype(int).to_numpy()
            r, s = evaluate(d2, y2, dirs, t4["n_strata"], t4["min_per_class"], lname, sus)
            rows += r; srows += s
            for f, (ep, ew) in expect_l2[lname].items():
                got = next(x for x in r if x["feature"] == f)
                if round(got["auc_pooled"], 4) != ep or round(got["auc_within_depth"], 4) != ew:
                    sys.exit(f"STOP: reproduction failed {lname} {f}")
        print("  reproduction check (L1, L2 raw, L2 wire-excluded): PASS")
        at = pd.DataFrame(rows); at.insert(0, "variant", name)
        st = pd.DataFrame(srows); st.insert(0, "variant", name)
        with pd.option_context("display.width", 250, "display.max_columns", None,
                               "display.float_format", "{:.4f}".format):
            print(at[["label", "feature", "auc_pooled", "auc_within_depth", "strata_below_0_5",
                      "n_pos", "n_neg", "suspicious"]].to_string(index=False))
        at.to_csv(f"{OUT}/{scene}_{name}_auc.csv", index=False)
        st.to_csv(f"{OUT}/{scene}_{name}_strata.csv", index=False)
    print(f"\ndone in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
