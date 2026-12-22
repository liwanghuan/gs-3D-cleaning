#!/usr/bin/env bash
# Lab machine: download the 13 ETH3D clean laser scans (4.5 GB together), record their
# checksums and extract them to $WORK/eth3d_scan/<scene>. Run again to resume.
# Licence of the data: CC BY-NC-SA 4.0 (www.eth3d.net).
#   export WORK=$HOME/gs_work_5090
#   bash cloud/get_eth3d_scans.sh
set -euo pipefail
cd "$(dirname "$0")/.."
WORK=${WORK:-$HOME/gs_work_5090}; export MAMBA_ROOT_PREFIX=$WORK/mamba PYTHONNOUSERSITE=1
mm() { "$WORK/bin/micromamba" "$@"; }
D=$WORK/download/eth3d_scan; X=$WORK/eth3d_scan; mkdir -p "$D" "$X"
[ -d "$WORK/mamba/envs/tools" ] || mm create -y -q -n tools -c conda-forge p7zip
mm run -n boot python -c "
import yaml; e=yaml.safe_load(open('configs/new_parts_analysis_v1.yaml'))['eth3d_scans']
for s,b in e['bytes'].items(): print(s, b, e['url'].replace('<scene>', s))" > "$D/list.txt"
while read -r s bytes url; do
  z=$D/${s}_scan_clean.7z
  if [ ! -f "$z" ] || [ "$(stat -c %s "$z")" != "$bytes" ]; then curl -fsSL -C - -o "$z" "$url" < /dev/null || true; fi
  [ "$(stat -c %s "$z" 2>/dev/null || echo 0)" = "$bytes" ] || { echo "STOP: $z is incomplete (expected $bytes bytes); run again to resume"; exit 1; }
  h=$(sha256sum "$z" | cut -d' ' -f1)
  if [ -f "$z.sha256" ]; then [ "$h" = "$(cat "$z.sha256")" ] || { echo "STOP: the checksum of $z changed"; exit 1; }; else echo "$h" > "$z.sha256"; fi
  if [ ! -f "$X/$s/.done" ]; then
    mkdir -p "$X/$s"
    mm run -n tools 7z x -y -o"$X/$s" "$z" > "$D/${s}_extract_log.txt" < /dev/null
    touch "$X/$s/.done"
  fi
  echo "$s $bytes $h"
done < "$D/list.txt"
echo "ETH3D_SCANS_DONE"
