#!/usr/bin/env python3
"""
Protocol v2 cross-scene tables. Reads out/reports/protocol_v2/<scene>_*.csv
for every scene and link multiplier and prints markdown: cluster structure,
within-depth and pooled AUC (scenes as rows, features as columns) for L1,
L2 on truck, the stability verdict (same rule as v1), and the pre-registered
improvement test (a cluster feature beats BOTH baselines within depth, on
the same label and the same Gaussians).

Usage:
    python src/v2_cross_scene.py > out/reports/protocol_v2/v2_tables.md
"""

import numpy as np
import pandas as pd
import yaml

PROTOCOL = "configs/protocol_v2.yaml"
D = "out/reports/protocol_v2"
BASE = ["view_frac", "isolation"]


def md(t, fmt="{:.3f}"):
    cols = list(t.columns)
    out = ["| " + " | ".join([t.index.name or ""] + [str(c) for c in cols]) + " |",
           "|" + "---|" * (len(cols) + 1)]
    for i, r in t.iterrows():
        cells = []
        for v in r:
            if isinstance(v, (float, np.floating)):
                if np.isnan(v):
                    cells.append("—")
                elif float(v).is_integer() and abs(v) >= 2:   # counts lost their int dtype in iterrows
                    cells.append(f"{int(v):,}")
                else:
                    cells.append(fmt.format(v))
            else:
                cells.append(f"{v:,}" if isinstance(v, (int, np.integer)) else str(v))
        out.append("| " + " | ".join([str(i)] + cells) + " |")
    return "\n".join(out)


def main():
    P = yaml.safe_load(open(PROTOCOL))
    scenes = list(P["scenes"])
    K = P["clustering"]
    mults = [K["link_spacing_mult"]] + list(K["sensitivity_link_mults"])
    tag = lambda m: f"{m:g}".replace(".", "p")  # noqa: E731

    cl = pd.concat([pd.read_csv(f"{D}/{s}_clusters_link{tag(m)}.csv") for s in scenes for m in mults])
    print("## Cluster structure (all Gaussians)\n")
    c = cl.set_index(["scene", "link_mult"])[["N", "n_components", "main_share", "size_2",
                                              "size_3", "n_candidates", "n_singletons",
                                              "cand_gaussians"]]
    c.index = [f"{a} × {b:g}" for a, b in c.index]
    c.index.name = "scene × link"
    print(md(c, "{:.4f}"))

    a = pd.concat([pd.read_csv(f"{D}/{s}_auc_link{tag(m)}.csv") for s in scenes for m in mults])
    feats = list(dict.fromkeys(a.feature))
    for m in mults:
        am = a[a.link_mult == m]
        for lab in ("L1",):
            w = am[am.label == lab].pivot(index="scene", columns="feature",
                                          values="auc_within_depth").loc[scenes, feats]
            p = am[am.label == lab].pivot(index="scene", columns="feature",
                                          values="auc_pooled").loc[scenes, feats]
            print(f"\n## {lab}, link {m:g} × spacing — within-depth AUC\n")
            print(md(w))
            print(f"\n## {lab}, link {m:g} × spacing — pooled AUC\n")
            print(md(p))
            rows = []
            for f in feats:
                v = w[f].to_numpy()
                above, below = int((v > 0.5).sum()), int((v < 0.5).sum())
                verdict = ("stable, as hypothesised" if above == len(v) else
                           "stable, INVERTED" if below == len(v) else "NOT stable")
                beats = (w[f] > w[BASE].max(axis=1)).to_numpy() if f not in BASE else None
                rows.append(dict(feature=f, min=v.min(), max=v.max(),
                                 scenes_above_0_5=f"{above}/{len(v)}", verdict=verdict,
                                 beats_both_baselines="—" if beats is None
                                 else f"{int(beats.sum())}/{len(v)}"))
            print(f"\n## {lab}, link {m:g} — stability and improvement test\n")
            print(md(pd.DataFrame(rows).set_index("feature")))
        t2 = am[am.label.str.startswith("L2")]
        if len(t2):
            x = t2.pivot(index="label", columns="feature", values="auc_within_depth")[feats]
            y = t2.pivot(index="label", columns="feature", values="auc_pooled")[feats]
            print(f"\n## L2 (truck), link {m:g} × spacing — within-depth AUC\n")
            print(md(x))
            print(f"\n## L2 (truck), link {m:g} × spacing — pooled AUC\n")
            print(md(y))
        sus = am[am.suspicious]
        print(f"\nAUC > 0.98 flags at link {m:g}: "
              + (", ".join(f"{r.scene}/{r.label}/{r.feature}" for r in sus.itertuples()) or "none"))

    d = pd.concat([pd.read_csv(f"{D}/{s}_desc_link{tag(m)}.csv") for s in scenes for m in mults])
    print("\n## Where the label's positives sit (seen Gaussians in scope)\n")
    dd = d.set_index(["scene", "link_mult", "label"])[["N_scope", "n_pos", "cand_share_of_scope",
                                                       "share_of_pos_in_cand", "pos_rate_in_cand",
                                                       "pos_rate_in_main"]]
    dd.index = [f"{a} × {b:g} / {c}" for a, b, c in dd.index]
    dd.index.name = "scene × link / label"
    print(md(dd, "{:.4f}"))


if __name__ == "__main__":
    main()
