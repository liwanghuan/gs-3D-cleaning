# Main line A — every paper_v1 signal against the laser label (L2) and L1 — Barn, Caterpillar, Courthouse, Ignatius, Meetingroom
Run: 2026-12-20 · configs: `configs/laser_scenes_v1.yaml` (main_line_A), `configs/paper_v1.yaml` · commit: 511add4 (+ uncommitted: `src/main_line_A.py`, this report)

## What I did
`src/paper_evaluate.py` ran inside `src/run_laser_scene.sh` on each scene. It computes the tie-aware AUC of every paper_v1 signal, pooled and within depth strata, with 95 % spatial block-bootstrap CIs (200 resamples), against:
- L1: COLMAP distance > 20 × spacing; 10 strata, at least 1,000 per class;
- L2_raw: laser distance > tau_scan, inside the official crop; 5 strata, at least 100 per class.

`src/main_line_A.py` only reads those outputs and applies the frozen stability rule of paper_v1: a signal is stable if it falls on the same side of 0.5 on every scene, using within-depth AUC as in A3. Controls are not judged. Nothing new was computed.

## Numbers

**Reproduction check (paper_v1).** view_frac and isolation on L1 PASS on all 5 scenes (within 1e-9, pooled and within depth). These scenes have no earlier run, so this checks that two code paths of the same run agree (`protocol_v1/<scene>_auc.csv` vs `paper_evaluate`). It is not a reproduction of an earlier result. L2 has no earlier value on these scenes.

**Sample sizes (n_pos / n_neg).**

| Label | Barn | Caterpillar | Courthouse | Ignatius | Meetingroom |
|---|---|---|---|---|---|
| L2_raw | 1,537 / 579,892 | 18,475 / 356,820 | 8,182 / 433,639 | 2,227 / 191,107 | 11,716 / 1,175,178 |
| L1 | 65,938 / 889,888 | 238,738 / 930,940 | 11,162 / 577,788 | 587,021 / 2,191,971 | 14,270 / 1,232,018 |

### Against the laser label L2 (within-depth AUC; artefact direction as frozen in paper_v1)
| Signal | Barn | Caterpillar | Courthouse | Ignatius | Meetingroom | Stability |
|---|---|---|---|---|---|---|
| isolation (ours, k = 8) | 0.999 | 0.775 | 0.974 | 0.757 | 0.967 | **stable above 0.5** |
| tidi_isolation_k16 (published) | 1.000 | 0.789 | 0.979 | 0.799 | 0.974 | **stable above 0.5** |
| volume | 0.931 | 0.565 | 0.946 | 0.800 | 0.716 | **stable above 0.5** |
| view_frac (ours) | 0.458 | 0.435 | 0.253 | 0.982 | 0.234 | **not stable** (below 0.5 on 4 of 5) |
| scale_max | 0.969 | 0.487 | 0.881 | 0.839 | 0.822 | not stable |
| max_parallax_deg | 0.760 | 0.934 | 0.485 | 0.993 | 0.325 | not stable |
| contrib_ratio | 0.515 | 0.411 | 0.654 | 0.048 | 0.832 | not stable |
| anisotropy | 0.451 | 0.425 | 0.242 | 0.519 | 0.612 | not stable |
| opacity | 0.538 | 0.388 | 0.400 | 0.661 | 0.601 | not stable |
| SplatAudit confidence (our re-implementation) | 0.599 | 0.650 | 0.462 | 0.408 | 0.746 | not stable |
| REFINE view weight | 0.598 | 0.449 | 0.482 | 0.580 | 0.614 | not stable |
| dist_to_reference (control) | 0.978 | 0.640 | 0.926 | 1.000 | 0.950 | control |

Per-scene CIs are in `out/reports/laser_v1/main_line_A.csv` and `out/reports/paper_v1/<scene>_auc.csv`.

**Paired comparison against L2, within depth** (frozen "beats" rule: the CI of the difference excludes 0). Isolation beats both published signals on all 5 scenes:
- vs SplatAudit: +0.125 to +0.512;
- vs REFINE: +0.177 to +0.492.

The smallest CI lower bound is +0.097 (Ignatius, vs REFINE). view_frac loses to isolation on 4 of 5 scenes (−0.340 to −0.733) and beats it on Ignatius (+0.224 [+0.109, +0.308]).

