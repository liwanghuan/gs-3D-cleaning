# Truck recomputed at the correct image size — truck
Run: 2026-12-16 · config: `configs/T1_truck.yaml` (979 × 546) and every config that reads truck features · protocol change logged before the run in 956a45e · old values: d3a08bd

## What I did
- **Error.** Truck features were projected at the COLMAP camera size, 1957 × 1091 px. The published photographs are 979 × 546 px (all 251), and `resolution=1` means training at the photograph size. The `protocol_v1` log had stated that truck was unaffected; that was wrong.
- **Rerun.** `src/run_truck_rerun.sh` recomputed the truck features and every analysis that reads them. `src/compare_truck_rerun.py` compares the result with commit d3a08bd. Full tables: `truck_resolution_rerun_tables.md`.
- **Wire set.** It is now pinned to the 2,103 Gaussians the researcher judged (`configs/wire_ids_truck.txt`); see "What broke".

## Numbers

| quantity | N | old (1957 × 1091) | new (979 × 546) |
|---|---|---|---|
| unseen by all 40 views | 2,541,226 | 10,397 | 9,692 |
| seen by < 3 views | 2,541,226 | 197,473 | 195,210 |
| Gaussians whose view count changed | 2,541,226 | – | 32,468 |
| L1 positives in scope | 2,530,829 → 2,531,534 | 1,068,450 | 1,069,154 |
| L2 positives in scope, raw | 516,491 → 516,497 | 4,985 | 4,991 |
| L2 positives in scope, wire excluded | 514,388 → 514,394 | 2,882 | 2,888 |

Within-depth AUC (L1: τ = 20 × spacing, 10 strata; L2: τ = 0.289 m, 5 strata):

| signal | L1 old → new | L2 raw old → new | L2 wire-excluded old → new |
|---|---|---|---|
| `view_frac` | 0.6900 → 0.6904 | 0.7104 → 0.7106 | 0.7050 → 0.7052 |
| `isolation` | 0.6203 → 0.6201 | 0.7801 → 0.7799 | 0.8345 → 0.8345 |
| `contrib_ratio` | 0.3970 → 0.4142 | 0.2909 → 0.3351 | 0.2950 → 0.3408 |

- In the main benchmark only `contrib_ratio` moves by more than 0.001. It stays below 0.5.
- **Paired comparisons:** 0 of 330 verdicts change. The L2 label itself and the T5 needle split are identical.
- **Sensitivity grid:** 4 of 219 cells change side of 0.5.

| cell | old | new | remark |
|---|---|---|---|
| L1, 40 × spacing, `opacity` | 0.4997 | 0.5245 | 8 → 9 strata now have ≥ 1,000 per class |
| L1, 40 × spacing, SplatAudit | 0.5044 | 0.4857 | same cause |
| L2 wire-excluded, 0.5 × τ, `contrib_ratio` | 0.4595 | 0.5181 | n_pos 7,288; raw label 0.4410 → 0.4958 (n_pos 9,391) |
| L2 wire-excluded, 3 strata, SplatAudit | 0.5001 | 0.4994 | at 0.5 before and after |

## What this does and does not show
- The conclusions at the fixed thresholds stand: `view_frac` and `isolation` separate, `contrib_ratio` is inverted.
- **One statement is weaker than before.** Against the laser, the inversion of `contrib_ratio` holds at τ and 2 τ but not at 0.5 τ, where it is uninformative.
- That the authors trained at 979 × 546 is inferred from the published files. Comparing rendered PSNR with the published value on a GPU will test it.
- The labels are weak supervision. L1 has 97.57 % precision and 35.23 % recall against the laser in the truck crop (N = 516,630) and is missing on the textureless white truck panels. L2 covers one crop, and surfaces the scanner missed count as positive, including the real overhead wire.

## What broke
- **The wire set changed on the first pass.** Six more Gaussians became visible in the overhead layer (3,941 → 3,947), and the RANSAC line fit returned a different line: 2,139 Gaussians, 1,983 of them shared. It dropped 120 judged-wire Gaussians and added 156, of which 129 come from clusters the researcher judged floaters. With that line `isolation` would read 0.8477 instead of 0.8345. It was not used. The affected steps were rerun with the pinned set (`src/diag_wire_set.py`, `wire_set_diag_stdout.txt`).
- The six new layer Gaussians have not been shown to the researcher.
- The matched photo-consistency check still fails its positive control (0.1156 vs 0.098), so it stays unusable, as before.
- **Not rerun:** the laser alignment, the human review sheets and their judgements, and the render-cost estimate. The alignment does not use image size.
- Older single-scene truck reports keep their original numbers under a dated note. T8 and A3 were corrected in place.
