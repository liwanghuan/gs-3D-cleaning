#!/usr/bin/env bash
# Lab RTX 5090: install gsplat at the commit of configs/implementations_v1.yaml in its own
# environment "gsplat". The environment "gs" of the official code is not touched.
# Needs cloud/setup.sh to have run first (micromamba, the "boot" environment).
# Usage (repository root):  WORK=$HOME/gs_work_5090 bash cloud/setup_gsplat.sh
# Prints GSPLAT_SETUP_DONE at the end; any failure prints STOP and exits.
set -euo pipefail
cd "$(dirname "$0")/.."
WORK=${WORK:-$HOME/gs_work}
export MAMBA_ROOT_PREFIX=$WORK/mamba PYTHONNOUSERSITE=1
mm() { "$WORK/bin/micromamba" "$@"; }
[ -x "$WORK/bin/micromamba" ] && [ -d "$WORK/mamba/envs/boot" ] || { echo "STOP: run cloud/setup.sh first"; exit 1; }
get() { TRAINING_CONFIG=configs/implementations_v1.yaml mm run -n boot python cloud/cfg.py "$1"; }

if [ ! -d "$WORK/mamba/envs/gsplat" ]; then
  mm create -y -q -n gsplat -c "nvidia/label/cuda-12.8.0" -c conda-forge \
     "python=$(get environment.python)" cuda-toolkit gxx_linux-64=11 ninja pyyaml git
fi
torch=$(get environment.torch); idx=${torch##*+}
mm run -n gsplat python -m pip install -q --extra-index-url "https://download.pytorch.org/whl/$idx" \
   "torch==$torch" "torchvision==$(get environment.torchvision)" "plyfile==$(get environment.plyfile)" "setuptools<70" wheel

GSP=$WORK/gsplat
[ -d "$GSP/.git" ] || git clone -q "$(get implementation.repository)" "$GSP"
git -C "$GSP" fetch -q --tags
git -C "$GSP" checkout -q "$(get implementation.commit)"
git -C "$GSP" submodule update -q --init --recursive
[ "$(git -C "$GSP" rev-parse HEAD)" = "$(get implementation.commit)" ] || { echo "STOP: gsplat is not at the pinned commit"; exit 1; }
arch=$(get environment.cuda_arch)
echo "building gsplat for compute capability $arch (takes several minutes)"
mm run -n gsplat bash -c "export CUDA_HOME=\$CONDA_PREFIX TORCH_CUDA_ARCH_LIST=$arch MAX_JOBS=8; python -m pip install -q --no-build-isolation '$GSP'"
# example requirements of the pinned commit, without fused-bilagrid (bilateral grid is off)
grep -v -E '^\s*(#|$)|fused-bilagrid' "$GSP/examples/requirements.txt" > "$WORK/gsplat_requirements.txt"
mm run -n gsplat bash -c "export CUDA_HOME=\$CONDA_PREFIX TORCH_CUDA_ARCH_LIST=$arch; python -m pip install -q --no-build-isolation -r '$WORK/gsplat_requirements.txt'"
[ -z "$(git -C "$GSP" status --porcelain --untracked-files=no --ignore-submodules=all)" ] || { echo "STOP: the gsplat source was modified"; git -C "$GSP" status --short --untracked-files=no; exit 1; }
mm run -n gsplat python -m pip freeze > "$WORK/pip_freeze_gsplat.txt"
mm run -n gsplat python - <<'P'
import os, site, sys
assert not site.ENABLE_USER_SITE, "user site-packages (~/.local) is visible; PYTHONNOUSERSITE=1 is missing"
import torch, gsplat, fused_ssim, plyfile
for m in (torch, gsplat, fused_ssim, plyfile):
    assert os.path.realpath(m.__file__).startswith(os.path.realpath(sys.prefix)), f"{m.__name__} is loaded from outside the environment"
from gsplat.rendering import rasterization
n = 1000
means = torch.randn(n, 3, device="cuda") * 0.3 + torch.tensor([0, 0, 3.0], device="cuda")
quats = torch.nn.functional.normalize(torch.randn(n, 4, device="cuda"), dim=-1)
scales = torch.rand(n, 3, device="cuda") * 0.05
op = torch.rand(n, device="cuda"); col = torch.rand(n, 3, device="cuda")
K = torch.tensor([[[300.0, 0, 160], [0, 300.0, 120], [0, 0, 1]]], device="cuda")
img, alpha, _ = rasterization(means, quats, scales, op, col, torch.eye(4, device="cuda")[None], K, 320, 240)
assert torch.isfinite(img).all() and alpha.max() > 0, "gsplat rasterisation produced no image"
x = torch.rand(1, 3, 64, 64, device="cuda", requires_grad=True)
fused_ssim.fused_ssim(x, torch.rand(1, 3, 64, 64, device="cuda")).backward()
print("OK gsplat", gsplat.__version__, "torch", torch.__version__, torch.cuda.get_device_name(0), "capability", torch.cuda.get_device_capability(0))
P
echo "GSPLAT_SETUP_DONE"