### Against L1 (within depth), same five scenes
| Signal | Barn | Caterpillar | Courthouse | Ignatius | Meetingroom | Stability |
|---|---|---|---|---|---|---|
| isolation | 0.725 | 0.784 | 0.930 | 0.714 | 0.930 | stable above 0.5 |
| tidi_isolation_k16 | 0.752 | 0.798 | 0.943 | 0.733 | 0.942 | stable above 0.5 |
| view_frac | 0.543 | 0.628 | 0.666 | 0.724 | 0.630 | stable above 0.5 |
| max_parallax_deg | 0.601 | 0.643 | 0.786 | 0.691 | 0.689 | stable above 0.5 |
| volume | 0.586 | 0.677 | 0.925 | 0.666 | 0.843 | stable above 0.5 |
| scale_max | 0.675 | 0.723 | 0.905 | 0.694 | 0.860 | stable above 0.5 |
| SplatAudit confidence | 0.591 | 0.546 | 0.539 | 0.519 | 0.636 | stable above 0.5 |
| contrib_ratio | 0.548 | 0.532 | 0.552 | 0.415 | 0.531 | not stable |
| anisotropy | 0.572 | 0.539 | 0.369 | 0.485 | 0.445 | not stable |
| opacity | 0.462 | 0.566 | 0.498 | 0.549 | 0.350 | not stable |
| REFINE view weight | 0.500 | 0.590 | 0.488 | 0.550 | 0.419 | not stable |

### AUC > 0.98 (paper_v1 suspicious_auc), pooled or within depth
| Scene | Signals flagged |
|---|---|
| Barn | isolation, tidi_isolation_k16, scale_max, max_parallax_deg (flagged by paper_evaluate), dist_to_reference (control) |
| Caterpillar | max_parallax_deg |
| Courthouse | isolation, tidi_isolation_k16 |
| Ignatius | view_frac, max_parallax_deg, dist_to_reference (control) |
| Meetingroom | isolation, tidi_isolation_k16, dist_to_reference (control) |

**Shared-input check.**
- No flagged signal shares data with L2. Isolation, tidi, volume and scale use Gaussians only. view_frac and max_parallax use the training cameras and the Gaussians. L2 uses the scan only.
- dist_to_reference uses the COLMAP points, which come from the same photographs but not from the scan. It is a control and is not judged.
- **The coupling check was fixed only for isolation** (`C_hypothesis.md`). There, near the threshold, isolation does not separate on 3 of 5 scenes.
- For the other flagged signals, no band check was fixed. Their values above 0.98 are reported but not explained.
- One relevant description: Ignatius's L2 positives are 98.3 % poorly observed, and 95 % of those in the near stratum are sky-coloured (`C_explore.md`). That makes view_frac and parallax separate almost perfectly there.

## What this does and does not show
**Against the laser label, only the neighbour-distance signals (isolation, the TIDI k16 variant) and volume are stable.** Isolation beats both published geometry-only signals on every scene.
- **This is not a verdict that isolation finds errors.** Its high AUCs mainly reflect that Gaussians far from every scanned surface are isolated. At the threshold it separates on 2 of 5 scenes only (coupling check).
- isolation and tidi_isolation_k16 are the same idea with a different k, so they are not two independent findings.

**view_frac, stable on L1 here and in A3, is inverted against L2 on 4 of 5 scenes.** So the two labels disagree about the second "stable" signal of the project.
- **A post hoc reading, not tested (`C_explore.md`):** many laser positives are seen by many views. They look like windows, vegetation, sky, water and people that the scanner missed or that moved. L2 counts them as positive, and view_frac rightly calls them well observed.
- **L1's own failure mode works the other way.** L1's agreement with the laser varies by scene: precision 48.03–100.00 % and recall 9.46–98.51 % on the five laser scenes (truck: 97.57 % / 35.23 %; `B_finding.md`) and has no positives on textureless surfaces, which COLMAP cannot triangulate.
- Neither label is ground truth. The finding is that the verdict on view_frac depends on which label is used.

**SplatAudit is stable above 0.5 on L1 on these five scenes** (0.519–0.636). It was not stable on the five A3 scenes (0.461–0.553). It is not stable on L2 (0.408–0.746).

**Label (L2) failure modes, per scene** (details in `C_hypothesis.md`):
- *Barn:* sky Gaussians; tau_scan 0.63 m.
- *Caterpillar:* ground under and in front of the vehicle.
- *Courthouse:* windows, trees, fountains, a tent and people; tau_scan 1.039 m; 8 bad T&T poses excluded from the alignment by a post hoc rule.
- *Ignatius:* sky; 3 of 5 strata unusable for C.
- *Meetingroom:* windows and an indoor plant.

## What broke
- Nothing failed in the pipeline.
- The reproduction check is weaker here than in A3, for the reason stated above.
- Shared-input band checks exist for isolation only. Every other flagged value above 0.98 is reported without one.
- `mean_depth` has no within-depth AUC by construction (pooled only); `src/main_line_A.py` skips it.
