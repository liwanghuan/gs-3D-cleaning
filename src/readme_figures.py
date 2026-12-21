#!/usr/bin/env python3
"""
The two figures of README.md, drawn from existing results only (no new computation).

  out/figures/readme/1_truck_labels.png      where the laser label and the SfM label put their
                                             positives on truck (published model, official crop)
  out/figures/readme/2_laser_benchmark.png   within-depth AUC of every signal against the laser
                                             label on the five laser scenes (main line A)

Inputs: out/features/truck.parquet and truck_L2_label.parquet (gitignored, from
src/run_scene.sh truck and the L2 label), configs/align_truck.yaml (alignment matrix),
out/reports/paper_v1/<scene>_auc.csv and out/reports/laser_v1/main_line_A.csv (committed).

Usage: python src/readme_figures.py
"""
import os

import matplotlib
import numpy as np
import pandas as pd
import yaml

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = "out/figures/readme"
SIZE, DPI = (7.4, 4.3), 200                       # AGENTS.md §3
BLUE, ORANGE, GREY, INK, MUTED, GRID = "#257de0", "#f47230", "#c9c9c9", "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": MUTED,
                     "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK,
                     "axes.linewidth": .6})
SCENES = ["Barn", "Caterpillar", "Courthouse", "Ignatius", "Meetingroom"]
NAMES = {"isolation": "Isolation (k = 8)", "tidi_isolation_k16": "Isolation (k = 16, TIDI-GS)", "volume": "Volume",
         "view_frac": "View fraction", "max_parallax_deg": "Max. parallax", "scale_max": "Largest scale",
         "opacity": "Opacity", "anisotropy": "Anisotropy", "contrib_ratio": "Footprint max/mean ratio",
         "splataudit_confidence": "SplatAudit confidence*", "refine_view_weight": "REFINE view weight*"}


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    fig.savefig(f"{OUT}/{name}.png", dpi=DPI)
    plt.close(fig)
    print("wrote", f"{OUT}/{name}.png")


def truck_labels():
    f = pd.read_parquet("out/features/truck.parquet", columns=["gaussian_id", "x", "y", "z", "unsupported"])
    l = pd.read_parquet("out/features/truck_L2_label.parquet")
    assert (f.gaussian_id.values == l.gaussian_id.values).all()
    a = yaml.safe_load(open(yaml.safe_load(open("configs/L2_scan_label.yaml"))["align_config"]))
    M = np.loadtxt(a["out_matrix"])
    p = f[["x", "y", "z"]].to_numpy(float) @ M[:3, :3].T + M[:3, 3]
    c = l.in_crop.to_numpy()
    sfm, las = f.unsupported.to_numpy()[c] == 1, l.unsupported_scan[c].to_numpy(dtype=int) == 1
    p = p[c]
    h = p[~las][:, :2]
    e = np.linalg.svd(h - h.mean(0), full_matrices=False)[2]          # long axis of the truck -> side view
    q = (p[:, :2] - h.mean(0)) @ e.T
    p[:, 2] -= p[~las][:, 2].min()
    groups = [("Gaussian close to the laser scan", ~las, GREY, .12),
              ("Far from the scan, missed by the SfM label", las & ~sfm, ORANGE, 1.4),
              ("Far from the scan, also flagged by the SfM label", las & sfm, BLUE, 1.4)]
    fig, ax = plt.subplots(1, 2, figsize=SIZE, gridspec_kw={"width_ratios": [1.05, 1]})
    for k, (t, v) in enumerate((("Side view", np.c_[q[:, 0], p[:, 2]]), ("Top view", q))):
        for n, m, col, s in groups:
            ax[k].scatter(v[m, 0], v[m, 1], s=s, c=col, lw=0, rasterized=True, label=f"{n} (n = {m.sum():,})")
        ax[k].set_aspect("equal")
        ax[k].set_title(f"({'ab'[k]}) {t}", loc="left")
        ax[k].set_xlabel("Along the truck (m)")
        ax[k].set_ylabel("Height (m)" if k == 0 else "Across the truck (m)")
    wire = np.isin(l.gaussian_id.to_numpy()[c], np.loadtxt("configs/wire_ids_truck.txt", dtype=int))
    ax[0].annotate("real overhead wire\n(the scanner missed it)", (np.median(q[wire, 0]) + .2, np.median(p[wire, 2])),
                   xytext=(.9, np.median(p[wire, 2]) + .55), arrowprops=dict(arrowstyle="-", color=MUTED, lw=.6), va="center")
    g = fig.legend(*ax[0].get_legend_handles_labels(), loc="lower center", ncol=1, frameon=False, handletextpad=.2)
    for t in g.legend_handles:
        t.set_sizes([16])
    fig.suptitle("Truck (published 3DGS model, official crop, N = %s Gaussians): laser label vs SfM label" % f"{c.sum():,}",
                 x=.01, ha="left", fontsize=8.5)
    fig.tight_layout(rect=(0, .16, 1, .97))
    save(fig, "1_truck_labels")


