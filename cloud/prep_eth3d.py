#!/usr/bin/env python3
"""
Part 2 of configs/view_density_v1.yaml: arrange the extracted ETH3D undistorted training
archive in the layout the official 3DGS code reads.

    python cloud/prep_eth3d.py <extracted archive folder> <output folder> <official code folder>

For each scene of runs.eth3d.scenes it writes <output>/<scene>/sparse/0/{cameras,images,points3D}.txt
(copies; the official code writes points3D.ply next to them) and <output>/<scene>/images/
(one symbolic link per photograph listed in images.txt). It checks the image count against
part2_eth3d.n_images and that every camera is PINHOLE, and STOPs on any mismatch.
"""
import glob
import os
import shutil
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = yaml.safe_load(open(f"{ROOT}/configs/view_density_v1.yaml"))


def image_names(images_txt):
    lines = [l.rstrip("\n") for l in open(images_txt) if not l.startswith("#")]
    return [l.split()[9] for l in lines[0::2] if l.strip()]   # pose line: ID QW QX QY QZ TX TY TZ CAMERA_ID NAME


def main():
    src, out, gs = (os.path.realpath(p) for p in sys.argv[1:4])
    reader = open(f"{gs}/scene/dataset_readers.py").read()
    uses_basename = "os.path.basename(extr.name)" in reader     # how the pinned code joins image paths
    print(f"official code joins images by {'basename' if uses_basename else 'full name'}")
    for scene in V["runs"]["eth3d"]["scenes"]:
        cal = glob.glob(f"{src}/**/{scene}/dslr_calibration_undistorted", recursive=True)
        if len(cal) != 1:
            sys.exit(f"STOP: {scene}: expected one dslr_calibration_undistorted folder, found {cal}")
        sdir = os.path.dirname(cal[0])
        names = image_names(f"{cal[0]}/images.txt")
        want = V["part2_eth3d"]["n_images"][scene]
        if len(names) != want:
            sys.exit(f"STOP: {scene}: {len(names)} images in images.txt, expected {want}")
        models = {l.split()[1] for l in open(f"{cal[0]}/cameras.txt") if l.strip() and not l.startswith("#")}
        if models != {"PINHOLE"}:
            sys.exit(f"STOP: {scene}: camera models {models}, expected PINHOLE (undistorted)")
        dst = f"{out}/{scene}"
        os.makedirs(f"{dst}/sparse/0", exist_ok=True)
        for f in ("cameras.txt", "images.txt", "points3D.txt"):
            if not os.path.exists(f"{dst}/sparse/0/{f}"):
                shutil.copy(f"{cal[0]}/{f}", f"{dst}/sparse/0/{f}")
        os.makedirs(f"{dst}/images", exist_ok=True)
        for n in names:
            photo = os.path.join(sdir, "images", n)
            if not os.path.exists(photo):
                sys.exit(f"STOP: {scene}: photograph {photo} listed in images.txt is missing")
            link = os.path.join(dst, "images", os.path.basename(n) if uses_basename else n)
            os.makedirs(os.path.dirname(link), exist_ok=True)
            if not os.path.islink(link):
                os.symlink(photo, link)
        print(f"{scene}: {len(names)} images, PINHOLE, -> {dst}")
    print("ETH3D_PREP_DONE")


if __name__ == "__main__":
    main()
