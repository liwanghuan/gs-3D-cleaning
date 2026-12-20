#!/usr/bin/env python3
"""
Finding B of configs/laser_scenes_v1.yaml: precision and recall of L1 (COLMAP distance)
against L2 (laser) inside the official crop, with counts, per scene. Descriptive.
Recomputed from the parquets; must equal the counts printed by src/scan_label.py.

Usage:  python src/finding_B.py
Writes out/reports/laser_v1/finding_B.csv.
"""
import os, sys
import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l2_scopes import l2_config  # noqa: E402

L = yaml.safe_load(open("configs/laser_scenes_v1.yaml"))
rows = []
for s in ["truck"] + L["scenes"]["order"]:
    t1 = yaml.safe_load(open(f"configs/T1_{s}.yaml"))
    l2c = l2_config(s)
    f = pd.read_parquet(t1["out"], columns=["gaussian_id", "unsupported", "view_count"])
    lab = pd.read_parquet(l2c["out"])
    assert np.array_equal(f.gaussian_id.to_numpy(), lab.gaussian_id.to_numpy())
    m = lab.in_crop.to_numpy()
    a, b = f.unsupported.to_numpy()[m].astype(int), lab.unsupported_scan.to_numpy()[m].astype(int)
    tp, fp, fn, tn = [int(((a == i) & (b == j)).sum()) for i, j in ((1, 1), (1, 0), (0, 1), (0, 0))]
    rows.append(dict(scene=s, role="generating scene (earlier result)" if s == "truck" else "new laser scene",
                     tau_scan_m=l2c["tau_scan_m"], n_in_crop=int(m.sum()), share_of_model_in_crop=float(m.mean()),
                     L1_pos=tp + fp, L2_pos=tp + fn, both=tp, L1_only=fp, L2_only=fn, neither=tn,
                     precision_L1_vs_L2=tp / (tp + fp), recall_L1_vs_L2=tp / (tp + fn), agreement=(tp + tn) / m.sum()))
o = pd.DataFrame(rows)
o.to_csv("out/reports/laser_v1/finding_B.csv", index=False)
with pd.option_context("display.width", 250, "display.max_columns", 20, "display.float_format", "{:.4f}".format):
    print(o.to_string(index=False))
