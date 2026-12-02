#!/usr/bin/env bash
# Protocol v2 pipeline for one scene: clusters + label-free evidence, then
# evaluation (reproduction check first). Needs the v1 outputs of the scene
# (T1 parquet, _extra parquet, out/reports/protocol_v1/<scene>_auc.csv).
# Logs go to out/reports/protocol_v2/<scene>_*_stdout.txt (progress bars stripped).
# Usage: bash src/run_scene_v2.sh <scene>
set -euo pipefail
s="$1"
cfg="configs/T1_${s}.yaml"
mkdir -p out/reports/protocol_v2
.venv/bin/python src/v2_clusters.py --config "$cfg" 2>&1 | tr '\r' '\n' \
  | grep -v 'it/s\]\|s/it\]\|^\s*$' > "out/reports/protocol_v2/${s}_clusters_stdout.txt"
.venv/bin/python src/v2_evaluate.py --config "$cfg" 2>&1 | tr '\r' '\n' \
  | grep -v 'it/s\]\|s/it\]\|^\s*$' > "out/reports/protocol_v2/${s}_evaluate_stdout.txt"
echo "${s}: done"
