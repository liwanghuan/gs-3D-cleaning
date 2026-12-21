#!/usr/bin/env python3
"""Mac-side checks of the gsplat package (configs/implementations_v1.yaml); no GPU, no gsplat.
    .venv/bin/python cloud/test_gsplat.py
"""
import os
import subprocess
import sys
import tempfile

import numpy as np
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{ROOT}/cloud")
from export_gsplat import KEEP, convert, quat_mul, rotmat_to_quat, split_similarity  # noqa: E402

C = yaml.safe_load(open(f"{ROOT}/configs/implementations_v1.yaml"))
res = []


def check(name, ok):
    res.append(ok)
    print(("PASS " if ok else "FAIL ") + name)


def quat_to_rot(q):
    w, x, y, z = (q / np.linalg.norm(q, axis=1, keepdims=True)).T
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1),
                     np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1),
                     np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], 1)


def cov(d):
    R = quat_to_rot(np.stack([d[f"rot_{i}"] for i in range(4)], 1).astype(np.float64))
    S = np.exp(np.stack([d[f"scale_{i}"] for i in range(3)], 1).astype(np.float64))
    return np.einsum("nij,nj,nkj->nik", R, S ** 2, R)


rng = np.random.default_rng(0)
# a random similarity like gsplat's (rotation, scale, translation)
A = np.linalg.qr(rng.normal(size=(3, 3)))[0]
A *= np.sign(np.linalg.det(A))
s = 0.37
M = np.eye(4); M[:3, :3] = s * A; M[:3, 3] = [0.4, -1.2, 2.0]
s2, R2, t2 = split_similarity(M)
check("split_similarity recovers scale, rotation, translation", abs(s2 - s) < 1e-12 and np.allclose(R2, A) and np.allclose(t2, M[:3, 3]))
try:
    B = M.copy(); B[:3, 0] *= -1; split_similarity(B); check("reflection refused", False)
except ValueError:
    check("reflection refused", True)
check("rotmat_to_quat inverts quat_to_rot", np.allclose(quat_to_rot(rotmat_to_quat(A)[None])[0], A))
q1, q2 = rng.normal(size=(1, 4)), rng.normal(size=(1, 4))
check("quat_mul composes rotations", np.allclose(quat_to_rot(quat_mul(q1[0] / np.linalg.norm(q1), q2 / np.linalg.norm(q2))),
                                                 quat_to_rot(q1) @ quat_to_rot(q2)))
# Gaussians in the COLMAP frame -> forward into the normalised frame -> convert back
n = 2000
world = {"x": rng.normal(size=n) * 5, "y": rng.normal(size=n) * 5, "z": rng.normal(size=n) * 5,
         **{f"rot_{i}": rng.normal(size=n) for i in range(4)}, **{f"scale_{i}": rng.normal(size=n) - 3 for i in range(3)},
         **{f"f_dc_{i}": rng.normal(size=n) for i in range(3)}, "opacity": rng.normal(size=n)}
xyz = np.stack([world["x"], world["y"], world["z"]], 1)
fx = xyz @ (s * A).T + M[:3, 3]
qn = quat_mul(rotmat_to_quat(A), np.stack([world[f"rot_{i}"] for i in range(4)], 1) /
              np.linalg.norm(np.stack([world[f"rot_{i}"] for i in range(4)], 1), axis=1, keepdims=True))
norm = dict(world, x=fx[:, 0], y=fx[:, 1], z=fx[:, 2], **{f"rot_{i}": qn[:, i] for i in range(4)},
            **{f"scale_{i}": world[f"scale_{i}"] + np.log(s) for i in range(3)})
