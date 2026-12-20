#!/usr/bin/env python3
"""
POST HOC exploration of hypothesis C, configs/c_explore_v1.yaml. Descriptive only.

Usage:  python src/c_explore.py
Writes out/reports/laser_v1/c_explore.csv and overlay figures to out/figures/laser_v1/c_explore/.
"""
import glob
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from plyfile import PlyData  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l2_scopes import l2_scopes  # noqa: E402
from paper_evaluate import strata  # noqa: E402

E = yaml.safe_load(open("configs/c_explore_v1.yaml"))
SH0 = 0.28209479177387814


def load(scene):
    cfg = yaml.safe_load(open(f"configs/T1_{scene}.yaml"))
    df = pd.read_parquet(cfg["out"], columns=["gaussian_id", "x", "y", "z", "view_count", "view_frac", "isolation"])
    ex = pd.read_parquet(cfg["out"].replace(".parquet", "_extra.parquet"), columns=["gaussian_id", "mean_depth"])
    assert np.array_equal(ex.gaussian_id.to_numpy(), df.gaussian_id.to_numpy())
    df["mean_depth"] = ex.mean_depth.to_numpy()
    run = f"data/models_laser/{scene}_run1"
    v = PlyData.read(glob.glob(f"{run}/point_cloud/iteration_*/point_cloud.ply")[-1])["vertex"]
    assert len(v) == len(df) and np.array_equal(df.gaussian_id.to_numpy(), np.arange(len(df)))
    assert np.allclose(np.stack([v["x"], v["y"], v["z"]], 1), df[["x", "y", "z"]].to_numpy(), atol=1e-5)
    rgb = np.clip(0.5 + SH0 * np.stack([v["f_dc_0"], v["f_dc_1"], v["f_dc_2"]], 1), 0, 1)
    lab, tau, scopes = l2_scopes(scene, df.gaussian_id.to_numpy(), df.view_count.to_numpy() > 0)
    m = scopes[E["scope"]]
    d = df[m].reset_index(drop=True)
    d["dist"] = lab.dist_to_scan_m.to_numpy()[m]
    d["lab"] = (d.dist > tau).astype(int)
    assert np.array_equal(d["lab"].to_numpy(), lab.unsupported_scan.to_numpy()[m].astype(int))
    d[["r", "g", "b"]] = rgb[m]
    d["stratum"], _ = strata(d.mean_depth.to_numpy(), E["strata"]["n"])
    return d, tau, run


def groups(d):
    well = np.zeros(len(d), bool)
    for k in range(E["strata"]["n"]):
        s = d.stratum.to_numpy() == k
        med = np.median(d.view_frac.to_numpy()[s & (d["lab"].to_numpy() == 0)])
        well |= s & (d["lab"].to_numpy() == 1) & (d.view_frac.to_numpy() >= med)
    pos = d["lab"].to_numpy() == 1
    return {"well_observed": well, "poorly_observed": pos & ~well, "negatives": ~pos}


def describe(d, tau, sel):
    x = d[sel]
    if len(x) == 0:
        return dict(n=0)
    g, r, b = x.g.to_numpy(), x.r.to_numpy(), x.b.to_numpy()
    bright, span = (r + g + b) / 3, np.max([r, g, b], 0) - np.min([r, g, b], 0)
    return dict(n=len(x), median_dist_over_tau=float(np.median(x.dist) / tau), median_isolation=float(np.median(x.isolation)),
                mean_r=float(r.mean()), mean_g=float(g.mean()), mean_b=float(b.mean()),
                green_share=float(np.mean((g > r + 0.02) & (g > b + 0.02))),
                sky_like_share=float(np.mean((bright > 0.8) & (span < 0.1))))


def near_far(scene):
    s = pd.read_csv(f"out/reports/laser_v1/{scene}_near_far.csv")
    s = s[s.primary & (s.label == E["scope"])].iloc[0]
    st = pd.read_csv(f"out/reports/laser_v1/{scene}_near_far_strata.csv").set_index("stratum")
    return int(s.near), int(s.far), s, st


