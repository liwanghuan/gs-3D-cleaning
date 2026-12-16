"""Checks for render.py, evaluate_views.py and refit.py on synthetic scenes (CPU, reference backend).

Usage: .venv-torch/bin/python src/checks_render.py [path/to/opensplat_p1]
With the OpenSplat binary (§2c-old) the renderer is also compared with OpenSplat's own CPU image.
"""

import json
import os
import struct
import subprocess
import sys
import tempfile
import numpy as np
import torch
from PIL import Image
import refit as refit_module
from evaluate_views import evaluate
from image_metrics import ssim
from refit import free_mask, optimise, refit, ssim_torch
from render import render, to_params
from splat_io import read_splat, write_splat
from views import load_photo, load_views

torch.manual_seed(0)
results = []


def check(name, ok, info=""):
    results.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (f" | {info}" if str(info) else ""), flush=True)


def raises(name, text, fn):
    try:
        fn()
    except (ValueError, RuntimeError) as e:
        check(name, text in str(e), e)
    else:
        check(name, False, "no error raised")


NAMES = (["x", "y", "z", "nx", "ny", "nz"] + [f"f_dc_{i}" for i in range(3)] + [f"f_rest_{i}" for i in range(45)]
         + ["opacity"] + [f"scale_{i}" for i in range(3)] + [f"rot_{i}" for i in range(4)])
logit = lambda p: np.log(p / (1 - p))
C0 = 0.28209479177387814


def save_ply(path, xyz, rgb, opacity, scale, rot=None, rest=None, comment=""):
    n = len(xyz); d = np.zeros((n, 62), np.float32)
    d[:, :3], d[:, 6:9], d[:, 54], d[:, 55:58], d[:, 58] = xyz, (np.asarray(rgb) - 0.5) / C0, logit(np.asarray(opacity)), np.log(scale), 1
    if rot is not None: d[:, 58:] = rot
    if rest is not None: d[:, 9:54] = rest
    with open(path, "wb") as f:
        f.write(("ply\nformat binary_little_endian 1.0\n" + comment + f"element vertex {n}\n"
                 + "".join(f"property float {c}\n" for c in NAMES) + "end_header\n").encode() + d.tobytes())
    return read_splat(path)


tmp = tempfile.TemporaryDirectory(); T = tmp.name
cam0 = dict(name="c", R=np.eye(3), t=np.zeros(3), fx=100.0, fy=100.0, cx=32.0, cy=24.0, width=64, height=48)
ref = lambda s, cam=cam0, bg=(0, 0, 0): render(to_params(s, dtype=torch.float64), cam, "reference", bg).detach().numpy()

# --- 1-4: by hand. A sphere of sigma 0.04 at z = 2 projects to sigma^2 = (100 * 0.04 / 2)^2 + 0.3 = 4.3 px^2
u, v = 40.5, 20.5                                                              # centre of pixel (row 20, column 40)
x = np.array([[(u - 32) * 2 / 100, (v - 24) * 2 / 100, 2.0]])
# off-axis the Jacobian adds (f s x / z^2)^2 etc.; include it
J = np.array([[50, 0, -100 * x[0, 0] / 4], [0, 50, -100 * x[0, 1] / 4]])
Cinv = np.linalg.inv(0.04 ** 2 * J @ J.T + 0.3 * np.eye(2))
im = ref(save_ply(f"{T}/a.ply", x, [[0.9, 0.5, 0.2]], [0.8], [[0.04] * 3]))
expect = np.zeros((48, 64, 3))
for r in range(48):
    for c in range(64):
        d = np.array([c + 0.5 - u, r + 0.5 - v]); a = 0.8 * np.exp(-0.5 * d @ Cinv @ d)
        if a >= 1 / 255: expect[r, c] = a * np.array([0.9, 0.5, 0.2])
check("1 one Gaussian equals the image computed by hand", abs(im - expect).max() < 1e-6, f"max diff {abs(im - expect).max():.1e}, centre pixel {im[20, 40].round(4)}")
xyz = np.array([[0.01, 0.01, 2.0], [0.02, 0.02, 4.0]]); rgb = np.array([[1, 0, 0], [0, 1, 0.0]])
A = ref(save_ply(f"{T}/b.ply", xyz, rgb, [0.6, 0.7], [[0.04] * 3, [0.08] * 3]), bg=(0, 0, 1))
B = ref(save_ply(f"{T}/c.ply", xyz[::-1], rgb[::-1], [0.7, 0.6], [[0.08] * 3, [0.04] * 3]), bg=(0, 0, 1))
hand = [0.6, 0.4 * 0.7, 0.4 * 0.3]                                             # both centres on pixel (24, 32)
check("2 two Gaussians: near one covers far one, background last", np.allclose(A[24, 32], hand, atol=1e-6), A[24, 32].round(4))
check("3 file order does not matter", np.allclose(A, B, atol=1e-12))
check("4 a Gaussian behind the camera is invisible", ref(save_ply(f"{T}/d.ply", [[0, 0, -2.0]], [[1, 1, 1]], [0.9], [[0.1] * 3])).max() == 0)