back = convert(norm, M)
check("convert keeps exactly the fields the features read", list(back) == KEEP)
check("centres back in the COLMAP frame (< 1e-4)", np.abs(np.stack([back["x"], back["y"], back["z"]], 1) - xyz).max() < 1e-4)
c0, c1 = cov(world), cov(back)
check("covariances back in the COLMAP frame (rel. < 1e-4)", (np.abs(c1 - c0).max(axis=(1, 2)) / np.abs(c0).max(axis=(1, 2))).max() < 1e-4)
check("opacity and colour unchanged", all(np.allclose(back[k], world[k], atol=1e-6) for k in ("opacity", "f_dc_0", "f_dc_1", "f_dc_2")))
# features read the written file as an official model
with tempfile.TemporaryDirectory() as d:
    from export_gsplat import write_ply
    write_ply(f"{d}/m.ply", back)
    sys.path.insert(0, f"{ROOT}/src")
    try:                                           # Mac only: the lab environments have no pandas / scipy
        from extract_features import covariance_3d, load_gaussians
    except ImportError:
        print("SKIP extract_features reads the exported model (run on the Mac)")
    else:
        g = load_gaussians(f"{d}/m.ply")
        cf = np.asarray(covariance_3d(g), np.float64)
        check("extract_features reads the exported model with the original covariances (rel. < 1e-3)",
              len(g["xyz"]) == n and (np.abs(cf - c0).max(axis=(1, 2)) / np.abs(c0).max(axis=(1, 2))).max() < 1e-3)
    # prep_gsplat on a fake data folder
    src = f"{d}/data/Barn"; os.makedirs(f"{src}/images"); os.makedirs(f"{src}/sparse/0")
    for i in range(3):
        open(f"{src}/images/{i:06d}.jpg", "w").close()
    r = subprocess.run([sys.executable, f"{ROOT}/cloud/prep_gsplat.py", src, f"{d}/dg/Barn"], capture_output=True, text=True)
    ok = (r.returncode == 0 and sorted(os.listdir(f"{d}/dg/Barn/images_2")) == ["000000.jpg", "000001.jpg", "000002.jpg"]
          and os.path.isdir(f"{d}/dg/Barn/sparse/0"))
    check("prep_gsplat links photographs and writes nothing into the official data", ok and sorted(os.listdir(src)) == ["images", "sparse"])
    r2 = subprocess.run([sys.executable, f"{ROOT}/cloud/prep_gsplat.py", src, f"{d}/dg/Barn"], capture_output=True, text=True)
    check("prep_gsplat can be re-run", r2.returncode == 0)
    open(f"{src}/images/x.png", "w").close()
    r3 = subprocess.run([sys.executable, f"{ROOT}/cloud/prep_gsplat.py", src, f"{d}/dg/B2"], capture_output=True, text=True)
    check("prep_gsplat stops on non-JPEG photographs", r3.returncode != 0 and "STOP" in r3.stdout + r3.stderr)
    # dry run of the training wrapper
    env = {**os.environ, "WORK": d, "TRAINING_CONFIG": "configs/training_v1_5090.yaml"}
    r = subprocess.run([sys.executable, f"{ROOT}/cloud/train_gsplat.py", "mcmc", "Barn", "--dry-run"], capture_output=True, text=True, env=env, cwd=ROOT)
    txt = r.stdout
    check("dry run: preset, data_factor 2, viewer off, ply saved",
          r.returncode == 0 and " mcmc " in txt and "--data_factor 2" in txt and "--disable_viewer" in txt and "--save_ply" in txt)
    check("dry run: refuses while the config is not FIXED" if C["status"] != "FIXED" else "dry run: config FIXED",
          ("not FIXED" in txt) == (C["status"] != "FIXED"))
    r = subprocess.run([sys.executable, f"{ROOT}/cloud/train_gsplat.py", "default", "Church", "--dry-run"], capture_output=True, text=True, env=env, cwd=ROOT)
    check("dry run: refuses a scene outside the config", "Church is not in scenes" in r.stdout)
# config consistency
T = yaml.safe_load(open(f"{ROOT}/configs/training_v1_5090.yaml"))
check("scenes = the five laser scenes + Truck", C["scenes"] == T["scenes"] + [T["control"]["scene"]])
check("variants are the two presets of simple_trainer.py", {k: v["preset"] for k, v in C["variants"].items()} == {"default": "default", "mcmc": "mcmc"})
check("torch and arch equal training_v1_5090", C["environment"]["torch"] == T["environment"]["torch"] and C["environment"]["cuda_arch"] == T["environment"]["cuda_arch"])
check("pinned commit is a full sha", len(C["implementation"]["commit"]) == 40)
import py_compile
py_compile.compile(f"{ROOT}/cloud/smoke_gsplat.py", doraise=True)
check("smoke test: a scene of the config, past the start of densification (step 500)",
      C["smoke_test"]["scene"] in C["scenes"] and int(C["smoke_test"]["steps"]) > 500 and "smoke_gsplat.py" in " ".join(C["code"]))
q = open(f"{ROOT}/cloud/run_lab_all.sh").read()
check("lab queue runs view density first, then gsplat", q.index("run_view_density.sh;") < q.index("run_gsplat.sh;"))
print(f"\n{sum(res)} of {len(res)} checks passed" + ("; ALL GSPLAT CHECKS PASSED" if all(res) else ""))
sys.exit(0 if all(res) else 1)
