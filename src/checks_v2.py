#!/usr/bin/env python3
"""
Synthetic checks for the protocol v2 cluster code (src/v2_clusters.py), run
before it touches real data. A known scene: a flat grid (the main surface),
a detached blob, a detached straight line, and a singleton, with hand-set
view masks. Every assertion has an exact expected value.

Usage:
    python src/checks_v2.py
"""

import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v2_clusters import knn, components, cluster_features  # noqa: E402


def main():
    rng = np.random.default_rng(0)
    gx, gy = np.meshgrid(np.arange(60.0), np.arange(60.0))
    plane = np.stack([gx.ravel(), gy.ravel(), np.zeros(gx.size)], 1)        # 3,600, step 1
    blob = np.array([30.0, 30.0, 10.0]) + rng.uniform(-0.2, 0.2, (40, 3))   # 40
    line = np.stack([10.0 + 0.5 * np.arange(20), np.full(20, 5.0), np.full(20, 20.0)], 1)
    single = np.array([[45.0, 45.0, 40.0]])
    xyz = np.concatenate([plane, blob, line, single]).astype(np.float32)
    N = len(xyz)
    sl = dict(plane=slice(0, 3600), blob=slice(3600, 3640), line=slice(3640, 3660),
              single=slice(3660, 3661))

    # views: plane seen by 0,1,2; blob by 0 only; line: first half by 0, second by 1; single none
    mask = np.zeros(N, np.uint64)
    mask[sl["plane"]] = np.uint64(0b111)
    mask[sl["blob"]] = np.uint64(0b001)
    mask[3640:3650] = np.uint64(0b001)
    mask[3650:3660] = np.uint64(0b010)
    centers = [np.array([30.0, -100.0, 50.0]), np.array([30.0, 160.0, 50.0]),
               np.array([-100.0, 30.0, 50.0])]

    spacing = 1.0
    dist, idx = knn(xyz, 8)
    nC, labels, _ = components(dist, idx, 1.0 * spacing)
    assert nC == 4, nC
    lab = {k: set(labels[s]) for k, s in sl.items()}
    assert all(len(v) == 1 for v in lab.values()), lab
    t, main = cluster_features(labels, xyz, np.ones(N, np.float32), mask, centers, spacing, 3)
    row = {k: t.iloc[next(iter(lab[k]))] for k in sl}
    assert main == next(iter(lab["plane"]))
    print("components: 4 (plane = main, blob, line, singleton): PASS")

    assert row["plane"].n_members == 3600 and row["blob"].n_members == 40
    assert row["line"].n_members == 20 and row["single"].n_members == 1

    # detachment = min member distance to the plane (z = 0), in spacing units
    def brute(pts):   # min distance from any point to any plane point, brute force
        P = plane.astype(np.float32).astype(np.float64)
        Q = pts.astype(np.float32).astype(np.float64)
        return min(np.sqrt(((P - q) ** 2).sum(1)).min() for q in Q)
    assert row["plane"].detachment == 0
    for k, pts in (("blob", blob), ("line", line), ("single", single)):
        assert np.isclose(row[k].detachment, brute(pts), atol=1e-5), (k, row[k].detachment, brute(pts))
    assert np.isclose(row["line"].detachment, 20.0, atol=1e-5)   # line sits over grid points
    print("detachment (against brute force): PASS")

    assert row["line"].union_n_views == 2 and row["blob"].union_n_views == 1
    assert row["plane"].union_n_views == 3 and row["single"].union_n_views == 0
    assert np.isclose(row["line"].union_view_frac, 2 / 3)
    print("union of seeing views: PASS")

    # parallax at the line centroid between cameras 0 and 1
    mu = line.mean(0)
    u0 = centers[0] - mu; u1 = centers[1] - mu
    ang = np.degrees(np.arccos(u0 @ u1 / np.linalg.norm(u0) / np.linalg.norm(u1)))
    assert np.isclose(row["line"].union_max_parallax_deg, ang, atol=1e-4), (row["line"].union_max_parallax_deg, ang)
    assert row["blob"].union_max_parallax_deg == 0 and row["single"].union_max_parallax_deg == 0
    assert np.isclose(row["blob"].union_angular_spread, 0.0, atol=1e-9)
    assert np.isnan(row["single"].union_angular_spread)
    print(f"parallax (line {ang:.4f} deg) and angular spread: PASS")

    assert row["line"].linearity > 0.999999
    assert np.isnan(row["single"].linearity) and np.isnan(row["single"].extent)
    # line of 20 points, step 0.5: std along x = 0.5 * std(0..19)
    assert np.isclose(row["line"].extent, 0.5 * np.arange(20).std(), atol=1e-5)
    print("linearity and extent: PASS")

    # link radius is inclusive and the graph is symmetric: at r slightly below 1
    # the grid falls apart into singletons
    nC2, _, _ = components(dist, idx, 0.999)
    assert nC2 > 3600, nC2
    print("radius test (0.999 x step splits the grid): PASS")
    print("ALL PASS")


if __name__ == "__main__":
    main()
