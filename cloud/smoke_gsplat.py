#!/usr/bin/env python3
"""
GPU smoke test of gsplat on this card, before the queue (configs/implementations_v1.yaml, smoke_test).
Runs in the "gsplat" environment after cloud/setup_gsplat.sh:

    python cloud/smoke_gsplat.py

For each variant, trains Truck for a few steps with the FIXED arguments, so that densification,
the held-out evaluation, the trajectory video and the ply export all run once, then maps the
model back to the COLMAP frame with cloud/export_gsplat.py. Output goes to
$WORK/smoke_gsplat/<time>/ and is never analysed or packed; the 30,000-step runs do not read it
(they only reuse gsplat's half-size PNG copies of the photographs, which are identical).
Ends with SMOKE_OK, or with SMOKE_FAILED and the log to send.
"""
import glob
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from train_gsplat import C, GSP, preflight_machine  # noqa: E402
from train_scene import ROOT, WORK, now  # noqa: E402

S = C["smoke_test"]


def tail(p, n=30):
    return "".join(open(p).readlines()[-n:]) if os.path.exists(p) else ""


def main():
    problems = preflight_machine()
    if problems:
        sys.exit("SMOKE_FAILED (machine):\n  " + "\n  ".join(problems))
    scene, steps = S["scene"], int(S["steps"])
    src, data = f"{WORK}/data/{scene}", f"{WORK}/data_gsplat/{scene}"
    if subprocess.call([sys.executable, f"{ROOT}/cloud/prep_gsplat.py", src, data]):
        sys.exit("SMOKE_FAILED: prep_gsplat")
    base = f"{WORK}/smoke_gsplat/{now():%Y%m%dT%H%M%S}"
    for variant, v in C["variants"].items():
        d = f"{base}/{variant}"
        os.makedirs(d)
        cmd = [sys.executable, "simple_trainer.py", v["preset"], "--data_dir", data, "--result_dir", f"{d}/gsplat",
               *map(str, C["args"]), "--max_steps", str(steps), "--eval_steps", str(steps),
               "--save_steps", str(steps), "--ply_steps", str(steps)]
        t = time.time()
        with open(f"{d}/train_log.txt", "w") as f:
            rc = subprocess.call(cmd, cwd=f"{GSP}/examples", stdout=f, stderr=subprocess.STDOUT)
        sec = round(time.time() - t)
        raw = glob.glob(f"{d}/gsplat/ply/point_cloud_*.ply")
        val = glob.glob(f"{d}/gsplat/stats/val_step*.json")
        if rc or not raw or not val:
            print(tail(f"{d}/train_log.txt"))
            sys.exit(f"SMOKE_FAILED {variant}: training exit {rc}, ply {len(raw)}, eval {len(val)}; "
                     f"log {d}/train_log.txt (send the 30 lines above)")
        exp = [sys.executable, f"{ROOT}/cloud/export_gsplat.py", data, raw[0], f"{d}/point_cloud.ply", f"{d}/export.json"]
        with open(f"{d}/export_log.txt", "w") as f:
            rc = subprocess.call(exp, stdout=f, stderr=subprocess.STDOUT, env={**os.environ, "GSPLAT_DIR": GSP})
        if rc:
            print(tail(f"{d}/export_log.txt"))
            sys.exit(f"SMOKE_FAILED {variant}: export exit {rc}; log {d}/export_log.txt (send the lines above)")
        e = json.load(open(f"{d}/export.json"))
        print(f"smoke {variant}: {steps} steps in {sec} s, {e['n_gaussians']:,} Gaussians, "
              f"held-out {json.load(open(val[0]))}, export ok")
    print(f"SMOKE_OK gsplat trains, evaluates and exports on this card ({base}; not analysed)")


if __name__ == "__main__":
    main()
