#!/usr/bin/env python3
"""
Protocol v2 evaluation of one scene (configs/protocol_v2.yaml, FROZEN
2026-12-02). Labels grade the cluster features; they never built them.

For every link multiplier (primary + sensitivity):
  - reproduction check: baselines view_frac and isolation must reproduce v1
    (L1 from out/reports/protocol_v1/<scene>_auc.csv; L2 on truck from the T4
    stdout files). If not: stop.
  - per-Gaussian AUC (pooled, within depth, per stratum) of each cluster
    feature and the two baselines, against L1 (all scenes) and against
    L2 raw / wire-excluded (truck)
  - cluster-level description: where the label's positives sit (main vs
    candidate clusters)

Writes out/reports/protocol_v2/<scene>_auc_link<m>.csv, _strata_link<m>.csv,
_desc_link<m>.csv.

Usage:
    python src/v2_evaluate.py --config configs/T1_<scene>.yaml
"""

import argparse
import os
import sys
import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from confound import auc_mann_whitney  # noqa: E402

PROTOCOL = "configs/protocol_v2.yaml"
P1 = "configs/protocol_v1.yaml"
BASE = {"view_frac": "low", "isolation": "high"}


def strata(depth, n):
    edges = np.quantile(depth, np.linspace(0, 1, n + 1))
    return np.clip(np.searchsorted(edges, depth, side="right") - 1, 0, n - 1), edges


