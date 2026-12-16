# Milestone summary — T1 to T8 (protocol v1), and the move to protocol v2
Written: 2026-12-01 · covers commits 82f8bfc → 1ec0f2c · every number below is quoted from a committed report (named in brackets)

> **Note 2026-12-16.** The truck numbers in this report were computed at 1957 × 1091 px. The published photographs are 979 × 546 px. The numbers below are kept as first reported; the corrected ones are in `out/reports/truck_resolution_rerun.md` and in the regenerated files next to this report.

## Where we started
3DGS optimises a photometric loss over the training images only, with no cross-view consistency test. So floaters, needles and dilated blobs are converged solutions that lower the loss, not failures. Each one is an indexable primitive. The question for T1–T8 was: **can simple per-Gaussian features, computed on CPU from a trained model plus its cameras, separate artefacts from real geometry, and how well can we even measure that?**

## What was done

| Task | Scope | Status | Report |
|---|---|---|---|
| T1 feature extraction | truck, then 4 more scenes | done | `T1_features.md` |
| T2 sanity checks | truck | 5/5 pass | `T2_checks.md` |
| T3 initialisation confound | truck + 5 scenes | done | `T3_confound.md`, `T8_cross_scene.md` |
| T4 floaters (ROC/AUC) | truck, against the L1 COLMAP label and the L2 laser label | done, plus human review of the overhead layer | `T4_floaters.md`, `T4_floaters_wire_excluded.md`, `cluster_review.md` |
| T5 needles | 5 scenes | done | `T5_needles.md` |
| T6 dilation | 5 scenes | done | `T6_dilation.md` |
| T7 coverage | 5 scenes | done | `T7_coverage.md` |
| T8 cross-scene | truck, bicycle, garden, room, playroom under a frozen protocol (`configs/protocol_v1.yaml`) | done | `T8_cross_scene.md` |

The work used no GPU, no training and no rendering, and every number comes from a committed script and config. Two protocol changes were made, both logged in the config's `changes` section before the affected step ran:
- the training resolution source (cameras.json holds the COLMAP image size, not the trained size);
- the T5 band (from within-subset percentiles to spacing multiples).

## Main findings

**1. The pipeline is sound.**
- T2: rotation matrices are orthonormal to 1.2e−6, and the isotropic covariance test passes to 1.1e−6.
- Extraction is bitwise reproducible.
- The Gaussians and the COLMAP reference share one frame: the model's init cloud matches points3D exactly.
- The laser scan was aligned to the COLMAP frame through the cameras and checked independently (`align_truck.md`).

**2. The COLMAP label (L1) is weak and biased.**
- Inside the laser crop on truck, L1 has precision **97.57 %** and recall **35.23 %** against the laser-scan label L2 (N = 516,630) [`L2_scan_label.md`]. What L1 flags is almost always far from real geometry, but it misses two thirds of what is.
- L1 is driven by camera distance: on truck it marks 0.13 % of the nearest tenth of Gaussians and 93.9 % of the farthest [`depth_strata.md`].
- It also shares a cause with camera coverage: few cameras means both few COLMAP points and low view-based features. This explains the one AUC > 0.98 flag (garden, stratum 3) [`T8_cross_scene.md`].
- On truck it labels a real overhead electric wire as unsupported. The researcher confirmed the wire on human review (2,103 Gaussians) [`T4_floaters_wire_excluded.md`].

**3. The initialisation confound is real but does not explain the signal.**
- 89.73 % of truck's Gaussians are far from any init point, i.e. densification products.
- Restricted to them, view_frac keeps an AUC of 0.796 and isolation 0.690, a loss of about 0.035 each [`T3_confound.md`].
- Far-from-init shares on the other scenes are 82.46–85.49 % [`T8_cross_scene.md`].

**4. Only two features separate stably and independently: view_frac and isolation.**

| feature | truck vs L2 (wire excluded), within depth | 5 scenes vs L1, within depth | verdict |
|---|---|---|---|
| view_frac (low = artefact) | 0.705 | 0.690 – 0.845 | stable 5/5 |
| isolation (high = artefact) | **0.835** | 0.587 – 0.715 | stable 5/5, nearly independent of view count (\|ρ\| ≤ 0.41) |
| contrib_F1 | — | 0.698 – 0.845 | stable, but view_count re-expressed (ρ down to −0.98) |
| max_parallax | — | 0.491 – 0.815 | not stable (4/5) |
| opacity | 0.618 | 0.489 – 0.602 | not stable (3/5) |
| sh_rest_ratio | — | 0.437 – 0.557 | not stable (1/5) |
| **contrib_ratio** (the original core feature) | **0.295** | **0.271 – 0.437** | **inverted on every scene and under both labels** |

