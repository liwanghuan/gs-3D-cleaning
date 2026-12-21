#!/usr/bin/env python3
"""
Part 1 of configs/view_density_v1.yaml: a 40-image copy of one T&T scene.

    python cloud/prep_subsample.py <full scene folder> <output folder> [--n 40]

From the full GOF reconstruction (images/, sparse/0/*.bin) it writes <output>/sparse/0 with
  - cameras.bin unchanged,
  - images.bin: only the selected images, records copied byte for byte (poses unchanged),
  - points3D.bin: only points whose track has >= 2 selected images, track cut to those,
and <output>/images/ with a symbolic link per selected photograph. No new SfM run.

Selection (same rule as select_views of src/extract_features.py): images sorted by name,
every 8th removed as in the official --eval split (index % 8 == 0), then a fixed stride
step = n_train // n over the remaining list, first n taken.
"""
import argparse
import json
import os
import struct
import sys

HOLDOUT = 8


def read_images_raw(path):
    """{image_id: (name, camera_id, raw record bytes)} in file order."""
    out = {}
    with open(path, "rb") as f:
        (n,) = struct.unpack("<Q", f.read(8))
        for _ in range(n):
            start = f.tell()
            head = f.read(struct.calcsize("<idddddddi"))
            img_id = struct.unpack("<idddddddi", head)[0]
            cam_id = struct.unpack("<idddddddi", head)[-1]
            name = b""
            while (c := f.read(1)) != b"\x00":
                name += c
            (n_pts,) = struct.unpack("<Q", f.read(8))
            f.seek(24 * n_pts, os.SEEK_CUR)
            end = f.tell()
            f.seek(start)
            out[img_id] = (name.decode(), cam_id, f.read(end - start))
    return out


def select(names, n):
    """Indices into sorted(names) of the training images kept."""
    order = sorted(range(len(names)), key=lambda i: names[i])
    train = [order[k] for k in range(len(order)) if k % HOLDOUT != 0]
    if len(train) < n:
        sys.exit(f"STOP: only {len(train)} training images, fewer than {n}")
    step = len(train) // n
    return train[::step][:n]


def main():
    a = argparse.ArgumentParser()
    a.add_argument("src"); a.add_argument("dst"); a.add_argument("--n", type=int, default=40)
    a = a.parse_args()
    s0, d0 = f"{a.src}/sparse/0", f"{a.dst}/sparse/0"
    if os.path.exists(f"{d0}/points3D.bin"):
        print(f"{a.dst} exists; nothing to do"); return
    imgs = read_images_raw(f"{s0}/images.bin")
    ids = list(imgs)
    keep_ids = [ids[i] for i in select([imgs[k][0] for k in ids], a.n)]
    keep = set(keep_ids)
    os.makedirs(d0); os.makedirs(f"{a.dst}/images")
    with open(f"{s0}/cameras.bin", "rb") as f, open(f"{d0}/cameras.bin", "wb") as g:
        g.write(f.read())
    with open(f"{d0}/images.bin", "wb") as g:
        g.write(struct.pack("<Q", len(keep_ids)))
        for k in sorted(keep_ids, key=lambda k: imgs[k][0]):
            g.write(imgs[k][2])
    n_in = n_out = 0
    with open(f"{s0}/points3D.bin", "rb") as f, open(f"{d0}/points3D.bin.tmp", "wb") as g:
        (n,) = struct.unpack("<Q", f.read(8))
        g.write(struct.pack("<Q", 0))
        for _ in range(n):
            head = f.read(struct.calcsize("<QdddBBBdQ"))
            tl = struct.unpack("<QdddBBBdQ", head)[-1]
            tr = f.read(8 * tl)
            pairs = [struct.unpack_from("<ii", tr, 8 * j) for j in range(tl)]
            sel = [p for p in pairs if p[0] in keep]
            n_in += 1
            if len({p[0] for p in sel}) >= 2:
                g.write(head[:-8] + struct.pack("<Q", len(sel)) + b"".join(struct.pack("<ii", *p) for p in sel))
                n_out += 1
        g.seek(0); g.write(struct.pack("<Q", n_out))
    os.rename(f"{d0}/points3D.bin.tmp", f"{d0}/points3D.bin")
    for k in keep_ids:
        name = os.path.basename(imgs[k][0])
        os.symlink(os.path.realpath(f"{a.src}/images/{name}"), f"{a.dst}/images/{name}")
        assert os.path.exists(f"{a.dst}/images/{name}"), f"missing photograph {name}"
    info = dict(source=os.path.realpath(a.src), n_images_full=len(ids), n_selected=len(keep_ids),
                selected=sorted(imgs[k][0] for k in keep_ids), points_full=n_in, points_kept=n_out)
    json.dump(info, open(f"{a.dst}/subsample_info.json", "w"), indent=1)
    print(f"{a.dst}: {len(keep_ids)} of {len(ids)} images; {n_out:,} of {n_in:,} sparse points kept (track >= 2 selected)")


if __name__ == "__main__":
    main()
