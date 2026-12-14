#!/usr/bin/env python3
"""
Paper protocol v1 (configs/paper_v1.yaml, FROZEN 2026-12-14), main table for
one scene, at the frozen setting:

  1. reproduction check: view_frac and isolation must reproduce protocol v1
     (L1: out/reports/protocol_v1/<scene>_auc.csv within 1e-9; L2 on truck: the
     4-decimal T4 values). If not: stop.
  2. AUC of every signal (ours, simple baselines, published geometric, controls),
     pooled and within depth, against L1 (all scenes) and L2 raw / wire-excluded
     (truck), with spatial block-bootstrap 95 % CIs (200 resamples, cube side
     20 x median COLMAP spacing, seed 0; same resamples for every signal, so
     paired differences are valid).
  3. paired differences (A - B) for every pair of non-control signals, with CI
     and the frozen "beats" rule (CI excludes 0).
  4. redundancy: Spearman rho of every signal with view_frac and isolation.

Stratum edges and the "used" strata are fixed on the full sample and kept for
every resample. Writes out/reports/paper_v1/<scene>_{auc,strata,delta,redundancy}.csv.

Usage:
    python src/paper_evaluate.py --config configs/T1_<scene>.yaml
"""

import argparse
import itertools
import os
import sys

import numpy as np
import pandas as pd
import yaml
from scipy.spatial import cKDTree
from scipy.stats import rankdata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from confound import auc_mann_whitney  # noqa: E402
from extract_features import load_colmap  # noqa: E402

PAPER = "configs/paper_v1.yaml"
P1 = "configs/protocol_v1.yaml"

# column in the feature tables for each signal name of the config
COLUMN = {"tidi_isolation_k16": "knn_mean_k16"}


def signal_table(P):
    """name -> (column, direction, role) from the frozen config."""
    S = P["signals"]
    out = {}
    for grp in ("ours", "simple_baselines"):
        for k, v in S[grp].items():
            out[k] = (k, v["direction"], grp)
    for k, v in S["published_geometric"].items():
        if k == "vis4gs_view_coverage":       # = view_frac (changes log, 2026-12-14)
            continue
        out[k] = (COLUMN.get(k, k), v["direction"], "published")
    for k, v in S["controls"].items():
        out[k] = (k, v["direction"], "control:" + v["report"])
    return out


class WeightedAUC:
    """Tie-aware Mann-Whitney AUC under integer resampling weights, O(n) per call."""

    def __init__(self, s, y):
        o = np.argsort(s, kind="stable")
        ss = s[o]
        self.order = o
        self.g = np.concatenate([[0], np.cumsum(ss[1:] != ss[:-1])]).astype(np.int64)
        self.ng = int(self.g[-1]) + 1
        self.y = y[o].astype(np.float64)

    def __call__(self, w):
        ws = w[self.order]
        pos = np.bincount(self.g, ws * self.y, minlength=self.ng)
        neg = np.bincount(self.g, ws * (1.0 - self.y), minlength=self.ng)
        P, N = pos.sum(), neg.sum()
        if P == 0 or N == 0:
            return np.nan
        below = np.cumsum(neg) - neg
        return float((pos * (below + 0.5 * neg)).sum() / (P * N))


def strata(depth, n):
    edges = np.quantile(depth, np.linspace(0, 1, n + 1))
    return np.clip(np.searchsorted(edges, depth, side="right") - 1, 0, n - 1), edges


def scene_spacing(cfg):
    _, pts = load_colmap(cfg["colmap"], cfg["projection"]["train_max_width"],
                         cfg["eval_holdout"], cfg["projection"].get("train_height"))
    d, _ = cKDTree(pts).query(pts, k=2, workers=-1)
    return float(np.median(d[:, 1]))


