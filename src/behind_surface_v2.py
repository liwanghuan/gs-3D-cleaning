#!/usr/bin/env python3
"""
Check A, version 2 (configs/behind_surface_v2.yaml): position of laser positives relative to
the laser surface, counted only in views where the Gaussian's nearest scan point is visible.

Usage:  python src/behind_surface_v2.py
Writes out/reports/laser_v1/behind_surface_v2.csv and prints the table.
"""
import json
import os
import sys

import numpy as np
import pandas as pd
import yaml
from plyfile import PlyData
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from align_reference import apply, crop_mask  # noqa: E402
from behind_surface import CHUNK, LD, project  # noqa: E402  (v1 projection and depth-map settings)
from c_explore import groups  # noqa: E402
from extract_features import load_colmap, select_views  # noqa: E402
from l2_scopes import l2_scopes  # noqa: E402
from paper_evaluate import strata  # noqa: E402

C2 = yaml.safe_load(open("configs/behind_surface_v2.yaml"))
C1 = yaml.safe_load(open(C2["inherits"]))


def scene_rows(scene):
    t1 = yaml.safe_load(open(f"configs/T1_{scene}.yaml"))
    acfg = yaml.safe_load(open(f"configs/align_{scene}.yaml"))
    df = pd.read_parquet(t1["out"], columns=["gaussian_id", "x", "y", "z", "view_count", "view_frac"])
    ex = pd.read_parquet(t1["out"].replace(".parquet", "_extra.parquet"), columns=["gaussian_id", "mean_depth"])
    assert np.array_equal(ex.gaussian_id.to_numpy(), df.gaussian_id.to_numpy())
    lab, tau, scopes = l2_scopes(scene, df.gaussian_id.to_numpy(), df.view_count.to_numpy() > 0)
    m = scopes[C1["scope"]]
    d = pd.DataFrame({"view_frac": df.view_frac.to_numpy()[m],
                      "lab": lab.unsupported_scan.to_numpy()[m].astype(int)})
    d["stratum"], _ = strata(ex.mean_depth.to_numpy()[m], C1["strata"]["n"])
    grp = groups(d)
    G = df[["x", "y", "z"]].to_numpy(np.float64)[m]

    T = np.loadtxt(acfg["out_matrix"])
    Minv = np.linalg.inv(T[:3, :3])
    scale = float(np.cbrt(abs(np.linalg.det(T[:3, :3]))))
    margin = tau / scale
    v = PlyData.read(acfg["tnt_gt"], mmap=True)["vertex"]
    n_scan = len(v)
    L = np.empty((n_scan, 3), np.float32)       # whole scan, model frame (depth maps, as v1)
    keep = np.zeros(n_scan, bool)               # cropped scan (nearest point, as the label)
    crop = json.load(open(acfg["tnt_crop"]))
    for a in range(0, n_scan, CHUNK):
        b = min(a + CHUNK, n_scan)
        S = np.stack([v["x"][a:b], v["y"][a:b], v["z"][a:b]], 1).astype(np.float64)
        keep[a:b] = crop_mask(S, crop)
        L[a:b] = (S - T[:3, 3]) @ Minv.T
    cidx = np.nonzero(keep)[0]
    Sc = np.stack([np.asarray(v["x"])[cidx], np.asarray(v["y"])[cidx], np.asarray(v["z"])[cidx]], 1).astype(np.float64)
    del v
    dist, j = cKDTree(Sc).query(apply(T, G), k=1, workers=-1)
    del Sc
    assert np.allclose(dist, lab.dist_to_scan_m.to_numpy()[m], atol=1e-6), "nearest point does not reproduce the label"
    Pn = L[cidx[j]].astype(np.float64)          # nearest scan point of each Gaussian, model frame
    print(f"[{scene}] scope N = {len(G):,}; scan {n_scan:,} points ({len(cidx):,} in crop); "
          f"tau_scan {tau} m = {margin:.4g} model units; nearest-point check PASS")

    cams = select_views(load_colmap(t1["colmap"], t1["projection"]["train_max_width"], t1["eval_holdout"],
                                    t1["projection"].get("train_height"))[0], t1["max_views"])
    assert len(cams) == t1["max_views"]
    f = LD["resolution_factor"]
    n_val, n_hole, n_beh, n_front, n_at = (np.zeros(len(G), np.int32) for _ in range(5))
    for cam in cams:
        depth = None
        for a in range(0, len(L), CHUNK):
            pix, z, ok, npx = project(cam, L[a:a + CHUNK].astype(np.float64), f)
            if depth is None:
                depth = np.full(npx, np.inf, np.float64)
            np.minimum.at(depth, pix[ok], z[ok])
        gp, gz, gok = project(cam, G, f)[:3]
        pp, pz, pok = project(cam, Pn, f)[:3]
        vis = np.zeros(len(G), bool)
        vis[pok] = pz[pok] <= depth[pp[pok]] + margin
        val = gok & vis
        ld = np.full(len(G), np.nan)
        ld[val] = depth[gp[val]]
        has = val & np.isfinite(ld)
        n_val += val
        n_hole += val & ~np.isfinite(ld)
        n_beh += has & (gz > ld + margin)
        n_front += has & (gz < ld - margin)
        n_at += has & (np.abs(gz - ld) <= margin)
    st = dict(behind_majority=n_beh > 0.5 * n_val, in_front_majority=n_front > 0.5 * n_val,
              at_surface_majority=n_at > 0.5 * n_val, hole_majority=n_hole > 0.5 * n_val)
    rows = []
    for g, sel in grp.items():
        w = sel & (n_val > 0)
        r = dict(scene=scene, group=g, n=int(sel.sum()), n_with_valid_view=int(w.sum()),
                 share_no_valid_view=float(np.mean(n_val[sel] == 0)) if sel.any() else np.nan,
                 median_valid_views=float(np.median(n_val[w])) if w.any() else np.nan)
        for k, s in st.items():                 # shares among Gaussians with >= 1 valid view
            r[f"share_{k}"] = float(s[w].mean()) if w.any() else np.nan
        rows.append(r)
    neg = next(r for r in rows if r["group"] == "negatives")
    ok = neg["share_at_surface_majority"] > 0.5
    for r in rows:
        r["method_control"] = "pass" if ok else "control failed, not interpreted"
    return rows


def main():
    out = pd.DataFrame([r for s in C1["scenes"] for r in scene_rows(s)])
    os.makedirs(os.path.dirname(C2["out"]), exist_ok=True)
    out.to_csv(C2["out"], index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 20, "display.float_format", "{:.3f}".format):
        print(out.to_string(index=False))
    print(f"\nwrote {C2['out']}")


if __name__ == "__main__":
    main()
