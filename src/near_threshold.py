#!/usr/bin/env python3
"""
Check B of configs/near_threshold_v1.yaml: isolation against SplatAudit / REFINE near the
laser-label threshold, with the evaluation of configs/paper_v1.yaml on each subset.

Usage:  python src/near_threshold.py
Writes out/reports/laser_v1/near_threshold_auc.csv and _delta.csv and prints the tables.
"""
import os
import sys

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l2_scopes import l2_scopes  # noqa: E402
from paper_evaluate import COLUMN, deltas, evaluate_label, scene_spacing  # noqa: E402

C = yaml.safe_load(open("configs/near_threshold_v1.yaml"))
P = yaml.safe_load(open("configs/paper_v1.yaml"))
OUT_AUC, OUT_DELTA = [s.strip() for s in C["out"].split(",")]


def scene_tables(scene):
    cfg = yaml.safe_load(open(f"configs/T1_{scene}.yaml"))
    t1 = pd.read_parquet(cfg["out"], columns=["gaussian_id", "x", "y", "z", "volume", "view_count",
                                              "view_frac", "isolation"])
    ex = pd.read_parquet(cfg["out"].replace(".parquet", "_extra.parquet"), columns=["gaussian_id", "mean_depth"])
    bl = pd.read_parquet(cfg["out"].replace(".parquet", "_paper_baselines.parquet"))
    for o in (ex, bl):
        assert np.array_equal(o.gaussian_id.to_numpy(), t1.gaussian_id.to_numpy())
    df = pd.concat([t1, ex.drop(columns="gaussian_id"), bl.drop(columns="gaussian_id")], axis=1)
    lab, tau, scopes = l2_scopes(scene, df.gaussian_id.to_numpy(), df.view_count.to_numpy() > 0)
    m = scopes[C["scope"]]
    d = df[m].reset_index(drop=True)
    dist = lab.dist_to_scan_m.to_numpy()[m]
    assert np.array_equal((dist > tau).astype(int), lab.unsupported_scan.to_numpy()[m].astype(int))
    side = P["uncertainty"]["block_side_spacing_mult"] * scene_spacing(cfg)
    sig = {k: (COLUMN.get(k, k), v, "signal") for k, v in C["signals"].items()}
    E, U = P["evaluation"], P["uncertainty"]
    rows, drows = [], []
    for name, sub in C["subsets"].items():
        plo, phi = sub["positives"]
        pos = (dist > plo * tau) & (dist <= phi * tau)
        if sub["negatives"] == "all":
            neg = dist <= tau
        else:
            nlo, nhi = sub["negatives"]
            neg = (dist > nlo * tau) & (dist <= nhi * tau)
        sel = pos | neg
        y = pos[sel].astype(int)
        print(f"[{scene}] {name}: tau_scan {tau} m")
        r, _, reps = evaluate_label(name, d[sel].reset_index(drop=True), y, sig,
                                    E["strata_L2"]["n"], E["strata_L2"]["min_per_class"], U, side, E["suspicious_auc"])
        point = {}
        for x in r:
            point[(x["signal"], "pooled")] = x["auc_pooled"]
            point[(x["signal"], "within_depth")] = x["auc_within_depth"]
        want = {tuple(c) for c in C["comparisons"]}
        for x in deltas(name, reps, point):
            if (x["a"], x["b"]) in want:
                drows.append(dict(scene=scene, subset=name, **{k: v for k, v in x.items() if k != "label"}))
            elif (x["b"], x["a"]) in want:      # deltas orders pairs by config order; flip to the asked pair
                drows.append(dict(scene=scene, subset=name, kind=x["kind"], a=x["b"], b=x["a"], delta=-x["delta"],
                                  ci_lo=-x["ci_hi"], ci_hi=-x["ci_lo"],
                                  verdict={"a beats b": "b beats a", "b beats a": "a beats b"}.get(x["verdict"], x["verdict"])))
        for x in r:
            x["subset"] = x.pop("label")
            rows.append(dict(scene=scene, tau_scan_m=tau, **x))
    return rows, drows


def main():
    rows, drows = [], []
    for s in C["scenes"]:
        r, dl = scene_tables(s)
        rows += r; drows += dl
    a, dlt = pd.DataFrame(rows), pd.DataFrame(drows)
    os.makedirs(os.path.dirname(OUT_AUC), exist_ok=True)
    a.to_csv(OUT_AUC, index=False)
    dlt.to_csv(OUT_DELTA, index=False)
    with pd.option_context("display.width", 250, "display.max_rows", 500, "display.float_format", "{:.3f}".format):
        print("\nwithin-depth AUC per subset (NaN: no stratum with >= 100 per class)")
        print(a.pivot_table(index=["subset", "scene"], columns="signal", values="auc_within_depth", dropna=False).to_string())
        print("\nn_pos / n_neg")
        print(a[a.signal == "isolation"][["subset", "scene", "n_pos", "n_neg", "strata_used"]].to_string(index=False))
        w = dlt[dlt.kind == "within_depth"]
        print("\npaired within-depth differences (95 % block-bootstrap CI)")
        print(w[["subset", "scene", "a", "b", "delta", "ci_lo", "ci_hi", "verdict"]].to_string(index=False))
        print("\nscenes where a beats b (within depth), per subset and pair; 5 = consistently")
        w2 = w.assign(win=w.verdict == "a beats b", lose=w.verdict == "b beats a")
        print(w2.groupby(["subset", "a", "b"])[["win", "lose"]].sum().to_string())
    print(f"\nwrote {OUT_AUC}, {OUT_DELTA}")


if __name__ == "__main__":
    main()
