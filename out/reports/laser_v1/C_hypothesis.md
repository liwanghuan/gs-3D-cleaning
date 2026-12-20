# Hypothesis C on five laser scenes, with the alignment checks and the AUC > 0.98 coupling check — Barn, Caterpillar, Courthouse, Ignatius, Meetingroom
Run: 2026-12-20 · configs: `configs/laser_scenes_v1.yaml`, `configs/training_v1_5090.yaml`, `configs/coupling_check_v1.yaml` · commit: 511add4 (+ uncommitted: `configs/coupling_check_v1.yaml`, `src/coupling_check.py`, this report)

## What I did
I trained the five scenes once each on the lab RTX 5090 with the FIXED recipe (official Inria 3DGS, 30,000 iterations, seed 0, GOF COLMAP input, every 8th image held out). I then ran the CPU pipeline `src/run_laser_scene.sh` on each scene in the fixed order. For each scene it aligns the model to the laser scan and checks the alignment. It then builds the laser label L2 (distance to scan > tau_scan) inside the official crop and tests hypothesis C with `src/near_far_test.py`.

Courthouse failed the v1 alignment check. After a read-only diagnosis, the researcher decided on a **post hoc** rule change (2026-12-20, logged in `configs/laser_scenes_v1.yaml` `changes`), and Courthouse was rerun under it. Both rule versions are reported. I also ran the AUC > 0.98 check that AGENTS.md §7 requires; its method was fixed in a config before it was computed.

## Numbers

### Training (descriptive; held-out every 8th image)
| Scene | Gaussians | PSNR | SSIM | LPIPS |
|---|---|---|---|---|
| Barn | 955,968 | 28.83 | 0.881 | 0.169 |
| Caterpillar | 1,176,470 | 24.01 | 0.823 | 0.197 |
| Courthouse | 588,950 | 22.54 | 0.800 | 0.243 |
| Ignatius | 2,946,525 | 22.37 | 0.826 | 0.157 |
| Meetingroom | 1,246,289 | 26.04 | 0.892 | 0.159 |

### Alignment check (accept if camera-centre RMS ≤ 0.1 × tau_scan)
| Scene | Cameras | RMS (m) | Limit (m) | Max orientation error | tau_scan (m) | Result |
|---|---|---|---|---|---|---|
| Barn | 410 | 0.01305 | 0.0630 | 0.25° | 0.630 | PASS |
| Caterpillar | 383 | 0.00438 | 0.0476 | 0.14° | 0.476 | PASS |
| Courthouse, v1 rule (all cameras) | 1,106 | 7.07142 | 0.1012 | 179.87° | 1.012 | **FAIL** |
| Courthouse, rule of 2026-12-20 (8 cameras > 90° excluded) | 1,098 | 0.05370 | 0.1039 | 0.24° | 1.039 | PASS |
| Ignatius | 263 | 0.00295 | 0.0417 | 0.14° | 0.417 | PASS |
| Meetingroom | 371 | 0.01025 | 0.0553 | 0.22° | 0.553 | PASS |

- **Courthouse.** The 8 excluded cameras are 000292–294, 000402, 000795–796 and 000880–881. Their positions are 74–91 m off and their orientations about 180° off.
  - An independent check supports the refit. After the refit, the median distance from a COLMAP sparse point to the scan falls from 0.2325 m to 0.0469 m (298,469 points inside the crop).
  - The held-out view 000881, rendered from the GOF pose, matches its photograph, background included. This makes it likely that the bad poses are in the T&T COLMAP log rather than in our training input. It was verified for only 1 of the 8 cameras.
  - The rule removes no camera on any other scene, and truck's maximum is 0.34°.
- **Positive counts.** Every scene passes the ≥ 100 rule: 1,543, 18,730, 8,182, 7,669 and 11,717 inside the crop. The hypothesis-C scope additionally requires a Gaussian to be seen by at least one training view, so its counts are the same or lower (column n_pos below). Ignatius loses the most: 7,669 positives in the crop but 2,227 in the scope, because 5,442 Gaussians in its crop are seen by no training view. I have not examined this.

