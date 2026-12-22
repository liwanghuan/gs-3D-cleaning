#!/usr/bin/env python3
"""
Tests of src/new_part.py, src/run_new_part.sh, src/compare_reproduction.py and
src/new_parts_summary.py. No result of the new runs is read.

  python src/test_new_parts.py                 # unit tests, a few seconds
  python src/test_new_parts.py --e2e <empty dir>   # one made-up run of each part through the whole pipeline
                                               # (thinned Barn model and scan, never reported)
"""
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile

import numpy as np
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, f"{ROOT}/src")
from plyfile import PlyData, PlyElement  # noqa: E402

import compare_reproduction as CR  # noqa: E402
import new_part as N  # noqa: E402
import new_parts_summary as S  # noqa: E402
from align_reference import crop_mask  # noqa: E402
from colmap_io import read_cameras, read_images, read_points3D  # noqa: E402

n_ok = 0


def ok(c, what):
    global n_ok
    if not c:
        sys.exit(f"FAIL {what}")
    n_ok += 1
    print("PASS", what, flush=True)


def stops(f, *a):
    try:
        f(*a)
    except SystemExit as e:
        return isinstance(e.code, str) and e.code.startswith("STOP")
    return False


def ply(path, x):
    a = np.empty(len(x), dtype=[(k, "f4") for k in "xyz"])
    for i, k in enumerate("xyz"):
        a[k] = x[:, i]
    PlyData([PlyElement.describe(a, "vertex")]).write(path)


def mlp(path, items):
    m = "".join(f'<MLMesh label="{f}" filename="{f}"><MLMatrix44>\n' + "\n".join(" ".join(repr(float(v)) for v in r) for r in M)
                + "\n</MLMatrix44></MLMesh>" for f, M in items)
    open(path, "w").write(f"<!DOCTYPE MeshLabDocument>\n<MeshLabProject><MeshGroup>{m}</MeshGroup></MeshLabProject>")


def rigid(seed):
    r = np.random.default_rng(seed)
    Q, _ = np.linalg.qr(r.normal(size=(3, 3)))
    M = np.eye(4); M[:3, :3] = Q * np.sign(np.linalg.det(Q)); M[:3, 3] = r.normal(size=3) * 5
    return M


def write_text_model(d, cams, imgs, pts):
    os.makedirs(d)
    f = lambda v: " ".join(repr(float(x)) for x in v)
    open(f"{d}/cameras.txt", "w").write("# c\n" + "".join(f"{i} PINHOLE {w} {h} {f(p)}\n" for i, (w, h, p) in cams.items()))
    open(f"{d}/images.txt", "w").write("# i\n" + "".join(f"{i} {f(q)} {f(t)} {c} {n}\n\n" for i, (q, t, c, n) in imgs.items()))
    open(f"{d}/points3D.txt", "w").write("# p\n" + "".join(f"{i} {f(x)} 1 2 3 0.5 1 2 3 4\n" for i, x in enumerate(pts)))


