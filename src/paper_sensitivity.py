#!/usr/bin/env python3
"""
Paper protocol v1 (configs/paper_v1.yaml) `sensitivity` grid for one scene.
Point estimates only (the CIs are for the frozen setting, src/paper_evaluate.py).
Every grid is reported in full; the frozen value of each axis must reproduce the
frozen result exactly, or the script stops.

  needle_band_N3   ambiguous fraction for top_pct x near x far (27 cells)
  L1_threshold     within-depth / pooled AUC of every signal vs L1 at 10 / 20 / 40 x spacing
  L2_threshold     (truck) same vs L2 at 0.5 / 1 / 2 x 0.289 m, raw and wire-excluded
  knn_k            isolation with k = 4 / 8 / 16 (knn_mean_k4, isolation, knn_mean_k16)
  depth_strata     within-depth AUC with n = 5 / 10 / 20 (L1) and 3 / 5 / 10 (L2)
  (evidence_views, truck only, is a separate run: it needs re-extraction)

Writes out/reports/paper_v1/<scene>_sens_<axis>.csv.

Usage:
    python src/paper_sensitivity.py --config configs/T1_<scene>.yaml
"""

import argparse
import os
import sys

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from confound import auc_mann_whitney  # noqa: E402
from paper_evaluate import signal_table, strata, scene_spacing  # noqa: E402
from colmap_io import read_sparse  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

PAPER = "configs/paper_v1.yaml"


def aucs(d, y, sig, n, mpc, label_is_L2):
    st, _ = strata(d["mean_depth"].to_numpy(), n)
    used = [min(int(y[st == k].sum()), int((st == k).sum() - y[st == k].sum())) >= mpc
            for k in range(n)]
    out = {}
    for f, (col, direc, role) in sig.items():
        if role == "control:L2_only" and not label_is_L2:
            continue
        s = d[col].to_numpy(np.float64)
        s = s if direc == "high" else -s
        pooled = auc_mann_whitney(s, y)[0]
        a, w = [], []
        for k in range(n):
            if used[k]:
                m = st == k
                a.append(auc_mann_whitney(s[m], y[m])[0]); w.append(int(m.sum()))
        within = float(np.average(a, weights=w)) if (a and role != "control:pooled_only") else np.nan
        out[f] = (pooled, within, int(sum(used)))
    return out


