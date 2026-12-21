#!/usr/bin/env bash
# Lab RTX 5090: every gsplat run of configs/implementations_v1.yaml in the fixed order
# (variant default on the six scenes, then variant mcmc on the six). Needs cloud/setup_gsplat.sh.
# Finished runs are skipped, so it can be restarted. A failed run is reported (RUN_FAILED) and
# the next one starts: a failure is a result and is never re-run with other settings.
# Usage:
#   export TRAINING_CONFIG=configs/training_v1_5090.yaml WORK=$HOME/gs_work_5090
#   bash cloud/run_gsplat.sh > $WORK/run_gsplat.log 2>&1
set -uo pipefail
cd "$(dirname "$0")/.."
WORK=${WORK:-$HOME/gs_work}; export WORK MAMBA_ROOT_PREFIX=$WORK/mamba PYTHONNOUSERSITE=1
py() { "$WORK/bin/micromamba" run -n gsplat python "$@"; }
get() { py -c "import yaml,sys; v=yaml.safe_load(open('configs/implementations_v1.yaml'))[sys.argv[1]]; print(' '.join(v) if isinstance(v,list) else ' '.join(v.keys()))" "$1"; }
failed=0
for s in $(get scenes); do
  py cloud/prep_gsplat.py "$WORK/data/$s" "$WORK/data_gsplat/$s" || { echo "RUN_FAILED prep $s"; failed=$((failed+1)); }
done
for v in $(get variants); do
  for s in $(get scenes); do
    py cloud/train_gsplat.py "$v" "$s" || { echo "RUN_FAILED gsplat $v $s"; failed=$((failed+1)); }
  done
done
echo "GSPLAT_ALL_DONE ($failed failed)"
