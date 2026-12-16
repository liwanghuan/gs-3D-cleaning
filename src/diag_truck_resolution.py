#!/usr/bin/env python3
"""
Diagnostic (2026-12-16), not a protocol run: how much do truck's view-dependent
signals change if the cameras are scaled to the photographs?

protocol_v1 `changes` states "Truck is unaffected (COLMAP size == image size)".
That is wrong: the 251 published photographs are 979 x 546, the COLMAP camera is
1957 x 1091, and cfg_args says resolution=1, i.e. the photograph's own size.

Same 40 views, same code, same frozen scope and depth strata as the main table
(as in paper_evidence_views.py); only the camera size changes. Nothing stored is
overwritten. Writes out/reports/paper_v1/truck_diag_resolution.csv.

Usage: python src/diag_truck_resolution.py
"""
import glob
import os
import sys

import numpy as np
import pandas as pd
import yaml
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_features import covariance_3d, load_colmap, load_gaussians, select_views  # noqa: E402
from layer_split import layer_wire_rest  # noqa: E402
from paper_evaluate import signal_table  # noqa: E402
from paper_evidence_views import SIGNALS, signals_for  # noqa: E402
from paper_sensitivity import aucs  # noqa: E402

cfg = yaml.safe_load(open("configs/T1_truck.yaml"))
P = yaml.safe_load(open("configs/paper_v1.yaml"))
proj, E = cfg["projection"], P["evaluation"]
sig = {k: v for k, v in signal_table(P).items() if k in SIGNALS}
sizes = {Image.open(f).size for f in glob.glob("data/tandt/truck/images/*.jpg")}
assert len(sizes) == 1, sizes
(W, H), = sizes

g = load_gaussians(cfg["ply"])
cov3d = covariance_3d(g)
runs = {}
for name, (w, h) in {"stored": (0, None), "photo": (W, H)}.items():
    cams = select_views(load_colmap(cfg["colmap"], w, cfg["eval_holdout"], h)[0], cfg["max_views"])
    print(f"{name}: {cams[0]['width']} x {cams[0]['height']}, fx {cams[0]['fx']:.2f}, {len(cams)} views", flush=True)
    runs[name] = signals_for(g, cov3d, cams, proj, proj["near_plane"])

OLD = "out/features/truck_1957x1091/truck"          # features as stored before the correction
t1 = pd.read_parquet(OLD + ".parquet")
ex = pd.read_parquet(OLD + "_extra.parquet")
for f in ("view_frac", "contrib_ratio"):
    if not np.array_equal(runs["stored"][f].to_numpy(), t1[f].to_numpy()):
        sys.exit(f"STOP: stored {f} does not reproduce")
print("stored view_frac and contrib_ratio reproduce exactly")

a, b = runs["stored"], runs["photo"]
seen = t1.view_count.to_numpy() > 0
print(f"N = {len(a):,}; seen by >= 1 view: {seen.sum():,} -> {(b.view_count > 0).sum():,}")
print(f"view_count changes for {(a.view_count != b.view_count).sum():,} Gaussians, by more than 1 view for {(abs(a.view_count - b.view_count) > 1).sum():,}")
for f in SIGNALS:
    print(f"  {f}: Spearman {a[f][seen].corr(b[f][seen], method='spearman'):.6f}, median |change| {(a[f] - b[f])[seen].abs().median():.3g}")

wire = np.zeros(len(t1), bool); wire[layer_wire_rest("configs/layer_split.yaml")[0]] = True
lab = pd.read_parquet(yaml.safe_load(open("configs/L2_scan_label.yaml"))["out"])
y2 = lab.unsupported_scan.to_numpy(dtype=float, na_value=np.nan)
crop = lab.in_crop.to_numpy() & seen
base = pd.DataFrame({"mean_depth": ex.mean_depth, "unsupported": t1.unsupported})
rows = []
for label, sc, y, S in [("L1", seen, t1.unsupported.to_numpy().astype(float), E["strata_L1"]),
                        ("L2_raw", crop, y2, E["strata_L2"]), ("L2_wire_excluded", crop & ~wire, y2, E["strata_L2"])]:
    yy = y[sc].astype(int)
    for name, r in runs.items():
        d = pd.concat([base, r[SIGNALS]], axis=1)[sc].reset_index(drop=True)
        for f, (p, w, u) in aucs(d, yy, sig, S["n"], S["min_per_class"], label.startswith("L2")).items():
            rows.append(dict(label=label, signal=f, cameras=name, auc_pooled=p, auc_within_depth=w, strata_used=u, n=len(yy), n_pos=int(yy.sum())))
t = pd.DataFrame(rows)
t.to_csv("out/reports/paper_v1/truck_diag_resolution.csv", index=False)
v = t.pivot_table(index=["label", "signal"], columns="cameras", values="auc_within_depth")[["stored", "photo"]]
v["change"] = v.photo - v.stored
print("within-depth AUC\n" + v.to_string(float_format="{:.4f}".format))
