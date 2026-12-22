#!/usr/bin/env python3
"""
Train one gsplat run of configs/implementations_v1.yaml and map it back to the COLMAP frame.
Runs in the "gsplat" environment (cloud/setup_gsplat.sh).

    python cloud/train_gsplat.py default Barn
    python cloud/train_gsplat.py mcmc Truck --dry-run      # print the commands only

Output: $WORK/runs_impl/<scene>_<variant>_run1/ with
  point_cloud/iteration_30000/point_cloud.ply   the model in the COLMAP frame (export_gsplat.py)
  gsplat/                                        gsplat's own output (raw ply, stats, cfg.yml)
  sparse/0, export.json, train_log.txt, manifest.json
A finished run is never overwritten; a failed one is kept as <name>_failed_<time>.
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import threading
import time

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from train_scene import GPU, ROOT, WORK, now, out, sample_gpu, sha  # noqa: E402

C = yaml.safe_load(open(f"{ROOT}/configs/implementations_v1.yaml"))
GSP = f"{WORK}/gsplat"


def preflight(variant, scene, data):
    e = []
    if C["status"] != "FIXED":
        e.append("configs/implementations_v1.yaml is not FIXED")
    if variant not in C["variants"]:
        e.append(f"unknown variant {variant}; variants are {list(C['variants'])}")
    if scene not in C["scenes"]:
        e.append(f"{scene} is not in scenes of implementations_v1")
    if now().date().isoformat() > str(C["cutoff"]):
        e.append(f"the cutoff date {C['cutoff']} has passed")
    if not os.path.isdir(f"{data}/images_2") or not os.path.islink(f"{data}/sparse"):
        e.append(f"{data} is not prepared; run cloud/prep_gsplat.py first")
    return e


def preflight_machine():
    e = []
    if out("git", "-C", ROOT, "status", "--porcelain", "--", "configs", "cloud"):
        e.append("configs/ or cloud/ has uncommitted changes; the run could not be traced to a commit")
    if out("git", "-C", GSP, "rev-parse", "HEAD") != C["implementation"]["commit"]:
        e.append("gsplat is not at the pinned commit")
    if out("git", "-C", GSP, "status", "--porcelain", "--untracked-files=no", "--ignore-submodules=all"):
        e.append("the gsplat source was modified")
    if not os.path.exists(f"{WORK}/pip_freeze_gsplat.txt"):
        e.append("cloud/setup_gsplat.sh has not finished")
    return e


def main():
    a = argparse.ArgumentParser()
    a.add_argument("variant"); a.add_argument("scene"); a.add_argument("--dry-run", action="store_true")
    a = a.parse_args()
    data = f"{WORK}/data_gsplat/{a.scene}"
    final = f"{WORK}/runs_impl/{a.scene}_{a.variant}_run1"
    tmp = final + "_partial"
    preset = C["variants"].get(a.variant, {}).get("preset", "?")
    train = [sys.executable, "simple_trainer.py", preset, "--data_dir", data, "--result_dir", f"{tmp}/gsplat",
             *map(str, C["args"])]
    problems = preflight(a.variant, a.scene, data)
    if a.dry_run:
        print(f"[train] (in {GSP}/examples)", " ".join(train))
        print("would stop because:" if problems else "no obstacle found in the configs", *problems, sep="\n  ")
        return
    if os.path.exists(f"{final}/manifest.json"):
        print(f"{final} is complete; nothing to do"); return
    problems += preflight_machine() if not problems else []
    if problems:
        sys.exit("STOP:\n  " + "\n  ".join(problems))
    if os.path.exists(tmp):
        os.rename(tmp, f"{final}_failed_{now():%Y%m%dT%H%M%S}")
    os.makedirs(tmp)
    man = dict(scene=a.scene, variant=a.variant, run=1, started=now().isoformat(),
               repo_commit=out("git", "-C", ROOT, "rev-parse", "HEAD"), implementation="gsplat",
               code_commit=C["implementation"]["commit"], seed=42,
               gpu=out("nvidia-smi", "-i", GPU, "--query-gpu=name,driver_version", "--format=csv,noheader"),
               config="configs/implementations_v1.yaml", data=data, commands={"train": train}, seconds={})
    mem, stop = [], threading.Event()
    threading.Thread(target=sample_gpu, args=(stop, mem), daemon=True).start()
    t = time.time()
    with open(f"{tmp}/train_log.txt", "w") as f:
        rc = subprocess.call(train, cwd=f"{GSP}/examples", stdout=f, stderr=subprocess.STDOUT)
    man["seconds"]["train"] = round(time.time() - t, 1)
    stop.set()
    raw = sorted(glob.glob(f"{tmp}/gsplat/ply/point_cloud_*.ply"), key=lambda p: int(p.rsplit("_", 1)[1][:-4]))
    if rc or not raw:
        json.dump({**man, "failed_step": "train", "exit_code": rc, "peak_gpu_mib": max(mem, default=None)},
                  open(f"{tmp}/failure.json", "w"), indent=1)
        sys.exit(f"STOP: training failed with code {rc}; see {tmp}/train_log.txt")
    os.makedirs(f"{tmp}/point_cloud/iteration_30000")
    exp = [sys.executable, f"{ROOT}/cloud/export_gsplat.py", data, raw[-1],
           f"{tmp}/point_cloud/iteration_30000/point_cloud.ply", f"{tmp}/export.json"]
    t = time.time()
    with open(f"{tmp}/export_log.txt", "w") as f:
        rc = subprocess.call(exp, stdout=f, stderr=subprocess.STDOUT, env={**os.environ, "GSPLAT_DIR": GSP})
    man["seconds"]["export"] = round(time.time() - t, 1)
    man["commands"]["export"] = exp
    if rc:
        json.dump({**man, "failed_step": "export", "exit_code": rc}, open(f"{tmp}/failure.json", "w"), indent=1)
        sys.exit(f"STOP: export failed with code {rc}; see {tmp}/export_log.txt")
    shutil.copytree(f"{data}/sparse/0", f"{tmp}/sparse/0")          # the analysis needs cameras and points
    for ck in glob.glob(f"{tmp}/gsplat/ckpts/*.pt"):                 # checkpoints repeat the model; not needed
        os.remove(ck)
    val = sorted(glob.glob(f"{tmp}/gsplat/stats/val_step*.json"), key=lambda p: int(p.rsplit("step", 1)[1][:-5]))
    ply = f"{tmp}/point_cloud/iteration_30000/point_cloud.ply"
    man.update(finished=now().isoformat(), peak_gpu_mib=max(mem, default=None), raw_ply=os.path.relpath(raw[-1], tmp),
               ply_sha256=sha(ply), n_gaussians=json.load(open(f"{tmp}/export.json"))["n_gaussians"],
               heldout=json.load(open(val[-1])) if val else None,
               pip_freeze=open(f"{WORK}/pip_freeze_gsplat.txt").read().splitlines())
    json.dump(man, open(f"{tmp}/manifest.json", "w"), indent=1)
    os.rename(tmp, final)
    print(f"RUN_DONE gsplat {a.variant} {a.scene}: {man['n_gaussians']:,} Gaussians, held-out {man['heldout']}, "
          f"{man['seconds']}, peak GPU {man['peak_gpu_mib']} MiB")


if __name__ == "__main__":
    main()
