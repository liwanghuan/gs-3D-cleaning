#!/usr/bin/env python3
"""
Hypothesis C of configs/laser_scenes_v1.yaml: is the advantage of isolation over
view_frac larger near the cameras than far from them, against the laser label?

Usage:
    python src/near_far_test.py --config configs/T1_<scene>.yaml    # one scene
    python src/near_far_test.py --summary                           # decision over the new scenes
    python src/near_far_test.py --selftest
Writes out/reports/laser_v1/<scene>_near_far.csv and ..._strata.csv.
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from confound import auc_mann_whitney  # noqa: E402
from paper_evaluate import WeightedAUC, scene_spacing, strata  # noqa: E402

L = yaml.safe_load(open("configs/laser_scenes_v1.yaml"))
P = yaml.safe_load(open("configs/paper_v1.yaml"))
OUT = "out/reports/laser_v1"
HC = L["hypothesis_C"]


def contrast(d, y, n, mpc, block=None):
    """C = D_near - D_far over the usable strata; bootstrap CI if blocks are given."""
    iso, vf = d.isolation.to_numpy(float), -d.view_frac.to_numpy(float)   # directions of paper_v1
    st, _ = strata(d.mean_depth.to_numpy(), n)
    rows = []
    for k in range(n):
        m = st == k
        p = int(y[m].sum()); usable = min(p, int(m.sum()) - p) >= mpc
        a, b = (auc_mann_whitney(s[m], y[m])[0] if usable else np.nan for s in (iso, vf))
        rows.append(dict(stratum=k + 1, N=int(m.sum()), n_pos=p, usable=usable, auc_isolation=a, auc_view_frac=b, D=a - b))
    use = [r for r in rows if r["usable"]]
    if len(use) < 2:
        return dict(testable=False, usable_strata=len(use)), rows
    near, far = use[0], use[-1]
    r = dict(testable=True, usable_strata=len(use), near=near["stratum"], far=far["stratum"],
             D_near=near["D"], D_far=far["D"], C=near["D"] - far["D"], crossover=bool(near["D"] > 0 > far["D"]))
    if block is not None:
        U = P["uncertainty"]
        B = int(block.max()) + 1
        rng = np.random.default_rng(U["seed"])
        f = []
        for x in (near, far):
            i = np.nonzero(st == x["stratum"] - 1)[0]
            f.append((i, WeightedAUC(iso[i], y[i]), WeightedAUC(vf[i], y[i])))
        rep = []
        for _ in range(U["n_resamples"]):
            w = np.bincount(rng.integers(0, B, B), minlength=B)[block].astype(float)
            dn, df = (a(w[i]) - b(w[i]) for i, a, b in f)
            rep.append(dn - df)
        r["ci_lo"], r["ci_hi"] = np.nanpercentile(rep, [2.5, 97.5])
        r["n_resamples_valid"] = int(np.isfinite(rep).sum())
    return r, rows


def decide(results):
    """results: {scene: C, or None if not testable} for the new scenes."""
    c = [v for v in results.values() if v is not None]
    up = sum(v > 0 for v in c)
    if len(c) == 5 and up == 5:
        return "supported"
    if c and up <= len(c) / 2:
        return "contradicted"
    return "inconclusive"


def selftest():
    assert decide(dict(zip("abcde", [.1] * 5))) == "supported"
    assert decide(dict(zip("abcde", [.1] * 4 + [-.1]))) == "inconclusive"
    assert decide(dict(zip("abcde", [.1] * 2 + [-.1] * 3))) == "contradicted"
    assert decide(dict(zip("abcd", [.1] * 4))) == "inconclusive"
    assert decide(dict(zip("abcde", [.1] * 4 + [None]))) == "inconclusive"
    assert decide({}) == "inconclusive"
    # synthetic scene: isolation informative only near, view_frac only far -> C > 0; swapped -> C < 0
    rng = np.random.default_rng(0)
    n = 50_000
    z, y = np.sort(rng.random(n)), (rng.random(n) < .1).astype(int)
    for near_iso in (True, False):
        on = (z < .5) == near_iso
        d = pd.DataFrame(dict(mean_depth=z, isolation=rng.normal(size=n) + 2 * y * on, view_frac=rng.normal(size=n) - 2 * y * ~on))
        r, _ = contrast(d, y, 5, 100)
        assert r["testable"] and (r["C"] > 0) == near_iso and r["crossover"] == near_iso, r
    assert not contrast(d, np.zeros(n, int), 5, 100)[0]["testable"]
    print("selftest: all 9 checks passed")


def run(cfg_path):
    cfg = yaml.safe_load(open(cfg_path))
    scene = cfg["scene"]
    df = pd.read_parquet(cfg["out"], columns=["gaussian_id", "x", "y", "z", "view_count", "view_frac", "isolation"])
    ex = pd.read_parquet(cfg["out"].replace(".parquet", "_extra.parquet"), columns=["gaussian_id", "mean_depth"])
    lab = pd.read_parquet(cfg["out"].replace(".parquet", "_L2_label.parquet"))
    for o in (ex, lab):
        assert np.array_equal(o.gaussian_id.to_numpy(), df.gaussian_id.to_numpy())
    df["mean_depth"] = ex.mean_depth
    scopes = {"L2_raw": lab.in_crop.to_numpy() & (df.view_count.to_numpy() > 0)}
    if scene == L["scenes"]["generating_scene"]:
        wire = np.loadtxt("configs/wire_ids_truck.txt", dtype=int)
        scopes["L2_wire_excluded"] = scopes["L2_raw"] & ~df.gaussian_id.isin(wire).to_numpy()
        print("truck generated hypothesis C: this run checks the code and is not a test")
    tau = yaml.safe_load(open("configs/L2_scan_label.yaml"))["tau_scan_m"] if scene == "truck" else cfg["tau_scan_m"]
    side = P["uncertainty"]["block_side_spacing_mult"] * scene_spacing(cfg)
    S, out, srows = HC["strata"], [], []
    for name, m in scopes.items():
        d = df[m].reset_index(drop=True)
        dist = lab.dist_to_scan_m[m].to_numpy()
        _, block = np.unique(np.floor(d[["x", "y", "z"]].to_numpy(float) / side).astype(np.int64), axis=0, return_inverse=True)
        for f, n in ((1.0, S["n"]), (0.5, S["n"]), (2.0, S["n"]), (1.0, 3), (1.0, 10)):
            y = (dist > f * tau).astype(int)
            primary = f == 1.0 and n == S["n"]
            if primary:
                assert np.array_equal(y, lab.unsupported_scan[m].to_numpy(dtype=int)), "label does not match tau"
            r, rows = contrast(d, y, n, S["min_per_class"], block.ravel() if primary else None)
            out.append(dict(scene=scene, label=name, primary=primary, tau_factor=f, n_strata=n, N=len(y), n_pos=int(y.sum()), **r))
            if primary:
                srows += [dict(scene=scene, label=name, **x) for x in rows]
    os.makedirs(OUT, exist_ok=True)
    o, s = pd.DataFrame(out), pd.DataFrame(srows)
    o.to_csv(f"{OUT}/{scene}_near_far.csv", index=False); s.to_csv(f"{OUT}/{scene}_near_far_strata.csv", index=False)
    with pd.option_context("display.width", 260, "display.max_columns", 30, "display.float_format", "{:.4f}".format):
        print(s.to_string(index=False)); print(); print(o.to_string(index=False))


def summary():
    res = {}
    for s in L["scenes"]["order"]:
        p = f"{OUT}/{s}_near_far.csv"
        if not os.path.exists(p):
            print(f"{s}: not run"); continue
        r = pd.read_csv(p); r = r[r.primary & (r.label == "L2_raw")].iloc[0]
        res[s] = float(r.C) if r.testable else None
        print(f"{s}: " + (f"C = {r.C:+.4f} [{r.ci_lo:+.4f}, {r.ci_hi:+.4f}], N = {r.N:,}, n_pos = {r.n_pos:,}" if r.testable else "not testable"))
    print(f"{len(res)} of {len(L['scenes']['order'])} scenes run; decision: {decide(res) if res else 'none yet'}")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--config"); a.add_argument("--summary", action="store_true"); a.add_argument("--selftest", action="store_true")
    a = a.parse_args()
    if a.selftest: selftest()
    elif a.summary: summary()
    elif a.config: run(a.config)
    else: sys.exit("give --config, --summary or --selftest")
