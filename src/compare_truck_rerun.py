#!/usr/bin/env python3
"""
Old (1957 x 1091, git d3a08bd) vs new (979 x 546) truck results, from the committed
CSVs and the two feature tables. Prints markdown; no new measurement.

Usage: python src/compare_truck_rerun.py > out/reports/truck_resolution_rerun_tables.md
"""
import io
import subprocess
import numpy as np
import pandas as pd

OLD = "d3a08bd"
R = "out/reports/"


def load(path):
    old = subprocess.run(["git", "show", f"{OLD}:{R}{path}"], capture_output=True, text=True, check=True).stdout
    return pd.read_csv(io.StringIO(old)), pd.read_csv(R + path)


print("## Feature table, per Gaussian\n")
a, b = (pd.read_parquet(f"out/features/{d}truck.parquet") for d in ("truck_1957x1091/", ""))
print(f"N = {len(a):,}\n\n| column | Gaussians changed | median old | median new |\n|---|---|---|---|")
for c in a.columns:
    print(f"| {c} | {int((a[c] != b[c]).sum()):,} | {a[c].median():.5g} | {b[c].median():.5g} |")
for what, x in (("unseen", lambda d: d.view_count == 0), ("seen by < 3 views", lambda d: d.view_count < 3)):
    print(f"\n{what}: {int(x(a).sum()):,} -> {int(x(b).sum()):,}")
la, lb = (pd.read_parquet(f"out/features/{d}truck_L2_label.parquet") for d in ("truck_1957x1091/", ""))
print(f"\nL2 label identical: {la.equals(lb)}")
sa, sb = (l.in_crop & (d.view_count > 0) for l, d in ((la, a), (lb, b)))
print(f"\nL2 scope (in crop and seen): {int(sa.sum()):,} -> {int(sb.sum()):,}; membership changed for {int((sa != sb).sum()):,}")

print("\n## Every AUC table\n")
print("Within-depth AUC unless the file only has one AUC column. 'Crosses 0.5' counts cells that change side.\n")
print("| file | cells | max abs change | cell with max change | crosses 0.5 |\n|---|---|---|---|---|")
FILES = (["protocol_v1/truck_auc.csv", "paper_v1/truck_auc.csv", "paper_v1/truck_sens_auc.csv", "paper_v1/truck_sens_evidence_views.csv"]
         + [f"protocol_v2/truck_auc_link{t}.csv" for t in ("0p5", "1", "2")]
         + [f"protocol_v2_1_dev/truck_{v}_auc.csv" for v in ("A_overlap", "B_all", "B_overlap_colour", "B_overlap_visibility")])
for f in FILES:
    o, n = load(f)
    assert list(o.columns) == list(n.columns) and len(o) == len(n), f
    ids = [c for c in o.columns if o[c].dtype == object or str(o[c].dtype).startswith("str")]
    assert o[ids].equals(n[ids]), f
    aucs = [c for c in o.columns if "auc" in c.lower() and c not in ids and "lo" not in c.split("_") and "hi" not in c.split("_")]
    pick = [c for c in aucs if "within" in c] or aucs
    d = (n[pick] - o[pick]).abs()
    i, c = np.unravel_index(np.nanargmax(d.to_numpy()), d.shape)
    cross = int((((o[pick] - .5) * (n[pick] - .5)) < 0).to_numpy().sum())
    print(f"| {f} | {int(d.notna().to_numpy().sum())} | {d.iat[i, c]:.4f} | {' / '.join(map(str, o.loc[i, ids]))} {pick[c]}: {o[pick].iat[i, c]:.4f} -> {n[pick].iat[i, c]:.4f} | {cross} |")

print("\nCells that change side:\n")
for f in FILES:
    o, n = load(f)
    for c in [c for c in o.columns if "within" in c and "ci" not in c]:
        for i in np.flatnonzero((o[c] - .5) * (n[c] - .5) < 0):
            ids = [str(v) for k, v in o.loc[i].items() if isinstance(v, str)]
            print(f"- {f}: {' / '.join(ids)}: {o.at[i, c]:.4f} -> {n.at[i, c]:.4f}")

print("\n## Main benchmark (paper_v1), every signal and label\n")
o, n = load("paper_v1/truck_auc.csv")
print("| label | signal | N old -> new | within-depth old | within-depth new | change |\n|---|---|---|---|---|---|")
for (_, x), (_, y) in zip(o.iterrows(), n.iterrows()):
    print(f"| {x.label} | {x.signal} | {x.n_pos + x.n_neg:,} -> {y.n_pos + y.n_neg:,} | {x.auc_within_depth:.4f} | {y.auc_within_depth:.4f} | {y.auc_within_depth - x.auc_within_depth:+.4f} |")

print("\n## Paired comparisons: verdicts that change\n")
o, n = load("paper_v1/truck_delta.csv")
ch = o.verdict != n.verdict
print(f"{int(ch.sum())} of {len(o)} comparisons change verdict.\n")
if ch.any():
    print("```\n" + pd.concat([o[ch], n[ch]], keys=["old", "new"]).to_string() + "\n```")

print("\n## T5, T6, T7 tables\n")
for t in ("T5", "T6", "T7"):
    o, n = load(f"protocol_v1/truck_{t}.csv")
    print(f"{t}: {'identical' if o.equals(n) else 'changed'}")
    if not o.equals(n):
        print("\n```\nold\n" + o.to_string() + "\nnew\n" + n.to_string() + "\n```\n")
