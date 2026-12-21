# Extent-aware laser label — 5 laser scenes
Run: 2026-12-21 · config: `configs/extent_label_v1.yaml` (FIXED 2026-12-21, before any number was computed) · commit: fe571ab + this change (config and `src/extent_label.py` uncommitted at run time)

## What I did
The primary laser label (L2) uses Gaussian centres only. As a sensitivity check, I re-labelled the L2_raw scope of each scene with a variant: a Gaussian is positive if `dist_to_scan_m − k · sigma_max_m > tau_scan`. Here `sigma_max_m` is the largest activated scale × the alignment scale. The variant is positive only if the whole k-sigma ellipsoid lies beyond tau_scan; it is a lower bound of the ellipsoid-to-scan distance.

k = 3 is the T1 footprint sigma; k = 1 is reported beside it, and neither is chosen. Evaluation is the unchanged paper_v1: within-depth AUC with 5 strata and at least 100 per class, plus block bootstrap. The centre label reproduces the paper_v1 L2_raw tables exactly (max |difference| 0 over AUCs and CIs).

## Numbers

**L2_raw positives.** Variants can only remove positives (asserted).

| Scene | N in scope | tau_scan (m) | centre | k = 3 | k = 1 | median sigma_max of centre positives (m) |
|---|---|---|---|---|---|---|
| Barn | 581,429 | 0.630 | 1,537 | 519 (−66 %) | 843 | 0.564 |
| Caterpillar | 375,295 | 0.476 | 18,475 | 14,164 (−23 %) | 17,095 | 0.020 |
| Courthouse | 441,821 | 1.039 | 8,182 | 1,605 (−80 %) | 4,490 | 0.722 |
| Ignatius | 193,334 | 0.417 | 2,227 | 2,099 (−6 %) | 2,169 | 0.029 |
| Meetingroom | 1,186,894 | 0.553 | 11,716 | 5,018 (−57 %) | 8,217 | 0.088 |

**Depth strata used by L2_raw.** paper_v1 skips strata with < 100 per class.

| Label | Barn | Caterpillar | Courthouse | Ignatius | Meetingroom |
|---|---|---|---|---|---|
| centre | 4 | 4 | 5 | 2 | 5 |
| k = 3 | 1 | 4 | 5 | 2 | 5 |
| k = 1 | 2 | 4 | 5 | 2 | 5 |

**Stability (same side of 0.5 on all 5 scenes, within depth).**

| | centre | k = 1 | k = 3 |
|---|---|---|---|
| stable | isolation, tidi k16, volume | isolation, tidi k16, volume* | isolation, tidi k16, volume* |
| all other 8 signals | unstable | unstable | unstable |

\* Under the variants, volume, scale_max and anisotropy share the input sigma_max with the label. They are reported but **not interpreted** (shared_input_warning of the config).

**Isolation and k16 vs SplatAudit and REFINE (within depth).** 4 pairs × 5 scenes under each label.

| Label | wins / losses |
|---|---|
| centre | 20 / 0 |
| k = 1 | 20 / 0 |
| k = 3 | 20 / 0 |

Range of isolation − SplatAudit under k = 3: +0.096 (Caterpillar) to +0.402 (Courthouse).

**Within-depth AUC of isolation, per scene.**

| Scene | centre | k = 1 | k = 3 |
|---|---|---|---|
| Barn | 0.999 | 0.999 | 0.999 |
| Caterpillar | 0.775 | 0.763 | 0.741 |
| Courthouse | 0.974 | 0.973 | 0.958 |
| Ignatius | 0.757 | 0.752 | 0.745 |
| Meetingroom | 0.967 | 0.955 | 0.945 |

**Scale-free signals that move by more than 0.1.**

| Scene | Signal | centre | k = 1 | k = 3 |
|---|---|---|---|---|
| Barn | view_frac | 0.458 | 0.524 | 0.938 |
| Barn | max_parallax | 0.760 | 0.873 | 1.000 |
| Barn | contrib_ratio | 0.515 | 0.339 | 0.150 |
| Barn | SplatAudit | 0.599 | 0.654 | 0.778 |
| Barn | REFINE | 0.598 | 0.654 | 0.747 |
| Courthouse | SplatAudit | 0.462 | 0.481 | 0.556 |
| Meetingroom | max_parallax | 0.325 | 0.257 | 0.196 |

Full tables are in `extent_label_auc.csv`, `extent_label_delta.csv` and `extent_label_counts.csv`; stdout is in `extent_label_stdout.txt`.

## What this does and does not show
**Taking extent into account changes no conclusion of the paper.** The stable set and every isolation-vs-baseline verdict are the same under the centre label and under both variants.

**It does change the label a lot where positives are large Gaussians.** On Barn and Courthouse the median sigma_max of the centre positives (0.56 m and 0.72 m) is close to tau_scan. At k = 3, 66 % and 80 % of their positives drop out. So on these two scenes a large part of the centre label is "big Gaussians whose centre is far but whose body reaches the scan", which is the dilation class rather than floaters.

**On Barn, what remains at k = 3 behaves like the other scenes' floaters:** low view fraction and low parallax (view_frac 0.938, parallax 1.000). This is the scene where view_frac had looked "inverted". Two cautions apply:
- Barn k = 3 rests on 1 depth stratum and 519 positives.
- This reading is post hoc: the config fixed only "report any change by name".

**Shared inputs:**
- AUCs above 0.98 under the variants are isolation and k16 on Barn (as under the centre label, covered by the coupling check), and view_frac and max_parallax on Barn (k = 3) and Ignatius.
- None of these signals uses the scales, so they share no input with the variant label. The Ignatius values are already > 0.98 under the centre label, on 2 strata.
- Volume, scale_max and anisotropy are coupled to the variant by construction and are not read.

**Label failure modes:**
- L2 still counts surfaces the scanner missed as positive (check A: laser holes on Caterpillar, content behind scanned surfaces on Barn and Courthouse).
- The variant uses sigma_max as if the Gaussian were a hard ellipsoid; Gaussians with low opacity have a smaller visible extent.
- tau_scan is L1 tau × alignment scale, so L1 and L2 share one threshold choice.

## What broke
Nothing errored.

Barn's k = 3 result uses a single depth stratum and k = 1 uses two. That is how the fixed paper_v1 rule treats few positives; the result is reported, not dropped or re-stratified.
