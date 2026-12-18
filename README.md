# Measuring artefacts in trained 3D Gaussian Splatting scenes

Can floaters, needles and oversized blobs in a **trained** 3DGS scene be found
**one Gaussian at a time**, from the model and its cameras alone? This repository
scores every Gaussian with simple signals (view coverage, distance to neighbours,
size, shape, opacity and several published scores) and measures how well they agree
with independent geometry.

It is a measurement study, not a new cleaning method. Negative results are
reported in full.

## Where to start

| To see | Open |
|---|---|
| A three-line summary of every experiment, newest first | [`RESULTS.md`](RESULTS.md) |
| The benchmark of eleven signals on five scenes | [`out/reports/paper_v1/A3_benchmark.md`](out/reports/paper_v1/A3_benchmark.md) |
| The occlusion-aware signal and the cost of deletion | [`out/reports/paper_v1_addendum/README.md`](out/reports/paper_v1_addendum/README.md) |
| The laser-scan reference label | [`out/reports/L2_scan_label.md`](out/reports/L2_scan_label.md) |
| An overview of the first phase (T1–T8) | [`out/reports/milestone_T1_T8.md`](out/reports/milestone_T1_T8.md) |
| The rules every analysis follows | [`AGENTS.md`](AGENTS.md) |

Every report has the same four parts: what was done, the numbers with sample
sizes, what the result does and does not show, and what broke.

## How the work is done

- **Thresholds and tests are fixed in `configs/` before results are seen.** Any later
  change is logged in the file with the old value, the new value and the reason.
- **Every reported number comes from a committed script and config.**
- **The reference labels are imperfect, and each report says how.** The label from the
  COLMAP point cloud is precise but incomplete, and it is missing on textureless
  surfaces. The laser-scan label covers one scene and counts surfaces the scanner
  missed as errors.

## Layout

```
src/       analysis code (numpy on CPU; src/composite.c for exact compositing)
configs/   one YAML per run, with its change log
out/       reports/ (markdown and CSV) and figures/
cloud/     training scripts for new scenes (prepared, not yet run on a GPU)
docs/      design notes for later work
```

Scene data (`data/`) and per-Gaussian feature tables (`out/features/`) are not
included: together they are about 16 GB. The pre-trained models, photographs and
laser scans come from their public sources (Inria 3DGS models, Mip-NeRF 360, Tanks
and Temples).

## Running

```
python -m venv .venv && .venv/bin/pip install -r requirements.txt
bash src/run_scene.sh truck          # features and evaluation for one scene
bash src/run_laser_scene.sh <scene>  # full pipeline for a laser-scanned scene
```

Paths and settings for each scene are in `configs/T1_<scene>.yaml`.

## Licence

MIT, see [`LICENSE`](LICENSE). The datasets keep their own licences.
