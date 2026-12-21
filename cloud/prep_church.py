#!/usr/bin/env python3
"""
Church (configs/view_density_v1.yaml, D5): extract it from the GOF archive already used for
the five scenes, if the archive holds it. Otherwise STOP (church.data_condition).

    python cloud/prep_church.py <TNT_GOF.zip> <output data folder>

Writes <output>/Church/{images, sparse/0, Church_COLMAP_SfM.log} and extract_info.json
(image count and camera size, which are not known in advance for Church).
"""
import json
import os
import struct
import sys
import zipfile

SCENE, INSIDE, KEEP = "Church", "TNT_GOF/TrainingSet", ("images/", "sparse/0/")


def main():
    zf, out = zipfile.ZipFile(sys.argv[1]), os.path.realpath(sys.argv[2])
    pre = f"{INSIDE}/{SCENE}/"
    entries = [i for i in zf.infolist() if i.filename.startswith(pre) and not i.is_dir()]
    if not entries:
        scenes = sorted({i.filename[len(INSIDE) + 1:].split("/")[0] for i in zf.infolist()
                         if i.filename.startswith(INSIDE + "/") and i.filename.count("/") > 2})
        sys.exit(f"STOP: the archive has no {pre}. Scenes in it: {', '.join(scenes)}. "
                 "Per church.data_condition, ask the researcher before any COLMAP run of our own.")
    for i in entries:
        rel = i.filename[len(pre):]
        if not (rel.startswith(KEEP) or rel == f"{SCENE}_COLMAP_SfM.log"):
            continue
        p = os.path.realpath(os.path.join(out, SCENE, rel))
        assert p.startswith(out + os.sep), i.filename            # no path may leave the output directory
        if os.path.exists(p) and os.path.getsize(p) == i.file_size:
            continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with zf.open(i) as a, open(p, "wb") as b:
            while chunk := a.read(1 << 20):
                b.write(chunk)
    n = len(os.listdir(f"{out}/{SCENE}/images"))
    b = open(f"{out}/{SCENE}/sparse/0/cameras.bin", "rb").read()
    size = list(struct.unpack("<QQ", b[16:32]))
    json.dump(dict(scene=SCENE, n_images=n, camera_size=size), open(f"{out}/{SCENE}/extract_info.json", "w"), indent=1)
    print(f"{SCENE}: {n} images, camera {size[0]} x {size[1]}")


if __name__ == "__main__":
    main()
