#!/usr/bin/env python3
"""
Diagnostic (2026-12-16): does the wire exclusion set survive the image-size rerun?

The RANSAC rule of configs/layer_split.yaml is re-run on the overhead layer, and the
layer gained a few Gaussians at the corrected image size. Compares the wire set from
the old and the new feature table, and scores the corrected features with each set
excluded, so the effect of the set is separated from the effect of the image size.
Classifies nothing; prints only.

Usage: python src/diag_wire_set.py > out/reports/wire_set_diag_stdout.txt
"""
import os
import sys
import tempfile
import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scipy.sparse import coo_matrix  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402
from align_reference import apply  # noqa: E402
from layer_split import layer_wire_rest  # noqa: E402
from paper_sensitivity import aucs  # noqa: E402

OLD = "out/features/truck_1957x1091/truck.parquet"


def wire_with(features):
    """The committed rule, run on another feature table (configs copied to a temp dir)."""
    s = yaml.safe_load(open("configs/layer_split.yaml"))
    s.pop("wire_ids", None)                       # the RANSAC rule itself
    i = yaml.safe_load(open(s["inspect_config"]))
    f = yaml.safe_load(open(i["features_config"]))
    with tempfile.TemporaryDirectory() as d:
        f["out"] = features
        for name, c in (("f", f), ("i", dict(i, features_config=f"{d}/f")), ("s", dict(s, inspect_config=f"{d}/i"))):
            yaml.safe_dump(c, open(f"{d}/{name}", "w"))
        wire, rest = layer_wire_rest(f"{d}/s")
    return set(map(int, wire)), set(map(int, rest))


wo, ro = wire_with(OLD)
wn, rn = wire_with("out/features/truck.parquet")
print(f"layer: {len(wo | ro):,} -> {len(wn | rn):,}; only in new {len((wn | rn) - (wo | ro))}, only in old {len((wo | ro) - (wn | rn))}")
print(f"wire: old {len(wo):,}, new {len(wn):,}, in both {len(wo & wn):,}, only old {len(wo - wn):,}, only new {len(wn - wo):,}")
# which reviewed clusters (configs/cluster_review.yaml: same components, largest first) the new members come from
cr = yaml.safe_load(open("configs/cluster_review.yaml"))
P = apply(np.loadtxt(yaml.safe_load(open("configs/align_truck.yaml"))["out_matrix"]), pd.read_parquet(OLD, columns=["x", "y", "z"]).to_numpy(np.float64))
rest = np.array(sorted(ro)); pairs = cKDTree(P[rest]).query_pairs(cr["link_m"], output_type="ndarray")
comp = connected_components(coo_matrix((np.ones(len(pairs)), pairs.T), shape=(len(rest),) * 2), directed=False)[1]
sizes = np.bincount(comp); top = np.argsort(-sizes, kind="stable")[:cr["max_clusters"]]
final = pd.read_csv("out/reports/cluster_judgements_final.csv").set_index("cluster")
assert list(sizes[top]) == list(final.n_gaussians), "components differ from the reviewed ones"
new_rest = np.isin(rest, list(wn - wo))
for k, c in enumerate(top, 1):
    if (n := int(new_rest[comp == c].sum())):
        print(f"  'only new' members from reviewed cluster C{k} (judged {final.final[f'C{k}']}): {n} of {sizes[c]}")
print(f"  'only new' members never shown for review: {int(new_rest[~np.isin(comp, top)].sum())}")
print(f"  of 'only new', already in the old layer (as non-wire): {len((wn - wo) & ro):,}")

t1, ex = pd.read_parquet("out/features/truck.parquet"), pd.read_parquet("out/features/truck_extra.parquet")
lab = pd.read_parquet("out/features/truck_L2_label.parquet")
S = yaml.safe_load(open("configs/paper_v1.yaml"))["evaluation"]["strata_L2"]
sig = {k: (k, v, "") for k, v in {"view_frac": "low", "isolation": "high", "contrib_ratio": "high", "opacity": "low"}.items()}
d = pd.concat([t1[list(sig)], ex[["mean_depth"]], t1[["unsupported"]]], axis=1)
scope = (lab.in_crop & (t1.view_count > 0)).to_numpy()
y = lab.unsupported_scan.to_numpy(dtype=float, na_value=np.nan)
print("\ncorrected features, L2 with each wire set excluded (pooled / within-depth AUC)")
for name, w in (("old wire set (the one the researcher was shown)", wo), ("new wire set (RANSAC re-run)", wn), ("union of both", wo | wn)):
    m = scope.copy(); m[list(w)] = False
    yy = y[m].astype(int)
    r = aucs(d[m].reset_index(drop=True), yy, sig, S["n"], S["min_per_class"], True)
    print(f"  {name}: N = {m.sum():,}, positives {yy.sum():,}: " + ", ".join(f"{k} {v[0]:.4f}/{v[1]:.4f}" for k, v in r.items()))
