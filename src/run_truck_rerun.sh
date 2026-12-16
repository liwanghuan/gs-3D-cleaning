#!/usr/bin/env bash
# Recompute every truck result after the image-size correction of 2026-12-16
# (configs/protocol_v1.yaml `changes`). Same scripts and order as the original runs.
# Old features must first be moved to out/features/truck_1957x1091/.
# Not re-run: alignment and literature (no camera size involved), the human review
# images and sheets (see out/reports/truck_resolution_rerun.md), CPU render cost.
set -euo pipefail
export PATH="$PWD/.venv/bin:$PATH"
[ ! -e out/features/truck.parquet ] || { echo "move the old truck features first"; exit 1; }
R=out/reports; C=configs/T1_truck.yaml
run() { local log=$1; shift; echo ">> $*"; python "$@" 2>&1 | tr '\r' '\n' | { grep -v -E '(it/s|s/it|\?it/s)\]|^ *$' || true; } > "$log"; }
run $R/T1_truck_stdout.txt src/extract_features.py --config $C
sha=$(shasum -a 256 out/features/truck.parquet | cut -d' ' -f1)
echo "$sha  out/features/truck.parquet" >> $R/T1_truck_stdout.txt
sed -i '' -E "s/^t1_parquet_sha256: [0-9a-f]+/t1_parquet_sha256: $sha/" configs/T2_checks.yaml
run $R/T2_checks_stdout.txt src/checks.py --config configs/T2_checks.yaml
run $R/L2_scan_label_stdout.txt src/scan_label.py --config configs/L2_scan_label.yaml
run $R/T3_confound_stdout.txt src/confound.py --config configs/T3_confound.yaml
run $R/diag_contrib_ratio_stdout.txt src/diagnose_contrib_ratio.py --config configs/diag_contrib_ratio.yaml
run $R/depth_strata_stdout.txt src/depth_strata.py --config configs/depth_strata.yaml
run $R/nearfield_checks_stdout.txt src/nearfield_checks.py --config configs/nearfield_checks.yaml
run $R/layer_split_stdout.txt src/layer_split.py --config configs/layer_split.yaml
run $R/photo_consistency_matched_stdout.txt src/photo_consistency_matched.py --config configs/photo_consistency_matched.yaml
run $R/T4_floaters_stdout.txt src/floaters_t4.py --config configs/T4_floaters.yaml
run $R/T4_floaters_wire_excluded_stdout.txt src/floaters_t4.py --config configs/T4_floaters_wire_excluded.yaml
run /dev/null src/extra_signals.py --config $C
run $R/protocol_v1/truck_stdout.txt src/evaluate_scene.py --config $C
run $R/protocol_v1/truck_T6T7_stdout.txt src/t6_t7_scene.py --config $C --canonical
run $R/protocol_v1/truck_T5_stdout.txt src/t5_needles.py --config $C --fig-also out/figures/2_needle_split.png
run $R/protocol_v1/T8_tables.md src/cross_scene.py
run $R/protocol_v1/redundancy.txt src/redundancy.py
bash src/run_scene_v2.sh truck
run $R/protocol_v2/v2_tables.md src/v2_cross_scene.py
run $R/protocol_v2/redundancy_and_flags.txt src/v2_redundancy.py
run $R/protocol_v2_1_dev/truck_stdout.txt src/v21_dev.py --config $C
run $R/paper_v1/baselines_truck_stdout.txt src/paper_baselines.py --config $C
run $R/paper_v1/truck_stdout.txt src/paper_evaluate.py --config $C
run $R/paper_v1/truck_sens_stdout.txt src/paper_sensitivity.py --config $C
run $R/paper_v1/truck_evidence_views_stdout.txt src/paper_evidence_views.py --config $C
run /dev/null src/paper_tables.py
echo RERUN_DONE
