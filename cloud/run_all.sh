#!/usr/bin/env bash
# On the cloud VM: control run 1, then the five scenes in the fixed order, then control run 2.
# Finished runs are skipped, so it can be restarted. Stops at the first failure.
# Usage: nohup bash cloud/run_all.sh > ~/gs_work/run_all.log 2>&1 &
#        ONLY=pilot bash cloud/run_all.sh      # control run 1 and the first scene only
#        export TRAINING_CONFIG=configs/training_v1_5090.yaml first on the lab RTX 5090
set -euo pipefail
cd "$(dirname "$0")/.."
WORK=${WORK:-$HOME/gs_work}; export WORK MAMBA_ROOT_PREFIX=$WORK/mamba PYTHONNOUSERSITE=1  # ignore ~/.local packages: only the pinned environment counts
run() { "$WORK/bin/micromamba" run -n gs python "$@"; }
control=$(run cloud/cfg.py control.scene); scenes=$(run cloud/cfg.py scenes)
[ "${ONLY:-}" = pilot ] && scenes=$(echo "$scenes" | head -1)
run cloud/train_scene.py "$control" --run 1
for s in $scenes; do run cloud/train_scene.py "$s"; done
if [ "${ONLY:-}" != pilot ]; then
  for k in $(seq 2 "$(run cloud/cfg.py control.runs)"); do run cloud/train_scene.py "$control" --run "$k"; done
fi
echo "ALL_DONE"
