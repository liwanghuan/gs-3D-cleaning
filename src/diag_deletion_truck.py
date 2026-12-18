#!/usr/bin/env python3
"""
Why is the view fraction almost perfect at small deletion shares on truck?
POST HOC diagnostic, written after the deletion results were seen; it changes no
reported number. The overhead layer, its wire part and its z cut are those of
configs/layer_split.yaml and configs/inspect_layer.yaml (2026-11-24).

Writes out/reports/paper_v1_addendum/truck_region.csv (section 5) and truck_first_deleted.csv (section 2).

Usage: python src/diag_deletion_truck.py
"""
import os
import sys

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from confound import auc_mann_whitney  # noqa: E402
from l2_scopes import l2_scopes  # noqa: E402
from layer_split import layer_wire_rest  # noqa: E402
from paper_addendum import Deletion  # noqa: E402
from paper_evaluate import strata  # noqa: E402

F = "out/features/truck"
d = pd.read_parquet(F + ".parquet", columns=["gaussian_id", "view_count", "view_frac", "isolation", "opacity", "scale_max"])
for s, c in (("_extra", ["mean_depth", "max_parallax_deg"]), ("_paper_baselines", ["knn_mean_k16"]), ("_primu", ["primu_coverage_max", "primu_coverage_max_opacity"])):
    d[c] = pd.read_parquet(F + s + ".parquet", columns=c)
SIG = {"view_frac": -1, "isolation": 1, "knn_mean_k16": 1, "max_parallax_deg": -1, "scale_max": 1, "primu_coverage_max": -1, "primu_coverage_max_opacity": -1}
shares = [q / 100 for q in yaml.safe_load(open("configs/paper_v1_addendum.yaml"))["deletion_cost"]["shares_pct"]]
lab, _, scopes = l2_scopes("truck", d.gaussian_id.to_numpy(), d.view_count.to_numpy() > 0)
wire, rest = (np.isin(np.arange(len(d)), i) for i in layer_wire_rest("configs/layer_split.yaml"))
y = lab.unsupported_scan.to_numpy()
raw = scopes["L2_raw"]

print("1. Laser positives of the crop by place")
pos = raw & (np.nan_to_num(y.astype(float)) == 1)
for n, m in (("wire (judged real object)", wire), ("rest of overhead layer", rest), ("everywhere else", ~wire & ~rest)):
    v = d.view_frac[pos & m]
    print(f"   {n:<26} {int((pos & m).sum()):>6,}   views of 40, median [5 %, 95 %]: {v.median() * 40:.0f} [{v.quantile(.05) * 40:.0f}, {v.quantile(.95) * 40:.0f}]")

print("2. What the view fraction deletes first (L2_raw; ties at the cut in table order)")
o = np.nonzero(raw)[0]
o = o[np.argsort(d.view_frac.to_numpy()[o], kind="stable")]
first = []
for q in shares[:3]:
    k = o[:round(q * len(o))]
    print(f"   {q * 100:.1f} %: n = {len(k):,}; wire {wire[k].sum():,}, rest of overhead layer {rest[k].sum():,}, other laser positives "
          f"{(pos[k] & ~wire[k] & ~rest[k]).sum():,}, close to the scan {(~pos[k]).sum():,}; view count up to {d.view_count[k].max()}")
    first.append(dict(share_pct=q * 100, n=len(k), wire=wire[k].sum(), rest_of_layer=rest[k].sum(), near_scan=(~pos[k]).sum()))
pd.DataFrame(first).to_csv("out/reports/paper_v1_addendum/truck_first_deleted.csv", index=False)

