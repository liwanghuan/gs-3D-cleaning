# POST HOC exploration: why is Courthouse C < 0? — five laser scenes
Run: 2026-12-20 · config: `configs/c_explore_v1.yaml` (fixed after the C decision, before any number here) · commit: 511add4 (+ uncommitted: this config, `src/c_explore.py`, this report)

**Status.** This exploration is post hoc. It does not change the decision of hypothesis C (inconclusive, `C_hypothesis.md`). Every explanation below is a new hypothesis that needs new scenes to test.

## What I did
I ran three analyses on all five scenes, with the same scope and label as hypothesis C:
- **E1** splits C into an isolation term and a view_frac term.
- **E2** splits the laser positives into two groups by observation. *Well-observed* positives have a view_frac at or above the median of the negatives in their own depth stratum; the rest are *poorly observed*. For each group it describes distance to the scan, isolation and the SH-DC colour.
- **E3** projects the positives onto 3 held-out photographs per scene. There is no depth test, so a point drawn on a surface may lie in front of it or behind it.

## Numbers
**E1: which signal moves C.** C = iso term + (−vf term), where iso term = AUC_iso,near − AUC_iso,far and vf term = AUC_vf,near − AUC_vf,far.

| Scene | C | Isolation term | −view_frac term |
|---|---|---|---|
| Barn | +0.792 | −0.000 | +0.792 |
| Caterpillar | +0.620 | +0.019 | +0.601 |
| Courthouse | −0.229 | −0.008 | −0.221 |
| Ignatius | +0.298 | +0.287 | +0.010 |
| Meetingroom | +0.291 | +0.056 | +0.234 |

**E2: share of positives that are well-observed** (view_frac ≥ the negatives' median in the same stratum).

| Scene | Pooled | Near stratum | Far stratum |
|---|---|---|---|
| Barn | 67.8 % (1,042 / 1,537) | 95.9 % (781 / 814) | 11.6 % (50 / 432) |
| Caterpillar | 41.7 % (7,709 / 18,475) | 99.2 % (1,858 / 1,873) | 7.0 % (695 / 9,887) |
| Courthouse | 75.2 % (6,151 / 8,182) | 51.2 % (949 / 1,852) | **80.2 %** (1,477 / 1,842) |
| Ignatius | 1.7 % (37 / 2,227) | 2.5 % (7 / 276) | 1.2 % (21 / 1,777) |
| Meetingroom | 87.3 % (10,225 / 11,716) | 95.5 % (3,198 / 3,350) | 68.5 % (1,139 / 1,663) |

The colour columns, the "sky-like" share (bright and grey) and the "green-dominant" share, both defined in the config, are in `out/reports/laser_v1/c_explore_stdout.txt`. The two clearest rows:
- **Barn, poorly observed positives:** 95.2 % sky-like (N = 495).
- **Ignatius, poorly observed positives in the near stratum:** 95.2 % sky-like (N = 269).

**E3: overlays.** Figures are in `out/figures/laser_v1/c_explore/` (15 figures, 3 per scene). They are drawn on Tanks and Temples photographs, whose terms forbid passing the data on, so since 2026-12-21 they are kept out of the repository; `python src/c_explore.py` regenerates them locally. What follows is my visual impression; no Gaussian is labelled.
- **Courthouse:** red (well-observed) points are scattered over the sky above the roof and over the facade and windows. Cyan (poorly observed) points sit at ground level, around the fountains, the bushes, a tent and a seated person.
- **Meetingroom:** red points are concentrated on the windows, where the outside is seen through glass, and on a large indoor plant.
- **Barn:** cyan points are in the sky; red points are spread over the walls and just above the roof.
- **Caterpillar:** a dense red band under the front bucket and a cyan patch on the shadowed ground in front of it.
- **Ignatius:** very few positives fall in the selected views (37 well-observed in total).

## What this does and does not show
**C mainly measures view_frac, not isolation.**
- On four of five scenes, C comes almost entirely from the view_frac term; the isolation term is between −0.008 and +0.056.
- Only on Ignatius does isolation drive C (+0.287), and there view_frac beats isolation in both usable strata.
- So the hypothesis as worded ("the advantage of isolation is larger near the cameras") largely describes where view_frac turns inverted.

**Where view_frac turns inverted depends on what kind of positive dominates each depth.** A well-observed laser positive is seen by many views yet lies far from the scan. That is the opposite of a textbook floater.
- On Barn and Caterpillar, almost all near positives are well-observed (96 %, 99 %) and few far ones are (12 %, 7 %). So view_frac is inverted near and works far, and C is large and positive.
- On Courthouse the mix runs the other way: 51 % near, 80 % far. view_frac is inverted at every depth (AUC 0.15–0.46), most strongly in the middle and far strata, and C is negative.

**A post hoc reading, not tested.** Based on the overlays, the well-observed positives look like real or view-dependent content that the scanner did not capture: windows and what is seen through them, vegetation, and sky. On Courthouse there are also transient or moving content (fountain water, a tent, people). If that is right, C is driven largely by the laser label's failure mode, namely scanner-missed or transient surfaces counted as positive, and by the scene content behind it. It would not be driven by a general property of the signals.
- This is a hypothesis. Testing it needs a pre-fixed rule on scenes that were not used to form it.

**Limits of the evidence.**
- The overlays have no depth test.
- The colour shares use fixed but crude rules on the SH DC term only.
- The visual descriptions are mine and cover 15 photographs.
- The split by view_frac uses the signal under study, so E2 is a description of the positives, not an independent test.

## What broke
My own bug: the first run of `src/c_explore.py` overwrote the coordinate column `y` with the label. Every overlay therefore drew the positives at wrong positions, so that each view appeared to contain all of them. I found this because the per-view counts were implausible. I checked the projection itself against COLMAP for Barn view 000001 (the camera centre matches; 61 % of Gaussians fall in the image), renamed the column, reran, and deleted the 7 figures left over from the bad run. E1 and E2 did not use the coordinates and were unaffected; the rerun reproduced them.
