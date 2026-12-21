#!/usr/bin/env python3
"""
Map a gsplat model from its normalised training frame back to the COLMAP frame
(configs/implementations_v1.yaml, `export`).

On the lab machine, in the "gsplat" environment (needs gsplat's examples/ on the path):
    python cloud/export_gsplat.py <data_dir> <gsplat ply> <out ply> <out transform json>

The transform is the one gsplat's own Parser computes for this data_dir (normalize=True,
factor 2, test_every 8). Only `convert` is numpy-only; it is tested on the Mac.
"""
import json
import os
import sys

import numpy as np

KEEP = ["x", "y", "z", "f_dc_0", "f_dc_1", "f_dc_2", "opacity", "scale_0", "scale_1", "scale_2",
        "rot_0", "rot_1", "rot_2", "rot_3"]


def split_similarity(M):
    """4x4 with top-left s*R -> (s, R, t); checks that R is a rotation."""
    A = M[:3, :3]
    s = np.cbrt(np.linalg.det(A))
    R = A / s
    err = np.abs(R.T @ R - np.eye(3)).max()
    if not (s > 0 and err < 1e-6 and np.linalg.det(R) > 0):
        raise ValueError(f"not a similarity with a rotation: scale {s}, |R^T R - I| {err}")
    return float(s), R, M[:3, 3].copy()


def rotmat_to_quat(R):
    """wxyz, w >= 0."""
    w = np.sqrt(max(0.0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
    x = np.sqrt(max(0.0, 1 + R[0, 0] - R[1, 1] - R[2, 2])) / 2
    y = np.sqrt(max(0.0, 1 - R[0, 0] + R[1, 1] - R[2, 2])) / 2
    z = np.sqrt(max(0.0, 1 - R[0, 0] - R[1, 1] + R[2, 2])) / 2
    x = np.copysign(x, R[2, 1] - R[1, 2]); y = np.copysign(y, R[0, 2] - R[2, 0]); z = np.copysign(z, R[1, 0] - R[0, 1])
    q = np.array([w, x, y, z])
    return q / np.linalg.norm(q)


def quat_mul(a, b):
    """Hamilton product, wxyz; a is (4,), b is (N, 4)."""
    w1, x1, y1, z1 = a
    w2, x2, y2, z2 = b.T
    return np.stack([w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                     w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2], 1)


def convert(v, M):
    """v: dict of KEEP arrays in the normalised frame (x' = s R x + t). Returns the COLMAP-frame dict."""
    s, R, t = split_similarity(M)
    xyz = np.stack([v["x"], v["y"], v["z"]], 1).astype(np.float64)
    back = (xyz - t) @ R / s                       # R^T (x' - t) / s, row vectors
    q = np.stack([v[f"rot_{i}"] for i in range(4)], 1).astype(np.float64)
    q = quat_mul(rotmat_to_quat(R.T), q)           # rotation R^T applied after the Gaussian's own
    out = dict(v)
    out.update(x=back[:, 0], y=back[:, 1], z=back[:, 2], **{f"rot_{i}": q[:, i] for i in range(4)},
               **{f"scale_{i}": np.asarray(v[f"scale_{i}"], np.float64) - np.log(s) for i in range(3)})
    return {k: np.asarray(out[k], np.float32) for k in KEEP}


def write_ply(path, d):
    from plyfile import PlyData, PlyElement
    arr = np.empty(len(d["x"]), dtype=[(k, "f4") for k in KEEP])
    for k in KEEP:
        arr[k] = d[k]
    PlyData([PlyElement.describe(arr, "vertex")]).write(path)


def main():
    data_dir, ply_in, ply_out, js = sys.argv[1:5]
    from plyfile import PlyData
    sys.path.insert(0, os.path.join(os.environ["GSPLAT_DIR"], "examples"))
    from datasets.colmap import Parser             # gsplat's own parser: the transform it trained in
    norm = Parser(data_dir=data_dir, factor=2, normalize=True, test_every=8)
    raw = Parser(data_dir=data_dir, factor=2, normalize=False, test_every=8)
    M = np.asarray(norm.transform, np.float64)
    s, R, t = split_similarity(M)
    back = (norm.points - t) @ R / s
    ext = float(np.ptp(raw.points, axis=0).max())
    err = float(np.abs(back - raw.points).max())
    if err > 1e-4 * ext:
        sys.exit(f"STOP: SfM points mapped back differ from COLMAP by {err} (scene extent {ext})")
    v = PlyData.read(ply_in)["vertex"]
    d = convert({k: np.asarray(v[k]) for k in KEEP}, M)
    write_ply(ply_out, d)
    json.dump(dict(transform=M.tolist(), scale=s, sfm_roundtrip_max_error=err, scene_extent=ext,
                   n_gaussians=len(d["x"]), dropped=["f_rest_*"], source=ply_in), open(js, "w"), indent=1)
    print(f"EXPORT_DONE {len(d['x']):,} Gaussians; scale {s:.6g}; SfM round trip {err:.3g} (extent {ext:.3g})")


if __name__ == "__main__":
    main()