def evaluate(d, y, dirs, n_strata, min_pc, label, suspicious):
    st, edges = strata(d["mean_depth"].to_numpy(), n_strata)
    rows, srows = [], []
    used = []
    for k in range(n_strata):
        m = st == k
        npos, nneg = int(y[m].sum()), int(m.sum() - y[m].sum())
        used.append(min(npos, nneg) >= min_pc)
    used = np.array(used)
    for f, direc in dirs.items():
        s = d[f].to_numpy(np.float64)
        s = s if direc == "high" else -s
        a, npos, nneg = auc_mann_whitney(s, y)
        ws, aucs = [], []
        for k in range(n_strata):
            m = st == k
            ak = auc_mann_whitney(s[m], y[m])[0] if used[k] else np.nan
            srows.append(dict(label=label, feature=f, stratum=k + 1, depth_lo=edges[k],
                              depth_hi=edges[k + 1], N=int(m.sum()), n_pos=int(y[m].sum()),
                              auc=ak))
            if used[k]:
                ws.append(m.sum()); aucs.append(ak)
        within = float(np.average(aucs, weights=ws)) if ws else np.nan
        flag = (a > suspicious) or any(x > suspicious for x in aucs)
        rows.append(dict(label=label, feature=f, artefact_if=direc, auc_pooled=a,
                         auc_within_depth=within, strata_used=int(used.sum()),
                         strata_below_0_5=int(np.sum(np.array(aucs) < 0.5)),
                         n_pos=npos, n_neg=nneg, suspicious=flag))
    return rows, srows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config))
    P = yaml.safe_load(open(PROTOCOL))
    E1 = yaml.safe_load(open(P1))["evaluation"]
    scene = cfg["scene"]
    feats = {k: v["direction"] for k, v in P["cluster_features"].items()
             if isinstance(v, dict) and v.get("direction") in ("high", "low")}
    dirs = dict(feats, **BASE)
    sus = E1["suspicious_auc"]
    os.makedirs("out/reports/protocol_v2", exist_ok=True)

    t1 = pd.read_parquet(cfg["out"], columns=["gaussian_id", "view_count", "view_frac",
                                               "isolation", "unsupported"])
    ex = pd.read_parquet(cfg["out"].replace(".parquet", "_extra.parquet"),
                         columns=["gaussian_id", "mean_depth"])
    assert np.array_equal(t1.gaussian_id.to_numpy(), ex.gaussian_id.to_numpy())
    base = pd.concat([t1, ex[["mean_depth"]]], axis=1)
    seen = base.view_count.to_numpy() > 0
    v1 = pd.read_csv(f"out/reports/protocol_v1/{scene}_auc.csv").set_index("feature")

    l2 = None
    if scene == "truck":
        from layer_split import layer_wire_rest
        lab = pd.read_parquet(yaml.safe_load(open("configs/L2_scan_label.yaml"))["out"])
        assert np.array_equal(lab.gaussian_id.to_numpy(), t1.gaussian_id.to_numpy())
        wire_idx, _ = layer_wire_rest("configs/layer_split.yaml")
        wire = np.zeros(len(t1), bool); wire[wire_idx] = True
        t4 = yaml.safe_load(open("configs/T4_floaters.yaml"))
        l2 = dict(y=lab.unsupported_scan, in_crop=lab.in_crop.to_numpy(), wire=wire,
                  n=t4["n_strata"], min_pc=t4["min_per_class"])
        expect_l2 = {"L2_raw": {"view_frac": (0.8610, 0.7104), "isolation": (0.5718, 0.7801)},
                     "L2_wire_excluded": {"view_frac": (0.7596, 0.7050),
                                          "isolation": (0.7782, 0.8345)}}

    K = P["clustering"]
    for mult in [K["link_spacing_mult"]] + list(K["sensitivity_link_mults"]):
        tag = f"{mult:g}".replace(".", "p")
        v2 = pd.read_parquet(cfg["out"].replace(".parquet", f"_v2_link{tag}.parquet"))
        assert np.array_equal(v2.gaussian_id.to_numpy(), t1.gaussian_id.to_numpy())
        df = pd.concat([base, v2.drop(columns="gaussian_id")], axis=1)
        print(f"\n=========== [{scene}] link {mult} x spacing")

        rows, srows = [], []
        # ---- L1, seen Gaussians, v1 strata
        d = df[seen].reset_index(drop=True)
        y = d.unsupported.to_numpy()
        r, s = evaluate(d, y, dirs, E1["depth_strata"]["n"], E1["depth_strata"]["min_per_class"],
                        "L1", sus)
        rows += r; srows += s
        for f in BASE:
            got = next(x for x in r if x["feature"] == f)
            for col in ("auc_pooled", "auc_within_depth"):
                if abs(got[col] - v1.loc[f, col]) > 1e-9:
                    sys.exit(f"STOP: reproduction failed, L1 {f} {col}: {got[col]} vs v1 {v1.loc[f, col]}")
        print("reproduction check L1 (view_frac, isolation; pooled and within depth): PASS")

        # ---- L2 on truck
        if l2 is not None:
            for name, excl in (("L2_raw", False), ("L2_wire_excluded", True)):
                scope = l2["in_crop"] & seen & (~l2["wire"] if excl else True)
                d2 = df[scope].reset_index(drop=True)
                y2 = l2["y"][scope].astype(int).to_numpy()
                r, s = evaluate(d2, y2, dirs, l2["n"], l2["min_pc"], name, sus)
                rows += r; srows += s
                for f, (ep, ew) in expect_l2[name].items():
                    got = next(x for x in r if x["feature"] == f)
                    if round(got["auc_pooled"], 4) != ep or round(got["auc_within_depth"], 4) != ew:
                        sys.exit(f"STOP: reproduction failed, {name} {f}: "
                                 f"{got['auc_pooled']:.4f}/{got['auc_within_depth']:.4f} vs {ep}/{ew}")
                print(f"reproduction check {name} (view_frac, isolation): PASS")

        t = pd.DataFrame(rows); t.insert(0, "scene", scene); t.insert(1, "link_mult", mult)
        st = pd.DataFrame(srows); st.insert(0, "scene", scene); st.insert(1, "link_mult", mult)
        with pd.option_context("display.width", 250, "display.max_columns", None,
                               "display.float_format", "{:.4f}".format):
            print(t.drop(columns=["scene", "link_mult"]).to_string(index=False))
        if t.suspicious.any():
            print("!! AUC above", sus, "for:", ", ".join(f"{a}/{b}" for a, b in
                  zip(t.label[t.suspicious], t.feature[t.suspicious])), "-> shared-input check required")

        # ---- cluster-level description (seen Gaussians)
        desc = []
        labels = [("L1", seen, df.unsupported.to_numpy().astype(bool))]
        if l2 is not None:
            y2all = l2["y"].to_numpy(dtype=float, na_value=np.nan)
            sc = l2["in_crop"] & seen
            labels += [("L2_raw", sc, y2all == 1),
                       ("L2_wire_excluded", sc & ~l2["wire"], y2all == 1)]
        cand = ~df.is_main.to_numpy()
        for name, sc, pos in labels:
            p, c = pos & sc, cand & sc
            desc.append(dict(scene=scene, link_mult=mult, label=name, N_scope=int(sc.sum()),
                             n_pos=int(p.sum()), cand_N=int(c.sum()),
                             cand_share_of_scope=c.sum() / max(sc.sum(), 1),
                             pos_in_cand=int((p & cand).sum()),
                             share_of_pos_in_cand=(p & cand).sum() / max(p.sum(), 1),
                             pos_rate_in_cand=(p & cand).sum() / max(c.sum(), 1),
                             pos_rate_in_main=(p & ~cand).sum() / max((sc & ~cand).sum(), 1)))
        dd = pd.DataFrame(desc)
        with pd.option_context("display.width", 250, "display.max_columns", None,
                               "display.float_format", "{:.4f}".format):
            print(dd.drop(columns=["scene", "link_mult"]).to_string(index=False))
        t.to_csv(f"out/reports/protocol_v2/{scene}_auc_link{tag}.csv", index=False)
        st.to_csv(f"out/reports/protocol_v2/{scene}_strata_link{tag}.csv", index=False)
        dd.to_csv(f"out/reports/protocol_v2/{scene}_desc_link{tag}.csv", index=False)


if __name__ == "__main__":
    main()
