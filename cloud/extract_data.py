#!/usr/bin/env python3
"""Extract photographs, sparse model and camera log of each scene; check counts and camera size.
Usage: extract_data.py <zip> <output directory>"""
import os
import struct
import sys
import zipfile
import yaml

C = yaml.safe_load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../configs/training_v1.yaml")))["data"]
zf, out = zipfile.ZipFile(sys.argv[1]), os.path.realpath(sys.argv[2])
for scene, n in C["n_images"].items():
    pre = f"{C['inside']}/{scene}/"
    for i in zf.infolist():
        rel = i.filename[len(pre):] if i.filename.startswith(pre) else ""
        if i.is_dir() or not (rel.startswith(tuple(k + "/" for k in C["keep"])) or rel == f"{scene}_COLMAP_SfM.log"):
            continue
        p = os.path.realpath(os.path.join(out, scene, rel))
        assert p.startswith(out + os.sep), i.filename            # no path may leave the output directory
        if os.path.exists(p) and os.path.getsize(p) == i.file_size:
            continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with zf.open(i) as a, open(p, "wb") as b:
            while chunk := a.read(1 << 20):
                b.write(chunk)
    got = len(os.listdir(f"{out}/{scene}/images"))
    b = open(f"{out}/{scene}/sparse/0/cameras.bin", "rb").read()
    size = list(struct.unpack("<QQ", b[16:32]))
    if got != n or size != C["camera_size"][scene]:
        sys.exit(f"STOP: {scene}: {got} images, camera {size}; expected {n}, {C['camera_size'][scene]}")
    print(f"{scene}: {got} images, camera {size[0]} x {size[1]}")
