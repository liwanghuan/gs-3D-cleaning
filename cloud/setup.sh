#!/usr/bin/env bash
# On the cloud VM: install the pinned environment and the pinned official 3DGS code.
# Usage: bash cloud/setup.sh      (from the repository root; needs an NVIDIA driver)
set -euo pipefail
cd "$(dirname "$0")/.."
WORK=${WORK:-$HOME/gs_work}; mkdir -p "$WORK"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
if [ ! -x "$WORK/bin/micromamba" ]; then
  curl -fLs https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xj -C "$WORK" bin/micromamba
fi
export MAMBA_ROOT_PREFIX=$WORK/mamba
mm() { "$WORK/bin/micromamba" "$@"; }
# the config is read with a small bootstrap environment, so no version is repeated here
[ -d "$WORK/mamba/envs/boot" ] || mm create -y -q -n boot -c conda-forge python=3.10 pyyaml
get() { mm run -n boot python cloud/cfg.py "$1"; }
if [ ! -d "$WORK/mamba/envs/gs" ]; then
  mm create -y -q -n gs -c "nvidia/label/cuda-$(get environment.cuda_toolkit).0" -c conda-forge \
     "python=$(get environment.python)" cuda-toolkit gxx_linux-64=11 ninja pyyaml
fi
mm run -n gs python -m pip install -q --extra-index-url https://download.pytorch.org/whl/cu118 \
   "torch==$(get environment.torch)" "torchvision==$(get environment.torchvision)" "numpy==$(get environment.numpy)" \
   "plyfile==$(get environment.plyfile)" "tqdm==$(get environment.tqdm)" "setuptools<70" wheel
GS=$WORK/gaussian-splatting
[ -d "$GS/.git" ] || git clone -q "$(get code.repository)" "$GS"
git -C "$GS" checkout -q "$(get code.commit)"
for m in submodules/diff-gaussian-rasterization submodules/simple-knn; do
  git -C "$GS" submodule update -q --init --recursive "$m"
  want=$(get "code.submodules.$m"); have=$(git -C "$GS/$m" rev-parse HEAD)
  [ "$want" = "$have" ] || { echo "STOP: $m is $have, expected $want"; exit 1; }
  mm run -n gs bash -c "export CUDA_HOME=\$CONDA_PREFIX; python -m pip install -q --no-build-isolation '$GS/$m'"
done
[ -z "$(git -C "$GS" status --porcelain --untracked-files=no --ignore-submodules=dirty)" ] || { echo "STOP: the official code was modified"; exit 1; }
mm run -n gs python -m pip freeze > "$WORK/pip_freeze.txt"
mm run -n gs python - <<'P'
import torch
from diff_gaussian_rasterization import GaussianRasterizer  # noqa: F401
from simple_knn._C import distCUDA2
x = torch.rand(1000, 3, device="cuda")
assert torch.isfinite(distCUDA2(x)).all()
print("OK torch", torch.__version__, "CUDA", torch.version.cuda, torch.cuda.get_device_name(0))
P
echo "SETUP_DONE"