def rows_from(tag, values, res, y):
    return [dict(axis=tag, value=values, signal=f, auc_pooled=p, auc_within_depth=w,
                 strata_used=u, n_pos=int(y.sum()), n=len(y)) for f, (p, w, u) in res.items()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config))
    P = yaml.safe_load(open(PAPER))
    S, E = P["sensitivity"], P["evaluation"]
    scene = cfg["scene"]
    sig = signal_table(P)
    os.makedirs("out/reports/paper_v1", exist_ok=True)
    main_tab = pd.read_csv(f"out/reports/paper_v1/{scene}_auc.csv")

    def frozen_check(label, res):
        ref = main_tab[main_tab.label == label].set_index("signal")
        for f, (p, w, _) in res.items():
            for got, col in ((p, "auc_pooled"), (w, "auc_within_depth")):
                exp = ref.loc[f, col]
                if not (np.isnan(got) and np.isnan(exp)) and abs(got - exp) > 1e-12:
                    sys.exit(f"STOP: frozen cell does not reproduce main table: {label} {f} {col}")

    t1 = pd.read_parquet(cfg["out"])
    ex = pd.read_parquet(cfg["out"].replace(".parquet", "_extra.parquet"))
    bl = pd.read_parquet(cfg["out"].replace(".parquet", "_paper_baselines.parquet"))
    df = pd.concat([t1, ex.drop(columns="gaussian_id"), bl.drop(columns="gaussian_id")], axis=1)
    seen = df.view_count.to_numpy() > 0
    spacing = scene_spacing(cfg)

    # ---------------- N3 needle band (all Gaussians, as T5)
    _, _, (pts, _, _) = read_sparse(cfg["colmap"])
    pts = pts.astype(np.float32)
    sp5 = float(np.median(cKDTree(pts).query(pts, k=2, workers=-1)[0][:, 1]))   # T5's spacing
    nb = S["needle_band_N3"]
    t5 = pd.read_csv(f"out/reports/protocol_v1/{scene}_T5.csv").iloc[0]
    rows = []
    for tp in nb["top_pct"]["values"]:
        thr = np.percentile(df.anisotropy, 100 - tp)
        dsub = df.dist_to_reference.to_numpy()[df.anisotropy.to_numpy() >= thr]
        for nm in nb["near_spacing_mult"]["values"]:
            for fm in nb["far_spacing_mult"]["values"]:
                near, far = dsub <= nm * sp5, dsub > fm * sp5
                amb = ~near & ~far
                frozen = (tp, nm, fm) == (nb["top_pct"]["frozen"], nb["near_spacing_mult"]["frozen"],
                                          nb["far_spacing_mult"]["frozen"])
                if frozen and (len(dsub) != t5.n_subset or int(amb.sum()) != t5.n_amb):
                    sys.exit("STOP: frozen N3 cell does not reproduce T5")
                rows.append(dict(scene=scene, top_pct=tp, near_mult=nm, far_mult=fm, frozen=frozen,
                                 n_subset=len(dsub), n_near=int(near.sum()), n_amb=int(amb.sum()),
                                 n_far=int(far.sum()), pct_amb=amb.mean() * 100))
    n3 = pd.DataFrame(rows)
    n3.to_csv(f"out/reports/paper_v1/{scene}_sens_needle_band.csv", index=False)
    print(f"[{scene}] N3 ambiguous %: frozen {n3[n3.frozen].pct_amb.iloc[0]:.2f}; "
          f"grid min {n3.pct_amb.min():.2f}, max {n3.pct_amb.max():.2f} (27 cells, reproduces T5)")

    # ---------------- L1 threshold, k, strata (L1, seen)
    d = df[seen].reset_index(drop=True)
    dist = d.dist_to_reference.to_numpy()
    n1, m1 = E["strata_L1"]["n"], E["strata_L1"]["min_per_class"]
    out = []
    for mult in S["L1_threshold"]["unsupported_spacing_mult"]["values"]:
        y = (dist > mult * spacing).astype(int)
        res = aucs(d, y, sig, n1, m1, False)
        if mult == S["L1_threshold"]["unsupported_spacing_mult"]["frozen"]:
            assert np.array_equal(y, d.unsupported.to_numpy().astype(int))
            frozen_check("L1", res)
        out += rows_from("L1_threshold", mult, res, y)
        print(f"  L1 x{mult:g}: pos {y.mean() * 100:.2f}%")
    y = d.unsupported.to_numpy().astype(int)
    for n in S["depth_strata"]["n_L1"]["values"]:
        out += rows_from("L1_depth_strata", n, aucs(d, y, sig, n, m1, False), y)
    ksig = {"k4": ("knn_mean_k4", "high", "k"), "k8": ("isolation", "high", "k"),
            "k16": ("knn_mean_k16", "high", "k")}
    out += rows_from("L1_knn_k", "4/8/16", aucs(d, y, ksig, n1, m1, False), y)

    # ---------------- L2 (truck)
    if scene == "truck":
        from layer_split import layer_wire_rest
        L2c = yaml.safe_load(open("configs/L2_scan_label.yaml"))
        lab = pd.read_parquet(L2c["out"])
        wire_idx, _ = layer_wire_rest("configs/layer_split.yaml")
        wire = np.zeros(len(df), bool); wire[wire_idx] = True
        n2, m2 = E["strata_L2"]["n"], E["strata_L2"]["min_per_class"]
        for name, excl in (("L2_raw", False), ("L2_wire_excluded", True)):
            scope = lab.in_crop.to_numpy() & seen & (~wire if excl else True)
            d2 = df[scope].reset_index(drop=True)
            dsc = lab.dist_to_scan_m.to_numpy()[scope]
            for fac in S["L2_threshold"]["tau_scan_factor"]["values"]:
                y2 = (dsc > fac * L2c["tau_scan_m"]).astype(int)
                res = aucs(d2, y2, sig, n2, m2, True)
                if fac == S["L2_threshold"]["tau_scan_factor"]["frozen"]:
                    assert np.array_equal(y2, lab.unsupported_scan[scope].astype(int).to_numpy())
                    frozen_check(name, res)
                out += [dict(r, axis=f"{name}_threshold") for r in rows_from("", fac, res, y2)]
            y2 = lab.unsupported_scan[scope].astype(int).to_numpy()
            for n in S["depth_strata"]["n_L2"]["values"]:
                out += [dict(r, axis=f"{name}_depth_strata") for r in rows_from("", n, aucs(d2, y2, sig, n, m2, True), y2)]
            out += [dict(r, axis=f"{name}_knn_k") for r in rows_from("", "4/8/16", aucs(d2, y2, ksig, n2, m2, True), y2)]
        print("  L2 grids done (frozen cells reproduce the main table)")

    t = pd.DataFrame(out); t.insert(0, "scene", scene)
    t.to_csv(f"out/reports/paper_v1/{scene}_sens_auc.csv", index=False)
    print(f"wrote out/reports/paper_v1/{scene}_sens_*.csv ({len(t)} AUC rows)")


if __name__ == "__main__":
    main()
