"""Render a 3DGS model from one camera: two interchangeable backends.

  gsplat     the gsplat library; NVIDIA GPU only. The only backend for real scenes.
  reference  plain PyTorch, slow. For tests and for cross-checking gsplat on small
             scenes; refuses large models so that it cannot produce a reported number.

Conventions (3DGS reference rasteriser): pixel centres at +0.5; EWA projection with
x/z, y/z clamped to 1.3 tan(fov/2) in the Jacobian; 0.3 px^2 added to the 2D
covariance diagonal; Gaussians with z <= 0.2 ignored; alpha below 1/255 ignored,
above 0.999 capped; colour = max(SH + 0.5, 0); sorted by depth of the centre.
gsplat's own handling of off-screen Gaussians may differ: compare at G0.
"""

import torch

NEAR, LOWPASS, FOV_CLAMP = 0.2, 0.3, 1.3
ALPHA_MIN, ALPHA_MAX = 1 / 255, 0.999
REFERENCE_MAX_GAUSSIANS = 50_000
GROUPS = {"xyz": ("x", "y", "z"), "f_dc": "f_dc", "f_rest": "f_rest", "opacity": "opacity", "scale": "scale", "rot": "rot"}


def group_columns(splat):
    """Stored columns of each parameter group."""
    return {g: [splat.names.index(n) for n in c] if isinstance(c, tuple) else splat.cols(c) for g, c in GROUPS.items()}


def to_params(splat, device="cpu", dtype=torch.float32):
    data = torch.tensor(splat.data, dtype=dtype, device=device)
    return {g: data[:, c] for g, c in group_columns(splat).items()}


def sh_coefficients(p):
    """[N, K, 3]; the file stores f_rest channel by channel."""
    n = len(p["xyz"])
    return torch.cat([p["f_dc"].reshape(n, 1, 3), p["f_rest"].reshape(n, 3, -1).transpose(1, 2)], 1)


def sh_basis(d):
    """Real SH up to degree 3 at unit directions [N, 3] -> [N, 16], 3DGS ordering and signs."""
    x, y, z = d.unbind(-1)
    xx, yy, zz = x * x, y * y, z * z
    return torch.stack([
        torch.full_like(x, 0.28209479177387814),
        -0.4886025119029199 * y, 0.4886025119029199 * z, -0.4886025119029199 * x,
        1.0925484305920792 * x * y, -1.0925484305920792 * y * z, 0.31539156525252005 * (2 * zz - xx - yy),
        -1.0925484305920792 * x * z, 0.5462742152960396 * (xx - yy),
        -0.5900435899266435 * y * (3 * xx - yy), 2.890611442640554 * x * y * z,
        -0.4570457994644658 * y * (4 * zz - xx - yy), 0.3731763325901154 * z * (2 * zz - 3 * xx - 3 * yy),
        -0.4570457994644658 * x * (4 * zz - xx - yy), 1.445305721320277 * z * (xx - yy),
        -0.5900435899266435 * x * (xx - 3 * yy)], -1)


def quat_to_rot(q):
    w, x, y, z = (q / q.norm(dim=-1, keepdim=True)).unbind(-1)
    return torch.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y),
                        2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x),
                        2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1).reshape(-1, 3, 3)


