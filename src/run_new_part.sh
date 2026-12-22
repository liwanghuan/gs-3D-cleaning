#!/usr/bin/env bash
# Complete CPU analysis of one run of configs/new_parts_analysis_v1.yaml. As
# src/run_laser_scene.sh, restricted to the analyses that config lists.
# Usage (repository root, analysis environment active): bash src/run_new_part.sh Barn_sub40
set -euo pipefail
n=$1; log=out/reports/new_parts_v1; p1=out/reports/protocol_v1; pv=out/reports/paper_v1
mkdir -p "$log" "$p1" "$pv"
strip() { grep -v -E '(it/s|s/it)\]' ; }
step() { echo "[$(date +%H:%M:%S)] $n $1"; }
# exit code 3 of a new_part step: go on without the laser label
may_exclude() { local rc=0; python src/new_part.py "$1" "$n" 2>&1 | tee "$log/${n}_$1_stdout.txt" || rc=$?
                if [ "$rc" = 3 ]; then return 3; elif [ "$rc" != 0 ]; then exit "$rc"; fi; }
cfg=configs/T1_$n.yaml; laser=1
rm -f "configs/L2_$n.yaml" "configs/L2_$n.yaml.excluded"
step prepare;  python src/new_part.py prepare "$n" 2>&1 | tee "$log/${n}_prepare_stdout.txt"
case $n in *_sub40|eth3d_*) ;; *)
  step align;  python src/align_reference.py --config "configs/align_$n.yaml" 2>&1 | tee "$log/${n}_align_stdout.txt" ;;
esac
step label;    may_exclude label || laser=0
step features; python src/extract_features.py --config "$cfg" 2>&1 | strip | tee "$p1/${n}_T1_stdout.txt"
step extra;    python src/extra_signals.py --config "$cfg" 2>&1 | strip | tee "$p1/${n}_extra_stdout.txt"
if [ $laser = 1 ]; then
  step scan_label; python src/scan_label.py --config "configs/L2_$n.yaml" 2>&1 | tee "$log/${n}_label_table_stdout.txt"
  may_exclude positives || laser=0
fi
step protocol_v1; python src/evaluate_scene.py --config "$cfg" 2>&1 | strip | tee "$p1/${n}_stdout.txt"
python src/new_part.py tidy "$n"
step baselines; python src/paper_baselines.py --config "$cfg" 2>&1 | strip | tee "$pv/baselines_${n}_stdout.txt"
step paper_v1;  python src/paper_evaluate.py --config "$cfg" 2>&1 | tee "$pv/${n}_stdout.txt"
step checks;    python src/new_part.py checks "$n" 2>&1 | tee "$log/${n}_checks_stdout.txt"
echo "PART_DONE $n laser=$laser"
