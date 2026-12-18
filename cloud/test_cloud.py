#!/usr/bin/env python3
"""Local test without a GPU: a fake official repository, fake nvidia-smi and a tiny archive.
Checks the logic of the scripts, not the training itself. Usage: python cloud/test_cloud.py"""
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
n_ok = 0


def ok(c, name):
    global n_ok
    assert c, name
    n_ok += 1; print("PASS", name)


with tempfile.TemporaryDirectory() as d:
    repo, work, bin_ = f"{d}/repo", f"{d}/work", f"{d}/bin"
    for p in (f"{repo}/configs", work, bin_): os.makedirs(p)
    shutil.copytree(f"{ROOT}/cloud", f"{repo}/cloud", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(f"{ROOT}/configs/laser_scenes_v1.yaml", f"{repo}/configs")
    git = lambda p, *c: subprocess.check_output(["git", "-C", p, "-c", "user.name=t", "-c", "user.email=t@example.invalid", *c], text=True).strip()
    gs = f"{work}/gaussian-splatting"; os.makedirs(gs)
    open(f"{gs}/train.py", "w").write("import sys,os\nm=sys.argv[sys.argv.index('-m')+1]\nif os.environ.get('FAIL'): sys.exit(3)\np=m+'/point_cloud/iteration_30000';os.makedirs(p)\nopen(p+'/point_cloud.ply','w').write('ply\\nelement vertex 42\\nend_header\\n')\n")
    open(f"{gs}/render.py", "w").write("")
    open(f"{gs}/metrics.py", "w").write("import sys,json\nm=sys.argv[sys.argv.index('-m')+1]\njson.dump({m:{'ours_30000':{'PSNR':1.0}}},open(m+'/results.json','w'))\n")
    git(gs, "init", "-q"); git(gs, "add", "."); git(gs, "commit", "-qm", "x")
    open(f"{bin_}/nvidia-smi", "w").write("#!/bin/sh\necho 'fake gpu, 0'\n"); os.chmod(f"{bin_}/nvidia-smi", 0o755)
    open(f"{work}/pip_freeze.txt", "w").write("fake==1\n")
    C = yaml.safe_load(open(f"{ROOT}/configs/training_v1.yaml"))
    C5 = yaml.safe_load(open(f"{ROOT}/configs/training_v1_5090.yaml"))
    ok({k for k in set(C) | set(C5) if C.get(k) != C5.get(k)} <= {"version", "derived_from", "status", "fixed", "environment", "machine", "changes"},
       "the 5090 config differs from training_v1 only in environment and machine")
    ok(C5["status"] != "FIXED" or C5["changes"], "the 5090 config logs its change")
    ok(C["scenes"] == yaml.safe_load(open(f"{ROOT}/configs/laser_scenes_v1.yaml"))["scenes"]["order"], "scene order equals laser_scenes_v1")
    C["code"]["commit"] = git(gs, "rev-parse", "HEAD"); C["data"]["n_images"] = {s: 2 for s in C["data"]["n_images"]}

    def write(status):
        C["status"] = status; yaml.safe_dump(C, open(f"{repo}/configs/training_v1.yaml", "w"))
    write("PROPOSED")
    shutil.copy(f"{ROOT}/configs/training_v1_5090.yaml", f"{repo}/configs")
    git(repo, "init", "-q"); git(repo, "add", "."); git(repo, "commit", "-qm", "x")
    z = f"{d}/a.zip"

    def archive(bad=None):
        with zipfile.ZipFile(z, "w") as f:
            for s, (w, h) in C["data"]["camera_size"].items():
                p = f"{C['data']['inside']}/{s}/"
                for k in range(1 if s == bad else 2): f.writestr(p + f"images/{k}.jpg", b"x")
                f.writestr(p + "sparse/0/cameras.bin", struct.pack("<QiiQQ", 1, 1, 1, w, h) + b"\0" * 32)
                f.writestr(p + "distorted/database.db", b"x"); f.writestr(p + f"{s}_COLMAP_SfM.log", b"x")
    env = dict(os.environ, WORK=work, PATH=f"{bin_}:{os.environ['PATH']}")
    run = lambda *c, **e: subprocess.run([sys.executable, *c], cwd=repo, env={**env, **e}, text=True, capture_output=True)
    archive("Barn"); ok("STOP: Barn" in run("cloud/extract_data.py", z, f"{d}/bad").stderr, "missing image is detected")
    archive(); r = run("cloud/extract_data.py", z, f"{work}/data"); ok(r.returncode == 0, "extraction works " + r.stderr)
    ok(not os.path.exists(f"{work}/data/Barn/distorted") and os.path.exists(f"{work}/data/Barn/Barn_COLMAP_SfM.log"), "only the needed files are extracted")
    t = "cloud/train_scene.py"
    r = run(t, "Barn"); ok(r.returncode and "not FIXED" in r.stderr, "refuses to train while PROPOSED")
    write("FIXED"); r = run(t, "Barn"); ok(r.returncode and "uncommitted" in r.stderr, "refuses with uncommitted configs")
    git(repo, "commit", "-qam", "fixed")
    ok("not in the fixed list" in run(t, "Church").stderr, "refuses a scene outside the list")
    ok("not planned" in run(t, "Barn", "--run", "2").stderr, "refuses an unplanned second run")
    r = run(t, "Barn", FAIL="1"); ok(r.returncode and os.path.exists(f"{work}/runs/Barn_run1_partial/failure.json"), "a failure is recorded")
    r = run(t, "Barn"); m = f"{work}/runs/Barn_run1/manifest.json"
    ok(r.returncode == 0 and json.load(open(m))["training_config"] == "configs/training_v1.yaml", "the manifest records the training config")
    ok(r.returncode == 0 and json.load(open(m))["n_gaussians"] == 42 and os.path.exists(f"{work}/runs/Barn_run1/sparse/0/cameras.bin"), "a run completes with a manifest " + r.stderr)
    ok(any("_failed_" in x for x in os.listdir(f"{work}/runs")), "the failed attempt is kept")
    before = open(m).read(); r = run(t, "Barn"); ok("nothing to do" in r.stdout and open(m).read() == before, "a finished run is not overwritten")
    v5 = dict(C, version="training_v1_5090", status="FIXED"); yaml.safe_dump(v5, open(f"{repo}/configs/training_v1_5090.yaml", "w")); git(repo, "commit", "-qam", "5090")
    ok(run("cloud/cfg.py", "environment.cuda_arch", TRAINING_CONFIG="configs/training_v1_5090.yaml").stdout.strip() == "" and
       run("cloud/cfg.py", "version", TRAINING_CONFIG="configs/training_v1_5090.yaml").stdout.strip() == "training_v1_5090", "cfg.py reads TRAINING_CONFIG; an absent key is empty")
    ok("all runs must use one config" in run(t, "Ignatius", TRAINING_CONFIG="configs/training_v1_5090.yaml").stderr, "refuses to mix training configs in one work directory")
    open(f"{gs}/train.py", "a").write("#\n"); ok("was modified" in run(t, "Ignatius").stderr, "refuses modified official code"); git(gs, "checkout", "-q", ".")
    L = yaml.safe_load(open(f"{repo}/configs/laser_scenes_v1.yaml")); L["scenes"]["cutoff"] = "2000-01-01"; yaml.safe_dump(L, open(f"{repo}/configs/laser_scenes_v1.yaml", "w")); git(repo, "commit", "-qam", "c")
    ok("cutoff" in run(t, "Ignatius").stderr, "refuses new scenes after the cutoff")
    ok(run(t, "Truck", "--run", "2").returncode == 0, "the control may still run after the cutoff")
for f in ("setup.sh", "get_data.sh", "run_all.sh"):
    ok(subprocess.call(["bash", "-n", f"{ROOT}/cloud/{f}"]) == 0, f"{f} syntax")
print(f"{n_ok} checks passed")
