# Finding B — how good is the COLMAP-distance label (L1) against the laser (L2)? — truck + five laser scenes
Run: 2026-12-20 · config: `configs/laser_scenes_v1.yaml` (finding_B: descriptive, no decision) · commit: 511add4 (+ uncommitted: `src/finding_B.py`, this report)

## What I did
For every Gaussian inside the official T&T crop, I compared the two labels:
- **L1:** `unsupported`, meaning distance to the nearest COLMAP point > 20 × median COLMAP spacing.
- **L2:** `unsupported_scan`, meaning distance to the laser scan > tau_scan, where tau_scan = L1 tau × alignment scale.

`src/finding_B.py` recomputes the counts from the parquets. They equal the counts that `src/scan_label.py` printed during each scene's run, and truck reproduces its earlier 97.57 % / 35.23 %.
- **Precision** = share of L1 positives that L2 also flags.
- **Recall** = share of L2 positives that L1 also flags.

## Numbers
| Scene | tau_scan (m) | Gaussians in crop (share of model) | L1 positives | L2 positives | Both | L1 only | L2 only | Precision of L1 | Recall of L1 |
|---|---|---|---|---|---|---|---|---|---|
| truck (generating scene, earlier result) | 0.289 | 516,630 (20.3 %) | 1,850 | 5,124 | 1,805 | 45 | 3,319 | 97.57 % | 35.23 % |
| Barn | 0.630 | 581,435 (60.8 %) | 1,774 | 1,543 | 882 | 892 | 661 | **49.72 %** | 57.16 % |
| Caterpillar | 0.476 | 375,550 (31.9 %) | 1,772 | 18,730 | 1,771 | 1 | 16,959 | 99.94 % | **9.46 %** |
| Courthouse | 1.039 | 441,821 (75.0 %) | 1,957 | 8,182 | 1,779 | 178 | 6,403 | 90.90 % | 21.74 % |
| Ignatius | 0.417 | 198,776 (6.8 %) | 7,555 | 7,669 | 7,555 | 0 | 114 | 100.00 % | 98.51 % |
| Meetingroom | 0.553 | 1,186,895 (95.2 %) | 3,814 | 11,717 | 1,832 | 1,982 | 9,885 | **48.03 %** | 15.64 % |

Over the five new scenes, precision ranges from 48.03 % to 100.00 % and recall from 9.46 % to 98.51 %. Per-scene counts are in `out/reports/laser_v1/finding_B.csv`.

## What this does and does not show
**"L1 is high-precision / low-recall" does not generalise.** That sentence came from truck, and every report so far has restated it.
- It holds on Caterpillar and Courthouse.
- It fails on precision on Barn and Meetingroom, where about half of L1's positives lie within tau_scan of the scan.
- It fails on recall on Ignatius, where the two labels nearly coincide.
- From now on, any metric against L1 has to cite the scene's own precision and recall, not truck's.

**Why L1 can be wrong in both directions** (a reading, not tested):
- *L1-only positives* sit within tau_scan of the scan but far from every COLMAP point. That is the documented L1 failure on textureless surfaces, which COLMAP cannot triangulate (AGENTS.md §7). Barn's plain walls and Meetingroom's plain walls and ceiling are plausible places for them.
- *L2-only positives* are far from the scan but near COLMAP points. They include L2's own failure, surfaces the scanner missed (`C_explore.md`: windows, vegetation, sky, ground), and errors that COLMAP also reconstructed.

**L2 is not ground truth either.** Precision and recall here measure the agreement of two weak labels, each with its own blind spots. A low "precision of L1" on Barn means the labels disagree; it does not prove that L1 is the wrong one.

**Ignatius should be read with care.**
- Only 6.8 % of the model lies inside its crop.
- The two labels agree on 7,555 of 7,669 laser positives, and 5,442 of those positives are seen by no training view (`C_hypothesis.md`).
- Both labels are distance thresholds over sources that agree closely on this statue. The median distance from a COLMAP point to the scan is 0.0030 m after alignment, so near-identity is expected. It does not show that L1 is good in general.

**tau_scan inherits L1's threshold** (tau_scan = L1 tau × scale), so the two labels are not independently thresholded. This was fixed before any new scene existed. It ties the comparison to one choice of 20 × spacing, and the sensitivity of B to that choice is not measured here.

## What broke
- My first run of `src/finding_B.py` crashed because truck's L2 config has a different file name. I switched to the shared lookup `l2_config`, and the rerun reproduced every printed count.
- **Text in today's earlier reports has to change.** `A_main_line.md`, `C_hypothesis.md` and the RESULTS entries restate "L1 remains high-precision / low-recall (97.57 % / 35.23 %, truck crop)". That is true of truck only. I have updated them to cite this table.
