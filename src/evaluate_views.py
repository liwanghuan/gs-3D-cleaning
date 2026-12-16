"""P3: render a fixed list of views of one model and score them against the photographs.

Never trains, never writes a model. Usage: python src/evaluate_views.py --config <yaml>

Config keys: ply, colmap, images, holdout (8), split (held_out | train), backend
(gsplat | reference), device, background, out, save_images.
Writes <out>/per_image.csv and <out>/summary.json.
"""

import argparse
import csv
import hashlib
import json
import os
import numpy as np
import torch
import yaml
from PIL import Image
from image_metrics import psnr, ssim
from render import render, to_params
from splat_io import read_splat
from views import load_photo, load_views


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 24):
            h.update(block)
    return h.hexdigest()


def evaluate(cfg):
    train, held = load_views(cfg["colmap"], cfg["images"], cfg["holdout"])
    views = {"train": train, "held_out": held}[cfg["split"]]
    if not views:
        raise ValueError(f"no views in split {cfg['split']}")
    params = to_params(read_splat(cfg["ply"]), cfg["device"])
    os.makedirs(cfg["out"], exist_ok=True)
    rows = []
    for cam in views:
        photo = load_photo(cam)
        with torch.no_grad():
            image = render(params, cam, cfg["backend"], cfg["background"]).cpu().numpy()
        rows.append(dict(image=cam["name"], psnr=psnr(image, photo), ssim=ssim(image, photo)))
        if cfg["save_images"]:
            Image.fromarray(np.round(image * 255).astype(np.uint8)).save(
                os.path.join(cfg["out"], os.path.splitext(cam["name"])[0].replace("/", "_") + ".png"))
    with open(os.path.join(cfg["out"], "per_image.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, ["image", "psnr", "ssim"]); w.writeheader(); w.writerows(rows)
    summary = dict(config=cfg, ply_sha256=sha256(cfg["ply"]), n_gaussians=len(params["xyz"]), n_images=len(rows),
                   psnr_mean=float(np.mean([r["psnr"] for r in rows])), ssim_mean=float(np.mean([r["ssim"] for r in rows])),
                   torch=torch.__version__)
    with open(os.path.join(cfg["out"], "summary.json"), "w") as f:
        json.dump(summary, f, indent=1)
    return rows, summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--config", required=True)
    _, s = evaluate(yaml.safe_load(open(ap.parse_args().config)))
    print(f"{s['n_images']} images: PSNR {s['psnr_mean']:.3f} dB, SSIM {s['ssim_mean']:.4f}")