def overlays(scene, d, grp, run):
    cams = json.load(open(f"{run}/cameras.json"))
    gts = sorted(glob.glob(f"{run}/test/ours_30000/gt/*.png"))
    test = cams[:len(gts)]                                   # Inria writes the test cameras first
    assert all(int(c["img_name"]) % 8 == 1 for c in test), "test cameras are not every 8th by name"
    xyz = d[["x", "y", "z"]].to_numpy(float)
    img0 = plt.imread(gts[0]); H, W = img0.shape[:2]
    def proj(c, P):
        R, C = np.array(c["rotation"]), np.array(c["position"])    # camera-to-world rotation, centre
        q = (P - C) @ R
        f = W / c["width"]
        u = c["fx"] * f * q[:, 0] / q[:, 2] + W / 2
        v = c["fy"] * f * q[:, 1] / q[:, 2] + H / 2
        return u, v, (q[:, 2] > 0) & (u >= 0) & (u < W) & (v >= 0) & (v < H)
    counts = [proj(c, xyz[grp["well_observed"]])[2].sum() for c in test]
    pick = np.argsort(counts, kind="stable")[::-1][:E["E3_overlays"]["views_per_scene"]]
    os.makedirs(E["out_figures"], exist_ok=True)
    rng = np.random.default_rng(0)
    rows = []
    for i in pick:
        c = test[i]
        fig = plt.figure(figsize=(E["E3_overlays"]["figure"]["width_in"], E["E3_overlays"]["figure"]["height_in"]))
        ax = fig.add_axes([0, 0.06, 1, 0.94]); ax.imshow(plt.imread(gts[i])); ax.set_axis_off()
        for name, col in (("poorly_observed", "cyan"), ("well_observed", "red")):
            u, v, ok = proj(c, xyz[grp[name]])
            idx = np.nonzero(ok)[0]
            if len(idx) > E["E3_overlays"]["max_points_per_overlay"]:
                idx = rng.choice(idx, E["E3_overlays"]["max_points_per_overlay"], replace=False)
            ax.scatter(u[idx], v[idx], s=0.6, c=col, linewidths=0, alpha=0.8)
            rows.append(dict(scene=scene, view=c["img_name"], group=name, n_in_image=int(ok.sum())))
        fig.text(0.01, 0.015, f"{scene} held-out view {c['img_name']} - red: well-observed positives, cyan: poorly observed "
                 "positives (no depth test; POST HOC, c_explore_v1)", fontsize=6)
        fig.savefig(f"{E['out_figures']}{scene}_{c['img_name']}.png", dpi=E["E3_overlays"]["figure"]["dpi"])
        plt.close(fig)
    return rows


def main():
    out, ov = [], []
    for scene in E["scenes"]:
        d, tau, run = load(scene)
        near, far, s, st = near_far(scene)
        ti = st.auc_isolation[near] - st.auc_isolation[far]
        tv = st.auc_view_frac[near] - st.auc_view_frac[far]
        assert abs((ti - tv) - s.C) < 1e-9
        out.append(dict(scene=scene, part="E1", where=f"near {near} / far {far}", C=s.C, iso_term=ti, minus_vf_term=-tv))
        grp = groups(d)
        npos = int(d["lab"].sum())
        for where, sel in (("pooled", np.ones(len(d), bool)), (f"near stratum {near}", d.stratum.to_numpy() == near - 1),
                           (f"far stratum {far}", d.stratum.to_numpy() == far - 1)):
            p = (d["lab"].to_numpy() == 1) & sel
            for g, m in grp.items():
                out.append(dict(scene=scene, part="E2", where=where, group=g, tau_scan_m=tau,
                                share_of_positives=float((m & sel).sum() / p.sum()) if g != "negatives" and p.any() else np.nan,
                                **describe(d, tau, m & sel)))
        ov += overlays(scene, d, grp, run)
        print(f"{scene}: done ({npos:,} positives)")
    o = pd.DataFrame(out)
    o.to_csv(E["out_csv"], index=False)
    pd.DataFrame(ov).to_csv(E["out_csv"].replace(".csv", "_overlays.csv"), index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 20, "display.max_rows", 500,
                           "display.float_format", "{:.3f}".format):
        print("\nE1: C = iso_term + minus_vf_term")
        print(o[o.part == "E1"][["scene", "where", "C", "iso_term", "minus_vf_term"]].to_string(index=False))
        print("\nE2: positives split by observation (view_frac vs median of negatives in the same stratum)")
        print(o[o.part == "E2"][["scene", "where", "group", "n", "share_of_positives", "median_dist_over_tau", "median_isolation",
                                 "mean_r", "mean_g", "mean_b", "green_share", "sky_like_share"]].to_string(index=False))
        print("\nE3 overlays")
        print(pd.DataFrame(ov).to_string(index=False))


if __name__ == "__main__":
    main()
