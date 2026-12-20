#!/usr/bin/env python3
"""
Main line A of configs/laser_scenes_v1.yaml: every paper_v1 signal against L2 (and L1),
per laser scene, with the stability rule of paper_v1 (same side of 0.5 on every scene
with that label; within-depth AUC as in A3; controls excluded). No new computation:
reads out/reports/paper_v1/<scene>_auc.csv written by src/paper_evaluate.py.

Usage:  python src/main_line_A.py
Writes out/reports/laser_v1/main_line_A.csv.
"""
import sys

import numpy as np
import pandas as pd
import yaml

L = yaml.safe_load(open("configs/laser_scenes_v1.yaml"))
P = yaml.safe_load(open("configs/paper_v1.yaml"))
SCENES = L["scenes"]["order"]
SUS = P["evaluation"]["suspicious_auc"]


def main():
    t = pd.concat([pd.read_csv(f"out/reports/paper_v1/{s}_auc.csv") for s in SCENES], ignore_index=True)
    out = []
    for label in ("L2_raw", "L1"):
        x = t[t.label == label]
        for sig, g in x.groupby("signal", sort=False):
            g = g.set_index("scene").reindex(SCENES)
            role = g.role.dropna().iloc[0]
            w = g.auc_within_depth.to_numpy(float)
            r = dict(label=label, signal=sig, role=role)
            for s in SCENES:
                r[s] = g.auc_within_depth[s]
                r[f"{s}_pooled"] = g.auc_pooled[s]
                r[f"{s}_ci"] = f"[{g.within_ci_lo[s]:.3f}, {g.within_ci_hi[s]:.3f}]"
                r[f"{s}_n"] = f"{int(g.n_pos[s]):,} / {int(g.n_neg[s]):,}"
            if role.startswith("control") or not np.isfinite(w).all():
                r["stability"] = "control (not judged)" if role.startswith("control") else "no within-depth AUC"
            elif (w > 0.5).all():
                r["stability"] = "stable above 0.5"
            elif (w < 0.5).all():
                r["stability"] = "stable below 0.5 (opposite of frozen direction)"
            else:
                r["stability"] = "not stable"
            r["min"], r["max"] = (np.nanmin(w), np.nanmax(w)) if np.isfinite(w).any() else (np.nan, np.nan)
            r["above_0.98"] = ", ".join(s for s in SCENES if g.auc_within_depth[s] > SUS or g.auc_pooled[s] > SUS)
            out.append(r)
    o = pd.DataFrame(out)
    o.to_csv("out/reports/laser_v1/main_line_A.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.float_format", "{:.3f}".format):
        for label in ("L2_raw", "L1"):
            q = o[o.label == label]
            print(f"\n{label}: within-depth AUC per scene (artefact direction of paper_v1)")
            print(q[["signal", "role"] + SCENES + ["stability", f"above_0.98"]].to_string(index=False))
        print("\nn_pos / n_neg (L2_raw):", {s: o[(o.label == "L2_raw")].iloc[0][f"{s}_n"] for s in SCENES})
        print("n_pos / n_neg (L1):", {s: o[(o.label == "L1")].iloc[0][f"{s}_n"] for s in SCENES})
    print("\nwrote out/reports/laser_v1/main_line_A.csv")


if __name__ == "__main__":
    sys.exit(main())
