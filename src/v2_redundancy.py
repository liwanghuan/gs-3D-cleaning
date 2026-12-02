#!/usr/bin/env python3
"""
Protocol v2 redundancy check (as v1 src/redundancy.py): is a cluster feature
just a per-Gaussian feature re-expressed? Spearman rho on a random 500,000
seen Gaussians per scene (seed 0), primary link 1 x spacing:
  union_view_frac ~ view_frac, n_members ~ isolation, n_members ~ view_count,
  detachment ~ dist_to_reference, detachment ~ isolation.
Also lists every stratum with AUC > 0.98 (the shared-input check list).

Usage:
    python src/v2_redundancy.py > out/reports/protocol_v2/redundancy_and_flags.txt
"""

import numpy as np
import pandas as pd
import yaml
from scipy.stats import spearmanr

PAIRS = [("union_view_frac", "view_frac"), ("n_members", "isolation"),
         ("n_members", "view_count"), ("detachment", "dist_to_reference"),
         ("detachment", "isolation")]


def main():
    P = yaml.safe_load(open("configs/protocol_v2.yaml"))
    rows = []
    for s in P["scenes"]:
        cfg = yaml.safe_load(open(f"configs/T1_{s}.yaml"))
        t1 = pd.read_parquet(cfg["out"], columns=["view_count", "view_frac", "isolation",
                                                   "dist_to_reference"])
        v2 = pd.read_parquet(cfg["out"].replace(".parquet", "_v2_link1.parquet"),
                             columns=["union_view_frac", "n_members", "detachment"])
        df = pd.concat([t1, v2], axis=1)
        df = df[df.view_count > 0]
        sm = df.sample(n=min(500_000, len(df)), random_state=0)
        r = {"scene": s, "n_sample": len(sm)}
        for a, b in PAIRS:
            r[f"{a}~{b}"] = spearmanr(sm[a], sm[b]).statistic
        rows.append(r)
    t = pd.DataFrame(rows).set_index("scene")
    print("Spearman rho, seen Gaussians, random 500,000 per scene (seed 0), link 1 x spacing\n")
    with pd.option_context("display.width", 250, "display.max_columns", None,
                           "display.float_format", "{:.3f}".format):
        print(t.T.to_string())

    print("\nStrata with AUC > 0.98 (all links, all labels)\n")
    out = []
    for s in P["scenes"]:
        for m in ("1", "0p5", "2"):
            st = pd.read_csv(f"out/reports/protocol_v2/{s}_strata_link{m}.csv")
            f = st[st.auc > 0.98]
            out.append(f[["scene", "link_mult", "label", "feature", "stratum", "depth_lo",
                           "depth_hi", "N", "n_pos", "auc"]])
    f = pd.concat(out)
    with pd.option_context("display.width", 250, "display.max_rows", None,
                           "display.float_format", "{:.4f}".format):
        print(f.to_string(index=False))


if __name__ == "__main__":
    main()
