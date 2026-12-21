#!/usr/bin/env python3
"""
Check A of configs/behind_surface_v1.yaml: where do laser positives lie relative to the
scanned surface along the training cameras' lines of sight? Descriptive only.

Usage:  python src/behind_surface.py
Writes out/reports/laser_v1/behind_surface.csv and prints the table.
"""
import os
import sys

import numpy as np
import pandas as pd
import yaml
from plyfile import PlyData

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from c_explore import groups  # noqa: E402  (well-observed split of c_explore_v1, unchanged)
from extract_features import load_colmap, select_views  # noqa: E402
from l2_scopes import l2_scopes  # noqa: E402
from paper_evaluate import strata  # noqa: E402

C = yaml.safe_load(open("configs/behind_surface_v1.yaml"))
LD = C["laser_depth_map"]
CHUNK = 5_000_000            # memory only; no effect on the result


def project(cam, P, f):
    """Pixel (at resolution factor f), depth and validity of points P (model frame)."""
    q = P @ cam["R"].T + cam["t"]
    z = q[:, 2]
    W, H = int(round(cam["width"] * f)), int(round(cam["height"] * f))
    with np.errstate(divide="ignore", invalid="ignore"):
        u = np.floor((cam["fx"] * q[:, 0] / z + cam["cx"]) * f).astype(np.int64)
        v = np.floor((cam["fy"] * q[:, 1] / z + cam["cy"]) * f).astype(np.int64)
    ok = (z > LD["near_plane"]) & (u >= 0) & (u < W) & (v >= 0) & (v < H)
    return v * W + u, z, ok, W * H


def scene_rows(scene):
    t1 = yaml.safe_load(open(f"configs/T1_{scene}.yaml"))
    acfg = yaml.safe_load(open(f"configs/align_{scene}.yaml"))
    df = pd.read_parquet(t1["out"], columns=["gaussian_id", "x", "y", "z", "view_count", "view_frac"])
    ex = pd.read_parquet(t1["out"].replace(".parquet", "_extra.parquet"), columns=["gaussian_id", "mean_depth"])
    assert np.array_equal(ex.gaussian_id.to_numpy(), df.gaussian_id.to_numpy())
    lab, tau, scopes = l2_scopes(scene, df.gaussian_id.to_numpy(), df.view_count.to_numpy() > 0)
    m = scopes[C["scope"]]
    d = pd.DataFrame({"view_frac": df.view_frac.to_numpy()[m],
                      "lab": lab.unsupported_scan.to_numpy()[m].astype(int)})
    d["stratum"], _ = strata(ex.mean_depth.to_numpy()[m], C["strata"]["n"])
    grp = groups(d)
    G = df[["x", "y", "z"]].to_numpy(np.float64)[m]

    # laser scan -> model frame (inverse of the similarity model -> scan)
    T = np.loadtxt(acfg["out_matrix"])
    v = PlyData.read(acfg["tnt_gt"], mmap=True)["vertex"]
    Minv = np.linalg.inv(T[:3, :3])
    L = np.empty((len(v), 3), np.float32)
    for a in range(0, len(v), CHUNK):                    # chunked: Courthouse has 59 M points
        b = min(a + CHUNK, len(v))
        S = np.stack([v["x"][a:b], v["y"][a:b], v["z"][a:b]], 1).astype(np.float64)
        L[a:b] = (S - T[:3, 3]) @ Minv.T
    del v
    scale = float(np.cbrt(abs(np.linalg.det(T[:3, :3]))))
    margin = tau / scale
    print(f"[{scene}] scope N = {len(G):,}; laser points {len(L):,}; tau_scan {tau} m = {margin:.4g} model units")

    cams = select_views(load_colmap(t1["colmap"], t1["projection"]["train_max_width"], t1["eval_holdout"],
                                    t1["projection"].get("train_height"))[0], t1["max_views"])
    assert len(cams) == t1["max_views"]
    n_in = np.zeros(len(G), np.int32)
    n_hole, n_beh, n_front, n_at = (np.zeros(len(G), np.int32) for _ in range(4))
    f = LD["resolution_factor"]
    for cam in cams:
        depth = None
        for a in range(0, len(L), CHUNK):
            pix, z, ok, npx = project(cam, L[a:a + CHUNK].astype(np.float64), f)
            if depth is None:
                depth = np.full(npx, np.inf, np.float64)
            np.minimum.at(depth, pix[ok], z[ok])
        gp, gz, gok = project(cam, G, f)[:3]
        n_in += gok
        ld = np.full(len(G), np.nan)
        ld[gok] = depth[gp[gok]]
        hole = gok & ~np.isfinite(ld)
        has = gok & np.isfinite(ld)
        n_hole += hole
        n_beh += has & (gz > ld + margin)
        n_front += has & (gz < ld - margin)
        n_at += has & (np.abs(gz - ld) <= margin)
    n_has = n_in - n_hole
    st = dict(hole_majority=n_hole > 0.5 * n_in,
              behind_majority=(n_has > 0) & (n_beh > 0.5 * n_has),
              in_front_majority=(n_has > 0) & (n_front > 0.5 * n_has),
              at_surface_majority=(n_has > 0) & (n_at > 0.5 * n_has),
              no_laser_depth_in_any_view=n_has == 0)
    rows = []
    for g, sel in grp.items():
        r = dict(scene=scene, group=g, n=int(sel.sum()), tau_scan_m=tau,
                 n_not_inside_any_view=int((sel & (n_in == 0)).sum()))
        for k, s in st.items():
            r[f"share_{k}"] = float(s[sel].mean()) if sel.any() else np.nan
        w = sel & (n_has > 0)
        r["median_behind_fraction"] = float(np.median(n_beh[w] / n_has[w])) if w.any() else np.nan
        rows.append(r)
    return rows


def main():
    out = pd.DataFrame([r for s in C["scenes"] for r in scene_rows(s)])
    os.makedirs(os.path.dirname(C["out"]), exist_ok=True)
    out.to_csv(C["out"], index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 20, "display.float_format", "{:.3f}".format):
        print(out.to_string(index=False))
    print(f"\nwrote {C['out']}")


if __name__ == "__main__":
    main()
