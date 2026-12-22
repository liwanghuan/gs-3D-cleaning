#!/usr/bin/env bash
# Lab machine, CPU only: the complete analysis of the 30 runs, after cloud/setup_analysis.sh,
# cloud/get_eth3d_scans.sh and the copy of data/tnt. Inside tmux.
#   export WORK=$HOME/gs_work_5090
#   bash cloud/run_analysis.sh check      # Barn again; must reproduce the committed Mac results
#   bash cloud/run_analysis.sh            # all 30 runs, then the tables and the archive
# JOBS=2 runs that many scenes at a time (default 2). Finished runs are skipped.
set -euo pipefail
WORK=${WORK:-$HOME/gs_work_5090}; export WORK MAMBA_ROOT_PREFIX=$WORK/mamba PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES=
A=$WORK/analysis; cd "$A"
JOBS=${JOBS:-2}; L=$WORK/analysis_logs; mkdir -p "$L"
# numpy threads per scene, so that the parallel scenes share the CPU
export OMP_NUM_THREADS=$(( $(nproc) / JOBS > 0 ? $(nproc) / JOBS : 1 )); export OPENBLAS_NUM_THREADS=$OMP_NUM_THREADS
run() { "$WORK/bin/micromamba" run -n analysis "$@"; }
one() {
  local n=$1 t0=$SECONDS
  if grep -q "^PART_DONE $n " "$L/$n.log" 2>/dev/null; then echo "PART_DONE $n (earlier)"; return 0; fi
  if "$WORK/bin/micromamba" run -n analysis bash src/run_new_part.sh "$n" > "$L/$n.log" 2>&1; then
    echo "$(grep "^PART_DONE" "$L/$n.log") $((SECONDS - t0)) s"
  else
    echo "PART_FAILED $n" >> "$L/$n.log"
    echo "PART_FAILED $n after $((SECONDS - t0)) s; see $L/$n.log: $(grep -E "^STOP|Error" "$L/$n.log" | tail -1)"
  fi
}
export -f one; export L
for s in Barn Caterpillar Courthouse Ignatius Meetingroom Truck; do
  f=data/tnt/$(echo "$s" | tr '[:upper:]' '[:lower:]')/$s.ply
  [ -s "$f" ] || { echo "STOP: $A/$f is missing (copy data/tnt from the Mac)"; exit 1; }
done
if [ "${1:-}" = check ]; then
  (cd data/tnt && sha256sum -c --quiet "$A/cloud/tnt_sha256.txt") || { echo "STOP: data/tnt differs from the Mac copy; copy the named files again"; exit 1; }
  rm -f "$L/Barn.log" "$L/reproduction_ok"
  one Barn | tee "$L/check.log"
  grep -q "^PART_DONE Barn" "$L/check.log" || exit 1
  run python src/compare_reproduction.py Barn | tee "$L/reproduction.txt"
  touch "$L/reproduction_ok"; exit 0
fi
[ -f "$L/reproduction_ok" ] || { echo "STOP: run 'bash cloud/run_analysis.sh check' first; it must end with REPRODUCTION_OK"; exit 1; }
date
run python src/new_part.py list | xargs -P "$JOBS" -I{} bash -c 'one {}'
run python src/new_parts_summary.py 2>&1 | tee "$L/summary.txt"
cp "$L/summary.txt" "$L/reproduction.txt" out/reports/new_parts_v1/
cp "$WORK/pip_freeze_analysis.txt" out/reports/new_parts_v1/pip_freeze.txt
mkdir -p out/reports/new_parts_v1/manifests out/reports/new_parts_v1/logs
for d in "$WORK"/runs_vd/*_run1 "$WORK"/runs_impl/*_run1; do cp "$d/manifest.json" "out/reports/new_parts_v1/manifests/$(basename "$d").json"; done
for z in "$WORK"/download/eth3d_scan/*.sha256; do echo "$(cat "$z")  $(basename "$z" .sha256)"; done > out/reports/new_parts_v1/eth3d_scans_sha256.txt
cp "$L"/*.log out/reports/new_parts_v1/logs/
# home directory (account name) out of everything that leaves this machine
grep -rlF "$HOME" out/reports/new_parts_v1 | while read -r f; do sed -i "s#$HOME#~#g" "$f"; done || true
# small archive: every new or changed table, config and log; no Gaussian tables, no scans
git ls-files -m -o --exclude-standard -- configs out > "$L/files.txt"
tar czf "$WORK/results_new_parts.tar.gz" -T "$L/files.txt"
ls -l "$WORK/results_new_parts.tar.gz"; sha256sum "$WORK/results_new_parts.tar.gz"
grep -h "^PART_FAILED\|^STOP" "$L"/*.log || true
echo "ANALYSIS_ALL_DONE"
