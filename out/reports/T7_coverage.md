# T7 Coverage — truck (with the four protocol-v1 scenes for comparison)
Run: 2026-12-01 · config: `configs/protocol_v1.yaml` (`coverage_T7`) + `configs/T1_truck.yaml` · commit: e2fa1b3

> **Note 2026-12-16.** The truck numbers in this report were computed at 1957 × 1091 px. The published photographs are 979 × 546 px. The numbers below are kept as first reported; the corrected ones are in `out/reports/truck_resolution_rerun.md` and in the regenerated files next to this report.

**In one sentence:** on truck, 197,473 of 2,541,226 Gaussians (7.77 %) are seen by fewer than 3 of 40 sampled training views. The case raw view count misses — many views but nearly parallel rays — is rare: 1,642 of 1,317,986 Gaussians seen by ≥ 10 views (0.12 %) have a maximum parallax below 5°.

## What I did
`src/t6_t7_scene.py` reports, over **all** Gaussians (unseen included, since coverage is the point):
- the cumulative distribution of `view_frac` and the share seen by fewer than 3 views;
- two angular measures from `out/features/<scene>_extra.parquet`, which use the same per-view visibility as T1 view_count:
  - `angular_spread` = 1 − |mean unit viewing direction| over the views that see the Gaussian. It is 0 when all rays are parallel, and it is the measure the T7 prompt asks for;
  - `max_parallax_deg` = the largest angle between any two viewing rays.
- the count of Gaussians seen by ≥ 10 views whose max parallax is below 5°.

All thresholds (3 views, 10 views, 5°) were fixed in the protocol before T7 ran.

The numbers are the protocol-v1 run (commit 52cab86). This task re-ran truck only to add `--canonical`, which writes the checkpoint figure `out/figures/4_coverage.png`. Stdout and CSVs are byte-identical to the 52cab86 outputs.

## Numbers

**Truck.** Gaussians: N = 2,541,226. 40 of 219 training views sampled.

| quantity | value | N |
|---|---|---|
| seen by 0 views | 10,397 (0.41 %) | 2,541,226 |
| seen by < 3 views | **197,473 (7.77 %)** | 2,541,226 |
| angular_spread p10 / p25 / p50 / p75 / p90 | 0.0005 / 0.0014 / 0.0053 / 0.0514 / 0.6633 | 2,530,829 seen |
| max parallax (deg) p10 / p25 / p50 / p75 / p90 | 5.72 / 10.04 / 19.84 / 87.57 / 166.90 | 2,433,415 seen by ≥ 2 |
| seen by ≥ 10 views but max parallax < 5° | **1,642 (0.12 %)** | 1,317,986 seen by ≥ 10 |

Figure: `out/figures/4_coverage.png` (7.4 × 4.3 in, 200 dpi), the same as `out/figures/protocol_v1/truck_4_coverage.png`. Left panel: cumulative view_frac with the < 3-views share marked. Right panel: max parallax histogram.

**Same measures on all five scenes** (`out/reports/protocol_v1/<scene>_T7.csv`):

| scene | N | seen by < 3 views | median angular_spread | max parallax p10 / p50 (deg, seen by ≥ 2) | ≥ 10 views but parallax < 5° |
|---|---|---|---|---|---|
| truck | 2,541,226 | 7.77 % | 0.005 | 5.7 / 19.8 | 1,642 of 1,317,986 |
| bicycle | 6,131,954 | 15.95 % | 0.005 | 5.4 / 16.9 | 0 of 1,850,721 |
| garden | 5,834,784 | 19.96 % | 0.016 | 12.0 / 32.8 | 0 of 3,136,227 |
| room | 1,593,376 | 23.19 % | 0.101 | 14.2 / 102.8 | 0 of 761,201 |
| playroom | 2,546,116 | 10.98 % | 0.085 | 34.4 / 59.7 | 0 of 11,632 |

## What this does and does not show
- **Under-coverage is the common problem, not narrow baselines.** 7.77 % (truck) to 23.19 % (room) of Gaussians are seen by fewer than 3 of 40 sampled views. The narrow-baseline case is 0.12 % of well-seen Gaussians on truck and 0 on the other four scenes, at the pre-set 10-view / 5° threshold. Under these thresholds raw view count misses little.
- **The two angular measures disagree in scale, and that is expected.** Median angular_spread on truck is 0.0053. 1 − |mean| is small whenever most rays agree, even if a few rays come from the other side. Median max parallax is 19.8°, and the parallax histogram is bimodal, with a second mode at 140–180°. That mode is consistent with Gaussians seen from opposite sides of a camera loop around the truck, but this report does not check it per Gaussian. Spread summarises the typical ray, parallax the extreme pair, and they answer different questions.
- **Everything depends on the 40-view sample.** With all 219 views, counts would rise and the < 3 share would fall. The numbers describe coverage under the sampled views, not under the training set.
- **No transmittance.** A Gaussian counts as "seen" if it projects inside the image and in front of the camera, even when it is occluded. Coverage is therefore overestimated, most for Gaussians inside or behind objects.
- T7 makes no use of the `unsupported` label. Whether low coverage predicts the label is in T4/T8: view_frac within-depth AUC 0.690–0.845, stable on 5/5 scenes. That relation is bound to the weak L1 label (truck: precision 97.57 %, recall 35.23 % against the laser scan inside the official crop). L1 also shares a cause with coverage, because few cameras means few COLMAP points (see the garden stratum-3 flag in `out/reports/T8_cross_scene.md`).

## What broke
- Nothing in the computation. The checkpoint figure path `out/figures/4_coverage.png` was added through `--canonical` (see T6).
- `angular_spread` has a minimum of −1.3e−7 on truck (float rounding of 1 − |mean|). It is not clipped.
- The figure's right panel shows max parallax, not angular_spread. Spread is given in the table only, because its distribution is concentrated near 0 and reads poorly as a histogram. The figure was produced by the frozen protocol script and is not changed here.
