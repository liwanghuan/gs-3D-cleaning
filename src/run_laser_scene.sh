#!/usr/bin/env bash
# Complete CPU analysis of one laser-referenced scene after its run was fetched to
# data/models_laser/. Stops at the first failed check.
# Usage (repository root, .venv active): bash src/run_laser_scene.sh Barn     (or Truck_run1)
set -euo pipefail
s=$1; log=out/reports/laser_v1; mkdir -p "$log"
strip() { grep -v -E '(it/s|s/it)\]' ; }
if [ "${SKIP_PREPARE:-}" != 1 ]; then python src/laser_scene.py prepare "$s"; fi
python src/align_reference.py  --config "configs/align_$s.yaml" | tee "$log/${s}_align_stdout.txt"
python src/laser_scene.py label "$s" | tee "$log/${s}_tau_stdout.txt"          # alignment check, before any AUC
# as src/run_scene.sh, with the laser label and its count check before the first AUC
p1=out/reports/protocol_v1; mkdir -p "$p1" out/reports/paper_v1; cfg=configs/T1_$s.yaml
python src/extract_features.py --config "$cfg" 2>&1 | strip | tee "$p1/${s}_T1_stdout.txt"
python src/extra_signals.py    --config "$cfg" 2>&1 | strip | tee "$p1/${s}_extra_stdout.txt"
python src/scan_label.py       --config "configs/L2_$s.yaml" | tee "$log/${s}_label_stdout.txt"
python src/laser_scene.py positives "$s" | tee "$log/${s}_positives_stdout.txt"
python src/evaluate_scene.py   --config "$cfg" 2>&1 | strip | tee "$p1/${s}_stdout.txt"
python src/t6_t7_scene.py      --config "$cfg" 2>&1 | strip | tee "$p1/${s}_T6T7_stdout.txt"
python src/t5_needles.py       --config "$cfg" 2>&1 | strip | tee "$p1/${s}_T5_stdout.txt"
python src/paper_baselines.py  --config "configs/T1_$s.yaml" 2>&1 | strip | tee "out/reports/paper_v1/baselines_${s}_stdout.txt"
python src/paper_evaluate.py   --config "configs/T1_$s.yaml" | tee "out/reports/paper_v1/${s}_stdout.txt"
python src/paper_sensitivity.py --config "configs/T1_$s.yaml" | tee "out/reports/paper_v1/${s}_sens_stdout.txt"
add=out/reports/paper_v1_addendum; mkdir -p "$add"                             # configs/paper_v1_addendum.yaml
python src/primu_coverage.py   --config "configs/T1_$s.yaml" | tee "$add/${s}_primu_stdout.txt"
python src/paper_addendum.py   --config "configs/T1_$s.yaml" | tee "$add/${s}_stdout.txt"
python src/near_far_test.py    --config "configs/T1_$s.yaml" | tee "$log/${s}_near_far_stdout.txt"
echo "LASER_SCENE_DONE $s"
