# Paper v1 addendum: PRIMU maximum coverage and deletion cost — five scenes
Run: 2026-12-16 · config: `configs/paper_v1_addendum.yaml` · commit: the commit that adds this report (parent fc22f8c)

## What I did
Added PRIMU's maximum coverage (largest transmittance in front of a Gaussian over 40 views; a second
version includes its opacity) and scored it exactly like the eleven frozen signals. Then computed, on
truck, what share of the deleted Gaussians the laser label calls unsupported when the top 0.1–5 % by each
score are deleted. Definitions, directions and shares were fixed before either was computed, but after
every earlier truck result was known. The compositing runs on the CPU (`src/composite.c`).

Checks: equal to brute force on 6 synthetic scenes (max difference 2e-16); mean PSNR 24.99 dB on the 32
held-out truck photographs at 979 × 546; all frozen AUCs and intervals reproduced within 1e-9 in every scene.

## Numbers
Within-depth AUC, 95 % block-bootstrap interval.

| Scene, label | N | positives | coverage | coverage × opacity |
|---|---|---|---|---|
| truck, L1 | 2,531,534 | 1,069,154 | 0.514 [0.499, 0.525] | 0.528 [0.521, 0.535] |
| truck, L2_raw | 516,497 | 4,991 | 0.414 [0.361, 0.446] | 0.592 [0.561, 0.621] |
| truck, L2_wire_excluded | 514,394 | 2,888 | 0.411 [0.365, 0.446] | 0.592 [0.562, 0.628] |
| bicycle, L1 | 6,071,563 | 1,962,278 | 0.541 [0.533, 0.548] | 0.530 [0.526, 0.535] |
| garden, L1 | 5,701,909 | 529,539 | 0.518 [0.494, 0.529] | 0.536 [0.527, 0.545] |
| room, L1 | 1,371,700 | 119,026 | 0.559 [0.543, 0.575] | 0.627 [0.613, 0.639] |
| playroom, L1 | 2,545,296 | 187,112 | 0.581 [0.557, 0.594] | 0.572 [0.551, 0.585] |

View fraction and isolation beat both versions on every scene (L1). All 219 views instead of 40 (truck): shift ≤ 0.007.

Deletion on truck, laser label, wire excluded (N = 514,394; 2,888 positives, 0.56 %): precision % (recall %).

| Signal | 0.1 % | 0.5 % | 1 % | 2 % | 5 % |
|---|---|---|---|---|---|
| view_frac | 100.0 (17.8) | 71.0 (63.2) | 35.6 (63.5) | 17.9 (63.6) | 7.2 (64.0) |
| isolation | 75.6 (13.5) | 30.5 (27.2) | 18.9 (33.6) | 11.8 (42.2) | 6.0 (53.2) |
| volume | 36.0 (6.4) | 12.9 (11.5) | 9.7 (17.2) | 6.9 (24.5) | 4.2 (37.0) |
| scale_max | 39.1 (7.0) | 15.4 (13.7) | 9.1 (16.2) | 5.3 (18.9) | 2.9 (25.6) |
| primu_coverage_max | 1.4 (0.2) | 1.4 (1.2) | 1.4 (2.5) | 1.4 (5.0) | 1.4 (12.4) |
| best possible | 100.0 | 100.0 | 56.1 | 28.1 | 11.2 |

All signals, the raw label and intervals: `truck_deletion.csv`.

### Post hoc diagnostic: why is view_frac so precise? (`src/diag_deletion_truck.py`)
- 1,844 of the 2,888 positives lie in the layer above the truck (scan z > −6.0 m), median 3 of 40 views.
- Raw label: the first 0.5 % by view_frac (2,582) are all positive; 1,058 of them are the real wire.
- All 3,947 crop Gaussians above the cut are positive. Without them (N = 512,550; 1,044 positives)
  within-depth AUC is 0.383 for view_frac and 0.949 for isolation.
- The near / far pattern behind hypothesis C disappears too. Logged in `configs/laser_scenes_v1.yaml`; the test is unchanged.

## What this does and does not show
- Occlusion-aware coverage, used this way, is a weak signal: stable but low on L1, inverted on the laser
  without the opacity term. This does not contradict PRIMU, which predicts pixel errors with a fitted regressor.
- view_frac's laser result on truck comes from one region. Isolation's does not.
- L1 is high-precision / low-recall (97.57 % / 35.23 % against the laser, truck crop), tracks camera
  distance and is blind on textureless surfaces. L2 covers one object on one scene and counts surfaces the
  scanner missed as positive: the wire is the clearest case. Precision here is not the share of true artefacts.
- The z cut was chosen on 2026-11-24 after seeing the data. The diagnostic replaces no table.
- Nothing here says whether deletion improves rendered images.

## What broke
- 44,081 of 516,497 crop Gaussians are never visible in the 40 views and tie at coverage 0. They fill the
  first 5 %, so PRIMU's precision there is just the positive rate of that group. Restricting the AUC to
  visible Gaussians does not help (0.314 / 0.558, wire excluded).
- "View fraction and isolation both separate against the laser" (A3 report) now needs the qualification above.
