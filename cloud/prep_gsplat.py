#!/usr/bin/env python3
"""
Data folder for one gsplat run of configs/implementations_v1.yaml, without copying photographs:

    python cloud/prep_gsplat.py $WORK/data/Barn $WORK/data_gsplat/Barn

<out>/images and <out>/sparse are links to the official run's data. <out>/images_2 holds one
link per photograph: gsplat requires that folder for --data_factor 2 and, because the photographs
are JPEG, downsamples them itself into <out>/images_2_png (so nothing is written into the
official data folder).
"""
import os
import sys


def main():
    src, out = map(os.path.abspath, sys.argv[1:3])
    names = sorted(os.listdir(f"{src}/images"))
    if not names or not os.path.isdir(f"{src}/sparse/0"):
        sys.exit(f"STOP: {src} has no images/ or sparse/0")
    if any(not n.lower().endswith((".jpg", ".jpeg")) for n in names):
        sys.exit("STOP: not all photographs are JPEG; gsplat would then use images_2 as already downsampled")
    os.makedirs(f"{out}/images_2", exist_ok=True)
    for name, target in (("images", f"{src}/images"), ("sparse", f"{src}/sparse")):
        if not os.path.islink(f"{out}/{name}"):
            os.symlink(target, f"{out}/{name}")
    for n in names:
        p = f"{out}/images_2/{n}"
        if not os.path.islink(p):
            os.symlink(f"{src}/images/{n}", p)
    print(f"PREP_DONE {out}: {len(names)} photographs linked")


if __name__ == "__main__":
    main()
