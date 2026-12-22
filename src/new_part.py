#!/usr/bin/env python3
"""
Adapter between the runs of 2026-12-21 and the unchanged analysis scripts
(configs/new_parts_analysis_v1.yaml). It writes the same three configs that
src/laser_scene.py writes for the official runs; nothing is measured differently.

  python src/new_part.py prepare Barn_sub40     # checks the run, writes T1 and align configs
  python src/new_part.py label Barn_sub40       # before any AUC: tau_scan, L2 config (exit 3: no laser label)
  python src/new_part.py positives Barn_sub40   # at least 100 laser positives (exit 3: excluded)
  python src/new_part.py tidy Barn_gsdefault    # removes the row that has no meaning for gsplat
  python src/new_part.py checks Barn_sub40      # checks A and B of this scene
  python src/new_part.py list [part]            # names

Names: <scene>_sub40, eth3d_<scene>, <scene>_gsdefault, <scene>_gsmcmc; a plain scene name
(Barn) is the official run and goes through src/laser_scene.py (reproduction check).
"""
import glob
import hashlib
import json
import math
import os
import re
import shutil
import struct
import sys
import xml.etree.ElementTree as ET

import numpy as np
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import laser_scene as LS  # noqa: E402
from align_reference import crop_mask  # noqa: E402
from colmap_io import CAMERA_MODELS, read_cameras, read_images, read_points3D  # noqa: E402

CFG = "configs/new_parts_analysis_v1.yaml"
C = yaml.safe_load(open(CFG))
OUT = "out/reports/new_parts_v1"
BINS = ("cameras.bin", "images.bin", "points3D.bin")
NO_LABEL = 3                                   # exit code: go on without the laser label


def names(part):
    p = C["parts"][part]
    return [p.get("prefix", "") + s + p.get("suffix", "") for s in p["scenes"]]


def find(name):
    """name -> (part, scene, run folder); an official run is ("official", scene, folder)."""
    for part, p in C["parts"].items():
        for s, n in zip(p["scenes"], names(part)):
            if n == name:
                return part, s, p["run"].replace("<scene>", s)
    if name in C["reproduction_check"]["scenes"]:
        return "official", name, f"{LS.RUNS}/{name}_run1"
    sys.exit(f"STOP: {name} is not a planned name")


def stop_unless(ok, what):
    if not ok:
        sys.exit(f"STOP: {what}")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(1 << 22):
            h.update(b)
    return h.hexdigest()


def status(name, **kw):
    os.makedirs(OUT, exist_ok=True)
    p = f"{OUT}/{name}_status.json"
    d = json.load(open(p)) if os.path.exists(p) else {}
    d.update(name=name, **kw)
    json.dump(d, open(p, "w"), indent=1)


