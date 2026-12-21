#!/usr/bin/env python3
"""Local test without a GPU for the view-density scripts: fake COLMAP model, fake ETH3D
layout, fake archive, fake official code and nvidia-smi. Checks logic, not training.
Usage: python cloud/test_view_density.py"""
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{ROOT}/src")
from colmap_io import read_cameras, read_images, read_points3D  # noqa: E402

n_ok = 0


def ok(c, name):
    global n_ok
    assert c, name
    n_ok += 1; print("PASS", name)


def fake_colmap(d, n_img, n_pts, rng):
    os.makedirs(f"{d}/sparse/0"); os.makedirs(f"{d}/images")
    with open(f"{d}/sparse/0/cameras.bin", "wb") as f:
        f.write(struct.pack("<Q", 1) + struct.pack("<iiQQ", 1, 1, 1954, 1090) + struct.pack("<dddd", 1000, 1000, 977, 545))
    names = [f"{i:06d}.jpg" for i in range(1, n_img + 1)]
    order = rng.permutation(n_img)                       # file order differs from name order
    with open(f"{d}/sparse/0/images.bin", "wb") as f:
        f.write(struct.pack("<Q", n_img))
        for k in order:
            f.write(struct.pack("<idddddddi", int(k) + 1, 1, 0, 0, 0, k, 0, 0, 1) + names[k].encode() + b"\x00")
            f.write(struct.pack("<Q", 1) + struct.pack("<ddq", 1.0, 2.0, -1))
            open(f"{d}/images/{names[k]}", "w").write("x")
    tracks = []
    with open(f"{d}/sparse/0/points3D.bin", "wb") as f:
        f.write(struct.pack("<Q", n_pts))
        for p in range(n_pts):
            t = rng.choice(n_img, size=rng.integers(2, 6), replace=False) + 1
            tracks.append(set(int(x) for x in t))
            f.write(struct.pack("<QdddBBBdQ", p + 1, p, 0, 0, 1, 2, 3, 0.5, len(t)))
            for x in t:
                f.write(struct.pack("<ii", int(x), 0))
    return names, tracks


