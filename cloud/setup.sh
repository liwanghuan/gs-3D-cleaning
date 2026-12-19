#!/usr/bin/env bash
# On the cloud VM: install the pinned environment and the pinned official 3DGS code.
# Usage: bash cloud/setup.sh      (from the repository root; needs an NVIDIA driver)
#        TRAINING_CONFIG=configs/training_v1_5090.yaml bash cloud/setup.sh   (lab RTX 5090)
set -euo pipefail
cd "$(dirname "$0")/.."
WORK=${WORK:-$HOME/gs_work}; mkdir -p "$WORK"
echo "training config: ${TRAINING_CONFIG:-configs/training_v1.yaml}"
nvidia-smi --query-gpu=index,name,memory.total,driver_version --format=csv
free -g 2>/dev/null | head -2 || true; df -h "$WORK" | tail -1
if [ ! -x "$WORK/bin/micromamba" ]; then
  curl -fLs https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xj -C "$WORK" bin/micromamba
fi
export MAMBA_ROOT_PREFIX=$WORK/mamba PYTHONNOUSERSITE=1  # ignore ~/.local packages: only the pinned environment counts
mm() { "$WORK/bin/micromamba" "$@"; }
# the config is read with a small bootstrap environment, so no version is repeated here
[ -d "$WORK/mamba/envs/boot" ] || mm create -y -q -n boot -c conda-forge python=3.10 pyyaml
get() { mm run -n boot python cloud/cfg.py "$1"; }
# one environment per work directory: a second config needs its own WORK
ver=$(get version)
if [ -f "$WORK/training_version" ] && [ "$(cat "$WORK/training_version")" != "$ver" ]; then
  echo "STOP: $WORK was set up for $(cat "$WORK/training_version"), not $ver; use another WORK"; exit 1
fi
echo "$ver" > "$WORK/training_version"
if [ ! -d "$WORK/mamba/envs/gs" ]; then
  mm create -y -q -n gs -c "nvidia/label/cuda-$(get environment.cuda_toolkit).0" -c conda-forge \
     "python=$(get environment.python)" cuda-toolkit gxx_linux-64=11 ninja pyyaml
fi
torch=$(get environment.torch); idx=${torch##*+}          # cu118 or cu128, from the pinned version
mm run -n gs python -m pip install -q --extra-index-url "https://download.pytorch.org/whl/$idx" \
 "torch==$torch" "torchvision==$(get environment.torchvision)" "numpy==$(get environment.numpy)" \
   "plyfile==$(get environment.plyfile)" "tqdm==$(get environment.tqdm)" "setuptools<70" wheel
arch=$(get environment.cuda_arch)    # empty for training_v1: the extensions build for the card present
GS=$WORK/gaussian-splatting
[ -d "$GS/.git" ] || git clone -q "$(get code.repository)" "$GS"
git -C "$GS" checkout -q "$(get code.commit)"
for m in submodules/diff-gaussian-rasterization submodules/simple-knn; do
  git -C "$GS" submodule update -q --init --recursive "$m"
  want=$(get "code.submodules.$m"); have=$(git -C "$GS/$m" rev-parse HEAD)
  [ "$want" = "$have" ] || { echo "STOP: $m is $have, expected $want"; exit 1; }
  nvf=$(get "environment.nvcc_append_flags.$m")    # build flag only, empty for training_v1; the source is not edited
  [ -z "$nvf" ] || echo "building $m with NVCC_APPEND_FLAGS=$nvf"
  mm run -n gs bash -c "export CUDA_HOME=\$CONDA_PREFIX ${arch:+TORCH_CUDA_ARCH_LIST=$arch} ${nvf:+NVCC_APPEND_FLAGS='$nvf'}; python -m pip install -q --no-build-isolation '$GS/$m'"
done
# tracked files of the official code and of each submodule must be untouched (build outputs are untracked)
for d in "$GS" "$GS/submodules/diff-gaussian-rasterization" "$GS/submodules/simple-knn"; do
  [ -z "$(git -C "$d" status --porcelain --untracked-files=no --ignore-submodules=all)" ] || { echo "STOP: the official code was modified in $d"; git -C "$d" status --short --untracked-files=no; exit 1; }
done
mm run -n gs python -m pip freeze > "$WORK/pip_freeze.txt"
mm run -n gs python - <<'P'
import importlib, os, site, sys
assert not site.ENABLE_USER_SITE, "user site-packages (~/.local) is visible; PYTHONNOUSERSITE=1 is missing"
for m in ["numpy", "torch", "torchvision", "plyfile", "tqdm", "diff_gaussian_rasterization", "simple_knn._C"]:
    mod = importlib.import_module(m)    # simple_knn is a namespace package without __file__: check its compiled _C
    f = getattr(mod, "__file__", None) or next(iter(getattr(mod, "__path__", [])), None)
    assert f, f"cannot tell where {m} is loaded from"
    assert os.path.realpath(f).startswith(os.path.realpath(sys.prefix)), f"{m} is loaded from outside the environment: {f}"
import torch
from diff_gaussian_rasterization import GaussianRasterizer  # noqa: F401
from simple_knn._C import distCUDA2
x = torch.rand(1000, 3, device="cuda")
assert torch.isfinite(distCUDA2(x)).all()
cap = torch.cuda.get_device_capability(0)
built = [(int(a[3:-1]), int(a[-1])) for a in torch.cuda.get_arch_list() if a.startswith("sm_")]
assert any(b[0] == cap[0] and b[1] <= cap[1] for b in built), f"this PyTorch build has no kernels for capability {cap}: {built}"
print("OK torch", torch.__version__, "CUDA", torch.version.cuda, torch.cuda.get_device_name(0), "capability", torch.cuda.get_device_capability(0))
P
echo "SETUP_DONE"
