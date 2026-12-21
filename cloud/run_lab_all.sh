#!/usr/bin/env bash
# Lab RTX 5090, one unattended queue (start it in tmux, detach, come back later):
#   1. configs/view_density_v1.yaml   (cloud/run_view_density.sh: 40 photographs, Church, ETH3D)
#   2. configs/implementations_v1.yaml (cloud/run_gsplat.sh: gsplat default and mcmc, six scenes)
# Runs one training at a time on the one card. If part 1 stops, part 2 still runs; the end
# line says which part failed. Finished runs are skipped, so the queue can be restarted.
# Usage:
#   export TRAINING_CONFIG=configs/training_v1_5090.yaml WORK=$HOME/gs_work_5090
#   bash cloud/run_lab_all.sh 2>&1 | tee $WORK/run_lab_all.log
set -uo pipefail
cd "$(dirname "$0")/.."
WORK=${WORK:-$HOME/gs_work}; export WORK
date; bash cloud/run_view_density.sh;  vd=$?
date; bash cloud/run_gsplat.sh;        gp=$?
date; echo "LAB_ALL_DONE view_density exit $vd, gsplat exit $gp"
