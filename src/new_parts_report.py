#!/usr/bin/env python3
"""
Tables for out/reports/new_parts_v1/new_parts_report.md (configs/new_parts_analysis_v1.yaml).
Reads the per-run tables that src/run_new_part.sh and src/new_parts_summary.py wrote; computes no
new AUC. Recounts the predictions from auc.csv and pairs.csv and stops if they differ from
predictions.csv. Replaces only the text between the marks "<!-- TABLE name -->" and "<!-- END -->".
Usage: python src/new_parts_report.py
"""
import glob
import os
import re

import pandas as pd

D = "out/reports/new_parts_v1"; MD = f"{D}/new_parts_report.md"
P1 = ["isolation", "tidi_isolation_k16", "volume"]; P2 = ["splataudit_confidence", "refine_view_weight"]
PARTS = ["sub40", "eth3d", "gsdefault", "gsmcmc"]


def many(tail):
    return pd.concat([pd.read_csv(f).assign(name=os.path.basename(f)[:-len(tail)]) for f in sorted(glob.glob(f"{D}/*{tail}"))])


def md(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


a = pd.read_csv(f"{D}/auc.csv"); a = a[a.label == "L2_raw"].set_index(["name", "signal"])
pairs = pd.read_csv(f"{D}/pairs.csv").set_index(["name", "b"]); pred = pd.read_csv(f"{D}/predictions.csv")
sc = pd.read_csv(f"{D}/scenes.csv").set_index("name"); near = many("_near_threshold_auc.csv").set_index(["name", "subset", "signal"])
nd = many("_near_threshold_delta.csv"); beh = many("_behind_surface_v2.csv")
num = lambda x, n=3: "n/a" if pd.isna(x) else f"{x:.{n}f}".replace("-", "−")
T = {}

# ---------------------------------------------------------------- predictions, recounted
rows = []
for part in PARTS:
    names = [n for n in sc.index[sc.part == part] if not n.startswith("Truck")]
    todo = [("P1", s, [n for n in names if pd.notna(a.loc[(n, s), "auc_within_depth"])], lambda n, s: a.loc[(n, s), "auc_within_depth"] > 0.5) for s in P1]
    todo += [("P2", b, [n for n in names if pairs.loc[(n, b), "verdict"] != "not testable"], lambda n, b: pairs.loc[(n, b), "ci_lo"] > 0) for b in P2]
    for p, s, test, ok in todo:
        fail = [n for n in test if not ok(n, s)]
        text = f"P1 {s} > 0.5" if p == "P1" else f"P2 isolation beats {s}"
        q = pred[(pred.part == part) & (pred.statement == text)].iloc[0]
        assert (q.holds_on, q.testable, q.verdict) == (len(test) - len(fail), len(test), "fails" if fail else "holds"), (part, text)
        rows.append([part, text, f"{len(test) - len(fail)}/{len(test)}", "**holds**" if not fail else "**fails**", ", ".join(fail) or "—",
                     ", ".join(n for n in names if n not in test) or "—"])
T["predictions"] = md(["part", "prediction", "scenes", "verdict", "fails on", "not testable"], rows)

# ---------------------------------------------------------------- per scene
rows = []
for n, r in sc.iterrows():
    ci = lambda s: f"{num(a.loc[(n, s), 'auc_within_depth'])} [{num(a.loc[(n, s), 'within_ci_lo'])}, {num(a.loc[(n, s), 'within_ci_hi'])}]"
    df = lambda b: f"{num(pairs.loc[(n, b), 'delta'])} [{num(pairs.loc[(n, b), 'ci_lo'])}, {num(pairs.loc[(n, b), 'ci_hi'])}]"
    rows.append([n, f"{r.n_pos + r.n_neg:,.0f}", f"{r.n_pos:,.0f} ({100 * r.n_pos / (r.n_pos + r.n_neg):.2f} %)", int(r.strata_used), *(ci(s) for s in P1), *(df(b) for b in P2)])
T["scenes"] = md(["run", "N", "positives", "strata", "isolation", "k16", "volume", "isolation − SplatAudit", "isolation − REFINE"], rows)

# ---------------------------------------------------------------- above 0.98
hi = a[(a.auc_within_depth > 0.98) | (a.auc_pooled > 0.98)].reset_index()
g = lambda n, s, sub: num(near.loc[(n, sub, s), "auc_within_depth"]) if (n, sub, s) in near.index else "n/a"
T["suspicious"] = md(["run", "signal", "pooled", "within depth", "strata", "positives", "positives 1–2 τ vs all", "1–2 τ vs 0.5–1 τ"],
                     [[r["name"], r.signal, num(r.auc_pooled, 4), num(r.auc_within_depth, 4), r.strata_used, f"{r.n_pos:,}", g(r["name"], r.signal, "band_1_2"),
                       g(r["name"], r.signal, "boundary")] for _, r in hi.iterrows()])

# ---------------------------------------------------------------- check B
nd = nd[(nd.a == "isolation") & nd.b.isin(P2) & (nd.kind == "within_depth")]; new = nd[nd.name != "Barn"].copy(); new["part"] = new.name.map(sc.part)
rows = []
for sub in ["band_1_2", "band_2_5", "band_5_inf", "boundary"]:
    for part in PARTS:
        q = new[(new.subset == sub) & (new.part == part) & ~new.name.str.startswith("Truck") & new.delta.notna()]
        c = lambda b: (q[q.b == b].ci_lo > 0).sum(); l = lambda b: (q[q.b == b].ci_hi < 0).sum(); n = lambda b: (q.b == b).sum()
        assert not q.duplicated(["name", "b"]).any()
        rows.append([sub, part, *(f"{c(b)} / {l(b)} / {n(b)}" for b in P2)])
T["near"] = md(["positives", "part", "vs SplatAudit: wins / loses / testable", "vs REFINE: wins / loses / testable"], rows)

# ---------------------------------------------------------------- check A
rows = []
for n in sc.index:
    q = beh[(beh.name == n) & (beh.group != "negatives")]; neg = beh[(beh.name == n) & (beh.group == "negatives")].iloc[0]; v = q.n_with_valid_view
    k = {x: (q[f"share_{x}_majority"] * v).sum() for x in ("in_front", "behind", "hole")}
    rows.append([n, f"{q.n.sum():,}", f"{v.sum():,}", *(f"{100 * k[x] / v.sum():.1f} %" for x in k), f"{100 * neg.share_at_surface_majority:.1f} %", neg.method_control])
T["position"] = md(["run", "positives", "with a valid view", "in front", "behind", "no scan point", "control: negatives at the surface", "control"], rows)

# ---------------------------------------------------------------- ETH3D frame and coverage
rows = [[n, int(r.n_images), num(r.tau_scan_m), num(r.frame_check_median_m), f"{100 * r.frame_check_median_m / (0.1 * r.tau_scan_m):.0f} %", r.principal_point_offset_px, num(r.psnr, 2)]
        for n, r in sc[sc.part == "eth3d"].iterrows()]
T["eth3d"] = md(["scene", "photographs", "tau_scan (m)", "median sparse point to scan (m)", "share of the limit", "principal point offset (px)", "held-out PSNR (dB)"], rows)

if __name__ == "__main__":
    t = open(MD).read()
    for k, v in T.items():
        t, c = re.subn(rf"(<!-- TABLE {k} -->\n).*?(<!-- END -->)", lambda m: m[1] + v + "\n" + m[2], t, flags=re.S)
        assert c == 1, k
    open(MD, "w").write(t); print("predictions recounted: identical to predictions.csv;", len(T), "tables written")
