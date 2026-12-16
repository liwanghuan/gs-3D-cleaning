"""P1 + P2 + P4: refit an already repaired model on its training photographs.

  P1  mode 'local' moves only Gaussians within radius_spacings x spacing of an edited
      point; all others are constants and are bitwise identical in the output (R3a).
      mode 'full' moves every Gaussian (R3b).
  P2  no clone, split, prune or opacity reset: count and row order never change.
  P4  every parameter group is updated at every step, at the full SH degree, with
      the constant learning rates of the config.

Held-out views are never loaded here. Usage: python src/refit.py --config <yaml>

Config keys: ply, colmap, images, holdout, backend, device, background, out (.ply),
mode, steps, seed, ssim_weight, lr {xyz, f_dc, f_rest, opacity, scale, rot}, and for
'local': edited_points (.npy [M, 3]), radius_spacings, spacing. No key has a default.
"""

import argparse
import json
import numpy as np
import torch
import torch.nn.functional as F
import yaml
from scipy.spatial import cKDTree
from image_metrics import C1, C2, WINDOW
from render import group_columns, render, to_params
from splat_io import read_splat, write_splat
from views import load_photo, load_views


def ssim_torch(a, b):
    """Differentiable twin of image_metrics.ssim, [H, W, 3]."""
    w = torch.tensor(WINDOW, dtype=a.dtype, device=a.device)
    k = torch.outer(w, w).expand(3, 1, 11, 11)
    blur = lambda x: F.conv2d(x.permute(2, 0, 1)[None], k, padding=5, groups=3)
    ma, mb = blur(a), blur(b)
    va, vb, cab = blur(a * a) - ma ** 2, blur(b * b) - mb ** 2, blur(a * b) - ma * mb
    return (((2 * ma * mb + C1) * (2 * cab + C2)) / ((ma ** 2 + mb ** 2 + C1) * (va + vb + C2))).mean()


def free_mask(xyz, cfg):
    if cfg["mode"] == "full":
        return np.ones(len(xyz), bool)
    if cfg["mode"] != "local":
        raise ValueError("mode must be 'local' or 'full'")
    points = np.load(cfg["edited_points"], allow_pickle=False).reshape(-1, 3)
    distance, _ = cKDTree(points).query(xyz)
    return distance <= cfg["radius_spacings"] * cfg["spacing"]


def optimise(splat, free, views, cfg):
    """-> (new stored values [N, F] as they are in memory, log)."""
    base = to_params(splat, cfg["device"])
    if set(cfg["lr"]) != set(base):
        raise ValueError(f"lr needs exactly the groups {sorted(base)}")
    index = torch.tensor(np.flatnonzero(free), device=cfg["device"])
    leaf = {g: v[index].clone().requires_grad_() for g, v in base.items()}          # P1: only these exist for the optimiser
    adam = torch.optim.Adam([dict(params=[leaf[g]], lr=cfg["lr"][g]) for g in leaf], eps=1e-15)
    full = lambda: {g: base[g].index_copy(0, index, leaf[g]) for g in base}
    rng, order, log = np.random.default_rng(cfg["seed"]), [], []
    photos = {}
    for step in range(cfg["steps"]):
        if not order:
            order = list(rng.permutation(len(views)))
        cam = views[order.pop()]
        if cam["name"] not in photos:
            photos[cam["name"]] = torch.tensor(load_photo(cam))
        photo = photos[cam["name"]].to(cfg["device"])
        image = render(full(), cam, cfg["backend"], cfg["background"])
        w = cfg["ssim_weight"]
        loss = (1 - w) * (image - photo).abs().mean() + w * (1 - ssim_torch(image, photo))
        if not torch.isfinite(loss):
            raise RuntimeError(f"loss is not finite at step {step}")
        adam.zero_grad()
        loss.backward()
        adam.step()                                                                # P4: every step
        log.append(dict(step=step, image=cam["name"], loss=loss.item()))
    new = splat.data.copy()
    with torch.no_grad():
        final = full()
        for g, columns in group_columns(splat).items():
            new[:, columns] = final[g].cpu().numpy()
    return new, log


def refit(cfg):
    splat = read_splat(cfg["ply"])
    xyz = splat.data[:, group_columns(splat)["xyz"]]
    free = free_mask(xyz, cfg)
    if not free.any():
        raise ValueError("no Gaussian is free to move")
    train, _ = load_views(cfg["colmap"], cfg["images"], cfg["holdout"])
    new, log = optimise(splat, free, train, cfg)
    changed = write_splat(cfg["out"], splat, new, ~free)                            # checks the freeze, then writes
    info = dict(config=cfg, n_gaussians=len(free), n_free=int(free.sum()), n_changed=changed, torch=torch.__version__, log=log)
    with open(cfg["out"] + ".json", "w") as f:
        json.dump(info, f, indent=1)
    return info


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--config", required=True)
    r = refit(yaml.safe_load(open(ap.parse_args().config)))
    print(f"{r['n_free']} of {r['n_gaussians']} Gaussians free, {r['n_changed']} changed; loss {r['log'][0]['loss']:.4f} -> {r['log'][-1]['loss']:.4f}")
