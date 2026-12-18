#!/usr/bin/env python3
"""Checks of src/occlusion.py before its first use (configs/paper_v1_addendum.yaml).

Usage: .venv-torch/bin/python src/checks_occlusion.py            synthetic scenes
       .venv-torch/bin/python src/checks_occlusion.py --truck 4  + held-out truck photographs
"""
import argparse
import sys
import time

import numpy as np
import torch

from occlusion import composite, project
from render import _render_reference, quat_to_rot, sh_basis, sh_coefficients

AMIN, TMIN = 1 / 255, 1e-3
ok_all = []


def check(name, ok, info=""):
    ok_all.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (f" | {info}" if info else ""), flush=True)


def covariance(p):
    M = quat_to_rot(p["rot"].double()) * torch.exp(p["scale"].double())[:, None, :]
    return (M @ M.transpose(1, 2)).numpy()


def colours(p, cam):
    d = p["xyz"].double() + torch.as_tensor(cam["R"].T @ cam["t"])
    B = sh_basis(d / d.norm(dim=-1, keepdim=True))
    sh = sh_coefficients(p).double()
    return ((B[:, :sh.shape[1], None] * sh).sum(1) + 0.5).clamp_min(0).numpy()


def brute(xyz, cov, op, cam):
    """Definition of the config, pixel by pixel, without any bounding box."""
    idx, u, v, a, b, c, z = project(xyz, cov, cam)
    bt, bat = np.zeros(len(xyz)), np.zeros(len(xyz))
    o = np.argsort(z, kind="stable")
    for y in range(cam["height"]):
        for x in range(cam["width"]):
            T = 1.0
            for k in o:
                d = np.array([x + .5 - u[k], y + .5 - v[k]])
                al = op[idx[k]] * np.exp(-.5 * d @ np.linalg.inv([[a[k], b[k]], [b[k], c[k]]]) @ d)
                if al < AMIN or T < 1e-4:
                    continue
                al = min(al, .999)
                if T >= TMIN:
                    bt[idx[k]] = max(bt[idx[k]], T)
                    bat[idx[k]] = max(bat[idx[k]], al * T)
                T *= 1 - al
    return bt, bat


def synthetic():
    cam = dict(R=np.eye(3), t=np.zeros(3), fx=60., fy=55., cx=16., cy=12., width=32, height=24)
    # by hand: three Gaussians on the axis of pixel (12, 16), the middle one nearly opaque
    z = np.array([2., 3., 4.])
    xyz = np.stack([.5 / 60 * z, .5 / 55 * z, z], 1)
    cov = np.stack([np.eye(3) * (.02 * k) ** 2 for k in z])
    op = np.array([.5, .9999, .8])
    bt, bat = np.zeros(3), np.zeros(3)
    composite(xyz, cov, op, cam, AMIN, TMIN, bt, bat)
    B = brute(xyz, cov, op, cam)
    check("1 front Gaussian: T = 1, alpha T = its opacity", bt[0] == 1 and abs(bat[0] - .5) < 1e-9, f"{bt[0]:.4f} {bat[0]:.4f}")
    check("2 hand scene equals brute force", np.allclose([bt, bat], B, atol=1e-12), f"T {bt.round(4)}")
    # wall: large opaque sheet hides a small Gaussian completely
    xyz = np.array([[0, 0, 2.], [0, 0, 2.2], [0, 0, 2.4], [0, 0, 5.]])
    cov = np.stack([np.diag([4., 4., 1e-6])] * 3 + [np.eye(3) * 1e-3])
    bt, bat = np.zeros(4), np.zeros(4)
    composite(xyz, cov, np.array([.99, .99, .99, .9]), cam, AMIN, TMIN, bt, bat)
    check("3 hidden behind three opaque sheets: never visible, both 0", bt[3] == 0 and bat[3] == 0)
    rng = np.random.default_rng(0)
    worst, nvis, worst_im = 0, 0, 0
    for s in range(6):
        n = 40
        p = dict(xyz=torch.tensor(np.c_[rng.uniform(-1.2, 1.2, (n, 2)), rng.uniform(.1, 5, n)]),
                 scale=torch.tensor(np.log(rng.uniform(.005, .5, (n, 3)))), rot=torch.tensor(rng.normal(size=(n, 4))),
                 opacity=torch.tensor(rng.normal(1, 3, (n, 1))), f_dc=torch.tensor(rng.normal(size=(n, 3))),
                 f_rest=torch.tensor(rng.normal(size=(n, 45)) * .1))
        op = torch.sigmoid(p["opacity"][:, 0]).numpy()
        bt, bat = np.zeros(n), np.zeros(n)
        im, T = composite(p["xyz"].numpy(), covariance(p), op, cam, AMIN, TMIN, bt, bat, rgb=colours(p, cam))
        B = brute(p["xyz"].numpy(), covariance(p), op, cam)
        worst = max(worst, abs(bt - B[0]).max(), abs(bat - B[1]).max()); nvis += int((bt > 0).sum())
        ref = _render_reference(p, cam, torch.zeros(3, dtype=torch.float64)).numpy()
        worst_im = max(worst_im, abs(im - ref).max())
    check("4 random scenes: both signals equal brute force", worst < 1e-9, f"6 x 40 Gaussians, {nvis} visible, max diff {worst:.1e}")
    check("5 image equals the reference renderer", worst_im < 2e-3, f"max diff {worst_im:.1e} (early stop at T < 1e-4)")


def truck(n):
    from PIL import Image
    from render import to_params
    from splat_io import read_splat
    from views import load_views
    p = to_params(read_splat("data/models/truck/point_cloud/iteration_30000/point_cloud.ply"))
    xyz, cov, op = p["xyz"].numpy(), covariance(p), torch.sigmoid(p["opacity"][:, 0]).numpy()
    _, held = load_views("data/tandt/truck/sparse/0", "data/tandt/truck/images", 8)
    for c in held:                         # cameras to the size of the photographs (configs/T1_truck.yaml)
        sx, sy = 979 / c["width"], 546 / c["height"]
        c.update(fx=c["fx"] * sx, cx=c["cx"] * sx, fy=c["fy"] * sy, cy=c["cy"] * sy, width=979, height=546)
    val = []
    for cam in held[::max(1, len(held) // n)][:n]:
        t0 = time.time()
        im, _ = composite(xyz, cov, op, cam, AMIN, TMIN, np.zeros(len(xyz)), np.zeros(len(xyz)), rgb=colours(p, cam))
        ph = np.asarray(Image.open(f"data/tandt/truck/images/{cam['name']}").convert("RGB"), float) / 255
        assert ph.shape == im.shape
        val.append(-10 * np.log10(((im.clip(0, 1) - ph) ** 2).mean()))
        print(f"  {cam['name']}: PSNR {val[-1]:.2f} dB, {time.time() - t0:.1f} s", flush=True)
    print(f"  mean PSNR {np.mean(val):.2f} dB on {len(val)} of {len(held)} held-out photographs "
          f"({held[0]['width']}x{held[0]['height']})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--truck", type=int, default=0)
    n = ap.parse_args().truck
    synthetic()
    if n and all(ok_all):
        truck(n)
    print(f"{sum(ok_all)}/{len(ok_all)} pass")
    sys.exit(not all(ok_all))