def _render_reference(p, cam, background, tile=32):
    if len(p["xyz"]) > REFERENCE_MAX_GAUSSIANS:
        raise ValueError(f"the reference renderer is for tests only (max {REFERENCE_MAX_GAUSSIANS} Gaussians)")
    dt, dev = p["xyz"].dtype, p["xyz"].device
    R, t = (torch.as_tensor(cam[k], dtype=dt, device=dev) for k in ("R", "t"))
    W, H, fx, fy = cam["width"], cam["height"], cam["fx"], cam["fy"]
    pc = p["xyz"] @ R.T + t
    front = torch.nonzero(pc[:, 2] > NEAR).flatten()
    front = front[torch.argsort(pc[front, 2].detach(), stable=True)]          # near to far
    x, y, z = pc[front].unbind(-1)
    u, v = fx * x / z + cam["cx"], fy * y / z + cam["cy"]
    lx, ly = FOV_CLAMP * 0.5 * W / fx, FOV_CLAMP * 0.5 * H / fy
    zero = torch.zeros_like(z)
    J = torch.stack([fx / z, zero, -fx * (x / z).clamp(-lx, lx) / z,
                     zero, fy / z, -fy * (y / z).clamp(-ly, ly) / z], -1).reshape(-1, 2, 3)
    M = J @ R @ (quat_to_rot(p["rot"][front]) * torch.exp(p["scale"][front])[:, None, :])
    C = M @ M.transpose(1, 2)
    a, b, c = C[:, 0, 0] + LOWPASS, C[:, 0, 1], C[:, 1, 1] + LOWPASS
    det = a * c - b * b
    opacity = torch.sigmoid(p["opacity"][front, 0])
    direction = p["xyz"][front].detach() + R.T @ t                             # centre minus camera position
    basis = sh_basis(direction / direction.norm(dim=-1, keepdim=True))
    sh = sh_coefficients(p)[front]
    colour = ((basis[:, :sh.shape[1], None] * sh).sum(1) + 0.5).clamp_min(0)
    rx, ry = (3.34 * torch.sqrt(s.detach()) for s in (a, c))                   # beyond this alpha < 1/255

    rows = []
    for y0 in range(0, H, tile):
        row = []
        for x0 in range(0, W, tile):
            y1, x1 = min(y0 + tile, H), min(x0 + tile, W)
            hit = torch.nonzero((u + rx > x0) & (u - rx < x1) & (v + ry > y0) & (v - ry < y1)).flatten()
            yy, xx = torch.meshgrid(torch.arange(y0, y1, dtype=dt, device=dev) + 0.5,
                                    torch.arange(x0, x1, dtype=dt, device=dev) + 0.5, indexing="ij")
            dx, dy = xx.reshape(-1, 1) - u[hit], yy.reshape(-1, 1) - v[hit]
            q = (c[hit] * dx * dx - 2 * b[hit] * dx * dy + a[hit] * dy * dy) / det[hit]
            alpha = (opacity[hit] * torch.exp(-0.5 * q)).clamp_max(ALPHA_MAX)
            alpha = torch.where(alpha < ALPHA_MIN, torch.zeros_like(alpha), alpha)
            T = torch.cumprod(torch.cat([torch.ones(len(dx), 1, dtype=dt, device=dev), 1 - alpha], 1), 1)
            row.append(((alpha * T[:, :-1]) @ colour[hit] + T[:, -1:] * background).reshape(y1 - y0, x1 - x0, 3))
        rows.append(torch.cat(row, 1))
    return torch.cat(rows, 0)


def _render_gsplat(p, cam, background):
    from gsplat import rasterization                                           # GPU machine only
    dev = p["xyz"].device
    if dev.type != "cuda":
        raise ValueError("gsplat needs an NVIDIA GPU (device cuda)")
    view = torch.eye(4, device=dev)
    view[:3, :3], view[:3, 3] = (torch.as_tensor(cam[k], dtype=torch.float32, device=dev) for k in ("R", "t"))
    K = torch.tensor([[cam["fx"], 0, cam["cx"]], [0, cam["fy"], cam["cy"]], [0, 0, 1]], dtype=torch.float32, device=dev)
    sh = sh_coefficients(p)
    image, _, _ = rasterization(p["xyz"], p["rot"], torch.exp(p["scale"]), torch.sigmoid(p["opacity"][:, 0]), sh,
                                view[None], K[None], cam["width"], cam["height"], near_plane=NEAR, eps2d=LOWPASS,
                                sh_degree=round(sh.shape[1] ** 0.5) - 1, backgrounds=background[None])
    return image[0]


def render(p, cam, backend, background=(0.0, 0.0, 0.0)):
    """[H, W, 3] in [0, 1]; differentiable with respect to the stored parameters in p."""
    bg = torch.tensor(background, dtype=p["xyz"].dtype, device=p["xyz"].device)
    image = {"reference": _render_reference, "gsplat": _render_gsplat}[backend](p, cam, bg)
    return image.clamp(0, 1)
