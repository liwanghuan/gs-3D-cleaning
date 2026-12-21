#!/usr/bin/env bash
# Lab RTX 5090: download the ETH3D undistorted multi-view TRAINING archive (listed 5.5 GB),
# record its checksum, extract it, and arrange the 13 scenes for the official code.
# Usage (same exports as for the five scenes):
#   export TRAINING_CONFIG=configs/training_v1_5090.yaml WORK=$HOME/gs_work_5090
#   bash cloud/get_eth3d.sh
# Licence of the data: CC BY-NC-SA 4.0 (www.eth3d.net). No checksum is published, so the
# sha256 of the first complete download is written to $WORK/download/<file>.sha256 and
# every later run must match it.
set -euo pipefail
cd "$(dirname "$0")/.."
WORK=${WORK:-$HOME/gs_work}; export MAMBA_ROOT_PREFIX=$WORK/mamba PYTHONNOUSERSITE=1
mm() { "$WORK/bin/micromamba" "$@"; }
get() { mm run -n gs python -c "import yaml,sys; v=yaml.safe_load(open('configs/view_density_v1.yaml'))['runs']['eth3d']['archive']; print(v[sys.argv[1]])" "$1"; }
URL=$(get url); D=$WORK/download; mkdir -p "$D"; Z=$D/$(basename "$URL")
if [ ! -f "$Z.done" ]; then
  echo "downloading $URL (listed $(get listed_gb) GB) to $Z"
  curl -fL -C - -o "$Z" "$URL" || true
  [ "$(stat -c %s "$Z")" = "$(get bytes)" ] || { echo "STOP: $Z has $(stat -c %s "$Z") bytes, expected $(get bytes); run again to resume"; exit 1; }
  touch "$Z.done"
fi
h=$(sha256sum "$Z" | cut -d' ' -f1)
if [ -f "$Z.sha256" ]; then
  [ "$h" = "$(cat "$Z.sha256")" ] || { echo "STOP: checksum $h differs from the first download $(cat "$Z.sha256")"; exit 1; }
else
  echo "$h" > "$Z.sha256"; echo "first download: sha256 $h (recorded)"
fi
echo "size $(stat -c %s "$Z") bytes, sha256 $h"
# 7-Zip from conda-forge in its own small environment (no system package needed)
[ -d "$WORK/mamba/envs/tools" ] || mm create -y -q -n tools -c conda-forge p7zip
X=$WORK/eth3d_extracted
if [ ! -f "$X/.done" ]; then
  mkdir -p "$X"
  mm run -n tools 7z x -y -o"$X" "$Z" > "$WORK/eth3d_extract_log.txt"
  touch "$X/.done"
fi
mm run -n gs python cloud/prep_eth3d.py "$X" "$WORK/data_eth3d" "$WORK/gaussian-splatting"
echo "ETH3D_DATA_DONE"
