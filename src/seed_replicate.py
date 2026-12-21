#!/usr/bin/env python3
"""
configs/seed_replicate_v1.yaml: how much do the results move when the same recipe is
trained twice (Truck_run1 vs Truck_run2)? Comparison only: it reads the per-scene tables
that src/run_laser_scene.sh wrote with configs/paper_v1.yaml (out/reports/paper_v1/
<scene>_auc.csv and _delta.csv) and computes nothing new.

Usage:  python src/seed_replicate.py
Writes out/reports/laser_v1/seed_replicate.csv (per signal) and seed_replicate_verdicts.csv.
"""
import os

import numpy as np
import pandas as pd
import yaml

C = yaml.safe_load(open("configs/seed_replicate_v1.yaml"))
OUT_CSV, _ = [s.strip() for s in C["out"].split(",")]
OUT_VERD = OUT_CSV.replace(".csv", "_verdicts.csv")
PAIRS = [("isolation", "splataudit_confidence"), ("isolation", "refine_view_weight"),
         ("tidi_isolation_k16", "splataudit_confidence"), ("tidi_isolation_k16", "refine_view_weight")]


def side(a):
    return "" if not np.isfinite(a) else (">0.5" if a > .5 else "<0.5" if a < .5 else "=0.5")


def load(scene):
    a = pd.read_csv(f"out/reports/paper_v1/{scene}_auc.csv")
    d = pd.read_csv(f"out/reports/paper_v1/{scene}_delta.csv")
    return a[a.label.isin(C["labels"])], d[d.label.isin(C["labels"]) & (d.kind == "within_depth")]


def verdict(d, a, b):
    r = d[(d.a == a) & (d.b == b)]
    if len(r):
        x = r.iloc[0]
        return x.delta, x.ci_lo, x.ci_hi, x.verdict
    r = d[(d.a == b) & (d.b == a)]                 # stored in config order; flip to the asked pair
    if len(r):
        x = r.iloc[0]
        v = {"a beats b": "b beats a", "b beats a": "a beats b"}.get(x.verdict, x.verdict)
        return -x.delta, -x.ci_hi, -x.ci_lo, v
    return np.nan, np.nan, np.nan, "not computed"


def compare(x, y, nx, ny, kind):
    (ax, dx), (ay, dy) = x, y
    m = ax.merge(ay, on=["label", "signal", "role", "artefact_if"], suffixes=("_1", "_2"))
    rows = []
    for _, r in m.iterrows():
        for k, ci in (("auc_within_depth", ("within_ci_lo", "within_ci_hi")), ("auc_pooled", ("pooled_ci_lo", "pooled_ci_hi"))):
            a1, a2 = r[f"{k}_1"], r[f"{k}_2"]
            rows.append(dict(comparison=kind, run_1=nx, run_2=ny, label=r.label, signal=r.signal, role=r.role, auc=k,
                             auc_1=a1, auc_2=a2, abs_diff=abs(a1 - a2),
                             ci_width_1=r[f"{ci[1]}_1"] - r[f"{ci[0]}_1"], ci_width_2=r[f"{ci[1]}_2"] - r[f"{ci[0]}_2"],
                             side_1=side(a1), side_2=side(a2), same_side=side(a1) == side(a2),
                             n_pos_1=r.n_pos_1, n_neg_1=r.n_neg_1, n_pos_2=r.n_pos_2, n_neg_2=r.n_neg_2,
                             strata_1=r.strata_used_1, strata_2=r.strata_used_2))
    vrows = []
    for lab in C["labels"]:
        for a, b in PAIRS:
            v1 = verdict(dx[dx.label == lab], a, b)
            v2 = verdict(dy[dy.label == lab], a, b)
            vrows.append(dict(comparison=kind, run_1=nx, run_2=ny, label=lab, a=a, b=b,
                              delta_1=v1[0], ci_lo_1=v1[1], ci_hi_1=v1[2], verdict_1=v1[3],
                              delta_2=v2[0], ci_lo_2=v2[1], ci_hi_2=v2[2], verdict_2=v2[3],
                              same_verdict=v1[3] == v2[3]))
    return rows, vrows


def main():
    r1, r2 = C["runs"]
    ref = C["reference"].split()[0]
    T = {s: load(s) for s in (r1, r2, ref)}
    rows, vrows = [], []
    for x, y, kind in ((r1, r2, "seed (same code, same seed)"), (r1, ref, "run 1 vs published (other code version)")):
        a, b = compare(T[x], T[y], x, y, kind)
        rows += a; vrows += b
    t, v = pd.DataFrame(rows), pd.DataFrame(vrows)
    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
    t.to_csv(OUT_CSV, index=False)
    v.to_csv(OUT_VERD, index=False)
    with pd.option_context("display.width", 250, "display.max_rows", 500, "display.float_format", "{:.4f}".format):
        for kind in t.comparison.unique():
            w = t[(t.comparison == kind) & (t.auc == "auc_within_depth")]
            print(f"\n=== {kind}: within-depth AUC")
            print(w[["label", "signal", "auc_1", "auc_2", "abs_diff", "ci_width_1", "ci_width_2", "same_side",
                     "n_pos_1", "n_pos_2", "strata_1", "strata_2"]].to_string(index=False))
            nc = w[~w.role.str.startswith("control")]
            print(f"  non-control signals: max |diff| {nc.abs_diff.max():.4f}, median {nc.abs_diff.median():.4f} "
                  f"(N = {len(nc)} signal-label pairs); side changes: {int((~nc.same_side).sum())} "
                  + ", ".join(f"{a}/{b}" for a, b in zip(nc.label[~nc.same_side], nc.signal[~nc.same_side])))
            print(f"  |diff| > smaller CI width: {int((nc.abs_diff > np.minimum(nc.ci_width_1, nc.ci_width_2)).sum())} of {len(nc)}")
            vv = v[v.comparison == kind]
            print(vv[["label", "a", "b", "delta_1", "verdict_1", "delta_2", "verdict_2", "same_verdict"]].to_string(index=False))
    print(f"\nwrote {OUT_CSV}, {OUT_VERD}")


if __name__ == "__main__":
    main()
