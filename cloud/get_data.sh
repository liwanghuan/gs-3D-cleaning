#!/usr/bin/env bash
# On the cloud VM: download the pinned data archive (8.0 GB), check it, extract what is needed.
# Usage: bash cloud/get_data.sh   (the data entries are the same in every training config)
set -euo pipefail
cd "$(dirname "$0")/.."
WORK=${WORK:-$HOME/gs_work}; export MAMBA_ROOT_PREFIX=$WORK/mamba PYTHONNOUSERSITE=1  # ignore ~/.local packages: only the pinned environment counts
run() { "$WORK/bin/micromamba" run -n gs "$@"; }
get() { run python cloud/cfg.py "$1"; }
D=$WORK/download; mkdir -p "$D"; Z=$D/$(get data.file)
if [ ! -f "$Z.ok" ]; then
  curl -fL -C - -o "$Z" "$(get data.source)/resolve/$(get data.revision)/$(get data.file)" || [ "$(stat -c %s "$Z")" = "$(get data.bytes)" ]
  echo "$(get data.sha256)  $Z" | sha256sum -c - && touch "$Z.ok"
fi
run python cloud/extract_data.py "$Z" "$WORK/data"
echo "DATA_DONE"
