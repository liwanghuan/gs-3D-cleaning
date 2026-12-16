"""COLMAP cameras with their photographs, split as 3DGS does (sorted by name, every n-th held out)."""

import os
import numpy as np
from PIL import Image
from colmap_io import qvec_to_R, read_cameras, read_images


def load_views(colmap, images, holdout):
    """-> (train, held_out) lists of camera dicts. Photographs are read by load_photo()."""
    cams = read_cameras(os.path.join(colmap, "cameras.bin"))
    ims = sorted(read_images(os.path.join(colmap, "images.bin")).values(), key=lambda im: im["name"])
    train, held = [], []
    for i, im in enumerate(ims):
        c = cams[im["camera_id"]]
        if c["model"] not in ("PINHOLE", "SIMPLE_PINHOLE"):
            raise ValueError(f"{c['model']}: rendering needs undistorted pinhole cameras")
        f = c["params"]
        fx, fy, cx, cy = f if c["model"] == "PINHOLE" else (f[0], f[0], f[1], f[2])
        cam = dict(name=im["name"], path=os.path.join(images, im["name"]), R=qvec_to_R(im["qvec"]), t=im["tvec"],
                   fx=float(fx), fy=float(fy), cx=float(cx), cy=float(cy), width=int(c["width"]), height=int(c["height"]))
        (held if holdout and i % holdout == 0 else train).append(cam)
    return train, held


def load_photo(cam):
    """[H, W, 3] float32 in [0, 1]. A photo of another size than its camera is an error, never resized."""
    with Image.open(cam["path"]) as im:
        if im.size != (cam["width"], cam["height"]):
            raise ValueError(f"{cam['name']}: photo is {im.size}, camera is {(cam['width'], cam['height'])}")
        return np.asarray(im.convert("RGB"), np.float32) / 255
