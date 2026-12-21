# Seed replicate — Truck_run1 vs Truck_run2 (and run 1 vs the published truck)
Run: 2026-12-21 · config: `configs/seed_replicate_v1.yaml` (FIXED 2026-12-21, before any number of either run was computed) · commit: fe571ab + this change (config and `src/seed_replicate.py` uncommitted at run time)

## What I did
I ran the unchanged laser pipeline `src/run_laser_scene.sh` on two truck models: Truck_run1 and Truck_run2. Both were trained on the lab RTX 5090 with identical code, settings and seed (`configs/training_v1_5090.yaml`). They still differ, because GPU training is not bitwise deterministic. The pipeline covers alignment check, T1 features, L1, L2 raw and the paper_v1 evaluation.

`src/seed_replicate.py` then compares the two runs' paper_v1 tables, signal by signal. It also compares run 1 with the published Inria truck model. That model was trained with a different code version, so run 1 vs published is reported but not read as seed variation.

## Numbers

Both runs pass the alignment check: camera-centre RMS 0.00368 m, limit 0.029 m, tau_scan 0.29 m (published truck: 0.289 m).

| | Truck_run1 | Truck_run2 | published truck |
|---|---|---|---|
| Gaussians seen by ≥ 1 view (L1 scope) | 2,396,246 | 2,383,121 | 2,531,534 |
| L1 positives (20 × spacing) | 988,579 | 984,525 | 1,069,154 |
| L2_raw scope (crop, seen) | 487,756 | 486,604 | 516,497 |
| L2_raw positives (tau_scan 0.29 m) | 3,707 | 4,482 | 4,991 |

**Within-depth AUC.** 11 signals × 2 labels gives 22 signal–label pairs (controls excluded).

| | run 1 vs run 2 (seed) | run 1 vs published |
|---|---|---|
| median \|ΔAUC\| (N = 22) | 0.027 | 0.038 |
| max \|ΔAUC\| | 0.082 (contrib_ratio, L2) | 0.101 (contrib_ratio, L2) |
| \|ΔAUC\| larger than the narrower 95 % CI width | 9 of 22 | 14 of 22 |
| side of 0.5 changes | 3: L1 opacity 0.496→0.507; L2 anisotropy 0.513→0.478; L2 SplatAudit 0.556→0.495 | 4: L1 anisotropy, L1 opacity, L2 anisotropy, L2 SplatAudit |
| isolation / k16 vs SplatAudit / REFINE verdicts (4 pairs × 2 labels) | same 8 of 8 (all "a beats b") | same 8 of 8 |

**L2_raw, within depth.** Columns are run 1 / run 2 / published.

| Signal | AUC (run 1 / run 2 / published) |
|---|---|
| isolation | 0.839 / 0.797 / 0.780 |
| tidi k16 | 0.858 / 0.813 / 0.799 |
| volume | 0.755 / 0.752 / 0.720 |
| view_frac | 0.636 / 0.689 / 0.711 |

**Paired differences, L2_raw.** Δ is isolation minus the baseline, run 1 / run 2.

| Comparison | Δ (run 1 / run 2) |
|---|---|
| isolation − SplatAudit | +0.283 / +0.303 |
| isolation − REFINE | +0.251 / +0.187 |

Full tables are in `seed_replicate.csv` and `seed_replicate_verdicts.csv`; stdout is in `seed_replicate_stdout.txt`.

## What this does and does not show
**Only the training draw differs between run 1 and run 2,** and that alone moves within-depth AUCs by a median of 0.027, up to 0.082. In 9 of 22 cases the change is larger than the block-bootstrap 95 % interval. So the bootstrap interval, which resamples space within one model, understates the run-to-run uncertainty. The paper's intervals must say so.

**Signals within about 0.06 of 0.5 can change side from the training draw alone:** opacity, anisotropy and SplatAudit did so here. A "same side of 0.5" verdict on such a signal is not robust to retraining. Isolation, k16 and volume stay far from 0.5 in both runs, and every isolation-vs-baseline verdict is unchanged.

**Limits of this check:**
- One scene and two runs: this gives the size of the effect on truck, not its distribution.
- The run-1-vs-published differences mix seed and code version, and are not interpreted.
- The wire-excluded scope is not available, because its 2,103 judged ids belong to the published model's Gaussians.

**Label failure modes on truck:**
- L2 counts scanner-missed surfaces as positive: the wire and the truck's underside.
- L1 is high-precision / low-recall here (truck precision 97.57 %, recall 35.23 %, `B_finding.md`). It is denser on textured surfaces and absent on blank ones.

## What broke
Nothing failed.

- Both runs needed no excluded camera.
- run 1 uses 8 of 10 L1 depth strata; run 2 and the published model use 9 (strata with < 100 per class are skipped by paper_v1). This is part of the measured variation.
- `src/run_laser_scene.sh` also wrote the T5–T7, sensitivity and addendum tables for both runs. They are committed with this check but not interpreted here.
