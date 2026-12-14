#!/usr/bin/env python3
"""
Paper protocol v1 `sensitivity.evidence_views` (truck): recompute the
view-dependent signals with ALL training views instead of the 40 evidence
views, and re-score them at the frozen setting.

View-dependent signals: view_frac, contrib_ratio (same code as T1,
extract_features.evidential_features_cpu), max_parallax_deg (largest angle
between rays to two seeing cameras; 0 if seen by < 2) and refine_view_weight.

Held fixed (configs/paper_v1.yaml `changes`, 2026-12-14): the evaluation scope
(seen by >= 1 of the 40 views) and the depth strata (mean_depth over the 40
views), so that only the signal changes between the two cells.

Checks: (a) the 40-view cell is recomputed by this script's own code and must
reproduce the stored signals (view_frac/contrib_ratio exactly, max_parallax
within 1e-3 deg) and the main-table AUCs; (b) per-view visibility counts must
equal the view_count of the all-view T1 run.

Memory: visibility is held per Gaussian chunk ([n_views, chunk] bool), never
[n_views, N] (AGENTS.md §7).

Writes out/features/truck_evidence_all.parquet and
out/reports/paper_v1/truck_sens_evidence_views.csv.

Usage: python src/paper_evidence_views.py --config configs/T1_truck.yaml
"""
import argparse
import os
import sys
import time

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_features import (load_gaussians, covariance_3d, evidential_features_cpu,  # noqa: E402
                              load_colmap, select_views)
from paper_baselines import refine_view_weight  # noqa: E402
from paper_sensitivity import aucs  # noqa: E402

PAPER = "configs/paper_v1.yaml"
SIGNALS = ["view_frac", "contrib_ratio", "max_parallax_deg", "refine_view_weight"]


def cam_center(cam):
    return -cam["R"].T @ cam["t"]


def max_parallax(g, cov3d, cams, proj, chunk=200_000, sub=1_000):
    """Exact max pairwise angle between unit rays to seeing cameras, per Gaussian."""
    N = len(g["xyz"])
    xyz = g["xyz"].astype(np.float64)
    C = np.stack([cam_center(c) for c in cams]).astype(np.float64)
    ones_op = np.ones(N, np.float32)
    out = np.zeros(N)
    count = np.zeros(N, np.int32)
    for a in range(0, N, chunk):
        b = min(a + chunk, N)
        gs = dict(xyz=g["xyz"][a:b], opacity=ones_op[a:b], scales=g["scales"][a:b],
                  quats=g["quats"][a:b])
        vis = np.stack([evidential_features_cpu(gs, cov3d[a:b], [c], proj).view_count.to_numpy() > 0
                        for c in cams])                      # [V, chunk]
        count[a:b] = vis.sum(0)
        for s in range(0, b - a, sub):
            e = min(s + sub, b - a)
            p = xyz[a + s:a + e]
            d = (C[None, :, :] - p[:, None, :]).astype(np.float32)        # [n, V, 3]
            d /= np.linalg.norm(d, axis=2, keepdims=True) + 1e-12
            G = np.einsum("nvk,nwk->nvw", d, d)                             # cosines
            m = vis[:, s:e].T                                               # [n, V]
            both = m[:, :, None] & m[:, None, :]
            G = np.where(both, G, np.float32(1.0))
            out[a + s:a + e] = np.degrees(np.arccos(np.clip(G.min(axis=(1, 2)), -1.0, 1.0)))
        print(f"    parallax {b:,}/{N:,}", flush=True)
    out[count < 2] = 0.0
    return out, count