with tempfile.TemporaryDirectory() as d:
    rng = np.random.default_rng(0)
    # ---------------------------------------------------------------- prep_subsample
    names, tracks = fake_colmap(f"{d}/full", 410, 3000, rng)
    run = lambda *c, **k: subprocess.run([sys.executable, *c], capture_output=True, text=True, **k)
    r = run(f"{ROOT}/cloud/prep_subsample.py", f"{d}/full", f"{d}/sub")
    ok(r.returncode == 0, "prep_subsample runs: " + r.stdout.strip() + r.stderr[-300:])
    im = read_images(f"{d}/sub/sparse/0/images.bin")
    got = sorted(v["name"] for v in im.values())
    srt = sorted(names); train = [srt[k] for k in range(len(srt)) if k % 8 != 0]
    ok(got == sorted(train[::len(train) // 40][:40]), "40 images chosen by the fixed stride after the official holdout")
    full = read_images(f"{d}/full/sparse/0/images.bin")
    byname = {v["name"]: v for v in full.values()}
    ok(all(np.array_equal(v["tvec"], byname[v["name"]]["tvec"]) for v in im.values()), "poses copied unchanged")
    ok(read_cameras(f"{d}/sub/sparse/0/cameras.bin")[1]["width"] == 1954, "cameras.bin unchanged")
    keep = {k for k, v in im.items()}
    xyz, _, tl = read_points3D(f"{d}/sub/sparse/0/points3D.bin")
    expect = [i for i, t in enumerate(tracks) if len(t & keep) >= 2]
    ok(np.array_equal(xyz[:, 0], np.array(expect, float)) and np.array_equal(tl, [len(tracks[i] & keep) for i in expect]),
       f"points kept iff >= 2 selected images in the track ({len(expect)} of {len(tracks)}), tracks cut")
    ok(sorted(os.listdir(f"{d}/sub/images")) == got and json.load(open(f"{d}/sub/subsample_info.json"))["n_selected"] == 40,
       "image links and subsample_info.json")
    ok("nothing to do" in run(f"{ROOT}/cloud/prep_subsample.py", f"{d}/full", f"{d}/sub").stdout, "second call leaves the copy alone")

    # ---------------------------------------------------------------- prep_church
    for with_church in (False, True):
        z = f"{d}/gof_{with_church}.zip"
        with zipfile.ZipFile(z, "w") as zf:
            zf.writestr("TNT_GOF/TrainingSet/Barn/images/000001.jpg", "x")
            if with_church:
                zf.writestr("TNT_GOF/TrainingSet/Church/images/000001.jpg", "x")
                zf.writestr("TNT_GOF/TrainingSet/Church/images/000002.jpg", "x")
                zf.writestr("TNT_GOF/TrainingSet/Church/sparse/0/cameras.bin", open(f"{d}/full/sparse/0/cameras.bin", "rb").read())
                zf.writestr("TNT_GOF/TrainingSet/Church/database.db", "x")
        r = run(f"{ROOT}/cloud/prep_church.py", z, f"{d}/data_c{with_church}")
        if with_church:
            ok(r.returncode == 0 and json.load(open(f"{d}/data_cTrue/Church/extract_info.json"))["n_images"] == 2
               and not os.path.exists(f"{d}/data_cTrue/Church/database.db"), "Church extracted when present (database not extracted)")
        else:
            ok(r.returncode != 0 and "STOP" in r.stderr and "Barn" in r.stderr, "Church absent: STOP naming the scenes found")

    # ---------------------------------------------------------------- prep_eth3d
    import yaml
    V = yaml.safe_load(open(f"{ROOT}/configs/view_density_v1.yaml"))
    src = f"{d}/eth"
    for s in V["runs"]["eth3d"]["scenes"]:
        cal = f"{src}/{s}/dslr_calibration_undistorted"; os.makedirs(cal); os.makedirs(f"{src}/{s}/images/dslr_images_undistorted")
        n = V["part2_eth3d"]["n_images"][s]
        open(f"{cal}/cameras.txt", "w").write("# c\n0 PINHOLE 6048 4032 1 1 1 1\n")
        lines = ["# header"]
        for i in range(n):
            lines += [f"{i} 1 0 0 0 0 0 0 0 dslr_images_undistorted/DSC_{i:04d}.JPG", "" if i % 2 else "1 2 -1"]
            open(f"{src}/{s}/images/dslr_images_undistorted/DSC_{i:04d}.JPG", "w").write("x")
        open(f"{cal}/images.txt", "w").write("\n".join(lines) + "\n")
        open(f"{cal}/points3D.txt", "w").write("# p\n")
    for basename in (True, False):
        gsd = f"{d}/gs_{basename}/scene"; os.makedirs(gsd)
        open(f"{gsd}/dataset_readers.py", "w").write("image_path = os.path.join(images_folder, os.path.basename(extr.name))" if basename
                                                     else "image_path = os.path.join(images_folder, extr.name)")
        o = f"{d}/eth_out_{basename}"
        r = run(f"{ROOT}/cloud/prep_eth3d.py", src, o, f"{d}/gs_{basename}")
        sub = "" if basename else "dslr_images_undistorted/"
        ok(r.returncode == 0 and os.path.exists(f"{o}/pipes/images/{sub}DSC_0013.JPG") and len(os.listdir(f"{o}/pipes/images/{sub}")) == 14,
           f"ETH3D layout for an official code that joins by {'basename' if basename else 'full name'} (empty point lines handled)")
    os.remove(f"{src}/pipes/images/dslr_images_undistorted/DSC_0003.JPG")
    r = run(f"{ROOT}/cloud/prep_eth3d.py", src, f"{d}/eth_out_x", f"{d}/gs_True")
    ok(r.returncode != 0 and "missing" in r.stderr, "ETH3D: a missing photograph stops")

    # ---------------------------------------------------------------- train_view_density with a fake official code
    repo, work, bin_ = f"{d}/repo", f"{d}/work", f"{d}/bin"
    os.makedirs(f"{repo}/configs"); os.makedirs(work); os.makedirs(bin_)
    shutil.copytree(f"{ROOT}/cloud", f"{repo}/cloud", ignore=shutil.ignore_patterns("__pycache__"))
    for c in ("laser_scenes_v1.yaml", "training_v1_5090.yaml", "view_density_v1.yaml"):
        shutil.copy(f"{ROOT}/configs/{c}", f"{repo}/configs")
    git = lambda p, *c: subprocess.check_output(["git", "-C", p, "-c", "user.name=t", "-c", "user.email=t@example.invalid", *c], text=True).strip()
    git(repo, "init", "-q"); git(repo, "add", "."); git(repo, "commit", "-qm", "x")
    T = yaml.safe_load(open(f"{ROOT}/configs/training_v1_5090.yaml"))
    gs = f"{work}/gaussian-splatting"; os.makedirs(gs)
    open(f"{gs}/train.py", "w").write("import sys,os,json\nm=sys.argv[sys.argv.index('-m')+1]\njson.dump(sys.argv,open(m+'/argv.json','w'))\np=m+'/point_cloud/iteration_30000';os.makedirs(p)\nopen(p+'/point_cloud.ply','w').write('ply\\nelement vertex 7\\nend_header\\n')\n")
    open(f"{gs}/render.py", "w").write("")
    open(f"{gs}/metrics.py", "w").write("import sys,json\nm=sys.argv[sys.argv.index('-m')+1]\njson.dump({m:{'ours_30000':{'PSNR':1.0}}},open(m+'/results.json','w'))\n")
    git(gs, "init", "-q"); git(gs, "add", "."); git(gs, "commit", "-qm", "x")
    pinned = git(gs, "rev-parse", "HEAD")
    tv = yaml.safe_load(open(f"{repo}/configs/training_v1_5090.yaml")); tv["code"]["commit"] = pinned
    yaml.safe_dump(tv, open(f"{repo}/configs/training_v1_5090.yaml", "w")); git(repo, "commit", "-qam", "pin fake code")
    open(f"{bin_}/nvidia-smi", "w").write("#!/bin/sh\necho 'fake gpu, 0'\n"); os.chmod(f"{bin_}/nvidia-smi", 0o755)
    open(f"{work}/pip_freeze.txt", "w").write("fake==1\n")
    os.makedirs(f"{work}/data_vd"); shutil.copytree(f"{d}/sub", f"{work}/data_vd/Barn_sub40", symlinks=True)
    shutil.copytree(f"{d}/eth_out_True/pipes", f"{work}/data_eth3d/pipes", symlinks=True)
    env = dict(os.environ, WORK=work, TRAINING_CONFIG="configs/training_v1_5090.yaml", PATH=f"{bin_}:{os.environ['PATH']}")
    tr = lambda *a: subprocess.run([sys.executable, f"{repo}/cloud/train_view_density.py", *a], capture_output=True, text=True, env=env)
    r = tr("sub40", "Barn")
    ok(r.returncode == 0 and "RUN_DONE" in r.stdout, "sub40 run completes: " + (r.stdout + r.stderr)[-200:])
    rd = f"{work}/runs_vd/Barn_sub40_run1"
    argv = json.load(open(f"{rd}/argv.json")); man = json.load(open(f"{rd}/manifest.json"))
    ok("--eval" not in argv and argv[argv.index("-r") + 1] == "2" and man["heldout"] is None and list(man["seconds"]) == ["train"],
       "sub40: no --eval, -r 2, train only, no held-out metric")
    ok(man["n_images"] == 40 and os.path.exists(f"{rd}/subsample_info.json") and os.path.exists(f"{rd}/sparse/0/points3D.bin"),
       "sub40: manifest, subsample_info and the restricted sparse model stored with the run")
    ok("nothing to do" in tr("sub40", "Barn").stdout, "a finished run is not repeated")
    r = tr("eth3d", "pipes")
    argv = json.load(open(f"{work}/runs_vd/eth3d_pipes_run1/argv.json"))
    ok(r.returncode == 0 and "--eval" in argv and argv[argv.index("-r") + 1] == "977"
       and json.load(open(f"{work}/runs_vd/eth3d_pipes_run1/manifest.json"))["heldout"] == {"ours_30000": {"PSNR": 1.0}},
       "eth3d: --eval, -r 977, held-out metric recorded")
    r = tr("eth3d", "Barn")
    ok(r.returncode != 0 and "not in runs.eth3d.scenes" in r.stderr, "a scene outside the fixed list is refused")
    r = tr("eth3d", "office")
    ok(r.returncode != 0 and "prep script" in r.stderr, "missing data is refused before training")
    env2 = dict(env, TRAINING_CONFIG="configs/laser_scenes_v1.yaml")
    r = subprocess.run([sys.executable, f"{repo}/cloud/train_view_density.py", "sub40", "Caterpillar"], capture_output=True, text=True, env=env2)
    ok(r.returncode != 0, "a training config other than runs.base is refused")
    open(f"{repo}/configs/view_density_v1.yaml", "a").write("# edit\n")
    os.makedirs(f"{work}/data_vd/Ignatius_sub40/images"); os.makedirs(f"{work}/data_vd/Ignatius_sub40/sparse/0")
    r = tr("sub40", "Ignatius")
    ok(r.returncode != 0 and "uncommitted" in r.stderr, "uncommitted config changes are refused")

print(f"\nALL {n_ok} CHECKS PASSED")