Sources: `T4_floaters_wire_excluded.md`, `T8_cross_scene.md`.

- **contrib_ratio is a negative result.** Opacity cancels out of the ratio, so what remains is camera geometry. The ratio is capped by view_count, and compared at equal view count its AUC is 0.51 [`diag_contrib_ratio.md`].
- The signal that does exist is moderate, and it comes from **camera coverage and spatial isolation**.

**5. Needles: distance to reference cannot place most of the most anisotropic Gaussians.**
- Of the top 2 % by anisotropy, 36.34 % (truck, n = 50,825) to 78.78 % (room) lie between 1× and 20× median spacing from a COLMAP point [`T5_needles.md`].
- That share depends on the band the protocol fixed.
- The subset is mostly near-transparent (median opacity 0.02–0.14).
- Wires and needle artefacts are both in it. Nothing here separates them, and the sample is left unclassified.

**6. Dilation: suggestive on truck, contaminated elsewhere.**
- On truck, L1+ Gaussians are larger (volume +0.728 decades, scale_max +0.209) while anisotropy is almost unchanged (−0.010). That is the dilation pattern.
- On the other four scenes anisotropy moves too (−0.56 to +0.29), which by the T6 rule means leakage.
- The comparison is correlational, and depth is not controlled [`T6_dilation.md`].

**7. Coverage: under-coverage is common, narrow baselines are rare.**
- 7.77 % (truck) to 23.19 % (room) of Gaussians are seen by fewer than 3 of 40 sampled views.
- Many views with nearly parallel rays: 0.12 % of well-seen Gaussians on truck, 0 elsewhere [`T7_coverage.md`].

**8. Human review needs wide-baseline views.**
- On the overhead layer above the truck, all 4 clusters judged "object" from adjacent frames that could be re-checked from views 34–65° apart flipped to "floater" [`cluster_review.md`].
- The earlier "real foliage" reading was overturned.

**9. Photo-consistency without occlusion does not work.**
- The positive control failed: real truck surface was itself colour-inconsistent across views (0.116 against the pre-set 0.098).
- So by the rule fixed before running, the method was not used [`photo_consistency_matched.md`].

## What this does not show
- No result here is measured against ground truth. L1 is weak supervision. L2 (laser) is independent but covers only the truck itself (20.33 % of Gaussians, depth deciles 1–3) on one scene.
- Transmittance and occlusion are ignored throughout, so "seen" is overcounted.
- 40 of 161–272 training views are sampled per scene.
- T6 is correlational; the causal test needs a pose-perturbation retrain (out of scope).

## Why protocol v2: from single Gaussians to groups
The unit of analysis so far has been the single Gaussian, as AGENTS.md §0 set it. But the artefacts we actually found are **groups**:
- the wire is 2,103 Gaussians;
- the 12 largest reviewed layer clusters hold 1,495;
- human review always judged a cluster, never a single primitive.

A single member of a floater can be tiny and transparent and look like nothing. The group, by contrast, is suspended, isolated and seen from few views. The two features that work (coverage, isolation) are already neighbourhood properties.

Protocol v2 will:
1. **Group Gaussians into clusters**, with the grouping radius set from the scene's median spacing and fixed in the config before results are seen.
2. **Compute cluster-level evidence** (size, extent, coverage, angular spread, isolation of the cluster) and pass the decision back to every member. Labels stay per primitive, as §0 requires.
3. **Prefer label-free, general evidence.** The method should use only what every 3DGS scene carries — cameras, images, the held-out views, multi-view consistency — with no per-scene annotation. The laser scan on truck (L2) stays as the independent reference for *evaluating* the method, not as training data.
4. **Prepare for the cleaning agent.** Its natural unit is the cluster: find suspicious groups, inspect them from wide-baseline views, decide.

Open decisions for the professor before v2 runs:
- does an occlusion z-buffer count as "rendering";
- may a vision-language model inspect clusters overlaid on training photos (a new external dependency);
- whether to relax "no training", which would open more laser-scanned scenes and BIM data.

A draft of `configs/protocol_v2.yaml` follows as a separate step, for review before any v2 number is computed.