def unit():
    C = N.C
    ns = [n for p in C["parts"] for n in N.names(p)]
    ok(len(ns) == 30 and len(set(ns)) == 30, "30 different names")
    ok(N.find("eth3d_relief_2") == ("eth3d", "relief_2", "data/runs_vd/eth3d_relief_2_run1")
       and N.find("Truck_gsmcmc") == ("gsmcmc", "Truck", "data/runs_impl/Truck_mcmc_run1"), "names lead to the run folders")
    V, I = (yaml.safe_load(open(f"configs/{f}.yaml")) for f in ("view_density_v1", "implementations_v1"))
    ok(C["parts"]["eth3d"]["scenes"] == V["part2_eth3d"]["scenes"] and set(C["parts"]["sub40"]["scenes"]) == set(V["part1_tt_subsampled"]["scenes"]) - {"Church"}
       and C["parts"]["gsmcmc"]["scenes"] == I["scenes"] == C["parts"]["gsdefault"]["scenes"], "scenes as in the two fixed configs, without Church")
    ok(set(C["eth3d_scans"]["bytes"]) == set(C["parts"]["eth3d"]["scenes"]), "one scan archive per ETH3D scene")
    ok(N.train_size(1954, 1090, 977) == (977, 545), "training size of a 1954 x 1090 photograph")
    with tempfile.TemporaryDirectory() as d:
        r = np.random.default_rng(0)
        cams = {3: (6208, 4135, [3400.1, 3401.2, 3110.5, 2060.25]), 7: (6200, 4130, [3390., 3391., 3100., 2065.])}
        q = r.normal(size=(5, 4)); q /= np.linalg.norm(q, axis=1)[:, None]
        imgs = {i + 1: (q[i], r.normal(size=3), [3, 7][i % 2], f"dslr/IMG_{i}.JPG") for i in range(5)}
        pts = r.normal(size=(50, 3))
        write_text_model(f"{d}/t", cams, imgs, pts)
        N.write_binary_model(f"{d}/b", *N.read_text_model(f"{d}/t"), 977)
        c, im, p = read_cameras(f"{d}/b/cameras.bin"), read_images(f"{d}/b/images.bin"), read_points3D(f"{d}/b/points3D.bin")[0]
        ok(np.array_equal(p, pts) and all(np.array_equal(im[i]["qvec"], imgs[i][0]) and np.array_equal(im[i]["tvec"], imgs[i][1])
           and im[i]["camera_id"] == imgs[i][2] and im[i]["name"] == imgs[i][3] for i in imgs), "text model -> binary: poses, names and points exact")
        X = np.array([.3, -.2, 4.])
        full = np.array([cams[3][2][0] * X[0] / X[2] + cams[3][2][2], cams[3][2][1] * X[1] / X[2] + cams[3][2][3]])
        w, h, k = c[3]["width"], c[3]["height"], c[3]["params"]
        small = np.array([k[0] * X[0] / X[2] + k[2], k[1] * X[1] / X[2] + k[3]])
        ok(np.allclose(small, full * [w / 6208, h / 4135]) and w in (976, 977), "a point projects to the same place at the training size")
        M = [rigid(1), rigid(2)]
        world = r.normal(size=(400, 3)) * [10, 6, 2]
        for i in range(2):
            ply(f"{d}/scan{i}.ply", (world[i::2] - M[i][:3, 3]) @ M[i][:3, :3])
        mlp(f"{d}/a.mlp", [("scan0.ply", M[0]), ("scan1.ply", M[1])])
        got = N.merge_scans(f"{d}/a.mlp", f"{d}/m.ply")
        ok(np.allclose(got, np.concatenate([world[0::2], world[1::2]]), atol=1e-5), "two scans merged into the common frame")
        crop = json.loads(json.dumps(N.bbox_crop(got)))
        lo, hi = got.min(0), got.max(0)
        out = np.concatenate([np.where(np.eye(3) > 0, hi + 1e-4, (lo + hi) / 2), np.where(np.eye(3) > 0, lo - 1e-4, (lo + hi) / 2)])
        ok(crop_mask(got, crop).all() and not crop_mask(out, crop).any(), "bounding box keeps every scan point and nothing outside")
        bad = M[0].copy(); bad[:3, :3] *= 1.5
        mlp(f"{d}/bad.mlp", [("scan0.ply", bad)])
        ok(stops(N.read_mlp, f"{d}/bad.mlp"), "a scan matrix that scales is refused")
        names = [f"{i:03d}.jpg" for i in range(20)]
        json.dump({"o": {"PSNR": {str(i): 1 for i in range(3)}}}, open(f"{d}/per_view.json", "w"))
        good = names[0::8] + [n for i, n in enumerate(names) if i % 8]
        json.dump([{"img_name": n[:-4]} for n in good], open(f"{d}/cameras.json", "w"))
        a = N.check_split(d, names, 8)
        json.dump([{"img_name": n[:-4]} for n in names], open(f"{d}/cameras.json", "w"))
        ok(len(a[0]) == 3 and len(a[1]) == 17 and stops(N.check_split, d, names, 8), "held-out images checked, wrong split refused")
    ok(stops(N.find, "Church_sub40"), "Church is not a planned name")
    if N.C["status"] != "FIXED":
        ok(stops(N.prepare, "Barn_sub40"), "refuses to run while the config is a DRAFT")

    f, keys = "out/reports/paper_v1/Barn_auc.csv", ["label", "signal"]
    old = CR.committed(f)
    ok(CR.compare(old.copy(), old, keys, "same") == [], "reproduction check: equal tables pass")
    t = old.copy(); t.loc[2, "auc_within_depth"] += 0.0004
    u = old.copy(); u.loc[2, "auc_within_depth"] += 0.0006
    v = old.copy(); v.loc[0, "n_pos"] += v.loc[0, "n_pos"] // 100
    ok(CR.compare(t, old, keys, "t") == [] and CR.compare(u, old, keys, "u") and CR.compare(v, old, keys, "v")
       and CR.compare(old.iloc[1:], old, keys, "w"), "reproduction check: tolerance, counts and missing rows")
    dl = CR.committed("out/reports/paper_v1/Barn_delta.csv")
    x = dl.copy(); x.loc[0, "verdict"] = "changed"
    ok(CR.compare(x, dl, ["label", "kind", "a", "b"], "x"), "reproduction check: a changed verdict fails")

    bs = CR.committed("out/reports/laser_v1/behind_surface.csv"); bs = bs[bs.scene == "Barn"].reset_index(drop=True)
    i = bs.index[bs.group == "poorly_observed"][0]
    y, z = bs.copy(), bs.copy()
    y.loc[i, "share_hole_majority"] += 2 / bs.n[i]; z.loc[i, "share_hole_majority"] += 3 / bs.n[i]
    ok(CR.compare(y, bs, ["group"], "y") == [] and CR.compare(z, bs, ["group"], "z"), "reproduction check: shares may move by 2 Gaussians, not 3")

    r = S.read_out("p", "s", {"a": True, "b": None, "c": True})
    ok(r["verdict"] == "holds" and r["testable"] == 2 and r["not_testable"] == "b", "prediction holds on the testable scenes")
    ok(S.read_out("p", "s", {"a": True, "c": False})["fails_on"] == "c" and S.read_out("p", "s", {"a": None})["verdict"] == "no testable scene", "prediction fails / not testable")
    L = dl[dl.label == "L2_raw"]
    a, b = L[L.kind == "within_depth"].iloc[0][["a", "b"]]
    p, q = S.pair(L, a, b), S.pair(L, b, a)
    ok(np.allclose([p[0], p[1], p[2]], [-q[0], -q[2], -q[1]]) and (p[3] == q[3]) == (p[3] == "no difference"), "a pair read in both orders")