def laser_benchmark():
    st = pd.read_csv("out/reports/laser_v1/main_line_A.csv")
    st = st[(st.label == "L2_raw") & ~st.role.str.startswith("control")].set_index("signal")
    auc = pd.concat([pd.read_csv(f"out/reports/paper_v1/{s}_auc.csv") for s in SCENES])
    auc = auc[auc.label == "L2_raw"].set_index(["scene", "signal"])
    order = sorted(st.index, key=lambda s: (st.stability[s] != "stable above 0.5", -st.loc[s, "min"]))
    style = {"stable above 0.5": (BLUE, "o", "Above 0.5 on all five scenes"),
             "stable below 0.5": (ORANGE, "s", "Below 0.5 on all five scenes"),
             "not stable": (MUTED, "D", "Changes side between scenes")}
    fig, ax = plt.subplots(1, 5, figsize=SIZE, sharey=True, sharex=True)
    for a, sc in zip(ax, SCENES):
        a.axvline(.5, color=INK, lw=.7)
        for i, s in enumerate(order):
            r = auc.loc[(sc, s)]
            col, mk, lb = style[st.stability[s]]
            a.plot([r.within_ci_lo, r.within_ci_hi], [i, i], color=col, lw=1.1, solid_capstyle="butt")
            a.plot(r.auc_within_depth, i, mk, color=col, ms=3.4 if mk != "D" else 2.8, mew=0, label=lb)
        n = auc.loc[(sc, order[0])]
        a.set_title(f"{sc}\n{int(n.n_pos):,} / {int(n.n_neg):,}", loc="left", fontsize=7.5)
        a.set_xlim(-.02, 1.02); a.set_xticks([0, .5, 1], ["0", "0.5", "1"]); a.xaxis.grid(True, color=GRID, lw=.5); a.set_axisbelow(True)
        a.tick_params(length=2)
    ax[0].set_yticks(range(len(order)), [NAMES[s] for s in order], color=INK)
    ax[0].invert_yaxis()
    fig.supxlabel("Within-depth AUC against the laser label (95 % block-bootstrap interval); "
                  "titles: positives / negatives", fontsize=7.5, y=.1)
    h = {l: x for x, l in zip(*ax[0].get_legend_handles_labels())}
    fig.legend(h.values(), h.keys(), loc="lower center", ncol=3, frameon=False)
    fig.text(.01, .985, "* published signals (SplatAudit: our re-implementation). Higher AUC = the signal ranks "
             "Gaussians far from the scan as more suspicious.", fontsize=7, color=MUTED, va="top")
    fig.tight_layout(rect=(0, .12, 1, .95), w_pad=.4)
    save(fig, "2_laser_benchmark")


if __name__ == "__main__":
    truck_labels()
    laser_benchmark()
