# Checks A (behind scanned surfaces) and B (near the threshold) — 5 laser scenes
Run: 2026-12-21 · configs: `configs/behind_surface_v1.yaml`, `configs/behind_surface_v2.yaml`, `configs/near_threshold_v1.yaml` · commit: a411809 + uncommitted scripts `src/behind_surface.py`, `src/behind_surface_v2.py`, `src/near_threshold.py`

## What I did

**Check B.** Using the same distance bands as the coupling check, I compared isolation (and k16) with SplatAudit confidence and the REFINE view weight close to the laser threshold. For each subset, positives in a band of the scan distance and the stated negatives form their own scope. The evaluation is that of `paper_v1`: within-depth AUC, 5 depth strata with at least 100 per class, a spatial block bootstrap (200 resamples, seed 0), and paired differences.

**Check A.** I asked whether the "well-observed" laser positives lie behind the scanned surface as seen from the 40 evidence views. Well-observed means view_frac at or above the median of the negatives in the same depth stratum (`c_explore_v1`).
- I built a laser depth map per view: the whole scan, projected in the model frame at 1/4 of the training image size, keeping the minimum depth per pixel.
- In each view, a Gaussian centre is classified as behind, in front, at the surface (within ± tau_scan), or over a hole (no laser point at that pixel).
- **v1** counted every view in which the centre falls inside the image. Its control failed, so I made **v2** (POST HOC, approved the same day after v1 was seen). v2 counts a view only if the Gaussian's nearest scan point is the front-most laser surface at its own pixel.

## Numbers

### Check B: within-depth AUC (artefact direction as in paper_v1)

| Subset (positives / negatives, × tau_scan) | Scene | n_pos | n_neg | isolation | k16 | SplatAudit | REFINE | volume | view_frac |
|---|---|---|---|---|---|---|---|---|---|
| (1,2] / all ≤ 1 (**primary**) | Barn | 655 | 579,892 | 0.998 | 0.998 | 0.363 | 0.509 | 0.988 | 0.108 |
| | Caterpillar | 16,920 | 356,820 | 0.762 | 0.776 | 0.652 | 0.437 | 0.545 | 0.427 |
| | Courthouse | 4,488 | 433,639 | 0.965 | 0.972 | 0.504 | 0.439 | 0.920 | 0.383 |
| | Ignatius | 685 | 191,107 | 0.585 | 0.622 | 0.614 | 0.608 | 0.521 | 0.963 |
| | Meetingroom | 9,801 | 1,175,178 | 0.967 | 0.974 | 0.743 | 0.621 | 0.731 | 0.231 |
| (0.5,1] vs (1,2] (boundary) | Barn | 655 | 4,715 | 0.943 | 0.950 | 0.461 | 0.523 | 0.815 | 0.320 |
| | Caterpillar | 16,920 | 10,863 | 0.503 | 0.501 | 0.508 | 0.460 | 0.507 | 0.615 |
| | Courthouse | 4,488 | 12,197 | 0.752 | 0.774 | 0.460 | 0.501 | 0.670 | 0.409 |
| | Ignatius | 685 | 196 | n/a | n/a | n/a | n/a | n/a | n/a |
| | Meetingroom | 9,801 | 14,972 | 0.551 | 0.572 | 0.542 | 0.562 | 0.435 | 0.365 |

The bands (2,5] and (5,∞) are in `near_threshold_auc.csv`. "n/a" means no depth stratum has 100 per class: Ignatius boundary, and the (5,∞) band on Ignatius (0 positives) and Meetingroom (56 positives).

**Number of scenes on which isolation beats a baseline** (95 % CI of the paired within-depth difference excludes 0). Scenes are counted only if they have a value:

| Subset | vs SplatAudit (win / lose) | vs REFINE (win / lose) |
|---|---|---|
| (1,2] / all (primary) | 4 / 0 of 5 | 4 / 0 of 5 |
| (2,5] / all | 5 / 0 of 5 | 5 / 0 of 5 |
| (5,∞) / all | 3 / 0 of 3 | 3 / 0 of 3 |
| boundary | 2 / 0 of 4 | 2 / 0 of 4 |

k16 gives the same counts. On the primary subset the non-win is Ignatius: isolation − SplatAudit = −0.029 [−0.128, 0.430], from one usable stratum. On the boundary subset the non-wins are Caterpillar and Meetingroom, where all three signals lie between 0.46 and 0.57.

### Check A v1: every view with the centre in the image (control failed)

Negatives "behind" in the majority of their views: Barn 98.9 %, Caterpillar 65.1 %, Courthouse 81.3 %, Ignatius 3.6 %, Meetingroom 16.4 %. Full table: `behind_surface.csv`. The cause is occlusion by other parts of the scene, for example the far wall of Barn seen through the near wall. v1 cannot separate "occluded" from "lies behind its own surface", so it is not interpreted.

### Check A v2: only views in which the nearest scan point is visible

Shares are taken over Gaussians with at least one valid view, by majority of their valid views. The nearest-point check passed on all 5 scenes: the nearest point reproduces `dist_to_scan_m` within 1e-6 m.

