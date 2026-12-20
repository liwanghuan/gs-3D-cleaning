#!/usr/bin/env python3
"""
Coupling check of configs/coupling_check_v1.yaml: is the high isolation AUC against
the laser label partly a consequence of the label definition?

Usage:  python src/coupling_check.py
Writes out/reports/laser_v1/coupling_check.csv and prints the tables.
"""
import json
import os
import sys

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from confound import auc_mann_whitney  # noqa: E402
from l2_scopes import l2_scopes  # noqa: E402
from paper_evaluate import strata  # noqa: E402

C = yaml.safe_load(open("configs/coupling_check_v1.yaml"))


def auc(s, y):
    p = int(y.sum())
    return auc_mann_whitney(s, y)[0] if min(p, len(y) - p) >= 1 else np.nan


def scene_rows(scene):
    cfg = yaml.safe_load(open(f"configs/T1_{scene}.yaml"))
    df = pd.read_parquet(cfg["out"], columns=["gaussian_id", "view_count", "view_frac", "isolation", "knn_mean"])
    ex = pd.read_parquet(cfg["out"].replace(".parquet", "_extra.parquet"), columns=["gaussian_id", "mean_depth"])
    assert np.array_equal(ex.gaussian_id.to_numpy(), df.gaussian_id.to_numpy())
    df["mean_depth"] = ex.mean_depth.to_numpy()
    lab, tau, scopes = l2_scopes(scene, df.gaussian_id.to_numpy(), df.view_count.to_numpy() > 0)
    m = scopes[C["scope"]]
    scale = json.load(open(yaml.safe_load(open(f"configs/align_{scene}.yaml"))["out_json"]))["scale"]
    dist = lab.dist_to_scan_m.to_numpy()[m]
    y = (dist > tau).astype(int)
    assert np.array_equal(y, lab.unsupported_scan.to_numpy()[m].astype(int)), "label does not match tau"
    sig = {k: s * df[k].to_numpy(float)[m] for k, s in C["signals"].items()}
    st, _ = strata(df.mean_depth.to_numpy()[m], C["strata"]["n"])
    knn_m = df.knn_mean.to_numpy(float)[m] * scale
    mpc = C["strata"]["min_per_class"]
    neg = y == 0
    rows = []

    def add(check, group, sel_pos, sel_neg, k=None):
        w = (sel_pos | sel_neg) if k is None else (sel_pos | sel_neg) & (st == k)
        yy = sel_pos[w].astype(int)
        npos, nneg = int(yy.sum()), int(len(yy) - yy.sum())
        ok = k is None or min(npos, nneg) >= mpc
        r = dict(scene=scene, check=check, group=group, stratum="pooled" if k is None else k + 1,
                 tau_scan_m=tau, n_pos=npos, n_neg=nneg)
        for name, s in sig.items():
            r[f"auc_{name}"] = auc(s[w], yy) if ok and npos and nneg else np.nan
        rows.append(r)

    # 0: primary label, pooled and per stratum (as hypothesis C), for the flag
    for k in [None] + list(range(C["strata"]["n"])):
        add("0_primary", "all positives", y == 1, neg, k)
    # 1: distance bands
    for lo, hi in C["checks"]["1_distance_bands"]["bands_tau_mult"]:
        band = (dist > lo * tau) & (dist <= hi * tau)
        for k in [None] + list(range(C["strata"]["n"])):
            add("1_distance_bands", f"pos ({lo},{hi}] x tau", band, neg, k)
    # 2: boundary
    add("2_boundary", "neg (0.5,1] vs pos (1,2] x tau",
        (dist > tau) & (dist <= 2 * tau), (dist > 0.5 * tau) & (dist <= tau))
    # 3: scale
    groups = [("negatives", neg)] + [(f"pos ({lo},{hi}] x tau", (dist > lo * tau) & (dist <= hi * tau))
                                     for lo, hi in C["checks"]["1_distance_bands"]["bands_tau_mult"]]
    for g, sel in groups:
        rows.append(dict(scene=scene, check="3_scale", group=g, stratum="pooled", tau_scan_m=tau,
                         n_pos=int(sel.sum()), median_knn_mean_scan_m=float(np.median(knn_m[sel])) if sel.any() else np.nan))
    return rows


def main():
    out = pd.DataFrame([r for s in C["scenes"] for r in scene_rows(s)])
    os.makedirs(os.path.dirname(C["out"]), exist_ok=True)
    out.to_csv(C["out"], index=False)
    f = C["flag_auc_above"]
    with pd.option_context("display.width", 250, "display.max_columns", 20, "display.max_rows", 500,
                           "display.float_format", "{:.4f}".format):
        p = out[out.check == "0_primary"]
        print(f"strata with isolation AUC > {f} (primary label):")
        print(p[p.auc_isolation > f][["scene", "stratum", "n_pos", "n_neg", "auc_isolation", "auc_view_frac"]].to_string(index=False))
        for c in ("0_primary", "1_distance_bands", "2_boundary"):
            q = out[(out.check == c) & (out.stratum == "pooled")]
            print(f"\n{c} (pooled over depth)")
            print(q[["scene", "group", "tau_scan_m", "n_pos", "n_neg", "auc_isolation", "auc_view_frac"]].to_string(index=False))
        q = out[out.check == "1_distance_bands"]
        print("\n1_distance_bands per depth stratum, isolation AUC (NaN: fewer than min_per_class)")
        print(q[q.stratum != "pooled"].pivot_table(index=["scene", "group"], columns="stratum", values="auc_isolation",
                                                   dropna=False).to_string())
        q = out[out.check == "3_scale"]
        print("\n3_scale: median knn_mean in scan metres")
        print(q[["scene", "group", "tau_scan_m", "n_pos", "median_knn_mean_scan_m"]].to_string(index=False))
    print(f"\nwrote {C['out']}")


if __name__ == "__main__":
    main()