def signals_for(g, cov3d, cams, proj, near):
    t0 = time.time()
    ev = evidential_features_cpu(g, cov3d, cams, proj)
    par, cnt = max_parallax(g, cov3d, cams, proj)
    assert np.array_equal(cnt, ev.view_count.to_numpy()), "visibility differs from view_count"
    rw = refine_view_weight(g["xyz"], g["opacity"], cams, near)
    print(f"  {len(cams)} views: {time.time() - t0:.0f} s")
    return pd.DataFrame({"view_count": ev.view_count.to_numpy(), "view_frac": ev.view_frac.to_numpy(),
                         "contrib_ratio": ev.contrib_ratio.to_numpy(), "max_parallax_deg": par,
                         "refine_view_weight": rw})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config))
    P = yaml.safe_load(open(PAPER))
    assert cfg["scene"] in P["sensitivity"]["evidence_views"]["scenes"]
    proj, E = cfg["projection"], P["evaluation"]
    sig = {k: v for k, v in __import__("paper_evaluate").signal_table(P).items() if k in SIGNALS}

    g = load_gaussians(cfg["ply"])
    cov3d = covariance_3d(g)
    cams_all, _ = load_colmap(cfg["colmap"], proj["train_max_width"], cfg["eval_holdout"],
                              proj.get("train_height"))
    cams40 = select_views(cams_all, cfg["max_views"])
    print(f"[{cfg['scene']}] {len(g['xyz']):,} Gaussians; {len(cams40)} vs {len(cams_all)} training views")

    # stored 40-view signals (frozen cell)
    t1 = pd.read_parquet(cfg["out"])
    ex = pd.read_parquet(cfg["out"].replace(".parquet", "_extra.parquet"))
    bl = pd.read_parquet(cfg["out"].replace(".parquet", "_paper_baselines.parquet"))
    stored = pd.DataFrame({"view_frac": t1.view_frac, "contrib_ratio": t1.contrib_ratio,
                           "max_parallax_deg": ex.max_parallax_deg,
                           "refine_view_weight": bl.refine_view_weight})

    # (a) recompute the 40-view cell with this script's code
    s40 = signals_for(g, cov3d, cams40, proj, proj["near_plane"])
    for f in ("view_frac", "contrib_ratio", "refine_view_weight"):
        same = np.array_equal(s40[f].to_numpy(), stored[f].to_numpy())
        print(f"  40-view {f} identical to stored: {same}")
        if not same:
            sys.exit(f"STOP: 40-view {f} does not reproduce")
    dp = np.abs(s40.max_parallax_deg.to_numpy() - stored.max_parallax_deg.to_numpy()).max()
    print(f"  40-view max_parallax_deg max |diff| vs stored = {dp:.2e} deg")
    if dp > 1e-3:
        sys.exit("STOP: 40-view max_parallax_deg does not reproduce")

    sall = signals_for(g, cov3d, cams_all, proj, proj["near_plane"])
    sall.insert(0, "gaussian_id", np.arange(len(sall)))
    sall.to_parquet(cfg["out"].replace(".parquet", "_evidence_all.parquet"), index=False)

    # scope and strata fixed from the 40-view run
    base = pd.DataFrame({"mean_depth": ex.mean_depth, "unsupported": t1.unsupported})
    seen = t1.view_count.to_numpy() > 0
    print(f"  scope: {int(seen.sum()):,} seen by >= 1 of 40; of these seen by >= 1 of all: "
          f"{int((sall.view_count.to_numpy()[seen] > 0).sum()):,}; outside scope but seen by all-view: "
          f"{int(((~seen) & (sall.view_count.to_numpy() > 0)).sum()):,}")
    main_tab = pd.read_csv(f"out/reports/paper_v1/{cfg['scene']}_auc.csv").set_index(["label", "signal"])

    scopes = [("L1", seen, t1.unsupported.to_numpy().astype(int), E["strata_L1"])]
    from layer_split import layer_wire_rest
    lab = pd.read_parquet(yaml.safe_load(open("configs/L2_scan_label.yaml"))["out"])
    wire_idx, _ = layer_wire_rest("configs/layer_split.yaml")
    wire = np.zeros(len(t1), bool); wire[wire_idx] = True
    y2 = lab.unsupported_scan.to_numpy(dtype=float, na_value=np.nan)
    for name, excl in (("L2_raw", False), ("L2_wire_excluded", True)):
        sc = lab.in_crop.to_numpy() & seen & (~wire if excl else True)
        scopes.append((name, sc, y2.astype(float), E["strata_L2"]))

    rows = []
    for name, sc, y, S in scopes:
        yy = y[sc].astype(int)
        for cell, sigdf in (("40", stored), ("all", sall)):
            d = pd.concat([base, sigdf[SIGNALS]], axis=1)[sc].reset_index(drop=True)
            res = aucs(d, yy, sig, S["n"], S["min_per_class"], name.startswith("L2"))
            for f, (p, w, u) in res.items():
                if cell == "40":
                    ref = main_tab.loc[(name, f)]
                    if abs(p - ref.auc_pooled) > 1e-12 or abs(w - ref.auc_within_depth) > 1e-12:
                        sys.exit(f"STOP: 40-view cell does not reproduce main table: {name} {f}")
                rows.append(dict(scene=cfg["scene"], label=name, views=cell, signal=f, auc_pooled=p,
                                 auc_within_depth=w, strata_used=u, n=len(yy), n_pos=int(yy.sum())))
        print(f"  {name}: 40-view cell reproduces the main table")
    t = pd.DataFrame(rows)
    t.to_csv(f"out/reports/paper_v1/{cfg['scene']}_sens_evidence_views.csv", index=False)
    with pd.option_context("display.width", 200, "display.float_format", "{:.4f}".format):
        print(t.pivot_table(index=["label", "signal"], columns="views",
                            values=["auc_pooled", "auc_within_depth"]).to_string())
    print(f"wrote out/reports/paper_v1/{cfg['scene']}_sens_evidence_views.csv")


if __name__ == "__main__":
    main()