def evaluate_label(name, d, y, sig, n_strata, min_pc, U, block_side, sus):
    """Point estimates, per-stratum AUCs and bootstrap replicates for one label scope."""
    st, edges = strata(d["mean_depth"].to_numpy(), n_strata)
    used = np.array([min(int(y[st == k].sum()), int((st == k).sum() - y[st == k].sum())) >= min_pc
                     for k in range(n_strata)])
    # spatial blocks and resample multiplicities (shared by all signals)
    cell = np.floor(d[["x", "y", "z"]].to_numpy(np.float64) / block_side).astype(np.int64)
    _, block = np.unique(cell, axis=0, return_inverse=True)
    block = block.ravel()
    B = int(block.max()) + 1
    rng = np.random.default_rng(U["seed"])
    mult = np.stack([np.bincount(rng.integers(0, B, B), minlength=B)
                     for _ in range(U["n_resamples"])])
    print(f"  [{name}] N = {len(d):,}, pos = {int(y.sum()):,}; strata used {int(used.sum())}/{n_strata}; "
          f"{B:,} blocks of side {block_side:.4g}")

    rows, srows, reps = [], [], {}
    for f, (col, direc, role) in sig.items():
        if role == "control:L2_only" and not name.startswith("L2"):
            continue
        s = d[col].to_numpy(np.float64)
        s = s if direc == "high" else -s
        a_pool = auc_mann_whitney(s, y)[0]
        ws_, as_ = [], []
        for k in range(n_strata):
            m = st == k
            ak = auc_mann_whitney(s[m], y[m])[0] if used[k] else np.nan
            srows.append(dict(label=name, signal=f, stratum=k + 1, depth_lo=edges[k],
                              depth_hi=edges[k + 1], N=int(m.sum()), n_pos=int(y[m].sum()), auc=ak))
            if used[k]:
                ws_.append(int(m.sum())); as_.append(ak)
        within = float(np.average(as_, weights=ws_)) if (ws_ and role != "control:pooled_only") else np.nan

        # bootstrap: pooled and within depth under the same block weights
        pooled_f = WeightedAUC(s, y)
        strat_f = [(k, WeightedAUC(s[st == k], y[st == k]), np.nonzero(st == k)[0])
                   for k in range(n_strata) if used[k]]
        rp, rw = np.empty(len(mult)), np.empty(len(mult))
        for r, mb in enumerate(mult):
            w = mb[block].astype(np.float64)
            rp[r] = pooled_f(w)
            if np.isnan(within):
                rw[r] = np.nan
                continue
            vals, wts = [], []
            for k, fk, idx in strat_f:
                v = fk(w[idx])
                if not np.isnan(v):
                    vals.append(v); wts.append(w[idx].sum())
            rw[r] = np.average(vals, weights=wts) if vals else np.nan
        reps[f] = (rp, rw, role)
        q = lambda x: np.nanpercentile(x, [2.5, 97.5]) if np.isfinite(x).any() else (np.nan, np.nan)
        (pl, ph), (wl, wh) = q(rp), q(rw)
        flag = (a_pool > sus) or any(x > sus for x in as_)
        rows.append(dict(label=name, signal=f, role=role, artefact_if=direc,
                         auc_pooled=a_pool, pooled_ci_lo=pl, pooled_ci_hi=ph,
                         auc_within_depth=within, within_ci_lo=wl, within_ci_hi=wh,
                         strata_used=int(used.sum()),
                         strata_below_0_5=int(np.sum(np.array(as_) < 0.5)),
                         n_pos=int(y.sum()), n_neg=int(len(y) - y.sum()), suspicious=flag))
        print(f"    {f:<24} pooled {a_pool:.4f} [{pl:.4f}, {ph:.4f}]   "
              f"within {within:.4f} [{wl:.4f}, {wh:.4f}]" + ("   !! >0.98" if flag else ""))
    return rows, srows, reps


