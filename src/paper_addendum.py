#!/usr/bin/env python3
"""
Evaluation of configs/paper_v1_addendum.yaml for one scene:
  1. PRIMU maximum coverage scored like every signal of paper_v1 (same code, scope, strata, resamples);
     the frozen signals are recomputed and must equal out/reports/paper_v1/<scene>_auc.csv.
  2. deletion cost against the laser label.
  3. truck: coverage from all training views, scope and strata held fixed.
Writes out/reports/paper_v1_addendum/<scene>_{auc,strata,delta,redundancy,deletion,allviews}.csv.

Usage: python src/paper_addendum.py --config configs/T1_<scene>.yaml
       python src/paper_addendum.py --selftest
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd
import yaml
from scipy.stats import rankdata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l2_scopes import l2_scopes  # noqa: E402
from paper_evaluate import PAPER, deltas, evaluate_label, scene_spacing, signal_table  # noqa: E402

ADD, OUT = "configs/paper_v1_addendum.yaml", "out/reports/paper_v1_addendum"
NEW = ["primu_coverage_max", "primu_coverage_max_opacity"]


class Deletion:
    """Delete the top share by score (high = suspicious). Ties at the cut: expected value."""

    def __init__(self, s, y):
        o = np.argsort(-s, kind="stable")
        self.o, ss = o, s[o]
        self.g = np.concatenate([[0], np.cumsum(ss[1:] != ss[:-1])]).astype(np.int64)
        self.y = y[o].astype(float)

    def __call__(self, w, share):
        """-> (deleted n, deleted positives), weighted."""
        ws = w[self.o].astype(float)
        n, p = np.bincount(self.g, ws), np.bincount(self.g, ws * self.y)
        cut = share * ws.sum()
        c = np.cumsum(n)
        i = int(np.searchsorted(c, cut - 1e-9))
        before_n, before_p = (c[i - 1], p[:i].sum()) if i else (0.0, 0.0)
        return cut, before_p + (p[i] * (cut - before_n) / n[i] if n[i] else 0.0)


def deletion_cost(label, d, y, sig, shares, U, side):
    cell = np.floor(d[["x", "y", "z"]].to_numpy(np.float64) / side).astype(np.int64)
    _, block = np.unique(cell, axis=0, return_inverse=True)
    block = block.ravel()
    B, rng = int(block.max()) + 1, np.random.default_rng(U["seed"])
    mult = [np.bincount(rng.integers(0, B, B), minlength=B) for _ in range(U["n_resamples"])]
    N, P, one, rows = len(y), int(y.sum()), np.ones(len(y)), []
    for f, (col, direc, role) in sig.items():
        s = d[col].to_numpy(np.float64) * (1 if direc == "high" else -1)
        D = Deletion(s, y)
        boot = np.array([[D(m[block], q)[1] / (q * m[block].sum()) for q in shares] for m in mult])
        brec = np.array([[D(m[block], q)[1] / max((m[block] * y).sum(), 1) for q in shares] for m in mult])
        for j, q in enumerate(shares):
            n, tp = D(one, q)
            (lo, hi), (rl, rh) = np.percentile(boot[:, j], [2.5, 97.5]), np.percentile(brec[:, j], [2.5, 97.5])
            rows.append(dict(label=label, signal=f, role=role, share_pct=q * 100, n_scope=N, n_pos=P, n_deleted=n,
                             true_deleted=tp, false_deleted=n - tp, precision=tp / n, precision_lo=lo, precision_hi=hi,
                             recall=tp / P, recall_lo=rl, recall_hi=rh, best_precision=min(1, P / n), base_rate=P / N))
    return rows


def selftest():
    y = np.array([1, 0, 1, 0, 0, 0, 0, 1, 0, 0]); w = np.ones(10)
    s = np.array([9., 8, 7, 6, 5, 4, 3, 2, 1, 0])
    ok = [Deletion(s, y)(w, .3) == (3.0, 2.0), np.allclose(Deletion(np.zeros(10), y)(w, .4), (4, 1.2)),
          np.allclose(Deletion(np.minimum(s, 8), y)(w, .1), (1, .5)), np.allclose(Deletion(s, y)(w, 1.0), (10, 3))]
    v = np.array([2, 0, 1, 3, 1, 0, 1, 1, 0, 1]); r = np.repeat(np.arange(10), v)      # weights = repeated rows
    ok.append(np.allclose(Deletion(s, y)(v, .5), Deletion(s[r], y[r])(np.ones(len(r)), .5)))
    print(f"deletion self-test: {sum(ok)}/{len(ok)} pass")
    sys.exit(not all(ok))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
    cfg, P, A = (yaml.safe_load(open(x)) for x in (a.config, PAPER, ADD))
    E, U, scene = P["evaluation"], P["uncertainty"], cfg["scene"]
    sig = signal_table(P)
    for f in NEW:
        sig[f] = (f, A["signals"][f]["direction"], "addendum")
    base = cfg["out"][:-len(".parquet")]
    df = pd.read_parquet(cfg["out"], columns=["gaussian_id", "x", "y", "z", "opacity", "volume", "scale_max", "anisotropy", "view_count",
                                             "view_frac", "isolation", "contrib_ratio", "dist_to_reference", "unsupported"])
    for suffix, cols in (("_extra", ["mean_depth", "max_parallax_deg"]), ("_paper_baselines", ["splataudit_confidence", "refine_view_weight", "knn_mean_k16"]), ("_primu", NEW)):
        t = pd.read_parquet(base + suffix + ".parquet", columns=["gaussian_id"] + cols)
        assert np.array_equal(t.gaussian_id, df.gaussian_id)
        df[cols] = t[cols]
    seen = df.view_count.to_numpy() > 0
    side = U["block_side_spacing_mult"] * scene_spacing(cfg)
    old = pd.read_csv(f"out/reports/paper_v1/{scene}_auc.csv").set_index(["label", "signal"])
    scopes = {"L1": (seen, df.unsupported.to_numpy(), E["strata_L1"])}
    l2 = l2_scopes(scene, df.gaussian_id.to_numpy(), seen)
    for name, m in (l2[2] if l2 else {}).items():
        scopes[name] = (m, l2[0].unsupported_scan.to_numpy(), E["strata_L2"])
    T = {k: [] for k in ("auc", "strata", "delta", "redundancy", "deletion", "allviews")}
    print(f"[{scene}] seen N = {int(seen.sum()):,}; of these never visible (coverage 0): {int((df.primu_coverage_max[seen] == 0).sum()):,}")
    for name, (m, lab, S) in scopes.items():
        d, y = df[m].reset_index(drop=True), lab[m].astype(int)
        r, s, reps = evaluate_label(name, d, y, sig, S["n"], S["min_per_class"], U, side, E["suspicious_auc"])
        for x in r:
            if x["signal"] not in NEW:
                for c in ("auc_pooled", "auc_within_depth", "within_ci_lo", "within_ci_hi"):
                    if not np.isclose(x[c], old.loc[(name, x["signal"]), c], rtol=0, atol=1e-9, equal_nan=True):
                        sys.exit(f"STOP: {name} {x['signal']} {c} differs from the frozen table")
        print(f"  {name}: frozen signals reproduced (AUC and CI, 1e-9)")
        pt = {(x["signal"], k): x[c] for x in r for k, c in (("pooled", "auc_pooled"), ("within_depth", "auc_within_depth"))}
        T["auc"] += [x for x in r if x["signal"] in NEW]
        T["strata"] += [x for x in s if x["signal"] in NEW]
        T["delta"] += [x for x in deltas(name, reps, pt) if x["a"] in NEW or x["b"] in NEW]
        if name.startswith("L2"):
            T["deletion"] += deletion_cost(name, d, y, sig, [q / 100 for q in A["deletion_cost"]["shares_pct"]], U, side)
        av = base + "_primu_allviews.parquet"
        if os.path.exists(av):
            d2 = d.copy()
            d2[NEW] = pd.read_parquet(av, columns=NEW)[m].to_numpy()
            from confound import auc_mann_whitney
            from paper_evaluate import strata
            st, _ = strata(d.mean_depth.to_numpy(), S["n"])
            for f in NEW:
                v = [(int((st == k).sum()), auc_mann_whitney(-d2[f].to_numpy()[st == k], y[st == k])[0]) for k in range(S["n"])
                     if min(y[st == k].sum(), (1 - y[st == k]).sum()) >= S["min_per_class"]]
                T["allviews"].append(dict(label=name, signal=f, auc_within_40=pt[(f, "within_depth")], auc_within_all=np.average([b for _, b in v], weights=[n for n, _ in v]),
                                          auc_pooled_40=pt[(f, "pooled")], auc_pooled_all=auc_mann_whitney(-d2[f].to_numpy(), y)[0]))
    rk = {f: rankdata(df.loc[seen, c].to_numpy(np.float64)) for f, (c, _, _) in sig.items()}
    T["redundancy"] = [dict(signal=f, other=o, rho=np.corrcoef(rk[f], rk[o])[0, 1]) for f in NEW for o in sig if o != f]
    os.makedirs(OUT, exist_ok=True)
    for k, v in T.items():
        if v:
            t = pd.DataFrame(v); t.insert(0, "scene", scene); t.to_csv(f"{OUT}/{scene}_{k}.csv", index=False)
    if T["deletion"]:
        t = pd.DataFrame(T["deletion"])
        with pd.option_context("display.width", 220):
            for name, u in t.groupby("label"):
                print(f"\n  {name}: precision in % (recall in %) by share deleted; base rate {u.base_rate.iloc[0] * 100:.2f} %, N = {u.n_scope.iloc[0]:,}")
                u = u.assign(v=[f"{p * 100:.1f} ({r * 100:.1f})" for p, r in zip(u.precision, u.recall)])
                print(u.pivot(index="signal", columns="share_pct", values="v").loc[list(sig)].to_string() if set(u.signal) == set(sig) else u)
                print("  best possible:", ", ".join(f"{b * 100:.1f}" for b in u.drop_duplicates("share_pct").best_precision))
    print(f"wrote {OUT}/{scene}_*.csv")


if __name__ == "__main__":
    main()