# --- a small scene with 10 views, written in COLMAP format
rng = np.random.default_rng(0)
N, W, H, F = 300, 96, 64, 110.0


def look_at(position):
    z = -position / np.linalg.norm(position); x = np.cross([0, 1, 0], z); x /= np.linalg.norm(x)
    R = np.stack([x, np.cross(z, x), z]); return R, -R @ position


def rot_to_quat(R):
    w = np.sqrt(1 + np.trace(R)) / 2
    return np.array([w, (R[2, 1] - R[1, 2]) / (4 * w), (R[0, 2] - R[2, 0]) / (4 * w), (R[1, 0] - R[0, 1]) / (4 * w)])


# camera positions on an arc with trace(R) > -1
poses = [look_at(np.array([4 * np.sin(a), 0.6 * np.cos(3 * a), -4 * np.cos(a)])) for a in np.linspace(-1.2, 1.2, 10)]
os.makedirs(f"{T}/scene/sparse"); os.makedirs(f"{T}/scene/images")
with open(f"{T}/scene/sparse/cameras.bin", "wb") as f:
    f.write(struct.pack("<QiiQQ4d", 1, 1, 1, W, H, F, F, W / 2, H / 2))
with open(f"{T}/scene/sparse/images.bin", "wb") as f:
    f.write(struct.pack("<Q", len(poses)))
    for i, (R, t) in enumerate(poses):
        f.write(struct.pack("<idddddddi", i + 1, *rot_to_quat(R), *t, 1) + f"{i:03d}.png".encode() + b"\0" + struct.pack("<Q", 0))
truth = save_ply(f"{T}/truth.ply", rng.uniform(-1, 1, (N, 3)), rng.random((N, 3)), rng.uniform(0.2, 0.95, N),
                 np.exp(rng.uniform(np.log(0.02), np.log(0.12), (N, 3))), rng.normal(size=(N, 4)), rng.normal(0, 0.08, (N, 45)),
                 comment="comment Generated by opensplat at iteration 0\n")
for i, (R, t) in enumerate(poses):
    im = ref(truth, dict(cam0, R=R, t=t, fx=F, fy=F, cx=W / 2, cy=H / 2, width=W, height=H))
    Image.fromarray(np.round(im * 255).astype(np.uint8)).save(f"{T}/scene/images/{i:03d}.png")
train, held = load_views(f"{T}/scene/sparse", f"{T}/scene/images", 8)
check("5 hold-out split as in 3DGS (every 8th by name)", [c["name"] for c in held] == ["000.png", "008.png"] and len(train) == 8)

# --- 6: independent renderer
if len(sys.argv) > 1:
    frames = []
    for i, (R, t) in enumerate(poses):
        M = np.eye(4); M[:3, :3] = R.T @ np.diag([1, -1, -1]); M[:3, 3] = -R.T @ t
        frames.append(dict(file_path=f"images/{i:03d}.png", w=W, h=H, fl_x=F, fl_y=F, cx=W / 2, cy=H / 2, k1=0, k2=0, p1=0, p2=0, k3=0, transform_matrix=M.tolist()))
    pts = np.zeros(N, [("p", "<f4", 3), ("c", "u1", 3)]); pts["p"] = truth.data[:, :3]; pts["c"] = 128
    open(f"{T}/scene/points.ply", "wb").write((f"ply\nformat binary_little_endian 1.0\nelement vertex {N}\nproperty float x\nproperty float y\nproperty float z\n"
                                               "property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n").encode() + pts.tobytes())
    json.dump(dict(camera_model="OPENCV", frames=frames, ply_file_path="points.ply"), open(f"{T}/scene/transforms.json", "w"))
    np.ones(N, np.uint8).tofile(f"{T}/all.u8")                                 # everything frozen: 10 steps render the model unchanged
    worst, off = 0.0, []
    for cam in held:
        out = f"{T}/os_{cam['name']}"
        r = subprocess.run([sys.argv[1], f"{T}/scene", "--cpu", "--resume", f"{T}/truth.ply", "--freeze-mask", f"{T}/all.u8", "-n", "10", "--sh-degree-interval", "1",
                            "--densify-from", "1000000", "--densify-until", "1000000", "--val-image", cam["name"], "--val-render", out, "-o", f"{T}/os.ply"], capture_output=True, text=True)
        if r.returncode: sys.exit(r.stdout + r.stderr)
        d = abs(np.asarray(Image.open(f"{out}/10.png").convert("RGB"), float) - 255 * ref(truth, cam))
        worst = max(worst, d.max()); off.append(d.mean())
    check("6 same image as OpenSplat's CPU renderer (degree-3 SH)", worst <= 1.5, f"2 views, {N} Gaussians; difference in grey levels of 255: max {worst:.2f}, mean {np.mean(off):.2f}")