def deltas(name, reps, point):
    out = []
    names = [f for f, (_, _, role) in reps.items() if not role.startswith("control")]
    for a, b in itertools.combinations(names, 2):
        for kind, i in (("within_depth", 1), ("pooled", 0)):
            da = reps[a][i] - reps[b][i]
            if not np.isfinite(da).any():
                continue
            lo, hi = np.nanpercentile(da, [2.5, 97.5])
            pa, pb = point[(a, kind)], point[(b, kind)]
            out.append(dict(label=name, kind=kind, a=a, b=b, delta=pa - pb, ci_lo=lo, ci_hi=hi,
                            verdict=("a beats b" if lo > 0 else "b beats a" if hi < 0 else "no difference")))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config))
    P = yaml.safe_load(open(PAPER))
    E1 = yaml.safe_load(open(P1))["evaluation"]
    E, U = P["evaluation"], P["uncertainty"]
    scene = cfg["scene"]
    sig = signal_table(P)
    sus = E["suspicious_auc"]

    t1 = pd.read_parquet(cfg["out"], columns=[
        "gaussian_id", "x", "y", "z", "opacity", "volume", "scale_max", "anisotropy",
        "view_count", "view_frac", "isolation", "contrib_ratio", "dist_to_reference", "unsupported"])
    ex = pd.read_parquet(cfg["out"].replace(".parquet", "_extra.parquet"),
                         columns=["gaussian_id", "mean_depth", "max_parallax_deg"])
    bl = pd.read_parquet(cfg["out"].replace(".parquet", "_paper_baselines.parquet"))
    for o in (ex, bl):
        assert np.array_equal(o.gaussian_id.to_numpy(), t1.gaussian_id.to_numpy())
    df = pd.concat([t1, ex.drop(columns="gaussian_id"), bl.drop(columns="gaussian_id")], axis=1)
    seen = df.view_count.to_numpy() > 0
    spacing = scene_spacing(cfg)
    side = U["block_side_spacing_mult"] * spacing
    print(f"[{scene}] N = {len(df):,}; unseen excluded = {int((~seen).sum()):,}; "
          f"median COLMAP spacing = {spacing:.5g}")

    rows, srows, drows = [], [], []

    def run(name, scope, y, n, mpc):
        r, s, reps = evaluate_label(name, df[scope].reset_index(drop=True), y, sig, n, mpc, U, side, sus)
        point = {}
        for x in r:
            point[(x["signal"], "pooled")] = x["auc_pooled"]
            point[(x["signal"], "within_depth")] = x["auc_within_depth"]
        return r, s, deltas(name, reps, point)

    # ---- L1
    v1 = pd.read_csv(f"out/reports/protocol_v1/{scene}_auc.csv").set_index("feature")
    r, s, dl = run("L1", seen, df.unsupported.to_numpy()[seen].astype(int),
                   E["strata_L1"]["n"], E["strata_L1"]["min_per_class"])
    for f in ("view_frac", "isolation"):
        got = next(x for x in r if x["signal"] == f)
        for col in ("auc_pooled", "auc_within_depth"):
            if abs(got[col] - v1.loc[f, col]) > 1e-9:
                sys.exit(f"STOP: reproduction failed, L1 {f} {col}: {got[col]} vs v1 {v1.loc[f, col]}")
    print("  reproduction check L1 (view_frac, isolation; pooled and within depth): PASS")
    rows += r; srows += s; drows += dl

    # ---- L2 (truck)
    if scene == "truck":
        from layer_split import layer_wire_rest
        lab = pd.read_parquet(yaml.safe_load(open("configs/L2_scan_label.yaml"))["out"])
        assert np.array_equal(lab.gaussian_id.to_numpy(), df.gaussian_id.to_numpy())
        wire_idx, _ = layer_wire_rest("configs/layer_split.yaml")
        wire = np.zeros(len(df), bool); wire[wire_idx] = True
        expect = {"L2_raw": {"view_frac": (0.8610, 0.7104), "isolation": (0.5718, 0.7801)},
                  "L2_wire_excluded": {"view_frac": (0.7596, 0.7050), "isolation": (0.7782, 0.8345)}}
        for name, excl in (("L2_raw", False), ("L2_wire_excluded", True)):
            scope = lab.in_crop.to_numpy() & seen & (~wire if excl else True)
            y2 = lab.unsupported_scan[scope].astype(int).to_numpy()
            r, s, dl = run(name, scope, y2, E["strata_L2"]["n"], E["strata_L2"]["min_per_class"])
            for f, (ep, ew) in expect[name].items():
                got = next(x for x in r if x["signal"] == f)
                if round(got["auc_pooled"], 4) != ep or round(got["auc_within_depth"], 4) != ew:
                    sys.exit(f"STOP: reproduction failed, {name} {f}: "
                             f"{got['auc_pooled']:.4f}/{got['auc_within_depth']:.4f} vs {ep}/{ew}")
            print(f"  reproduction check {name} (view_frac, isolation): PASS")
            rows += r; srows += s; drows += dl

    # ---- redundancy (seen Gaussians)
    rk = {f: rankdata(df.loc[seen, col].to_numpy(np.float64)) for f, (col, _, _) in sig.items()}
    red = [dict(signal=f, rho_view_frac=np.corrcoef(rk[f], rk["view_frac"])[0, 1],
                rho_isolation=np.corrcoef(rk[f], rk["isolation"])[0, 1]) for f in sig]

    os.makedirs("out/reports/paper_v1", exist_ok=True)
    for nm, data in (("auc", rows), ("strata", srows), ("delta", drows), ("redundancy", red)):
        t = pd.DataFrame(data); t.insert(0, "scene", scene)
        t.to_csv(f"out/reports/paper_v1/{scene}_{nm}.csv", index=False)
    t = pd.DataFrame(rows)
    if t.suspicious.any():
        print("!! AUC above", sus, "for:", ", ".join(f"{a}/{b}" for a, b in
              zip(t.label[t.suspicious], t.signal[t.suspicious])), "-> shared-input check required")
    with pd.option_context("display.width", 250, "display.float_format", "{:.3f}".format):
        print(pd.DataFrame(red).to_string(index=False))
    print(f"wrote out/reports/paper_v1/{scene}_*.csv")


if __name__ == "__main__":
    main()
