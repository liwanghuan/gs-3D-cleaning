#!/usr/bin/env python3
"""
Synthetic checks for src/paper_baselines.py (configs/paper_v1.yaml, A2).
Every check compares against a value computed by hand or by a brute-force
O(N^2) implementation written directly from the paper's definitions.

Usage: python src/checks_paper.py   (exit code 1 on any failure)
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paper_baselines import splataudit_confidence, refine_view_weight, knn_mean  # noqa: E402
from extract_features import quats_to_R  # noqa: E402

FAIL = []


def check(name, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")
    if not ok:
        FAIL.append(name)


def splataudit_bruteforce(xyz, scales, quats, opacity):
    """Direct transcription of SplatAudit Eqs. 3-8 (as resolved from its code)."""
    N = len(xyz)
    R = quats_to_R(quats.astype(np.float32)).astype(np.float64)
    Sinv = [R[k] @ np.diag(1 / scales[k].astype(np.float64) ** 2) @ R[k].T for k in range(N)]
    cover = np.zeros((N, N), bool)          # cover[i, j]: j's 3-sigma ellipsoid contains mu_i
    for i in range(N):
        for j in range(N):
            if i != j:
                d = xyz[i] - xyz[j]
                cover[i, j] = d @ Sinv[j] @ d < 9.0
    d_cnt = cover.sum(1)
    m_cnt = np.array([sum(cover[j, i] for j in np.nonzero(cover[i])[0]) for i in range(N)])
    s = np.full(N, 1 / 3)
    for i in range(N):
        J = np.nonzero(cover[i])[0]
        if len(J) >= 4:
            w = opacity[J].astype(np.float64)
            mu = (w[:, None] * xyz[J]).sum(0) / w.sum()
            C = ((w[:, None, None] * np.einsum("ni,nj->nij", xyz[J] - mu, xyz[J] - mu)).sum(0)
                 / w.sum())
            ev = np.clip(np.linalg.eigvalsh(C), 0, None)
            s[i] = ev[0] / ev.sum() if ev.sum() > 1e-12 else 1 / 3
    v = np.full(N, 1 / 3)
    for j in range(N):
        I = [i for i in np.nonzero(cover[:, j])[0] if d_cnt[i] >= 4]
        if I:
            v[j] = np.mean(s[I])
    conf = (1 - np.clip(3 * v, 0, 1)) * m_cnt / (d_cnt + 1)
    conf[d_cnt < 4] = 0
    return conf, d_cnt, m_cnt


def main():
    # 1. hand value: 5x5 planar grid, spacing 1, isotropic sigma 0.6 (3 sigma = 1.8)
    gx, gy = np.meshgrid(np.arange(5.0), np.arange(5.0))
    xyz = np.stack([gx.ravel(), gy.ravel(), np.zeros(25)], 1)
    xyz = np.vstack([xyz, [[100.0, 100.0, 100.0]]])          # + one isolated Gaussian
    N = len(xyz)
    scales = np.full((N, 3), 0.6)
    quats = np.tile([1.0, 0, 0, 0], (N, 1))
    opac = np.full(N, 0.8)
    conf, d, m = splataudit_confidence(xyz, scales, quats, opac, verbose=False)
    centre = 12                                                # (2, 2): 8 planar coverers
    check("splataudit hand: interior planar Gaussian, C = 8/9",
          abs(conf[centre] - 8 / 9) < 1e-12, f"(got {conf[centre]:.12f}, d={d[centre]}, m={m[centre]})")
    check("splataudit hand: isolated Gaussian, C = 0", conf[-1] == 0 and d[-1] == 0)

    # 2. brute force on a random anisotropic scene, incl. tiny chunks
    rng = np.random.default_rng(0)
    N = 400
    xyz = rng.uniform(0, 4, (N, 3))
    xyz[:200, 2] = rng.normal(0, 0.02, 200)                    # half on a plane
    scales = np.exp(rng.uniform(np.log(0.05), np.log(0.6), (N, 3)))
    q = rng.normal(size=(N, 4)); quats = q / np.linalg.norm(q, axis=1, keepdims=True)
    opac = rng.uniform(0.05, 1.0, N)
    ref, rd, rm = splataudit_bruteforce(xyz, scales, quats, opac)
    for mc, st in [(20_000_000, 50_000), (50, 7)]:
        got, gd, gm = splataudit_confidence(xyz, scales, quats, opac, verbose=False,
                                            max_candidates=mc, step=st)
        check(f"splataudit vs brute force (max_candidates={mc}, step={st})",
              np.array_equal(gd, rd) and np.array_equal(gm, rm) and np.allclose(got, ref, atol=1e-10),
              f"(max |diff| = {np.abs(got - ref).max():.2e}, edges = {rd.sum()}, "
              f"nonzero C = {(ref > 0).sum()})")

    # 3. REFINE hand value
    cam_front = dict(R=np.eye(3), t=np.zeros(3))
    cam_behind = dict(R=np.diag([1.0, -1.0, -1.0]), t=np.zeros(3))  # looks down -z
    w = refine_view_weight(np.array([[0.0, 0.0, 2.0]]), np.array([0.5]),
                           [cam_front, cam_behind], near=0.2)
    check("refine hand: 0.5 / (4 + 0.05) / 2 views", abs(w[0] - 0.5 / 4.05 / 2) < 1e-15, f"(got {w[0]})")

    # 4. kNN hand value
    k = knn_mean(np.array([[0.0, 0, 0], [1, 0, 0], [3, 0, 0]]), 2)
    check("knn_mean hand: [ (1+3)/2, (1+2)/2, (2+3)/2 ]", np.allclose(k, [2.0, 1.5, 2.5]), f"(got {k})")

    # 5. weighted AUC (bootstrap engine) vs explicit replication
    from paper_evaluate import WeightedAUC
    from confound import auc_mann_whitney
    rng = np.random.default_rng(1)
    sc = np.round(rng.normal(size=500), 1)                    # many ties
    yy = (rng.random(500) < 0.3).astype(int)
    f = WeightedAUC(sc, yy)
    check("weighted AUC, unit weights = Mann-Whitney",
          abs(f(np.ones(500)) - auc_mann_whitney(sc, yy)[0]) < 1e-12)
    w = rng.integers(0, 4, 500)
    rep = np.repeat(np.arange(500), w)
    check("weighted AUC, integer weights = replicated sample",
          abs(f(w.astype(float)) - auc_mann_whitney(sc[rep], yy[rep])[0]) < 1e-12)

    print(f"\n{len(FAIL)} failure(s)")
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
