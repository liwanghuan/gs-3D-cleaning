#!/usr/bin/env python3
"""
Tables over the runs of configs/new_parts_analysis_v1.yaml. No new computation: reads the
per-scene tables of src/run_new_part.sh. Predictions P1 and P2 of view_density_v1 and
implementations_v1 are read out by the rules fixed in the config.

Usage:  python src/new_parts_summary.py
Writes out/reports/new_parts_v1/{auc,pairs,predictions,scenes,compare_full}.csv and prints them.
"""
import json
import os
import sys

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from new_part import C, OUT, find, names  # noqa: E402

PV, READ = "out/reports/paper_v1", C["reading"]
LABEL, ASIDE = READ["label"], C["reported_beside_never_counted"]


def pair(d, a, b):
    """(delta a - b, lo, hi, verdict) within depth; the table stores each pair once."""
    x = d[(d.kind == "within_depth") & (d.a == a) & (d.b == b)]
    if len(x):
        x = x.iloc[0]
        return x.delta, x.ci_lo, x.ci_hi, x.verdict
    x = d[(d.kind == "within_depth") & (d.a == b) & (d.b == a)]
    if len(x):
        x = x.iloc[0]
        return -x.delta, -x.ci_hi, -x.ci_lo, {"a beats b": "b beats a", "b beats a": "a beats b"}.get(x.verdict, x.verdict)
    return np.nan, np.nan, np.nan, "not testable"


def read_out(part, what, values):
    """values: {scene name: True / False / None (not testable)}, counted scenes only."""
    t = {n: v for n, v in values.items() if v is not None}
    return dict(part=part, statement=what, holds_on=sum(t.values()), testable=len(t),
                verdict="no testable scene" if not t else "holds" if all(t.values()) else "fails",
                fails_on=", ".join(n for n, v in t.items() if not v), not_testable=", ".join(n for n, v in values.items() if v is None))


def main():
    auc, pairs, pred, scenes, comp = [], [], [], [], []
    for part in C["parts"]:
        p1 = {s: {} for s in READ["P1_signals"]}
        p2 = {tuple(p): {} for p in READ["P2_pairs"]}
        for n in names(part):
            f = f"{PV}/{n}_auc.csv"
            sp = f"{OUT}/{n}_status.json"
            st = json.load(open(sp)) if os.path.exists(sp) else {"laser_label": "not analysed"}
            if not os.path.exists(f):
                scenes.append(dict(part=part, name=n, laser_label="NOT ANALYSED")); continue
            a, d = pd.read_csv(f), pd.read_csv(f"{PV}/{n}_delta.csv")
            x = a[a.label == LABEL].set_index("signal")
            h = st.get("heldout_30000") or json.load(open(f"{find(n)[2]}/manifest.json")).get("heldout") or {}
            h = {k.lower(): v for k, v in h.items()}
            scenes.append(dict(part=part, name=n, laser_label=st["laser_label"], n_gaussians=st.get("n_gaussians"), n_images=st.get("n_images"),
                               tau_scan_m=st.get("tau_scan_m"), frame_check_median_m=st.get("frame_check_median_m"),
                               principal_point_offset_px=st.get("principal_point_offset_px"),
                               n_pos=int(x.n_pos.iloc[0]) if len(x) else np.nan, n_neg=int(x.n_neg.iloc[0]) if len(x) else np.nan,
                               strata_used=int(x.strata_used.iloc[0]) if len(x) else np.nan, psnr=h.get("psnr"), ssim=h.get("ssim"), lpips=h.get("lpips")))
            auc.append(a.assign(part=part, name=n))
            if not len(x):
                continue
            count = n not in ASIDE
            for s in p1:
                w = x.auc_within_depth[s]
                if count:
                    p1[s][n] = None if not np.isfinite(w) else bool(w > 0.5)
            for q in p2:
                dl, lo, hi, v = pair(d[d.label == LABEL], *q)
                pairs.append(dict(part=part, name=n, a=q[0], b=q[1], delta=dl, ci_lo=lo, ci_hi=hi, verdict=v, counted=count))
                if count:
                    p2[q][n] = None if v == "not testable" else v == "a beats b"
            ref = find(n)[1] if part != "eth3d" else None
            ref = "Truck_run1" if ref == "Truck" else ref
            if ref:
                r = pd.read_csv(f"{PV}/{ref}_auc.csv")
                r = r[r.label == LABEL].set_index("signal")
                for s in x.index:
                    if not str(x.role[s]).startswith("control"):
                        comp.append(dict(part=part, name=n, reference=ref, signal=s, auc_reference=r.auc_within_depth[s], auc=x.auc_within_depth[s],
                                         change=x.auc_within_depth[s] - r.auc_within_depth[s],
                                         same_side=bool((x.auc_within_depth[s] > .5) == (r.auc_within_depth[s] > .5)) if np.isfinite(x.auc_within_depth[s]) else None))
        pred += [read_out(part, f"P1 {s} > 0.5", v) for s, v in p1.items()]
        pred += [read_out(part, f"P2 {a} beats {b}", v) for (a, b), v in p2.items()]
    T = dict(scenes=pd.DataFrame(scenes), auc=pd.concat(auc) if auc else pd.DataFrame(), pairs=pd.DataFrame(pairs),
             predictions=pd.DataFrame(pred), compare_full=pd.DataFrame(comp))
    os.makedirs(OUT, exist_ok=True)
    for k, t in T.items():
        t.to_csv(f"{OUT}/{k}.csv", index=False)
    with pd.option_context("display.width", 260, "display.max_columns", 40, "display.max_rows", 500, "display.max_colwidth", 80, "display.float_format", "{:.3f}".format):
        print("scenes\n" + T["scenes"].to_string(index=False))
        if len(T["auc"]):
            a = T["auc"]; a = a[(a.label == LABEL)]
            print(f"\nwithin-depth AUC against {LABEL}\n" + a.pivot_table(index=["part", "name"], columns="signal", values="auc_within_depth", dropna=False).dropna(how="all").to_string())
            print("\npairs\n" + T["pairs"].to_string(index=False))
            print("\nchange against the full / official model\n" + (T["compare_full"].pivot_table(index=["part", "name"], columns="signal", values="change").to_string() if len(T["compare_full"]) else "none"))
            hi = a[a.suspicious.astype(bool)]
            print("\nAUC above 0.98 (shared-input check before reporting): " + (", ".join(f"{r['name']}/{r.signal}" for _, r in hi.iterrows()) or "none"))
        print("\npredictions (Truck beside, never counted)\n" + T["predictions"].to_string(index=False))
    missing = [s["name"] for s in scenes if s["laser_label"] == "NOT ANALYSED"]
    print(f"\nSUMMARY_DONE {len(scenes) - len(missing)} of {len(scenes)} runs" + (f"; NOT ANALYSED: {', '.join(missing)}" if missing else ""))


if __name__ == "__main__":
    main()
