#!/usr/bin/env python3
"""
Does this machine reproduce the committed results of an official run? (reproduction_check of
configs/new_parts_analysis_v1.yaml). Compares the tables just written with the version in git.

Usage:  python src/compare_reproduction.py Barn      # exit code 1 = STOP
"""
import io
import subprocess
import sys

import numpy as np
import pandas as pd
import yaml

R = yaml.safe_load(open("configs/new_parts_analysis_v1.yaml"))["reproduction_check"]
TEXT = {"verdict", "label", "signal", "role", "artefact_if", "a", "b", "kind", "scene", "subset", "group", "method_control", "feature"}
COUNT = {"n_pos", "n_neg", "n", "n_pos_far", "n_far", "N"}
SKIP = {"n_with_valid_view", "n_not_inside_any_view", "suspicious", "median_valid_views", "median_behind_fraction"}


def committed(path):
    return pd.read_csv(io.StringIO(subprocess.run(["git", "show", f"HEAD:{path}"], check=True, capture_output=True, text=True).stdout))


def compare(new, old, keys, what):
    """List of problems; prints the largest differences."""
    bad = []
    m = old.merge(new, on=keys, how="outer", suffixes=("_old", "_new"), indicator=True)
    if (m._merge != "both").any() or len(m) != len(old):
        return [f"{what}: rows differ ({len(old)} committed, {len(new)} new)"]
    worst = {"value": 0.0, "count": 0.0, "gaussians": 0.0}
    for c in old.columns:
        if c in keys or c in SKIP:
            continue
        if c not in new.columns:
            bad.append(f"{what}: column {c} is missing"); continue
        a, b = m[f"{c}_old"], m[f"{c}_new"]
        if c in TEXT:
            if not (a.fillna("") == b.fillna("")).all():
                bad.append(f"{what}: {c} differs in {int((a.fillna('') != b.fillna('')).sum())} rows")
            continue
        a, b = a.to_numpy(float), b.to_numpy(float)
        if not np.array_equal(np.isnan(a), np.isnan(b)):
            bad.append(f"{what}: {c} is missing in different rows"); continue
        d = np.abs(a - b)
        if c.startswith("share_"):              # check A: shares of groups of n Gaussians
            d, tol, k = d * m["n_old"].to_numpy(float), R["share_tolerance_gaussians"] + 1e-6, "gaussians"
        elif c in COUNT:
            d, tol, k = d / np.maximum(np.abs(a), 1), R["count_tolerance_rel"], "count"
        else:
            tol, k = R["auc_tolerance"], "value"
        x = float(np.nanmax(d)) if np.isfinite(d).any() else 0.0
        worst[k] = max(worst[k], x)
        if x > tol:
            bad.append(f"{what}: {c} differs by {x:.3g} (tolerance {tol})")
    print(f"{what}: {len(old)} rows; largest difference {worst['value']:.3g}, counts {worst['count']:.3g} (relative)" + (f", shares {worst['gaussians']:.2g} Gaussians" if worst["gaussians"] else ""))
    return bad


def main(s):
    pv, lv, nv = "out/reports/paper_v1", "out/reports/laser_v1", "out/reports/new_parts_v1"
    bad = compare(pd.read_csv(f"{pv}/{s}_auc.csv"), committed(f"{pv}/{s}_auc.csv"), ["label", "signal"], "paper_v1 AUC")
    bad += compare(pd.read_csv(f"{pv}/{s}_delta.csv"), committed(f"{pv}/{s}_delta.csv"), ["label", "kind", "a", "b"], "paper_v1 pairs")
    for f, keys in (("near_threshold_auc", ["subset", "signal"]), ("near_threshold_delta", ["subset", "kind", "a", "b"]),
                    ("behind_surface", ["group"]), ("behind_surface_v2", ["group"])):
        old = committed(f"{lv}/{f}.csv")
        bad += compare(pd.read_csv(f"{nv}/{s}_{f}.csv"), old[old.scene == s].reset_index(drop=True), keys, f)
    print("\n".join(["STOP: this machine does not reproduce the Mac:"] + bad) if bad else f"REPRODUCTION_OK {s}")
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]) if len(sys.argv) == 2 else __doc__)