# ================================================================ end to end
def e2e(d):
    os.makedirs(d, exist_ok=True)
    if os.listdir(d):
        sys.exit("the directory must be empty")
    from scipy.spatial import cKDTree
    from align_reference import apply
    from laser_scene import RUNS
    src, rng = f"{ROOT}/{RUNS}/Barn_run1", np.random.default_rng(0)
    for x in ("src", "configs", "out/alignment", "out/reports/paper_v1"):
        shutil.copytree(f"{ROOT}/{x}", f"{d}/{x}", ignore=shutil.ignore_patterns("__pycache__"))
    cp = f"{d}/configs/new_parts_analysis_v1.yaml"
    s = open(cp).read().replace("status: DRAFT", "status: FIXED"); open(cp, "w").write(s)
    os.makedirs(f"{d}/data/models_laser"); os.makedirs(f"{d}/data/tnt/barn")
    os.symlink(src, f"{d}/data/models_laser/Barn_run1")
    T = np.loadtxt(f"{ROOT}/out/alignment/Barn_to_gt.txt")
    # thinned scan, thinned model
    v = PlyData.read(f"{ROOT}/data/tnt/barn/Barn.ply")["vertex"]
    scan = np.stack([v["x"], v["y"], v["z"]], 1).astype(np.float64); scan = scan[rng.permutation(len(scan))[:1_500_000]]
    ply(f"{d}/data/tnt/barn/Barn.ply", scan)
    for f in ("Barn.json", "Barn_COLMAP_SfM.log", "Barn_trans.txt"):
        os.symlink(f"{ROOT}/data/tnt/barn/{f}", f"{d}/data/tnt/barn/{f}")
    g = PlyData.read(f"{src}/point_cloud/iteration_30000/point_cloud.ply")["vertex"].data
    g = g[np.sort(rng.permutation(len(g))[:60_000])]
    Tr, Im = (yaml.safe_load(open(f"{ROOT}/configs/{f}.yaml")) for f in ("training_v1", "implementations_v1"))

    def run_dir(rel, data, **man):
        r = f"{d}/data/{rel}"
        os.makedirs(f"{r}/point_cloud/iteration_30000")
        p = f"{r}/point_cloud/iteration_30000/point_cloud.ply"
        PlyData([PlyElement.describe(data, "vertex")]).write(p)
        json.dump(dict(run=1, n_gaussians=len(data), ply_sha256=N.sha(p), **man), open(f"{r}/manifest.json", "w"))
        return r

    # 40 photographs
    r = run_dir("runs_vd/Barn_sub40_run1", g, part="sub40", scene="Barn", code_commit=Tr["code"]["commit"], n_images=40)
    os.makedirs(f"{d}/full/images")
    os.symlink(f"{src}/sparse", f"{d}/full/sparse")
    names = [x["name"] for x in read_images(f"{src}/sparse/0/images.bin").values()]
    for n in names:
        open(f"{d}/full/images/{n}", "w").close()
    subprocess.run([sys.executable, f"{ROOT}/cloud/prep_subsample.py", f"{d}/full", f"{d}/sub"], check=True)
    shutil.copytree(f"{d}/sub/sparse", f"{r}/sparse")
    N.write_input_ply(f"{r}/input.ply", read_points3D(f"{r}/sparse/0/points3D.bin")[0])
    open(f"{r}/cfg_args", "w").write("Namespace(eval=False, resolution=2)")
    json.dump([{"img_name": n[:-4]} for n in sorted(x["name"] for x in read_images(f"{r}/sparse/0/images.bin").values())], open(f"{r}/cameras.json", "w"))

    # gsplat: no f_rest
    keep = [n for n in g.dtype.names if not n.startswith(("f_rest", "n"))]
    h = np.empty(len(g), dtype=[(k, "f4") for k in keep])
    for k in keep:
        h[k] = g[k]
    r = run_dir("runs_impl/Barn_default_run1", h, variant="default", scene="Barn", code_commit=Im["implementation"]["commit"])
    shutil.copytree(f"{src}/sparse", f"{r}/sparse"); os.makedirs(f"{r}/gsplat/stats")
    json.dump(dict(n_gaussians=len(h)), open(f"{r}/export.json", "w"))
    json.dump(dict(num_GS=len(h), psnr=1., ssim=1., lpips=1.), open(f"{r}/gsplat/stats/val_step29999.json", "w"))

    # ETH3D layout: 14 Barn photographs, the scan in the model frame, split into two moved scans
    sc = "pipes"
    r = run_dir(f"runs_vd/eth3d_{sc}_run1", g, part="eth3d", scene=sc, code_commit=Tr["code"]["commit"], n_images=14)
    im = sorted(read_images(f"{src}/sparse/0/images.bin").values(), key=lambda x: x["name"])[::29][:14]
    k = next(iter(read_cameras(f"{src}/sparse/0/cameras.bin").values()))
    cams = {1: (k["width"], k["height"], k["params"]), 2: (k["width"] + 6, k["height"] + 3, k["params"])}
    Minv = np.linalg.inv(T)
    model_scan = apply(Minv, scan)
    pts = read_points3D(f"{src}/sparse/0/points3D.bin")[0]
    near = cKDTree(model_scan).query(pts, workers=-1)[0]
    pts = pts[near < np.quantile(near, .3)]
    write_text_model(f"{r}/sparse/0", cams, {i + 1: (x["qvec"], x["tvec"], 1 + i % 2, "dslr/" + x["name"]) for i, x in enumerate(im)}, pts)
    N.write_input_ply(f"{r}/input.ply", pts)
    nm = [x["name"] for x in im]; test = nm[0::8]
    json.dump([{"img_name": n[:-4]} for n in test + [n for n in nm if n not in test]], open(f"{r}/cameras.json", "w"))
    json.dump({"ours_30000": {"PSNR": {n: 1 for n in test}}}, open(f"{r}/per_view.json", "w"))
    open(f"{r}/cfg_args", "w").write("Namespace(eval=True, resolution=977)")
    os.makedirs(f"{r}/test/ours_30000/gt")
    for i, n in enumerate(test):
        W, H, _ = cams[1 + nm.index(n) % 2]
        open(f"{r}/test/ours_30000/gt/{i:05d}.png", "wb").write(b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", *N.train_size(W, H, 977)))
    e = f"{d}/data/eth3d_scan/{sc}/{sc}/scan_clean"; os.makedirs(e)
    M = [rigid(3), rigid(4)]
    for i in range(2):
        ply(f"{e}/scan{i + 1}.ply", (model_scan[i::2] - M[i][:3, 3]) @ M[i][:3, :3])
    mlp(f"{e}/scan_alignment.mlp", [(f"scan{i + 1}.ply", M[i]) for i in range(2)])

    env = dict(os.environ, PATH=f"{os.path.dirname(sys.executable)}:{os.environ['PATH']}")
    ns = ["Barn_sub40", "Barn_gsdefault", f"eth3d_{sc}"]
    ps = {n: subprocess.Popen(["bash", "src/run_new_part.sh", n], cwd=d, env=env, stdout=open(f"{d}/{n}.log", "w"), stderr=subprocess.STDOUT) for n in ns}
    for n, p in ps.items():
        rc = p.wait(); log = open(f"{d}/{n}.log").read()
        ok(rc == 0 and f"PART_DONE {n} laser=1" in log, f"{n}: the whole pipeline runs" if rc == 0 else f"{n}\n" + log[-2500:])
    import pandas as pd
    P = {n: pd.read_csv(f"{d}/out/reports/paper_v1/{n}_auc.csv").set_index(["label", "signal"]) for n in ns}
    lab = {n: pd.read_parquet(f"{d}/out/features/{n}_L2_label.parquet") for n in ns}
    ok(lab["Barn_sub40"].equals(lab["Barn_gsdefault"]), "same Gaussians, scan and transform: 40-photograph and gsplat path give the same laser label")
    m = lab["Barn_sub40"].in_crop & lab[f"eth3d_{sc}"].in_crop
    s = float(np.cbrt(np.linalg.det(T[:3, :3])))
    a, b = lab["Barn_sub40"].dist_to_scan_m[m] / s, lab[f"eth3d_{sc}"].dist_to_scan_m[m]
    ok(m.sum() > 1000 and (b <= a + 1e-3).all() and np.mean(np.abs(a - b) < 1e-3) > .9, "ETH3D path: distances agree with the T&T path after scaling")
    ok("sh_rest_ratio" not in set(pd.read_csv(f"{d}/out/reports/protocol_v1/Barn_gsdefault_auc.csv").feature), "sh_rest_ratio removed for gsplat")
    ok(yaml.safe_load(open(f"{d}/configs/T1_eth3d_{sc}.yaml"))["max_views"] == 12, "ETH3D: all 12 training images are evidence views")
    ok(all(np.isfinite(P[n].loc[("L2_raw", "isolation"), "auc_pooled"]) for n in ns), "laser AUC computed for the three parts")
    out = subprocess.run([sys.executable, "src/new_parts_summary.py"], cwd=d, env=env, capture_output=True, text=True)
    ok(out.returncode == 0 and "SUMMARY_DONE 3 of 30 runs" in out.stdout, "summary over an incomplete set names what is missing" if out.returncode == 0 else out.stderr[-2000:])

    # exclusions: scan moved away -> frame check fails -> L1 only
    mlp(f"{e}/scan_alignment.mlp", [(f"scan{i + 1}.ply", np.array([[1, 0, 0, 50.], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]) @ M[i]) for i in range(2)])
    q = subprocess.run(["bash", "src/run_new_part.sh", f"eth3d_{sc}"], cwd=d, env=env, capture_output=True, text=True)
    t = pd.read_csv(f"{d}/out/reports/paper_v1/eth3d_{sc}_auc.csv")
    ok(q.returncode == 0 and f"PART_DONE eth3d_{sc} laser=0" in q.stdout and set(t.label) == {"L1"}, "failed frame check: no laser label, L1 only" if q.returncode == 0 else q.stdout[-2500:])


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--e2e":
        e2e(os.path.abspath(sys.argv[2]))
    elif len(sys.argv) == 1:
        unit()
    else:
        sys.exit(__doc__)
    print(f"ALL {n_ok} NEW-PART CHECKS PASSED")
