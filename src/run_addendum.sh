#!/usr/bin/env bash
# configs/paper_v1_addendum.yaml for the given scenes (default: the five published models).
# Usage (repository root, .venv active): bash src/run_addendum.sh [scene ...]
set -euo pipefail
L=out/reports/paper_v1_addendum; mkdir -p "$L"
for s in "${@:-truck room playroom garden bicycle}"; do for s in $s; do
  python src/primu_coverage.py --config "configs/T1_$s.yaml" | tee "$L/${s}_primu_stdout.txt"
  if [ "$s" = truck ]; then python src/primu_coverage.py --config configs/T1_truck.yaml --all-views | tee "$L/truck_primu_allviews_stdout.txt"; fi
  python src/paper_addendum.py --config "configs/T1_$s.yaml" | tee "$L/${s}_stdout.txt"
done; done
echo ADDENDUM_DONE
