#!/usr/bin/env python3
"""
End-to-end check of src/run_laser_scene.sh without a new model: the published truck
model goes through it under the name Truck_run1, in a separate directory, and every
table must equal the committed truck result. The refactored truck path is re-run too.

The published model was trained at 979 x 546, so its T1 config is written with that
size after `prepare` has been checked (prepare gives 978 x 546 for our own truck runs).

Usage: python src/test_laser_pipeline.py <new empty directory>
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

import numpy as np
import pandas as pd
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{ROOT}/src")
n_ok = 0


def ok(c, what):
    global n_ok
    if not c:
        sys.exit(f"FAIL {what}")
    n_ok += 1
    print("PASS", what, flush=True)


def sandbox(d):
    os.makedirs(d)
    if os.listdir(d):
        sys.exit("the directory must be empty")
    shutil.copytree(f"{ROOT}/src", f"{d}/src", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(f"{ROOT}/configs", f"{d}/configs")
    shutil.copytree(f"{ROOT}/out/reports", f"{d}/out/reports")
    shutil.copytree(f"{ROOT}/out/alignment", f"{d}/out/alignment")
    os.makedirs(f"{d}/out/features"); os.makedirs(f"{d}/data")
    for f in os.listdir(f"{ROOT}/out/features"):
        if f.startswith("truck"):
            os.symlink(f"{ROOT}/out/features/{f}", f"{d}/out/features/{f}")
    for f in ("tnt", "tandt", "models"):
        os.symlink(f"{ROOT}/data/{f}", f"{d}/data/{f}")
    run = f"{d}/data/models_laser/Truck_run1"
    os.makedirs(f"{run}/point_cloud/iteration_30000"); os.makedirs(f"{run}/sparse")
    ply = "point_cloud/iteration_30000/point_cloud.ply"
    os.symlink(f"{ROOT}/data/models/truck/{ply}", f"{run}/{ply}")
    os.symlink(f"{ROOT}/data/tandt/truck/sparse/0", f"{run}/sparse/0")
    os.symlink(f"{ROOT}/data/models/truck/input.ply", f"{run}/input.ply")     # written by the official train.py
    open(f"{run}/cfg_args", "w").write("Namespace(eval=True, resolution=2)")
    T = yaml.safe_load(open(f"{ROOT}/configs/training_v1.yaml"))
    h = hashlib.sha256(open(f"{run}/{ply}", "rb").read()).hexdigest()
    return run, dict(scene="Truck", run=1, ply_sha256=h, code_commit=T["code"]["commit"])


def same(a, b, what):
    """Equal tables apart from the scene name."""
    a, b = (x.drop(columns="scene", errors="ignore").reset_index(drop=True) for x in (a, b))
    try:
        pd.testing.assert_frame_equal(a, b, check_exact=False, rtol=0, atol=1e-12)
    except AssertionError as e:
        sys.exit(f"FAIL {what}: {e}")
    ok(len(a) > 0, f"{what}: {len(a)} rows equal")


def main(d):
    d = os.path.abspath(d)
    run, man = sandbox(d)
    env = dict(os.environ, PATH=f"{os.path.dirname(sys.executable)}:{os.environ['PATH']}")
    call = lambda *c, **e: subprocess.run(c, cwd=d, env={**env, **e}, text=True, capture_output=True)
    step = lambda s, n="Truck_run1": call("python", "src/laser_scene.py", s, n)
    J = lambda m: json.dump(m, open(f"{run}/manifest.json", "w"))

    J({**man, "ply_sha256": "0"}); ok("does not match its manifest" in step("prepare").stderr, "prepare rejects a changed model")
    J({**man, "code_commit": "0"}); ok("another code version" in step("prepare").stderr, "prepare rejects another code version")
    J(man); r = step("prepare"); ok(r.returncode == 0, "prepare accepts a matching run " + r.stderr)
    t1 = yaml.safe_load(open(f"{d}/configs/T1_Truck_run1.yaml"))
    ref = yaml.safe_load(open(f"{ROOT}/configs/T1_truck.yaml"))
    ok((t1["projection"]["train_max_width"], t1["projection"]["train_height"]) == (978, 546), "our truck runs get 978 x 546")
    ok(step("prepare", "Truck").returncode != 0 and step("prepare", "Church").returncode != 0, "unplanned names are rejected")
    t1["projection"].update(train_max_width=979)
    ok(all(t1[k] == ref[k] for k in ("max_views", "knn_k", "unsupported_spacing_mult", "projection", "eval_holdout")), "constants equal T1_truck")
    yaml.safe_dump(t1, open(f"{d}/configs/T1_Truck_run1.yaml", "w"), sort_keys=False)

    # the alignment stop: the same scene with an impossible residual
    r = call("python", "src/align_reference.py", "--config", "configs/align_Truck_run1.yaml"); ok(r.returncode == 0, "alignment runs " + r.stderr[-300:])
    p = f"{d}/out/alignment/Truck_run1_to_gt.json"; a = json.load(open(p))
    for bad in (1.0, float("nan")):
        json.dump({**a, "rms_m": bad}, open(p, "w"))
        ok("alignment check" in step("label").stderr and not os.path.exists(f"{d}/configs/L2_Truck_run1.yaml"), f"residual {bad} stops the scene")

    with open(f"{d}/pipeline.log", "w") as f:
        rc = subprocess.call(["bash", "src/run_laser_scene.sh", "Truck_run1"], cwd=d, env={**env, "SKIP_PREPARE": "1"}, stdout=f, stderr=subprocess.STDOUT)
    ok(rc == 0, f"the whole pipeline runs (log: {d}/pipeline.log)")
    ok(yaml.safe_load(open(f"{d}/configs/L2_Truck_run1.yaml"))["tau_scan_m"] == 0.289, "tau_scan = 0.289 m")
    ok(np.allclose(np.loadtxt(f"{d}/out/alignment/Truck_run1_to_gt.txt"), np.loadtxt(f"{ROOT}/out/alignment/truck_inria_to_gt.txt"), rtol=0, atol=1e-9), "alignment matrix equal")
    for s in ("", "_extra", "_L2_label", "_paper_baselines", "_primu"):
        x, y = (pd.read_parquet(f"{q}/out/features/{n}{s}.parquet") for q, n in ((d, "Truck_run1"), (ROOT, "truck")))
        ok(x.equals(y), f"features{s} identical, {len(x):,} rows")
    R = f"{ROOT}/out/reports"
    raw = lambda t, c: t[~t[c].astype(str).str.startswith("L2_wire")]
    for f, c in (("protocol_v1/{}_auc", None), ("protocol_v1/{}_strata", None), ("protocol_v1/{}_T5", None), ("protocol_v1/{}_T6", None), ("protocol_v1/{}_T7", None),
                 ("paper_v1/{}_auc", "label"), ("paper_v1/{}_strata", "label"), ("paper_v1/{}_delta", "label"), ("paper_v1/{}_redundancy", None),
                 ("paper_v1/{}_sens_needle_band", None), ("paper_v1/{}_sens_auc", "axis"), ("laser_v1/{}_near_far", "label"), ("laser_v1/{}_near_far_strata", "label"),
                 *((f"paper_v1_addendum/{{}}_{k}", "label") for k in ("auc", "strata", "delta", "deletion")), ("paper_v1_addendum/{}_redundancy", None)):
        x, y = pd.read_csv(f"{d}/out/reports/{f.format('Truck_run1')}.csv"), pd.read_csv(f"{R}/{f.format('truck')}.csv")
        same(x, raw(y, c) if c else y, f)

    # the refactored truck path, including the wire-excluded scope
    for s in ("paper_evaluate", "paper_sensitivity", "near_far_test"):
        r = call("python", f"src/{s}.py", "--config", "configs/T1_truck.yaml"); ok(r.returncode == 0, f"truck {s} runs " + r.stderr[-300:])
    for f in ("paper_v1/truck_auc", "paper_v1/truck_strata", "paper_v1/truck_delta", "paper_v1/truck_sens_auc", "laser_v1/truck_near_far", "laser_v1/truck_near_far_strata"):
        same(pd.read_csv(f"{d}/out/reports/{f}.csv"), pd.read_csv(f"{R}/{f}.csv"), f)
    print(f"LASER_PIPELINE_TEST: {n_ok} checks passed")


if __name__ == "__main__":
    main(sys.argv[1]) if len(sys.argv) == 2 else sys.exit(__doc__)