print("3. Deletion without the whole overhead layer")
m = raw & ~wire & ~rest
yy = y[m].astype(int)
print(f"   N = {m.sum():,}, positives {yy.sum():,} (base rate {yy.mean() * 100:.2f} %)   precision % (recall %) at shares " + ", ".join(f"{q * 100:g}" for q in shares))
st, _ = strata(d.mean_depth.to_numpy()[m], 5)
for f, sg in SIG.items():
    s = sg * d[f].to_numpy(float)[m]
    D = Deletion(s, yy)
    c = [D(np.ones(len(yy)), q) for q in shares]
    print(f"   {f:<28}" + "  ".join(f"{p / n * 100:5.1f} ({p / yy.sum() * 100:4.1f})" for n, p in c) + f"   pooled AUC {auc_mann_whitney(s, yy)[0]:.3f}")
print("   positives per depth stratum:", [int(yy[st == k].sum()) for k in range(5)])

print("4. PRIMU coverage on the visible Gaussians only (PRIMU never renders the others)")
for name, sc in scopes.items():
    vis = d.primu_coverage_max.to_numpy() > 0
    h = sc & ~vis
    print(f"   {name}: never visible {h.sum():,} of {sc.sum():,}; laser-positive rate {y[h].astype(int).mean() * 100:.2f} % (visible: {y[sc & vis].astype(int).mean() * 100:.2f} %)")
    dep, yv = d.mean_depth.to_numpy()[sc], y[sc].astype(int)
    st, _ = strata(dep, 5)
    for f in ("primu_coverage_max", "primu_coverage_max_opacity"):
        s, vv, r = -d[f].to_numpy()[sc], vis[sc], []
        for k in range(5):
            t = (st == k) & vv
            if yv[t].sum() >= 100:
                r.append((t.sum(), auc_mann_whitney(s[t], yv[t])[0]))
        print(f"      {f:<28} within-depth AUC {np.average([b for _, b in r], weights=[a for a, _ in r]):.3f} ({len(r)} strata)")

print("5. Is removing the layer fair, and what happens to the near / far pattern?")
A = np.loadtxt("out/alignment/truck_inria_to_gt.txt")
xyz = pd.read_parquet(F + ".parquet", columns=["x", "y", "z"]).to_numpy(float)
zc = yaml.safe_load(open("configs/inspect_layer.yaml"))["layer_min_scan_z"]
above = (xyz @ A[:3, :3].T + A[:3, 3])[:, 2] > zc
print(f"   Gaussians of the crop above z = {zc} m: {(raw & above).sum():,}, of which close to the scan {(raw & above & ~pos).sum():,}")
dep, reg = d.mean_depth.to_numpy(), []
for name, sc in (("L2_wire_excluded", scopes["L2_wire_excluded"]), ("without everything above the cut", raw & ~above)):
    yv = y[sc].astype(int)
    st, _ = strata(dep[sc], 5)
    print(f"   {name}: N = {sc.sum():,}, positives per stratum {[int(yv[st == k].sum()) for k in range(5)]}; in the overhead layer {[int(rest[sc][st == k].sum()) for k in range(5)]}")
    for f in ("view_frac", "isolation", "knn_mean_k16", "max_parallax_deg", "scale_max"):
        s = SIG[f] * d[f].to_numpy(float)[sc]
        a = [auc_mann_whitney(s[st == k], yv[st == k])[0] for k in range(5)]
        u = [k for k in range(5) if yv[st == k].sum() >= 100]
        w = np.average([a[k] for k in u], weights=[(st == k).sum() for k in u])
        reg += [dict(scope=name, signal=f, stratum=k + 1, n_pos=int(yv[st == k].sum()), auc=a[k], used=k in u) for k in range(5)]
        reg.append(dict(scope=name, signal=f, stratum=0, n_pos=int(yv.sum()), auc=w, used=True))
        print(f"      {f:<18} per stratum " + " ".join(f"{x:.3f}" + ("" if k in u else "*") for k, x in enumerate(a))
              + f"   within-depth {w:.3f}")
print("   * fewer than 100 positives, not used in the within-depth mean")
pd.DataFrame(reg).to_csv("out/reports/paper_v1_addendum/truck_region.csv", index=False)   # stratum 0 = within-depth mean