# ================================================================ COLMAP text -> binary
def read_text_model(d):
    """cameras.txt, images.txt, points3D.txt -> dicts / arrays (values as written)."""
    rows = lambda f: [l.rstrip("\n") for l in open(f"{d}/{f}") if not l.startswith("#")]
    cams = {}
    for l in rows("cameras.txt"):
        t = l.split()
        if t:
            cams[int(t[0])] = (t[1], int(t[2]), int(t[3]), [float(x) for x in t[4:]])
    imgs = {}
    for l in rows("images.txt")[0::2]:         # pose line, then its 2D points (possibly an empty line)
        t = l.split()
        if t:
            imgs[int(t[0])] = ([float(x) for x in t[1:8]], int(t[8]), t[9])
    pts = [(int(t[0]), [float(x) for x in t[1:4]], [int(x) for x in t[4:7]], float(t[7]), (len(t) - 8) // 2)
           for t in map(str.split, rows("points3D.txt")) if t]
    return cams, imgs, pts


def train_size(W, H, width):
    """Size of a training image under the official `-r <width>`."""
    scale = float(W / width)
    return int(W / scale), int(H / scale)


def write_binary_model(d, cams, imgs, pts, width):
    """COLMAP binaries with the cameras at the training size; 2D points and tracks are not
    needed by any analysis and are left out (track length 0)."""
    ids = {v[0]: k for k, v in CAMERA_MODELS.items()}
    os.makedirs(d, exist_ok=True)
    with open(f"{d}/cameras.bin", "wb") as f:
        f.write(struct.pack("<Q", len(cams)))
        for i, (model, W, H, p) in cams.items():
            stop_unless(model == "PINHOLE", f"camera model {model}")
            w, h = train_size(W, H, width)
            q = [p[0] * w / W, p[1] * h / H, p[2] * w / W, p[3] * h / H]
            f.write(struct.pack("<iiQQ4d", i, ids[model], w, h, *q))
    with open(f"{d}/images.bin", "wb") as f:
        f.write(struct.pack("<Q", len(imgs)))
        for i, (pose, cam, name) in imgs.items():
            f.write(struct.pack("<idddddddi", i, *pose, cam) + name.encode() + b"\0" + struct.pack("<Q", 0))
    with open(f"{d}/points3D.bin", "wb") as f:
        f.write(struct.pack("<Q", len(pts)))
        for i, xyz, rgb, err, _ in pts:
            f.write(struct.pack("<QdddBBBdQ", i, *xyz, *rgb, err, 0))


# ================================================================ ETH3D scans
def read_mlp(path):
    """MeshLab project -> [(ply path, 4x4 matrix)]."""
    out = []
    for m in ET.parse(path).getroot().iter("MLMesh"):
        M = np.array(m.find("MLMatrix44").text.split(), float).reshape(4, 4)
        stop_unless(np.allclose(M[3], [0, 0, 0, 1]) and np.abs(M[:3, :3] @ M[:3, :3].T - np.eye(3)).max() < 1e-4,
                    f"{path}: the matrix of {m.get('filename')} is not a rigid motion")
        out.append((os.path.join(os.path.dirname(path), m.get("filename")), M))
    stop_unless(out, f"{path} lists no scan")
    return out


def merge_scans(mlp, ply_out):
    from plyfile import PlyData, PlyElement
    parts = []
    for path, M in read_mlp(mlp):
        v = PlyData.read(path)["vertex"]
        x = np.stack([v["x"], v["y"], v["z"]], 1).astype(np.float64) @ M[:3, :3].T + M[:3, 3]
        print(f"  {os.path.basename(path)}: {len(x):,} points")
        parts.append(x.astype(np.float32))
    x = np.concatenate(parts)
    a = np.empty(len(x), dtype=[(k, "f4") for k in "xyz"])
    for i, k in enumerate("xyz"):
        a[k] = x[:, i]
    PlyData([PlyElement.describe(a, "vertex")]).write(ply_out)
    return x.astype(np.float64)


def bbox_crop(x):
    """The bounding box in the format of the T&T crop files. crop_mask leaves out points exactly
    on the upper x and y side, so those two sides are moved by one floating-point step."""
    lo, hi = x.min(0), x.max(0)
    X, Y = (float(np.nextafter(v, np.inf)) for v in hi[:2])
    crop = dict(axis_min=float(lo[2]), axis_max=float(hi[2]),
                bounding_polygon=[[float(lo[0]), float(lo[1]), 0.0], [X, float(lo[1]), 0.0], [X, Y, 0.0], [float(lo[0]), Y, 0.0]])
    stop_unless(crop_mask(x, crop).all(), "the bounding box does not hold the whole scan")
    return crop


# ================================================================ checks of a run
def check_ply(d, want_sha):
    ply = f"{d}/point_cloud/iteration_30000/point_cloud.ply"
    stop_unless(os.path.exists(ply), f"{ply} is missing")
    stop_unless(sha(ply) == want_sha, "the model does not match its manifest")
    return ply


def check_split(d, image_names, holdout):
    """The official code writes the test cameras first, then the training cameras."""
    stem = lambda s: os.path.splitext(os.path.basename(s))[0]
    cj = [stem(c["img_name"]) for c in json.load(open(f"{d}/cameras.json"))]
    ordered = [stem(n) for n in sorted(image_names)]
    test = [n for i, n in enumerate(ordered) if holdout and i % holdout == 0]
    train = [n for i, n in enumerate(ordered) if not (holdout and i % holdout == 0)]
    stop_unless(sorted(cj) == sorted(ordered), "cameras.json lists other images than the COLMAP model")
    stop_unless(set(cj[:len(test)]) == set(test), "the held-out images are not every 8th image by name")
    if holdout:
        pv = json.load(open(f"{d}/per_view.json"))
        n = len(next(iter(next(iter(pv.values())).values())))
        stop_unless(n == len(test), f"{n} held-out images were measured, expected {len(test)}")
    return test, train


def link(src, dst):
    if os.path.lexists(dst):
        os.remove(dst)
    os.symlink(os.path.abspath(src), dst)


def write_input_ply(path, xyz):
    from plyfile import PlyData, PlyElement
    a = np.empty(len(xyz), dtype=[(k, "f4") for k in "xyz"])
    for i, k in enumerate("xyz"):
        a[k] = xyz[:, i]
    PlyData([PlyElement.describe(a, "vertex")]).write(path)


def png_size(path):
    with open(path, "rb") as f:
        return struct.unpack(">II", f.read(24)[16:24])


# ================================================================ prepare
def prepare(name):
    stop_unless(C["status"] == "FIXED", f"{CFG} is not FIXED")
    part, scene, d = find(name)
    if part == "official":
        return LS.prepare(name)
    if os.path.exists(f"{OUT}/{name}_status.json"):
        os.remove(f"{OUT}/{name}_status.json")
    P = yaml.safe_load(open("configs/protocol_v1.yaml"))
    stop_unless(os.path.exists(f"{d}/manifest.json"), f"{d}/manifest.json is missing")
    man = json.load(open(f"{d}/manifest.json"))
    stop_unless((man["scene"], man["run"]) == (scene, 1), "the manifest is of another run")
    ply = check_ply(d, man["ply_sha256"])
    {"sub40": prepare_sub40, "eth3d": prepare_eth3d}.get(part, prepare_gsplat)(name, part, scene, d, man, ply, P)
    status(name, part=part, scene=scene, n_gaussians=man["n_gaussians"], n_images=man.get("n_images"), laser_label="pending")


def official_commit(man):
    T = yaml.safe_load(open("configs/training_v1.yaml"))
    stop_unless(man["code_commit"] == T["code"]["commit"], "trained with another code version")
    return T


def write_t1(name, ply, sparse, w, h, P, holdout, views):
    """As laser_scene.write_t1, plus the two values that differ here."""
    f = P["features"]
    pr = dict(f["projection"], train_max_width=w)
    if h:
        pr["train_height"] = h
    else:
        pr.pop("train_height", None)
    LS.write(f"configs/T1_{name}.yaml", dict(
        scene=name, protocol="configs/protocol_v1.yaml", ply=ply, colmap=sparse, out=f"out/features/{name}.parquet",
        max_views=views, knn_k=f["knn_k"], unsupported_spacing_mult=P["label"]["unsupported_spacing_mult"],
        projection=pr, eval_holdout=holdout), f"T1 feature extraction, {name} ({CFG}).")


def prepare_sub40(name, part, scene, d, man, ply, P):
    T = official_commit(man)
    args = open(f"{d}/cfg_args").read()
    stop_unless("eval=False" in args and "resolution=2" in args and man["part"] == part, f"unexpected training arguments: {args}")
    sp = f"{d}/sparse/0"
    full = f"{LS.RUNS}/{scene}_run1/sparse/0"
    cam, cam0 = read_cameras(f"{sp}/cameras.bin"), read_cameras(f"{full}/cameras.bin")
    im = {v["name"]: v for v in read_images(f"{sp}/images.bin").values()}
    im0 = {v["name"]: v for v in read_images(f"{full}/images.bin").values()}
    stop_unless(len(im) == 40 and set(im) <= set(im0), "not 40 images of the full model")
    stop_unless(all(np.array_equal(im[n][k], im0[n][k]) for n in im for k in ("qvec", "tvec"))
                and all(np.array_equal(cam[i]["params"], cam0[i]["params"]) for i in cam), "poses differ from the full model")
    from extract_features import select_views
    want = select_views([n for i, n in enumerate(sorted(im0)) if i % 8], 40)
    stop_unless(sorted(im) == want, "the 40 images are not the fixed stride of select_views")
    check_split(d, im, 0)
    c = next(iter(cam.values()))
    stop_unless([c["width"], c["height"]] == T["data"]["camera_size"][scene], "camera size")
    write_t1(name, ply, sp, round(c["width"] / 2), round(c["height"] / 2), P, 0, P["inputs"]["max_views"])
    a = yaml.safe_load(open(f"configs/align_{scene}.yaml"))
    LS.write(f"configs/align_{name}.yaml", dict(a, scene=name, colmap=sp),
             f"Transform of the full model ({scene}); src/align_reference.py is not run on this file.")
    print(f"PREPARED {name}: 40 images, poses equal to the full model")


def prepare_eth3d(name, part, scene, d, man, ply, P):
    official_commit(man)
    args = open(f"{d}/cfg_args").read()
    stop_unless("eval=True" in args and "resolution=977" in args and man["part"] == part, f"unexpected training arguments: {args}")
    cams, imgs, pts = read_text_model(f"{d}/sparse/0")
    want = yaml.safe_load(open("configs/view_density_v1.yaml"))["part2_eth3d"]["n_images"][scene]
    stop_unless(len(imgs) == want, f"{len(imgs)} images, expected {want}")
    hold = P["inputs"]["eval_holdout"]
    test, train = check_split(d, [v[2] for v in imgs.values()], hold)
    dd = f"data/derived/{name}"
    write_binary_model(f"{dd}/sparse/0", cams, imgs, pts, 977)
    link(f"{d}/point_cloud", f"{dd}/point_cloud")
    link(f"{d}/input.ply", f"{dd}/input.ply")
    small = read_cameras(f"{dd}/sparse/0/cameras.bin")
    by_name = {os.path.basename(v["name"]): small[v["camera_id"]] for v in read_images(f"{dd}/sparse/0/images.bin").values()}
    test_full = [os.path.basename(n) for i, n in enumerate(sorted(v[2] for v in imgs.values())) if i % hold == 0]
    gt = sorted(glob.glob(f"{d}/test/ours_30000/gt/*.png"))
    stop_unless(len(gt) == len(test_full), f"{len(gt)} held-out images on disk, expected {len(test_full)}")
    for f, n in zip(gt, test_full):
        stop_unless(png_size(f) == (by_name[n]["width"], by_name[n]["height"]), f"{n}: trained at {png_size(f)}, expected "
                    f"{(by_name[n]['width'], by_name[n]['height'])}")
    off = [(c["params"][2] - c["width"] / 2, c["params"][3] - c["height"] / 2) for c in small.values()]
    off = max(off, key=lambda o: math.hypot(*o))
    write_t1(name, f"{dd}/point_cloud/iteration_30000/point_cloud.ply", f"{dd}/sparse/0", 977, None, P, hold,
             min(P["inputs"]["max_views"], len(train)))
    mlp = glob.glob(f"data/eth3d_scan/{scene}/**/*.mlp", recursive=True)
    stop_unless(len(mlp) == 1, f"expected one .mlp file for {scene}, found {mlp}")
    os.makedirs("out/alignment", exist_ok=True)
    scan = merge_scans(mlp[0], f"{dd}/scan.ply")
    json.dump(bbox_crop(scan), open(f"{dd}/crop.json", "w"), indent=1)
    np.savetxt(f"out/alignment/{name}_to_gt.txt", np.eye(4), fmt="%.12e", header="ETH3D: model frame = scan frame (checked in `label`)")
    LS.write(f"configs/align_{name}.yaml", dict(scene=name, colmap=f"{dd}/sparse/0", tnt_crop=f"{dd}/crop.json", tnt_gt=f"{dd}/scan.ply",
             out_matrix=f"out/alignment/{name}_to_gt.txt", out_json=f"out/alignment/{name}_to_gt.json"),
             "Identity (configs/view_density_v1.yaml part2_eth3d.frame); src/align_reference.py is not run on this file.")
    status(name, n_train=len(train), n_test=len(test), n_cameras=len(cams), principal_point_offset_px=[round(float(o), 3) for o in off], scan_points=len(scan))
    print(f"PREPARED {name}: {len(train)} training images, {len(cams)} camera(s), largest principal-point offset "
          f"from the image centre {off[0]:+.2f}, {off[1]:+.2f} px at the training size; scan {len(scan):,} points")


def prepare_gsplat(name, part, scene, d, man, ply, P):
    I = yaml.safe_load(open("configs/implementations_v1.yaml"))
    variant = part[2:]
    stop_unless(man["code_commit"] == I["implementation"]["commit"] and man["variant"] == variant, "another gsplat version or variant")
    n = json.load(open(f"{d}/export.json"))["n_gaussians"]
    val = json.load(open(f"{d}/gsplat/stats/val_step29999.json"))
    stop_unless(n == man["n_gaussians"] == val["num_GS"], f"Gaussian counts differ: export {n}, final evaluation {val['num_GS']}")
    off = f"{LS.RUNS}/{scene}_run1/sparse/0"
    for b in BINS:
        stop_unless(sha(f"{d}/sparse/0/{b}") == sha(f"{off}/{b}"), f"{b} differs from the official run")
    dd = f"data/derived/{name}"
    os.makedirs(dd, exist_ok=True)
    link(f"{d}/point_cloud", f"{dd}/point_cloud")
    link(f"{d}/sparse", f"{dd}/sparse")
    write_input_ply(f"{dd}/input.ply", read_points3D(f"{d}/sparse/0/points3D.bin")[0])     # gsplat starts from all SfM points
    c = next(iter(read_cameras(f"{d}/sparse/0/cameras.bin").values()))
    write_t1(name, f"{dd}/point_cloud/iteration_30000/point_cloud.ply", f"{dd}/sparse/0", round(c["width"] / 2), round(c["height"] / 2),
             P, P["inputs"]["eval_holdout"], P["inputs"]["max_views"])
    LS.write_align(name, scene, f"{dd}/sparse/0")
    status(name, heldout_30000={k: val[k] for k in ("psnr", "ssim", "lpips")})
    print(f"PREPARED {name}: {n:,} Gaussians at step 30,000, cameras identical to the official run")


# ================================================================ label
def label(name):
    part, scene, _ = find(name)
    if part == "official":
        return LS.label(name)
    if part == "sub40":
        L = yaml.safe_load(open(f"configs/L2_{scene}.yaml"))
        tau = L["tau_scan_m"]
        write_l2(name, tau)
        return status(name, tau_scan_m=tau, laser_label="yes")
    if part == "eth3d":
        return label_eth3d(name)
    o = scene if scene != "Truck" else "Truck_run1"
    diff = float(np.abs(np.loadtxt(f"out/alignment/{name}_to_gt.txt") - np.loadtxt(f"out/alignment/{o}_to_gt.txt")).max())
    print(f"transform against the official run {o}: largest difference {diff:.3g}")
    stop_unless(diff <= 1e-6, "the transform differs from the official run")
    LS.label(name)
    tau, tau0 = (yaml.safe_load(open(f"configs/L2_{n}.yaml"))["tau_scan_m"] for n in (name, o))
    stop_unless(tau == tau0, f"tau_scan {tau} differs from the official run ({tau0})")
    status(name, tau_scan_m=tau, laser_label="yes")


def write_l2(name, tau):
    LS.write(f"configs/L2_{name}.yaml", dict(
        features_config=f"configs/T1_{name}.yaml", align_config=f"configs/align_{name}.yaml",
        out=f"out/features/{name}_L2_label.parquet", tau_scan_m=tau, scope="official_crop"), f"tau_scan by the rule of {CFG}.")


def label_eth3d(name):
    from paper_evaluate import scene_spacing
    from plyfile import PlyData
    from scipy.spatial import cKDTree
    t1, a = (yaml.safe_load(open(f"configs/{k}_{name}.yaml")) for k in ("T1", "align"))
    tau = round(t1["unsupported_spacing_mult"] * scene_spacing(t1), 3)           # metres: scale 1
    v = PlyData.read(a["tnt_gt"])["vertex"]
    pts = read_points3D(f"{t1['colmap']}/points3D.bin")[0]
    dist = cKDTree(np.stack([v["x"], v["y"], v["z"]], 1).astype(np.float64)).query(pts, k=1, workers=-1)[0]
    med = float(np.median(dist))
    ok = tau > 0 and med <= 0.1 * tau
    q = "  ".join(f"p{p} {x:.4f}" for p, x in zip((25, 50, 75, 90), np.percentile(dist, (25, 50, 75, 90))))
    print(f"tau_scan {tau} m; sparse points to scan (m), N = {len(pts):,}: {q}; limit for the median {0.1 * tau:.4f} -> {'PASS' if ok else 'FAIL'}")
    json.dump(dict(scale=1.0, frame_check_median_m=med, frame_check_limit_m=0.1 * tau, n_sparse=len(pts)), open(a["out_json"], "w"), indent=1)
    status(name, tau_scan_m=tau, frame_check_median_m=med, frame_check="PASS" if ok else "FAIL",
           laser_label="yes" if ok else "no: the frame check failed")
    if not ok:
        print("no laser label for this scene (rule of view_density_v1); L1 only")
        sys.exit(NO_LABEL)
    write_l2(name, tau)


def positives(name):
    part = find(name)[0]
    if part == "official":
        return LS.positives(name)
    import pandas as pd
    lab = pd.read_parquet(f"out/features/{name}_L2_label.parquet")
    n, m = int((lab.unsupported_scan == 1).sum()), int(lab.in_crop.sum())
    need = int(re.search(r"fewer than (\d+) laser positives", " ".join(yaml.safe_load(open("configs/laser_scenes_v1.yaml"))["scenes"]["allowed_exclusions"]))[1])
    print(f"laser positives: {n:,} of {m:,} in the scope; at least {need} needed")
    status(name, laser_positives=n, laser_scope=m)
    if n < need:
        shutil.move(f"configs/L2_{name}.yaml", f"configs/L2_{name}.yaml.excluded")     # l2_scopes then finds no label
        status(name, laser_label=f"no: {n} laser positives, fewer than {need}")
        print("the scene is excluded from the laser analysis by the rule of laser_scenes_v1; L1 only")
        sys.exit(NO_LABEL)


def tidy(name):
    import pandas as pd
    if not find(name)[0].startswith("gs"):
        return
    a, s = (f"out/reports/protocol_v1/{name}_{k}.csv" for k in ("auc", "strata"))
    t = pd.read_csv(a); t[t.feature != "sh_rest_ratio"].to_csv(a, index=False)
    pd.read_csv(s).drop(columns="sh_rest_ratio", errors="ignore").to_csv(s, index=False)
    print("sh_rest_ratio removed: the gsplat export has no f_rest")


def checks(name):
    """Checks A (v1 and v2) and B with the functions of the existing scripts, one scene at a time."""
    import pandas as pd
    if not os.path.exists(f"configs/L2_{name}.yaml"):
        return print("no laser label: checks A and B need one")
    import behind_surface as A1
    import behind_surface_v2 as A2
    import near_threshold as B
    os.makedirs(OUT, exist_ok=True)
    pd.DataFrame(A1.scene_rows(name)).to_csv(f"{OUT}/{name}_behind_surface.csv", index=False)
    pd.DataFrame(A2.scene_rows(name)).to_csv(f"{OUT}/{name}_behind_surface_v2.csv", index=False)
    r, d = B.scene_tables(name)
    pd.DataFrame(r).to_csv(f"{OUT}/{name}_near_threshold_auc.csv", index=False)
    pd.DataFrame(d).to_csv(f"{OUT}/{name}_near_threshold_delta.csv", index=False)
    print(f"CHECKS_DONE {name}")


if __name__ == "__main__":
    steps = dict(prepare=prepare, label=label, positives=positives, tidy=tidy, checks=checks)
    if len(sys.argv) in (2, 3) and sys.argv[1] == "list":
        print("\n".join(n for p in ([sys.argv[2]] if len(sys.argv) == 3 else C["parts"]) for n in names(p)))
    elif len(sys.argv) == 3 and sys.argv[1] in steps:
        steps[sys.argv[1]](sys.argv[2])
    else:
        sys.exit(__doc__)