# --- 7-9: evaluation program
ev = dict(ply=f"{T}/truth.ply", colmap=f"{T}/scene/sparse", images=f"{T}/scene/images", holdout=8, split="held_out", backend="reference",
          device="cpu", background=[0, 0, 0], out=f"{T}/ev", save_images=True)
rows, s = evaluate(ev)
check("7 true model scores at the 8-bit rounding limit", s["n_images"] == 2 and s["psnr_mean"] > 55, f"PSNR {s['psnr_mean']:.2f} dB, SSIM {s['ssim_mean']:.5f}")
bad = truth.data.copy(); bad[:30, :3] += 0.15
write_splat(f"{T}/bad.ply", truth, bad, np.zeros(N, bool))
_, sb = evaluate(dict(ev, ply=f"{T}/bad.ply", out=f"{T}/ev2"))
check("8 damaged model scores lower", sb["psnr_mean"] < s["psnr_mean"] - 5, f"PSNR {sb['psnr_mean']:.2f} dB, SSIM {sb['ssim_mean']:.5f}")
raises("9 photo of another size than its camera refused", "photo is", lambda: load_photo(dict(held[0], width=48)))

# --- 10-17: refit program, starting from the damaged model
a, b = rng.random((40, 50, 3)), rng.random((40, 50, 3))
check("10 loss SSIM equals the reported SSIM", abs(ssim(a, b) - ssim_torch(torch.tensor(a), torch.tensor(b)).item()) < 1e-12)
np.save(f"{T}/edited.npy", bad[:30, :3])
rc = dict(ply=f"{T}/bad.ply", colmap=ev["colmap"], images=ev["images"], holdout=8, backend="reference", device="cpu", background=[0, 0, 0], out=f"{T}/local.ply",
          mode="local", steps=40, seed=0, ssim_weight=0.2, lr=dict(xyz=0.005, f_dc=0.0025, f_rest=0.000125, opacity=0.025, scale=0.005, rot=0.001),
          edited_points=f"{T}/edited.npy", radius_spacings=2.0, spacing=0.05)    # test values only, not proposals for decision 11
r = refit(rc); src, out = read_splat(f"{T}/bad.ply"), read_splat(f"{T}/local.ply")
dist = np.linalg.norm(src.data[:, None, :3] - bad[None, :30, :3], axis=2).min(1)
near = dist <= 0.1
moved = (src.data.view(np.uint32) != out.data.view(np.uint32)).any(1)
check("11 P1 local: everything beyond the radius is bitwise identical", r["n_free"] == near.sum() and not moved[~near].any() and moved[near].all(), f"{(~near).sum()} frozen, {near.sum()} free")
check("12 P2: same number and order of Gaussians, same header", len(out.data) == N and out.header == src.header)
check("13 held-out views are never used", {e["image"] for e in r["log"]} == {c["name"] for c in train})
_, sl = evaluate(dict(ev, ply=f"{T}/local.ply", out=f"{T}/ev3"))
check("14 refit recovers the damage (synthetic, held-out views)", sl["psnr_mean"] > sb["psnr_mean"], f"PSNR {sb['psnr_mean']:.2f} -> {sl['psnr_mean']:.2f} dB after 40 steps")
f = refit(dict(rc, mode="full", out=f"{T}/full.ply", steps=1)); o = read_splat(f"{T}/full.ply").data
cols = {"xyz": slice(0, 3), "f_dc": slice(6, 9), "f_rest": slice(9, 54), "opacity": slice(54, 55), "scale": slice(55, 58), "rot": slice(58, 62)}
share = {g: float((o[:, c] != src.data[:, c]).any(1).mean()) for g, c in cols.items()}
check("15 P4: one single step already updates every parameter group", f["n_free"] == N and min(share.values()) > 0.5, {g: round(v, 2) for g, v in share.items()})
refit(dict(rc, out=f"{T}/again.ply"))
check("16 same seed gives the same file on this CPU", open(f"{T}/local.ply", "rb").read() == open(f"{T}/again.ply", "rb").read())


def leaky(splat, free, views, cfg):
    new, log = optimise(splat, free, views, dict(cfg, steps=1))
    new[np.flatnonzero(~free)[:3], 0] += 1e-3
    return new, log


refit_module.optimise = leaky
raises("17 a freeze that leaks is caught and nothing is written", "3 frozen", lambda: refit(dict(rc, out=f"{T}/leak.ply")))
check("18 no file left behind by the refused run", not os.path.exists(f"{T}/leak.ply"))
print(f"{sum(results)}/{len(results)} pass")
sys.exit(not all(results))