### Hypothesis C (C = D_near − D_far, D = AUC(isolation) − AUC(view_frac); 5 depth strata, ≥ 100 per class)
| Scene | N | n_pos | Usable strata (near → far) | D_near | D_far | C [95 % block-bootstrap CI] | Crossover |
|---|---|---|---|---|---|---|---|
| Barn | 581,429 | 1,537 | 4 (1 → 5) | +0.897 | +0.105 | **+0.792** [+0.755, +0.828] | no |
| Caterpillar | 375,295 | 18,475 | 4 (2 → 5) | +0.484 | −0.135 | **+0.620** [+0.498, +0.771] | yes |
| Courthouse (rule of 2026-12-20) | 441,821 | 8,182 | 5 (1 → 5) | +0.511 | +0.740 | **−0.229** [−0.289, −0.176] | no |
| Ignatius | 193,334 | 2,227 | 2 (1 → 5) | −0.075 | −0.373 | **+0.298** [+0.124, +0.434] | no |
| Meetingroom | 1,186,894 | 11,716 | 5 (1 → 5) | +0.862 | +0.571 | **+0.291** [+0.241, +0.372] | no |

Each CI uses 200 valid resamples. Per-stratum AUCs are in `out/reports/laser_v1/<scene>_near_far_strata.csv`.

**Decision under the pre-fixed rule:**

| Alignment rule | Testable scenes | C > 0 | Decision |
|---|---|---|---|
| v1 (Courthouse excluded) | 4 | 4 | **inconclusive** (fewer than five testable) |
| 2026-12-20 (post hoc) | 5 | 4 | **inconclusive** (not five of five; more than half) |

Under the rule, "supported" needs five testable scenes with C > 0 on all five, and "contradicted" needs C > 0 on at most half of them.

**Secondary results (reported; they do not change the decision):** C under the four pre-fixed variants.

| Scene | tau × 0.5 | tau × 2 | 3 strata | 10 strata |
|---|---|---|---|---|
| Barn | +0.439 | +0.823 | +0.765 | +0.843 |
| Caterpillar | +0.254 | not testable (1 usable stratum) | +0.412 | +0.709 |
| Courthouse | −0.119 | −0.107 | −0.185 | −0.217 |
| Ignatius | +0.315 | +0.261 | +0.264 | +0.365 |
| Meetingroom | +0.318 | +0.466 | +0.175 | +0.472 |

Every variant keeps the sign of its scene's primary C.

### AUC > 0.98 coupling check (`configs/coupling_check_v1.yaml`, fixed before computing; descriptive)
Isolation AUC exceeds 0.98 in these places:
- Barn: pooled 0.9992, and every usable stratum (0.9991–0.9997);
- Courthouse: strata 3 (0.9906) and 5 (0.9800);
- Meetingroom: stratum 1 (0.9864).

**Shared input.** There is none in the data. Isolation uses only Gaussian centres; the label uses only the scan. The possible coupling is in the definition: a Gaussian farther than tau_scan from every scanned surface tends to be far from other Gaussians too.

| Scene | tau_scan (m) | All positives | Positives in (1, 2] × tau only (n) | Boundary: neg (0.5, 1] vs pos (1, 2] × tau (n_pos / n_neg) | Median knn_mean (m): negatives / pos (1, 2] × tau |
|---|---|---|---|---|---|
| Barn | 0.630 | 0.999 | 0.999 (655) | 0.951 (655 / 4,715) | 0.029 / 0.504 |
| Caterpillar | 0.476 | 0.762 | 0.741 (16,920) | 0.496 (16,920 / 10,863) | 0.012 / 0.026 |
| Courthouse | 1.039 | 0.971 | 0.962 (4,488) | 0.735 (4,488 / 12,197) | 0.075 / 0.643 |
| Ignatius | 0.417 | 0.731 | 0.685 (685) | 0.141 (685 / 196) | 0.009 / 0.013 |
| Meetingroom | 0.553 | 0.970 | 0.971 (9,801) | 0.579 (9,801 / 14,972) | 0.017 / 0.177 |

