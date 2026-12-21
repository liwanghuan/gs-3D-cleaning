#!/usr/bin/env python3
"""
configs/extent_label_v1.yaml: does a laser label that accounts for the extent of each
Gaussian change the conclusions? Variant label: positive if
dist_to_scan_m - k * sigma_max_m > tau_scan, sigma_max_m = scale_max x alignment scale.
Evaluation unchanged (configs/paper_v1.yaml) on the L2_raw scope.

Usage:  python src/extent_label.py
Writes out/reports/laser_v1/extent_label_auc.csv, _delta.csv and _counts.csv.
"""
import json
import os
import sys

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l2_scopes import l2_scopes  # noqa: E402
from paper_evaluate import deltas, evaluate_label, scene_spacing, signal_table  # noqa: E402

C = yaml.safe_load(open("configs/extent_label_v1.yaml"))
P = yaml.safe_load(open("configs/paper_v1.yaml"))
OUT_AUC, _ = [s.strip() for s in C["out"].split(",")]
OUT_DELTA = OUT_AUC.replace("_auc.csv", "_delta.csv")
OUT_N = OUT_AUC.replace("_auc.csv", "_counts.csv")
KS = [C["variant_label"]["k"], C["variant_label"]["also_reported"]["k"]]
PAIRS = [("isolation", "splataudit_confidence"), ("isolation", "refine_view_weight"),
         ("tidi_isolation_k16", "splataudit_confidence"), ("tidi_isolation_k16", "refine_view_weight")]
COUPLED = {"scale_max", "volume", "anisotropy"}       # shared_input_warning of the config


def scene_tables(scene):
    cfg = yaml.safe_load(open(f"configs/T1_{scene}.yaml"))
    sig = signal_table(P)
    t1 = pd.read_parquet(cfg["out"], columns=[
        "gaussian_id", "x", "y", "z", "opacity", "volume", "scale_max", "anisotropy",
        "view_count", "view_frac", "isolation", "contrib_ratio", "dist_to_reference", "unsupported"])
    ex = pd.read_parquet(cfg["out"].replace(".parquet", "_extra.parquet"),
                         columns=["gaussian_id", "mean_depth", "max_parallax_deg"])
    bl = pd.read_parquet(cfg["out"].replace(".parquet", "_paper_baselines.parquet"))
    for o in (ex, bl):
        assert np.array_equal(o.gaussian_id.to_numpy(), t1.gaussian_id.to_numpy())
    df = pd.concat([t1, ex.drop(columns="gaussian_id"), bl.drop(columns="gaussian_id")], axis=1)
    assert (df.scale_max > 0).all()
    lab, tau, scopes = l2_scopes(scene, df.gaussian_id.to_numpy(), df.view_count.to_numpy() > 0)
    m = scopes[C["scope"]]
    d = df[m].reset_index(drop=True)
    dist = lab.dist_to_scan_m.to_numpy()[m]
    y0 = lab.unsupported_scan.to_numpy()[m].astype(int)
    assert np.array_equal((dist > tau).astype(int), y0)           # centre label reproduced
    scale = json.load(open(yaml.safe_load(open(f"configs/align_{scene}.yaml"))["out_json"]))["scale"]
    sigma = d.scale_max.to_numpy() * scale
    side = P["uncertainty"]["block_side_spacing_mult"] * scene_spacing(cfg)
    E, U = P["evaluation"], P["uncertainty"]
    rows, drows, nrows = [], [], []
    for lname, y in [("centre", y0)] + [(f"extent_k{k}", ((dist - k * sigma) > tau).astype(int)) for k in KS]:
        assert not (y.astype(bool) & ~y0.astype(bool)).any()      # a variant can only remove positives
        nrows.append(dict(scene=scene, label=lname, tau_scan_m=tau, alignment_scale=scale, n_scope=len(y),
                          n_pos=int(y.sum()), n_neg=int(len(y) - y.sum()), pos_to_neg=int(y0.sum() - y.sum()),
                          median_sigma_max_m_of_centre_pos=float(np.median(sigma[y0 == 1]))))
        print(f"[{scene}] {lname}: {int(y.sum()):,} positives of {len(y):,} (centre {int(y0.sum()):,}); tau_scan {tau} m")
        r, _, reps = evaluate_label(lname, d, y, sig, E["strata_L2"]["n"], E["strata_L2"]["min_per_class"],
                                    U, side, E["suspicious_auc"])
        point = {}
        for x in r:
            point[(x["signal"], "pooled")] = x["auc_pooled"]
            point[(x["signal"], "within_depth")] = x["auc_within_depth"]
        for x in deltas(lname, reps, point):
            if (x["a"], x["b"]) in PAIRS:
                drows.append(dict(scene=scene, **x))
            elif (x["b"], x["a"]) in PAIRS:
                drows.append(dict(scene=scene, label=lname, kind=x["kind"], a=x["b"], b=x["a"], delta=-x["delta"],
                                  ci_lo=-x["ci_hi"], ci_hi=-x["ci_lo"],
                                  verdict={"a beats b": "b beats a", "b beats a": "a beats b"}.get(x["verdict"], x["verdict"])))
        for x in r:
            x["coupled_to_variant"] = lname != "centre" and x["signal"] in COUPLED
            rows.append(dict(scene=scene, **x))
    return rows, drows, nrows


def main():
    rows, drows, nrows = [], [], []
    for s in C["scenes"]:
        r, dl, n = scene_tables(s)
        rows += r; drows += dl; nrows += n
    a, dlt, cnt = pd.DataFrame(rows), pd.DataFrame(drows), pd.DataFrame(nrows)
    os.makedirs(os.path.dirname(OUT_AUC), exist_ok=True)
    a.to_csv(OUT_AUC, index=False); dlt.to_csv(OUT_DELTA, index=False); cnt.to_csv(OUT_N, index=False)
    with pd.option_context("display.width", 250, "display.max_rows", 500, "display.float_format", "{:.3f}".format):
        print("\npositives per label")
        print(cnt.to_string(index=False))
        nc = a[~a.role.str.startswith("control")]
        print("\nwithin-depth AUC (coupled signals marked * under the variants are NOT interpreted)")
        print(nc.pivot_table(index=["signal"], columns=["label", "scene"], values="auc_within_depth", dropna=False).to_string())
        print("\nstability: same side of 0.5 on all scenes (within depth)")
        st = nc.groupby(["label", "signal"]).auc_within_depth.agg(
            above=lambda v: int((v > .5).sum()), below=lambda v: int((v < .5).sum()), nan=lambda v: int(v.isna().sum()))
        st["stable"] = (st.above == len(C["scenes"])) | (st.below == len(C["scenes"]))
        st["coupled"] = [l != "centre" and s in COUPLED for l, s in st.index]
        print(st.unstack("label").to_string())
        w = dlt[dlt.kind == "within_depth"]
        print("\npaired within-depth differences")
        print(w[["label", "scene", "a", "b", "delta", "ci_lo", "ci_hi", "verdict"]].to_string(index=False))
        w2 = w.assign(win=w.verdict == "a beats b", lose=w.verdict == "b beats a")
        print(w2.groupby(["label", "a", "b"])[["win", "lose"]].sum().to_string())
    print(f"\nwrote {OUT_AUC}, {OUT_DELTA}, {OUT_N}")


if __name__ == "__main__":
    main()
