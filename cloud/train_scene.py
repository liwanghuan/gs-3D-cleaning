#!/usr/bin/env python3
"""
Train one scene with the pinned official code, score it on the held-out images and
store everything needed to reproduce and audit the run.

    python cloud/train_scene.py Barn              # one scene
    python cloud/train_scene.py Truck --run 2     # second control run
    python cloud/train_scene.py Barn --dry-run    # print the commands only

Output: $WORK/runs/<scene>_run<k>/ with the model, logs, results.json and manifest.json.
A finished run is never overwritten. A failed one is kept as <name>_failed_<time>.
The training config is $TRAINING_CONFIG, default configs/training_v1.yaml. All runs in
$WORK/runs must come from one config; a second one is refused.
"""
import argparse
import glob
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.environ.get("WORK", os.path.expanduser("~/gs_work"))
CFG = os.environ.get("TRAINING_CONFIG", "configs/training_v1.yaml")
T = yaml.safe_load(open(f"{ROOT}/{CFG}"))
GPU = os.environ.get("CUDA_VISIBLE_DEVICES", "0").split(",")[0]   # the card the run uses, for nvidia-smi
os.environ["PYTHONNOUSERSITE"] = "1"   # the official scripts see only the pinned environment, never ~/.local
L = yaml.safe_load(open(f"{ROOT}/configs/laser_scenes_v1.yaml"))
now = lambda: dt.datetime.now(dt.timezone.utc)
out = lambda *c: subprocess.check_output(c, text=True).strip()


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 22):
            h.update(b)
    return h.hexdigest()


def preflight(scene, run):
    """Reasons not to train, as a list."""
    e = []
    is_control = scene == T["control"]["scene"]
    if T["status"] != "FIXED":
        e.append(f"{CFG} is not FIXED: the settings have not been confirmed")
    if T["scenes"] != L["scenes"]["order"]:
        e.append(f"scene lists of {CFG} and laser_scenes_v1 differ")
    if not is_control and scene not in T["scenes"]:
        e.append(f"{scene} is not in the fixed list")
    if not 1 <= run <= (T["control"]["runs"] if is_control else T["training"]["runs_per_scene"]):
        e.append(f"run {run} is not planned for {scene}")
    if not is_control and now().date().isoformat() > str(L["scenes"]["cutoff"]):
        e.append(f"the cutoff date {L['scenes']['cutoff']} has passed")
    for m in sorted(glob.glob(f"{WORK}/runs/*/manifest.json")):
        other = json.load(open(m)).get("training_config", "configs/training_v1.yaml")
        if other != CFG:
            e.append(f"{m} was trained with {other}; all runs must use one config, here {CFG}")
            break
    return e


def preflight_machine(scene, gs):
    e = []
    if out("git", "-C", ROOT, "status", "--porcelain", "--", "configs", "cloud"):
        e.append("configs/ or cloud/ has uncommitted changes; the run could not be traced to a commit")
    if out("git", "-C", gs, "rev-parse", "HEAD") != T["code"]["commit"]:
        e.append("the official code is not at the pinned commit")
    if out("git", "-C", gs, "diff", "--stat", "HEAD", "--ignore-submodules=dirty"):
        e.append("the official code was modified")
    if len(os.listdir(f"{WORK}/data/{scene}/images")) != T["data"]["n_images"][scene]:
        e.append("image count differs from the config")
    return e


def sample_gpu(stop, rec):
    while not stop.wait(10):
        try:
            rec.append(int(out("nvidia-smi", "-i", GPU, "--query-gpu=memory.used", "--format=csv,noheader,nounits").splitlines()[0]))
        except Exception:
            pass


def main():
    a = argparse.ArgumentParser()
    a.add_argument("scene"); a.add_argument("--run", type=int, default=1); a.add_argument("--dry-run", action="store_true")
    a = a.parse_args()
    gs, final = f"{WORK}/gaussian-splatting", f"{WORK}/runs/{a.scene}_run{a.run}"
    tmp = final + "_partial"
    cmds = [("train", [sys.executable, "train.py", "-s", f"{WORK}/data/{a.scene}", "-m", tmp, *map(str, T["training"]["args"])]),
            ("render", [sys.executable, "render.py", "-m", tmp, "--skip_train", "--quiet"]),
            ("metrics", [sys.executable, "metrics.py", "-m", tmp])]
    problems = preflight(a.scene, a.run)
    if a.dry_run:
        for n, c in cmds: print(f"[{n}] (in {gs})", " ".join(c))
        print("would stop because:" if problems else "no obstacle found in the configs", *problems, sep="\n  ")
        return
    if os.path.exists(f"{final}/manifest.json"):
        print(f"{final} is complete; nothing to do"); return
    problems += preflight_machine(a.scene, gs) if not problems else []
    if problems:
        sys.exit("STOP:\n  " + "\n  ".join(problems))
    if os.path.exists(tmp):
        os.rename(tmp, f"{final}_failed_{now():%Y%m%dT%H%M%S}")
    os.makedirs(tmp)
    man = dict(scene=a.scene, run=a.run, started=now().isoformat(), repo_commit=out("git", "-C", ROOT, "rev-parse", "HEAD"),
               code_commit=T["code"]["commit"], seed=T["training"]["seed"], gpu=out("nvidia-smi", "-i", GPU, "--query-gpu=name,driver_version", "--format=csv,noheader"),
               training_config=CFG, training_version=T["version"],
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
    shutil.copytree(f"{WORK}/data/{a.scene}/sparse/0", f"{tmp}/sparse/0")     # the analysis needs the cameras and points
    ply = f"{tmp}/point_cloud/iteration_30000/point_cloud.ply"
    with open(ply, "rb") as f:
        head = f.read(4096).split(b"end_header")[0].decode()
    man.update(finished=now().isoformat(), peak_gpu_mib=max(mem, default=None), ply_sha256=sha(ply),
               n_gaussians=int(next(l for l in head.splitlines() if l.startswith("element vertex")).split()[-1]),
               heldout=next(iter(json.load(open(f"{tmp}/results.json")).values())), pip_freeze=open(f"{WORK}/pip_freeze.txt").read().splitlines())
    json.dump(man, open(f"{tmp}/manifest.json", "w"), indent=1)
    os.rename(tmp, final)
    print(f"RUN_DONE {a.scene} run {a.run}: {man['n_gaussians']:,} Gaussians, held-out {man['heldout']}, {man['seconds']}, peak GPU {man['peak_gpu_mib']} MiB")


if __name__ == "__main__":
    main()
