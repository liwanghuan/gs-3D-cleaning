#!/usr/bin/env python3
"""
Paper protocol v1: cross-scene tables from the per-scene CSVs written by
src/paper_evaluate.py and src/paper_sensitivity.py. No new computation on
Gaussians; only collation and the frozen decision rules:

  stable      within-depth AUC on the same side of 0.5 on every scene (L1)
  beats       paired Delta-AUC bootstrap CI excludes 0 (per scene)
  consistently beats   "beats" on every scene

Writes out/reports/paper_v1/tables.md.

Usage: python src/paper_tables.py
"""
import numpy as np
import pandas as pd
import yaml

P = yaml.safe_load(open("configs/paper_v1.yaml"))
SCENES = ["truck", "room", "playroom", "garden", "bicycle"]
D = "out/reports/paper_v1"


def f3(x):
    return "–" if pd.isna(x) else f"{x:.3f}"


def main():
    auc = pd.concat([pd.read_csv(f"{D}/{s}_auc.csv") for s in SCENES])
    dl = pd.concat([pd.read_csv(f"{D}/{s}_delta.csv") for s in SCENES])
    sens = pd.concat([pd.read_csv(f"{D}/{s}_sens_auc.csv") for s in SCENES])
    nb = pd.concat([pd.read_csv(f"{D}/{s}_sens_needle_band.csv") for s in SCENES])
    red = pd.concat([pd.read_csv(f"{D}/{s}_redundancy.csv") for s in SCENES])
    out = []
    w = out.append

    # ---- Table 1: L1 within-depth AUC with CI, scenes as rows
    a1 = auc[auc.label == "L1"]
    sigs = [s for s in a1.signal.unique() if not a1[a1.signal == s].role.iloc[0].startswith("control")]
    w("## Table 1 — within-depth AUC vs L1 (95 % spatial block-bootstrap CI)\n")
    w("Label L1 = COLMAP distance > 20 x median spacing (weak: high precision, low recall; "
      "absent on textureless surfaces, so 'unsupported' partly means 'untextured').\n")
    w("| scene | N | n_pos | " + " | ".join(sigs) + " |")
    w("|---|---|---|" + "---|" * len(sigs))
    for s in SCENES:
        r = a1[a1.scene == s].set_index("signal")
        w(f"| {s} | {int(r.n_pos.iloc[0] + r.n_neg.iloc[0]):,} | {int(r.n_pos.iloc[0]):,} | " +
          " | ".join(f"{f3(r.loc[g, 'auc_within_depth'])} [{f3(r.loc[g, 'within_ci_lo'])}, "
                     f"{f3(r.loc[g, 'within_ci_hi'])}]" for g in sigs) + " |")
    w("")
    w("| signal | min | max | stable (same side of 0.5 on all 5) |")
    w("|---|---|---|---|")
    for g in sigs:
        v = a1[a1.signal == g].auc_within_depth.to_numpy()
        st = "yes, > 0.5" if (v > 0.5).all() else "yes, < 0.5" if (v < 0.5).all() else "**no**"
        w(f"| {g} | {v.min():.3f} | {v.max():.3f} | {st} |")
    w("")

    # ---- Table 2: L2 (truck)
    w("## Table 2 — truck, within-depth AUC vs L2 (laser, tau = 0.289 m, official crop; one scene)\n")
    for lab in ("L2_raw", "L2_wire_excluded"):
        r = auc[auc.label == lab].set_index("signal")
        w(f"**{lab}** — N = {int(r.n_pos.iloc[0] + r.n_neg.iloc[0]):,}, n_pos = {int(r.n_pos.iloc[0]):,}\n")
        w("| signal | pooled [CI] | within depth [CI] | strata < 0.5 |")
        w("|---|---|---|---|")
        for g, x in r.iterrows():
            w(f"| {g} | {f3(x.auc_pooled)} [{f3(x.pooled_ci_lo)}, {f3(x.pooled_ci_hi)}] | "
              f"{f3(x.auc_within_depth)} [{f3(x.within_ci_lo)}, {f3(x.within_ci_hi)}] | "
              f"{x.strata_below_0_5}/{x.strata_used} |")
        w("")

    # ---- Table 3: published baselines vs ours, L1 within depth, per scene
    w("## Table 3 — paired comparisons, L1 within depth (Delta = a - b, 95 % CI)\n")
    w("'consistent' = the same verdict ('a beats b' or 'b beats a') on all 5 scenes; "
      "otherwise the per-scene verdicts are shown.\n")
    ours = ["view_frac", "isolation", "contrib_ratio", "anisotropy", "max_parallax_deg"]
    pub = ["splataudit_confidence", "refine_view_weight", "tidi_isolation_k16"]
    d1 = dl[(dl.label == "L1") & (dl.kind == "within_depth")]
    w("| a | b | " + " | ".join(SCENES) + " | verdict across scenes |")
    w("|---|---|" + "---|" * len(SCENES) + "---|")
    for a in ours:
        for b in pub + ["opacity", "volume", "scale_max"]:
            m = d1[((d1.a == a) & (d1.b == b)) | ((d1.a == b) & (d1.b == a))]
            cells, verd = [], []
            for s in SCENES:
                x = m[m.scene == s].iloc[0]
                sign = 1 if x.a == a else -1
                dd, lo, hi = sign * x.delta, *(sorted([sign * x.ci_lo, sign * x.ci_hi]))
                v = "a" if lo > 0 else "b" if hi < 0 else "="
                verd.append(v)
                cells.append(f"{dd:+.3f} [{lo:+.3f}, {hi:+.3f}]")
            cons = ("**a consistently beats b**" if all(v == "a" for v in verd) else
                    "**b consistently beats a**" if all(v == "b" for v in verd) else
                    "not consistent (" + "".join(verd) + ")")
            w(f"| {a} | {b} | " + " | ".join(cells) + f" | {cons} |")
    w("\nVerdict string: one letter per scene in the order " + ", ".join(SCENES) +
      "; a = a beats b, b = b beats a, = = CI includes 0.\n")

    # ---- Table 4: sensitivity, L1 within depth
    w("## Table 4 — sensitivity, within-depth AUC vs L1 (point estimates)\n")
    for axis in ("L1_threshold", "L1_depth_strata"):
        t = sens[sens.axis == axis]
        vals = sorted(t.value.unique(), key=float)
        w(f"**{axis}** (frozen: {'20' if axis == 'L1_threshold' else '10'})\n")
        w("| signal | " + " | ".join(f"{s} @ {v}" for s in SCENES for v in vals) + " | side of 0.5 ever flips? |")
        w("|---|" + "---|" * (len(SCENES) * len(vals)) + "---|")
        for g in sigs:
            row, allv = [], []
            for s in SCENES:
                for v in vals:
                    x = t[(t.scene == s) & (t.signal == g) & (t.value == v)].auc_within_depth
                    xv = x.iloc[0] if len(x) else np.nan
                    allv.append(xv); row.append(f3(xv))
            allv = np.array(allv, float)
            flip = "no" if (allv[~np.isnan(allv)] > 0.5).all() or (allv[~np.isnan(allv)] < 0.5).all() else "**yes**"
            w(f"| {g} | " + " | ".join(row) + f" | {flip} |")
        w("")
    t = sens[sens.axis == "L1_knn_k"]
    w("**isolation k** (frozen k = 8; k = 16 is TIDI-GS)\n")
    w("| scene | k4 | k8 | k16 |\n|---|---|---|---|")
    for s in SCENES:
        r = t[t.scene == s].set_index("signal").auc_within_depth
        w(f"| {s} | {f3(r['k4'])} | {f3(r['k8'])} | {f3(r['k16'])} |")
    w("")
    for lab in ("L2_raw", "L2_wire_excluded"):
        t = sens[(sens.scene == "truck") & (sens.axis == f"{lab}_threshold")]
        vals = sorted(t.value.unique(), key=float)
        w(f"**truck {lab}, tau factor** (frozen 1 = 0.289 m; n_pos per factor: " +
          ", ".join(f"{v}: {int(t[t.value == v].n_pos.iloc[0]):,}" for v in vals) + ")\n")
        w("| signal | " + " | ".join(f"x{v}" for v in vals) + " |\n|---|" + "---|" * len(vals))
        for g in t.signal.unique():
            w(f"| {g} | " + " | ".join(f3(t[(t.signal == g) & (t.value == v)].auc_within_depth.iloc[0]) for v in vals) + " |")
        w("")

    # ---- Table 5: N3 needle band
    w("## Table 5 — N3 ambiguous needle fraction (% of top-p % by anisotropy)\n")
    w("| scene | frozen (2 %, 1x, 20x) n_amb / n_subset | grid min | grid max | at top 1 % | at top 5 % |")
    w("|---|---|---|---|---|---|")
    for s in SCENES:
        t = nb[nb.scene == s]
        fz = t[t.frozen].iloc[0]
        r1 = t[(t.top_pct == 1) & (t.near_mult == 1) & (t.far_mult == 20)].iloc[0]
        r5 = t[(t.top_pct == 5) & (t.near_mult == 1) & (t.far_mult == 20)].iloc[0]
        w(f"| {s} | {fz.pct_amb:.2f} % ({int(fz.n_amb):,} / {int(fz.n_subset):,}) | "
          f"{t.pct_amb.min():.2f} % | {t.pct_amb.max():.2f} % | {r1.pct_amb:.2f} % | {r5.pct_amb:.2f} % |")
    w("")
    w("Range over near in {0.5, 1, 2} x far in {10, 20, 40} at top 2 %:\n")
    w("| scene | " + " | ".join(f"n{n}/f{f}" for n in (0.5, 1, 2) for f in (10, 20, 40)) + " |")
    w("|---|" + "---|" * 9)
    for s in SCENES:
        t = nb[(nb.scene == s) & (nb.top_pct == 2)]
        w(f"| {s} | " + " | ".join(f"{t[(t.near_mult == n) & (t.far_mult == f)].pct_amb.iloc[0]:.1f}"
                                    for n in (0.5, 1, 2) for f in (10, 20, 40)) + " |")
    w("")

    # ---- Table 6: redundancy
    w("## Table 6 — Spearman rho with view_frac / isolation (seen Gaussians)\n")
    w("| signal | " + " | ".join(SCENES) + " |\n|---|" + "---|" * len(SCENES))
    for g in red.signal.unique():
        w(f"| {g} | " + " | ".join(
            f"{red[(red.scene == s) & (red.signal == g)].rho_view_frac.iloc[0]:+.2f} / "
            f"{red[(red.scene == s) & (red.signal == g)].rho_isolation.iloc[0]:+.2f}" for s in SCENES) + " |")
    w("")

    # ---- flags
    w("## AUC > 0.98 flags (any pooled, depth-weighted or single-stratum value)\n")
    st = pd.concat([pd.read_csv(f"{D}/{s}_strata.csv") for s in SCENES])
    f = st[st.auc > P["evaluation"]["suspicious_auc"]]
    w("| scene | label | signal | stratum | N | n_pos | AUC |\n|---|---|---|---|---|---|---|")
    for x in f.itertuples():
        w(f"| {x.scene} | {x.label} | {x.signal} | {x.stratum} | {x.N:,} | {x.n_pos:,} | {x.auc:.4f} |")
    open(f"{D}/tables.md", "w").write("\n".join(out) + "\n")
    print(f"wrote {D}/tables.md")


if __name__ == "__main__":
    main()
