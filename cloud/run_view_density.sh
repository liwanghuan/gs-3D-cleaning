#!/usr/bin/env bash
# Lab RTX 5090: every run of configs/view_density_v1.yaml in the fixed order.
#   1. Part 1: the five T&T scenes with 40 photographs (data from the five-scene runs)
#   2. Church: extracted from TNT_GOF.zip if it is there; full model, then 40 photographs
#   3. ETH3D: the 13 training scenes (needs bash cloud/get_eth3d.sh first)
# Finished runs are skipped, so it can be restarted. A failed TRAINING stops the script.
# If Church is not in the archive, the Church runs are skipped with a STOP message and
# the ETH3D runs continue (the researcher decides about Church later).
# Usage:
#   export TRAINING_CONFIG=configs/training_v1_5090.yaml WORK=$HOME/gs_work_5090
#   nohup bash cloud/run_view_density.sh > $WORK/run_vd.log 2>&1 &
#   ONLY=sub40 | church | eth3d   bash cloud/run_view_density.sh     (one part only)
set -euo pipefail
cd "$(dirname "$0")/.."
WORK=${WORK:-$HOME/gs_work}; export WORK MAMBA_ROOT_PREFIX=$WORK/mamba PYTHONNOUSERSITE=1
py() { "$WORK/bin/micromamba" run -n gs python "$@"; }
scenes() { py -c "import yaml,sys; print(' '.join(yaml.safe_load(open('configs/view_density_v1.yaml'))['runs'][sys.argv[1]]['scenes']))" "$1"; }
want() { [ -z "${ONLY:-}" ] || [ "${ONLY}" = "$1" ]; }

if want sub40; then
  for s in $(scenes sub40); do
    [ "$s" = Church ] && continue                       # after the Church data exist
    py cloud/prep_subsample.py "$WORK/data/$s" "$WORK/data_vd/${s}_sub40"
    py cloud/train_view_density.py sub40 "$s"
  done
fi
if want church; then
  if py cloud/prep_church.py "$WORK/download/TNT_GOF.zip" "$WORK/data"; then
    py cloud/train_view_density.py church Church
    py cloud/prep_subsample.py "$WORK/data/Church" "$WORK/data_vd/Church_sub40"
    py cloud/train_view_density.py sub40 Church
  else
    echo "CHURCH_SKIPPED (see the STOP message above); continuing"
  fi
fi
if want eth3d; then
  if [ -d "$WORK/data_eth3d" ]; then
    for s in $(scenes eth3d); do py cloud/train_view_density.py eth3d "$s"; done
  else
    echo "ETH3D_SKIPPED: run bash cloud/get_eth3d.sh first"
  fi
fi
echo "VD_ALL_DONE"