All values in the table are isolation AUCs, except the last column. Full tables, including per stratum: `out/reports/laser_v1/coupling_check_stdout.txt`.

## What this does and does not show
**Hypothesis C is inconclusive.** The direction it predicts holds on four scenes and is clearly reversed on Courthouse, whose CI lies wholly below zero and whose four variants are all negative. Three limits on what C > 0 means:
- **Ignatius.** C > 0 does not mean isolation beats view_frac near the cameras. Only 2 strata are usable there, and D is negative in both; C is positive only because view_frac's lead shrinks near the cameras.
- **Crossover.** Isolation better near and view_frac better far, the pattern behind the hypothesis, occurs only on Caterpillar.
- **Independence.** The sign test treats the scenes as independent, but all come from one dataset and one laser protocol.

**The post hoc alignment rule did not favour the hypothesis.** The one scene it admitted is the one with C < 0. That is the strongest available answer to the obvious objection, but the rule was still decided after the failure and must be stated as such in the paper.

**The AUC > 0.98 values describe an easy population, not subtle errors.**
- On Barn, the separation holds even just past the threshold: 0.999 in (1, 2] × tau and 0.951 at the boundary. Barn's laser positives are sparse Gaussians, with a median neighbour distance 17 times that of the negatives (0.504 vs 0.029 m). The label is real there, but almost everything it catches is isolated by construction.
- On three of five scenes, isolation does not separate the Gaussians just above the threshold from those just below it (0.496, 0.141, 0.579). Ignatius's boundary comparison has only 196 negatives.
- So the pooled isolation AUCs mainly reflect that Gaussians far from every surface are isolated. Every isolation AUC in the paper should be reported with this table.

**Label (L2) failure modes in these scenes.** L2 counts every surface the scanner missed as a positive.
- *All scenes:* positives in uncovered regions can be real geometry. Such regions are also sparsely reconstructed, which would inflate isolation; this is untested here.
- *Barn:* an outdoor scene; tau_scan 0.63 m is wide, so only gross departures are labelled (0.26 % of the scope).
- *Caterpillar:* 9,887 of 18,475 positives sit in the farthest stratum, which suggests ground or surroundings beyond the scan coverage. This is not verified.
- *Courthouse:* tau_scan 1.039 m is the widest of the five. The facade is partly hidden behind trees, where laser returns are sparse and noisy. The 8 bad T&T poses were excluded from the alignment only, not from the label.
- *Ignatius:* a statue; tau_scan 0.417 m is large against the object, and 3 of 5 strata have too few positives to use.
- *Meetingroom:* indoor; glass and reflective surfaces are commonly missed by the scanner. This is not checked here.

L1's agreement with the laser varies by scene: precision 48.03–100.00 % and recall 9.46–98.51 % on the five laser scenes (truck: 97.57 % / 35.23 %; `B_finding.md`).

## What broke
- **Courthouse failed the v1 alignment check** (RMS 7.071 m against 0.101 m). It took 96 minutes on the 8 GB Mac because of memory pressure from the 1.6 GB scan. The scene was rerun under the post hoc rule (1,896 s), and the v1 records are kept as `*_v1rule.*`.
- **Only 1 of the 8 bad cameras was checked visually** (000881, the only held-out one). The other 7 need their photographs from the server.
- **My own errors, now fixed:**
  - The first run of `src/coupling_check.py` crashed because I had not attached `mean_depth`. Its reproduced per-stratum AUCs now match `<scene>_near_far_strata.csv` exactly (Barn and Courthouse checked).
  - A diagnostic script initially failed because a stray scratch file shadowed a standard-library module.
- **Not done:**
  - main line A (every paper_v1 signal against L2, per scene, with the stability rule);
  - finding B (L1 precision and recall against L2, per scene);
  - the Truck control runs (Truck_run1, Truck_run2) against the published model;
  - the 3DGS paper's published truck metrics, which are still to be verified before citing.
