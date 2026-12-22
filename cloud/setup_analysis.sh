#!/usr/bin/env bash
# Lab machine, CPU: a separate copy of the repository and a Python environment with the Mac's
# versions (configs/new_parts_analysis_v1.yaml). The training environments are not touched.
#   export WORK=$HOME/gs_work_5090
#   bash cloud/setup_analysis.sh
set -euo pipefail
cd "$(dirname "$0")/.."
WORK=${WORK:-$HOME/gs_work_5090}; export MAMBA_ROOT_PREFIX=$WORK/mamba PYTHONNOUSERSITE=1
mm() { "$WORK/bin/micromamba" "$@"; }
C=configs/new_parts_analysis_v1.yaml
[ -x "$WORK/bin/micromamba" ] || { echo "STOP: $WORK/bin/micromamba is missing"; exit 1; }
[ -z "$(git status --porcelain -- configs src cloud)" ] || { echo "STOP: configs/, src/ or cloud/ has uncommitted changes"; exit 1; }
get() { mm run -n boot python -c "import yaml; e=yaml.safe_load(open('$C'))['environment']; print($1)"; }
[ -d "$WORK/mamba/envs/analysis" ] || mm create -y -q -n analysis -c conda-forge "python=$(get "e['python']")" pip
get "'\n'.join(e['packages'])" > "$WORK/analysis_requirements.txt"
mm run -n analysis python -m pip install -q -r "$WORK/analysis_requirements.txt"
mm run -n analysis python -m pip freeze > "$WORK/pip_freeze_analysis.txt"
# separate working copy, so that the repository used for training stays clean
A=$WORK/analysis
[ -d "$A/.git" ] || git clone -q "$PWD" "$A"
[ -z "$(git -C "$A" status --porcelain --untracked-files=no)" ] || { echo "STOP: $A has changed files (results of an earlier run?); send me this message"; exit 1; }
git -C "$A" fetch -q "$PWD" HEAD && git -C "$A" checkout -q --detach FETCH_HEAD
mkdir -p "$A/data/tnt" "$WORK/eth3d_scan"
ln -sfn "$WORK/runs" "$A/data/models_laser"
ln -sfn "$WORK/runs_vd" "$A/data/runs_vd"
ln -sfn "$WORK/runs_impl" "$A/data/runs_impl"
ln -sfn "$WORK/eth3d_scan" "$A/data/eth3d_scan"
(cd "$A" && mm run -n analysis python src/test_new_parts.py)
echo "analysis copy: $A at $(git -C "$A" rev-parse --short HEAD)"
echo "memory: $(free -g | awk '/^Mem/{print $2}') GB, $(nproc) CPU threads"
echo "ANALYSIS_SETUP_DONE"
