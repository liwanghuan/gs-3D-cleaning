#!/usr/bin/env python3
"""
Train one run of configs/view_density_v1.yaml with the pinned official code.

    python cloud/train_view_density.py sub40 Barn
    python cloud/train_view_density.py church Church
    python cloud/train_view_density.py eth3d courtyard
    python cloud/train_view_density.py eth3d courtyard --dry-run     # print the commands only

Output: $WORK/runs_vd/<run name>/ with the model, the sparse model it was trained from, logs,
results.json (only for parts that render) and manifest.json. A finished run is never
overwritten; a failed one is kept as <name>_failed_<time>. Code commit, environment, seed and
iterations come from runs.base (configs/training_v1_5090.yaml); arguments, data folders and
steps from runs.<part>. Needs $TRAINING_CONFIG=configs/training_v1_5090.yaml (as for the five scenes).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
import time

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from train_scene import CFG, GPU, ROOT, T, WORK, now, out, sample_gpu, sha  # noqa: E402

V = yaml.safe_load(open(f"{ROOT}/configs/view_density_v1.yaml"))
R = V["runs"]


def paths(part, scene):
    p = R[part]
    sub = lambda s: s.replace("$WORK", WORK).replace("<scene>", scene)
    return sub(p["data"]), f"{WORK}/{R['work_subdir']}/{sub(p['name'])}"


def preflight(part, scene, data):
    e = []
    if V["status"] != "FIXED":
        e.append("configs/view_density_v1.yaml is not FIXED")
    if CFG != R["base"]:
        e.append(f"TRAINING_CONFIG is {CFG}; runs.base requires {R['base']}")
    if T["status"] != "FIXED":
        e.append(f"{CFG} is not FIXED")
    if part not in R["order"]:
        e.append(f"unknown part {part}; parts are {R['order']}")
    elif scene not in R[part]["scenes"]:
        e.append(f"{scene} is not in runs.{part}.scenes")
    if now().date().isoformat() > str(V["cutoff"]):
        e.append(f"the cutoff date {V['cutoff']} has passed")
    if not os.path.isdir(f"{data}/images") or not os.path.isdir(f"{data}/sparse/0"):
        e.append(f"{data} has no images/ or sparse/0; run the prep script first")
    return e


def preflight_machine(gs):
    e = []
    if out("git", "-C", ROOT, "status", "--porcelain", "--", "configs", "cloud"):
        e.append("configs/ or cloud/ has uncommitted changes; the run could not be traced to a commit")
    if out("git", "-C", gs, "rev-parse", "HEAD") != T["code"]["commit"]:
        e.append("the official code is not at the pinned commit")
    if out("git", "-C", gs, "diff", "--stat", "HEAD", "--ignore-submodules=dirty"):
        e.append("the official code was modified")
    return e


def main():
    a = argparse.ArgumentParser()
    a.add_argument("part"); a.add_argument("scene"); a.add_argument("--dry-run", action="store_true")
    a = a.parse_args()
    gs = f"{WORK}/gaussian-splatting"
    data, final = paths(a.part, a.scene) if a.part in R["order"] else ("?", "?")
    tmp = final + "_partial"
    problems = preflight(a.part, a.scene, data)
    steps = R[a.part]["steps"] if a.part in R["order"] else []
    allc = {"train": [sys.executable, "train.py", "-s", data, "-m", tmp, *map(str, R[a.part]["args"])] if steps else [],
            "render": [sys.executable, "render.py", "-m", tmp, "--skip_train", "--quiet"],
            "metrics": [sys.executable, "metrics.py", "-m", tmp]}
    cmds = [(n, allc[n]) for n in steps]
    if a.dry_run:
        for n, c in cmds: print(f"[{n}] (in {gs})", " ".join(c))
        print("would stop because:" if problems else "no obstacle found in the configs", *problems, sep="\n  ")
        return
    if os.path.exists(f"{final}/manifest.json"):
        print(f"{final} is complete; nothing to do"); return
    problems += preflight_machine(gs) if not problems else []
    if problems:
        sys.exit("STOP:\n  " + "\n  ".join(problems))
    if os.path.exists(tmp):
        os.rename(tmp, f"{final}_failed_{now():%Y%m%dT%H%M%S}")
    os.makedirs(tmp)
    n_images = len(os.listdir(f"{data}/images"))
    man = dict(part=a.part, scene=a.scene, run=1, started=now().isoformat(), repo_commit=out("git", "-C", ROOT, "rev-parse", "HEAD"),
               code_commit=T["code"]["commit"], seed=T["training"]["seed"], n_images=n_images,
               gpu=out("nvidia-smi", "-i", GPU, "--query-gpu=name,driver_version", "--format=csv,noheader"),
               training_config=CFG, view_density_config="configs/view_density_v1.yaml", data=data,
               commands={n: c for n, c in cmds}, seconds={})
    mem, stop = [], threading.Event()
    threading.Thread(target=sample_gpu, args=(stop, mem), daemon=True).start()
    for n, c in cmds:
        t = time.time()
        with open(f"{tmp}/{n}_log.txt", "w") as f:
            rc = subprocess.call(c, cwd=gs, stdout=f, stderr=subprocess.STDOUT)
        man["seconds"][n] = round(time.time() - t, 1)
        if rc:
            stop.set()
            json.dump({**man, "failed_step": n, "exit_code": rc, "peak_gpu_mib": max(mem, default=None)}, open(f"{tmp}/failure.json", "w"), indent=1)
            sys.exit(f"STOP: {n} failed with code {rc}; see {tmp}/{n}_log.txt")
    stop.set()
    shutil.copytree(f"{data}/sparse/0", f"{tmp}/sparse/0")           # the analysis needs cameras and points
    for extra in ("subsample_info.json", "extract_info.json"):
        if os.path.exists(f"{data}/{extra}"):
            shutil.copy(f"{data}/{extra}", tmp)
    ply = f"{tmp}/point_cloud/iteration_30000/point_cloud.ply"
    with open(ply, "rb") as f:
        head = f.read(4096).split(b"end_header")[0].decode()
    heldout = next(iter(json.load(open(f"{tmp}/results.json")).values())) if "metrics" in steps else None
    man.update(finished=now().isoformat(), peak_gpu_mib=max(mem, default=None), ply_sha256=sha(ply),
               n_gaussians=int(next(l for l in head.splitlines() if l.startswith("element vertex")).split()[-1]),
               heldout=heldout, pip_freeze=open(f"{WORK}/pip_freeze.txt").read().splitlines())
    json.dump(man, open(f"{tmp}/manifest.json", "w"), indent=1)
    os.rename(tmp, final)
    print(f"RUN_DONE {a.part} {a.scene}: {n_images} images, {man['n_gaussians']:,} Gaussians, held-out {heldout}, "
          f"{man['seconds']}, peak GPU {man['peak_gpu_mib']} MiB")


if __name__ == "__main__":
    main()