| Scene | Group | N | with valid view | behind | in front | at surface | hole | control |
|---|---|---|---|---|---|---|---|---|
| Barn | well-observed | 1,042 | 854 | **62.8 %** | 5.9 % | 0.0 % | 29.7 % | pass |
| | poorly observed | 495 | 344 | 5.2 % | 0.6 % | 0.0 % | 93.3 % | |
| | negatives | 579,892 | 579,303 | 2.6 % | 0.2 % | 96.4 % | 0.0 % | |
| Caterpillar | well-observed | 7,709 | 7,696 | 2.4 % | 0.2 % | 0.0 % | **96.8 %** | pass |
| | poorly observed | 10,766 | 10,266 | 7.5 % | 0.0 % | 0.0 % | 92.0 % | |
| | negatives | 356,820 | 356,774 | 0.2 % | 0.2 % | 92.1 % | 5.5 % | |
| Courthouse | well-observed | 6,151 | 5,577 | **70.5 %** | 10.9 % | 0.1 % | 13.5 % | pass |
| | poorly observed | 2,031 | 2,021 | 10.1 % | 27.0 % | 0.0 % | 51.2 % | |
| | negatives | 433,639 | 432,575 | 1.5 % | 0.7 % | 95.4 % | 0.8 % | |
| Ignatius | well-observed | 37 | 37 | 35.1 % | 0.0 % | 0.0 % | 64.9 % | pass |
| | poorly observed | 2,190 | 1,320 | 0.1 % | 0.0 % | 0.0 % | 99.8 % | |
| | negatives | 191,107 | 191,107 | 0.0 % | 0.0 % | 99.5 % | 0.4 % | |
| Meetingroom | well-observed | 10,225 | 10,136 | 17.1 % | **70.7 %** | 0.0 % | 6.5 % | pass |
| | poorly observed | 1,491 | 1,369 | 54.4 % | 37.1 % | 0.4 % | 5.6 % | |
| | negatives | 1,175,178 | 1,172,101 | 1.1 % | 1.0 % | 95.0 % | 1.6 % | |

Fixed parameters: tau_scan per scene (0.417–1.039 m), used as the margin; 40 views; depth map at 0.25 × training size; near plane 0.2; majority > 0.5.

## What this does and does not show

**Check B.**
- Near the threshold, isolation never loses to SplatAudit or REFINE in any band on any scene.
- On the primary band it wins on 4 of 5 scenes. On the hardest pair (negatives just inside, positives just outside tau_scan) it wins on 2 of 4, and none of the three signals separates on Caterpillar or Meetingroom.
- The practical claim should therefore read: "not worse anywhere, better on most scenes, and no method separates at the boundary". It should not read "better everywhere".
- Barn's primary value comes from one usable stratum only.
- 29 AUC values in the far bands exceed 0.98. The shared-input check is the coupling check (`coupling_check.csv`): there is no shared data input, and the coupling lies in the label definition.

**Check A.** The method control passes on every scene, so v2 can be read. The post hoc reading of the paper draft (Section 5.3: "reflections modelled as geometry behind glass") holds only in part, and it differs by scene:
- **Barn and Courthouse.** Most well-observed positives lie *behind* the visible scanned surface (62.8 %, 70.5 %). This fits virtual geometry behind reflective or transparent surfaces. It equally fits real interior geometry seen through windows that the scanner did not reach. This check cannot tell the two apart.
- **Caterpillar.** Well-observed positives sit over laser *holes* (96.8 %): along their line of sight the scan has no point at all, for example sky or parts outside the scanner's reach.
- **Meetingroom.** Most well-observed positives lie *in front of* the scanned surface (70.7 %), in the free space of the room. This is the geometry of a floater, yet they are seen by many views. Objects present in the photographs but not in the scan (moved furniture, people) would look like this; this check cannot confirm it. Here the "behind glass" reading does not hold.
- **Ignatius.** Only 37 well-observed positives exist, so it is not read.

**Label failure modes** (AGENTS.md rule 3). L2 counts surfaces the scanner missed as positive, which is exactly what "hole" measures here. Its precision against L1 differs by scene (`B_finding.md`).

**Confounds that remain.**
- Gaussian centres only, with no extent.
- No occlusion between Gaussians.
- The visibility test uses the laser scan, which itself has gaps. Through those gaps a farther surface can count as "front-most", so "behind" is undercounted.
- Between 0.2 % and 39.7 % of a group has no valid view (Ignatius poorly observed 39.7 %, Barn poorly observed 30.5 %). These Gaussians are reported, not interpreted.

## What broke

- **Check A v1 failed its own control** (see above). v2 is a POST HOC change, approved by the researcher on 2026-12-21 after v1 was seen. Both versions are reported.
- **A stray file shadowed the standard library.** While debugging v1, a script of mine from 2026-12-16 left in the scratch folder (`gettext.py`) shadowed Python's `gettext` module, and one debug run executed it. It re-fetched a public arXiv page and did nothing else. It was renamed. No reported number came from that run.
- **Memory.** Courthouse (59.1 M scan points) needed chunked loading on the 8 GB machine. The chunk size affects memory only, not results.
