# RESULTS

Running log, newest first. Each entry: three lines. Every number from a committed script + config.

## 2026-12-25 · 30 new models: 40 photographs, 13 ETH3D scenes, gsplat default and mcmc · `configs/new_parts_analysis_v1.yaml`
- P1 (isolation, k16, volume > 0.5 vs L2_raw) and P2 (isolation beats SplatAudit and REFINE): both hold with 40 photographs (4/4 testable; Ignatius not testable, 169 positives) and with gsplat mcmc (5/5). Report: `out/reports/new_parts_v1/new_parts_report.md`.
- Failures: ETH3D fails both (isolation > 0.5 on 12/13; beats SplatAudit 11/13, REFINE 10/13; exceptions electro, meadow, facade, and office for volume); gsplat default fails P2 (4/5; no difference on Meetingroom). The claim is restricted to Tanks and Temples with the official code or mcmc.
- L2_raw counts scanner-missed surfaces as positive: on electro 83.5 % of the positives with a valid view (N = 514,652) have no scan point at their pixel, and its frame check passed at 99 % of the limit. Several AUCs > 0.98 (Barn, Ignatius, Meetingroom) fall to 0.728–0.952 at the threshold.

## 2026-12-21 · Extent-aware laser label (dist − k·sigma_max > tau_scan, k = 3 and 1), 5 laser scenes · `configs/extent_label_v1.yaml`
- No conclusion changes: stable set is still isolation, tidi k16 and volume (volume coupled under the variants, not read); isolation and k16 still beat SplatAudit and REFINE 20/0 under k = 3 and k = 1. Report: `out/reports/laser_v1/extent_label.md`.
- The label itself changes where positives are large: at k = 3, Barn loses 66 % (1,537 → 519) and Courthouse 80 % (8,182 → 1,605) of its positives; Ignatius loses 6 % (2,227 → 2,099).
- Post hoc: on Barn the remaining positives have high view_frac / parallax AUCs (0.938 / 1.000), but this uses 1 depth stratum. L2 still counts scanner-missed surfaces as positive.

## 2026-12-21 · Seed replicate: Truck_run1 vs Truck_run2 (same code and seed, RTX 5090) · `configs/seed_replicate_v1.yaml`
- Retraining alone moves within-depth AUCs by a median of 0.027 and up to 0.082 (N = 22 signal–label pairs; L2 positives 3,707 vs 4,482). 9 of 22 changes exceed the bootstrap CI width. Report: `out/reports/laser_v1/seed_replicate.md`.
- 3 signals within ~0.06 of 0.5 change side (L1 opacity, L2 anisotropy, L2 SplatAudit). All 8 isolation / k16 vs SplatAudit / REFINE verdicts are unchanged (L2 isolation 0.839 vs 0.797).
- One scene, two runs: size, not distribution. Run 1 vs the published model (other code version) differs by a median of 0.038 and is not read as seed variation. L2 on truck counts the wire and other scanner-missed surfaces as positive.

## 2026-12-21 · Check B (isolation vs SplatAudit / REFINE near the threshold) and check A (are positives behind scanned surfaces?) · `configs/near_threshold_v1.yaml`, `configs/behind_surface_v1.yaml`, `configs/behind_surface_v2.yaml`
- B: isolation never loses in any distance band. Positives in (1,2] × tau vs all negatives: it beats both on 4/5 scenes (not Ignatius: −0.029 [−0.128, 0.430]). At the boundary (0.5,1] vs (1,2]: 2/4; on Caterpillar and Meetingroom all three are at 0.46–0.57. Report: `out/reports/laser_v1/checks_A_B.md`.
- A v1 failed its control (negatives "behind" on Barn 98.9 %: occlusion by other surfaces). v2 (POST HOC, same day) counts only views where the nearest scan point is visible; control passes on 5/5 (negatives at the surface 92.1–99.5 %). Well-observed positives: behind on Barn 62.8 % (N = 854) and Courthouse 70.5 % (N = 5,577); over laser holes on Caterpillar 96.8 % (N = 7,696); in front on Meetingroom 70.7 % (N = 10,136).
- The "geometry behind glass" reading of view_frac's inversion therefore holds on 2 of 5 scenes and is contradicted on Meetingroom. "Behind" cannot separate reflections from unscanned interiors seen through windows. L2 counts surfaces the scanner missed as positive, which is what "hole" measures.

## 2026-12-20 · Finding B: L1 (COLMAP distance) vs L2 (laser) inside the crop, truck + 5 laser scenes · `configs/laser_scenes_v1.yaml`
- Precision of L1 vs L2: Barn 49.72 %, Caterpillar 99.94 %, Courthouse 90.90 %, Ignatius 100.00 %, Meetingroom 48.03 % (truck 97.57 %); recall 57.16 %, 9.46 %, 21.74 %, 98.51 %, 15.64 % (truck 35.23 %). Report: `out/reports/laser_v1/B_finding.md`.
- "L1 is high-precision / low-recall" holds on truck, Caterpillar and Courthouse only; on Barn and Meetingroom about half of L1's positives lie within tau_scan of the scan (textureless surfaces, untested reading). Ignatius: near-identical labels on a 6.8 % crop.
- Neither label is ground truth: L2 counts scanner-missed surfaces as positive, and tau_scan is L1 tau × scale, so the two labels share one threshold choice. Counts in `out/reports/laser_v1/finding_B.csv`, N in crop 198,776–1,186,895.

## 2026-12-20 · Main line A on 5 laser scenes: every paper_v1 signal vs L2 and L1 · `configs/laser_scenes_v1.yaml`, `configs/paper_v1.yaml`
- Against L2 (within depth), stable above 0.5: isolation 0.757–0.999, tidi k16 0.789–1.000, volume 0.565–0.946; isolation beats SplatAudit and REFINE on 5/5 (+0.125 to +0.512). Report: `out/reports/laser_v1/A_main_line.md`.
- view_frac, stable on L1 (0.543–0.724), is inverted against L2 on 4 of 5 scenes (0.234–0.458; Ignatius 0.982): the two labels disagree. Post hoc reading (untested): many L2 positives are well-observed content the scanner missed.
- Several AUC > 0.98 (isolation, view_frac, max_parallax); no shared data input, but only isolation has a coupling check (separates at the threshold on 2 of 5). L2 counts scanner-missed surfaces as positive; L1's agreement with the laser varies by scene: precision 48.03–100.00 % and recall 9.46–98.51 % on the five laser scenes (truck: 97.57 % / 35.23 %; `B_finding.md`).

## 2026-12-20 · Hypothesis C on 5 laser scenes (RTX 5090 training) + AUC > 0.98 coupling check · `configs/laser_scenes_v1.yaml`, `configs/coupling_check_v1.yaml`
- Decision: **inconclusive** under both alignment rules. C > 0 on Barn +0.792, Caterpillar +0.620, Ignatius +0.298, Meetingroom +0.291; Courthouse −0.229 [−0.289, −0.176] (N = 441,821; 8,182 positives), negative under all 4 variants. Report: `out/reports/laser_v1/C_hypothesis.md`.
- Courthouse failed the v1 alignment check (RMS 7.071 m vs 0.101 m; 8 of 1,106 T&T poses ~180° off); POST HOC rule of 2026-12-20 (exclude cameras > 90°) gives 0.0537 m, PASS. It removes no camera elsewhere. The admitted scene is the one with C < 0.
- Isolation AUC > 0.98 (Barn 0.999, N = 581,429) has no shared data input, but near the threshold isolation does not separate on 3 of 5 scenes (0.496, 0.141, 0.579). L2 counts scanner-missed surfaces as positive; L1's agreement with the laser varies by scene: precision 48.03–100.00 % and recall 9.46–98.51 % on the five laser scenes (truck: 97.57 % / 35.23 %; `B_finding.md`).

## 2026-12-16 · Paper v1 addendum: PRIMU maximum coverage + deletion cost (5 scenes; deletion on truck) · `configs/paper_v1_addendum.yaml`
- Occlusion-aware coverage is stable but weak on L1 (within-depth AUC 0.514–0.581; with opacity 0.528–0.627); on the truck laser label without the wire 0.411 and 0.592 (N = 514,394). view_frac and isolation beat it on 5/5 scenes. Report: `out/reports/paper_v1_addendum/README.md`.
- Deleting the top 1 % by isolation on truck: 18.9 % precision, 33.6 % recall (wire excluded, 2,888 positives). view_frac reaches 71.0 % at 0.5 %, but post hoc this is one region above the truck: without it view_frac falls to 0.383 and isolation rises to 0.949 (N = 512,550; 1,044 positives), and the near / far pattern behind hypothesis C disappears. The test of C is unchanged.
- L2 counts scanner-missed surfaces as positive: 1,058 of the first 2,582 Gaussians deleted by view_frac (raw label) are the real wire. L1's agreement with the laser varies by scene: precision 48.03–100.00 % and recall 9.46–98.51 % on the five laser scenes (truck: 97.57 % / 35.23 %; `B_finding.md`).

## 2026-12-16 · Truck recomputed at 979 × 546 px (was 1957 × 1091) · `configs/T1_truck.yaml` · protocol change 956a45e
- At the fixed thresholds no conclusion changes: 0 of 330 paired verdicts differ; view_frac and isolation move ≤ 0.0004 within depth; contrib_ratio 0.397 → 0.414 (L1, N = 2,531,534) and 0.295 → 0.341 (L2 wire-excluded, N = 514,394), still inverted. Report: `out/reports/truck_resolution_rerun.md`.
- 4 of 219 sensitivity cells change side of 0.5. Against the laser at 0.5 × τ contrib_ratio is now uninformative (0.496 raw, 0.518 wire-excluded), not inverted.
- The RANSAC wire set drifted on the rerun and took in 129 judged floaters; it is now pinned to the 2,103 judged Gaussians. L1 remains high-precision / low-recall (97.57 % / 35.23 % vs laser, truck crop); L2 counts scanner-missed surfaces as positive.

## 2026-12-14 · Paper v1 A3: benchmark vs published geometric baselines (5 scenes) · `configs/paper_v1.yaml` · code a8122ac
- Reproduction of v1 passed on all 5 scenes (L1) and both truck L2 variants. Stable on L1 (same side of 0.5 on 5/5): view_frac 0.690–0.845, isolation 0.587–0.715, TIDI k16 0.604–0.730, volume, scale_max; contrib_ratio stable but inverted (0.271–0.437). Report: `out/reports/paper_v1/A3_benchmark.md`.
- Published geometry-only signals do not separate: SplatAudit (our re-implementation) 0.461–0.553 on L1, 0.485/0.493 on truck L2; REFINE 0.486–0.605. view_frac and isolation beat both on every scene (paired block-bootstrap CI). L1 is high-precision / low-recall (97.57 % / 35.23 % vs laser, truck crop) and absent on textureless surfaces.
- Sensitivity: no stable L1 signal flips over L1 threshold or depth strata; isolation AUC rises with k on all scenes; truck L2 view_frac vs isolation order reverses at 2 x tau. N3 ambiguous fraction 36.3–78.8 % frozen, 9.9–93.6 % over the 27-cell band grid. Evidence views 40 → 219 (truck): every within-depth AUC moves ≤ 0.02, none changes side of 0.5.

## 2026-12-02 · Protocol v2 (frozen, 5 scenes) + v2.1 development (truck) · `configs/protocol_v2.yaml`, `configs/protocol_v2_1_dev.yaml` · commit cc38ae1
- The main-surface assumption fails: at 1 × spacing the largest component is 3.03–24.67 % of each scene; most clusters are 1–3 Gaussians. Reproduction of v1 baselines passed in all 15 runs. Report: `out/reports/V2_clusters.md`.
- Under L1, union_view_frac beats both v1 baselines on 5/5 scenes, but is view_frac re-expressed on 4 (ρ 0.93–1.00; gain +0.004 to +0.029); playroom is the exception (ρ 0.29, +0.062). On truck vs L2 (wire-excluded), n_members 0.876 > isolation 0.835 but ρ −0.865 with isolation and strongly radius-dependent.
- v2.1 option B on truck (4 pre-registered variants): no variant beats isolation vs L2 (best 0.740). L1 remains high-precision / low-recall (97.57 % / 35.23 % vs laser, truck crop); playroom stratum-1 detachment flag (0.9998) not yet examined.

## 2026-12-01 · Milestone summary T1–T8 · all scenes · no new computation
- Summary of protocol v1: L1 precision 97.57 % / recall 35.23 % vs laser; view_frac and isolation the only stable independent signals; contrib_ratio inverted everywhere. Report: `out/reports/milestone_T1_T8.md`.
- Every number quoted from an earlier committed report; nothing recomputed.
- Next: protocol v2, cluster-level, label-free evidence, L2 kept for evaluation only; draft config before any v2 run.

## 2026-12-01 · T6 dilation + T7 coverage checkpoints · truck (+4 scenes) · `configs/protocol_v1.yaml` · commit e2fa1b3
- T6 (seen, L1+ 1,068,450 vs L1− 1,462,379): median shift volume +0.728 dec [+0.721, +0.734], scale_max +0.209, anisotropy −0.010, planarity −0.033. Truck fits the dilation pattern; anisotropy moves on the other 4 scenes (leakage). Correlational; depth not controlled. Report `out/reports/T6_dilation.md`, figure `out/figures/3_dilation.png`.
- T7: 197,473 of 2,541,226 (7.77 %) seen by < 3 of 40 views (other scenes 10.98–23.19 %); ≥ 10 views but parallax < 5°: 1,642 of 1,317,986 (0.12 %), 0 elsewhere. Report `out/reports/T7_coverage.md`, figure `out/figures/4_coverage.png`.
- Truck re-run with `--canonical` reproduced the 52cab86 stdout and CSVs byte for byte. L1's agreement with the laser varies by scene: precision 48.03–100.00 % and recall 9.46–98.51 % on the five laser scenes (truck: 97.57 % / 35.23 %; `B_finding.md`).

## 2026-12-01 · T5 needles checkpoint · truck (+4 scenes) · `configs/protocol_v1.yaml` `needles_T5` · commit 2879582
- Option B (near ≤ 1 × spacing, far > 20 × = L1+). Truck: top 2 % by anisotropy n = 50,825 (≥ 4.77e4); near 312 (0.61 %), **ambiguous 18,470 (36.34 %)**, far 32,043 (63.05 %). Other scenes ambiguous 56.67–78.78 %. Report: `out/reports/T5_needles.md`, figure `out/figures/2_needle_split.png`.
- The share depends on the fixed 1×–20× band; "far" equals the label by construction; the subset is mostly near-transparent (median opacity 0.023–0.035 on truck). L1 is high-precision / low-recall (97.57 % / 35.23 % vs laser, truck crop) and misses the real overhead wire.
- 20 ambiguous Gaussians per scene dumped unclassified for human review (16 of truck's 20 lie at x 8.3–12.5). Re-run reproduced the 52cab86 outputs byte for byte.

## 2026-11-24 · T8 cross-scene, protocol v1 · truck, bicycle, garden, room, playroom · `configs/protocol_v1.yaml` · commit 52cab86
- One frozen pipeline (signed off before download) on 5 scenes vs L1. Within-depth AUC range: view_frac 0.690–0.845 and isolation 0.587–0.715 stable on 5/5; contrib_ratio 0.271–0.437 and F2 0.248–0.428 inverted on 5/5; max_parallax (4/5), opacity (3/5), sh_rest_ratio (1/5) not stable. Report: `out/reports/T8_cross_scene.md`.
- F1 is stable but is view_count re-expressed (Spearman −0.69 to −0.98); isolation is the only stable signal nearly independent of view_count (|ρ| ≤ 0.41). Garden's AUC > 0.98 stratum is a shared cause (positives outside the camera ring, seen by ≤ 2 views), reported not removed.
- T6: L1+ larger on every scene, but anisotropy also moves on 4/5 (leakage per the T6 rule). T5 (option B, researcher's choice: near ≤ 1 × spacing, far > 20 ×): ambiguous share of the top-2 % anisotropic Gaussians is 36.3 % (truck, n = 50,825), 56.7 % (bicycle, 122,640), 73.9 % (garden, 116,696), 78.8 % (room, 31,868), 66.7 % (playroom, 50,923); the subset is mostly near-transparent (median opacity 0.02–0.14). Two protocol changes logged, both before the affected step ran.

## 2026-11-24 · Cluster review, two rounds · truck · `configs/cluster_review*.yaml`
- 12 largest non-wire layer clusters (1,495 Gaussians), judged by the researcher: floater 1,247 (383 on wide views, 864 on narrow views only), second wire segment 185 (C2), object 63 (C9, narrow only). Report: `out/reports/cluster_review.md`.
- All 4 clusters called "object" on adjacent frames that could be re-shown from views 34–65° apart flipped to floater. Human review needs wide-baseline views, a lesson for the agent's human-in-the-loop step.
- The earlier "near-tree = real foliage" reading is overturned. Inside the layer, L2 is right about the reviewed non-wire positives (floaters) and wrong about the two wire segments.

## 2026-11-24 · T4 wire-excluded + cluster review set-up · truck · `configs/T4_floaters_wire_excluded.yaml`, `configs/cluster_review.yaml`
- Excluding the 2,103 human-confirmed wire Gaussians leaves N = 514,388 with 2,882 L2+. Pooled / within-depth AUC: isolation 0.778/0.835 (0 of 5 strata below 0.5), view_frac 0.760/0.705, opacity 0.641/0.618, contrib_ratio 0.221/0.295. Report: `out/reports/T4_floaters_wire_excluded.md`.
- The wire had inflated view_frac (stratum 5: 0.989 → 0.963) and deflated isolation (stratum 5: 0.440 → 0.711). Both uncorrected and corrected results are kept.
- The non-wire layer (1,838) splits into 160 components at 0.10 m. The 12 largest (1,495 Gaussians, 81.3 %) are rendered for human tree/floater judgement; the sheet is `out/reports/cluster_judgements.csv`.

## 2026-11-24 · Matched photo-consistency · truck · `configs/photo_consistency_matched.yaml`
- Same 9 views (000110–000119, test view 000113 excluded) for every group; reference = 5,000 truck-surface Gaussians facing all window cameras within 60°. Report: `out/reports/photo_consistency_matched.md`.
- Reference median colour std fell from 0.196 (unmatched) to 0.116, but the pre-set positive control needed ≤ 0.098: **FAIL**.
- By the rule fixed before running, single-pixel photo-consistency is not used to judge floaters. A patch-based (NCC) version would be one pre-registered further attempt, if agreed.

## 2026-11-24 · Overhead layer: human inspection + split · truck · `configs/layer_split.yaml`
- Researcher's judgement (6 views, region level): the line is a real electric wire; scattered points over the near tree are real foliage; the rest are floaters (background changes between views). Reports: `out/reports/inspect_layer.md`, `out/reports/layer_split.md`.
- A fixed RANSAC rule puts 2,103 of 3,941 layer Gaussians on one 2.82 m horizontal line, so 42 % of the 4,985 in-scope L2 positives are a wire the scanner missed (label failure).
- Photo-consistency without occlusion does not separate (layer rest vs truck surface P = 0.533; the reference is itself inconsistent). It needs a z-buffer, which waits on the professor's "is it rendering" decision.

## 2026-11-24 · T4 floaters (L2) · truck · `configs/T4_floaters.yaml`
- Scope N = 516,491 (in crop, seen; 139 unseen excluded, all L2+), 4,985 L2 positives. AUC vs L2 pooled / within depth: view_frac 0.861/0.710, isolation 0.572/0.780, opacity 0.652/0.615, contrib_ratio 0.142/0.291. Report: `out/reports/T4_floaters.md`.
- contrib_ratio is inverted against the independent laser label as well, so the problem is the feature definition, not the COLMAP label.
- Most L2 positives form one thin layer about 1.5 m above the truck (z ≈ −5.29), including a straight line about 2.8 m long the scanner missed: either a real thin structure (§2 ambiguity) or floaters. A human must inspect it before the AUCs mean "floater detection".

## 2026-11-10 · L2 laser-scan label · truck · `configs/L2_scan_label.yaml`
- Approved by the professor (reported by the user). τ = 0.289 m (the L1 τ converted to metres). Inside the official crop, 5,124 of 516,630 Gaussians (0.99 %) are unsupported_scan; the 2,024,596 outside the crop have no label. Report: `out/reports/L2_scan_label.md`.
- Against L2 inside the crop, L1 has recall 35.23 % and precision 97.57 % (1,805 overlap). The label file is reproducible (identical SHA-256 over two runs).
- All 139 in-crop Gaussians seen by no view are L2 positives, so T4 must fix their handling (exclude or not) in its config before running.

## 2026-11-10 · Near-field checks · truck · `configs/nearfield_checks.yaml`
- The official scan crop covers only the truck: 0 of 219 cameras, 20.33 % of Gaussians (516,630), depth deciles 1–2 almost fully, decile 3 at 17.6 %, deciles 4–10 not at all. Report: `out/reports/nearfield_checks.md`.
- Inside the crop, 75–79 % of Gaussians are within 2 cm of the scan and 0.97 % (4,985) are more than 0.289 m away. L1 agrees with "far from scan" at precision 97.37 % and recall 33.42 %.
- Mean-depth deciles do not isolate near-camera floaters, and the camera ring lies outside the crop. That needs nearest-camera depth or a free-space test (L4), neither run yet.

## 2026-11-10 · Literature review: is the distance confound known? · `out/reports/literature_review.md`
- The mechanism is textbook (triangulation error ∝ depth²). Floaters cluster near cameras (Floaters No More, EGSR 2023). SfM pseudo-GT can invert benchmark rankings (Brachmann et al., ICCV 2021, the closest precedent).
- No paper found uses distance to SfM points as a per-Gaussian artefact label and measures its depth dependence, or evaluates per-Gaussian features within depth strata. The search was not systematic, so any claim must read "to our knowledge".
- ArtifactWorld's taxonomy confirmed: Floaters, Dilation and Needles are in its Geometric Structure domain. Its labels are image-space, not per Gaussian.

## 2026-11-10 · Depth-stratified AUC · truck · `configs/depth_strata.yaml`
- The unsupported rate rises from 0.13 % (nearest depth decile) to 93.9 % (farthest), each decile N = 253,083, so the label is largely a depth detector here. Report: `out/reports/depth_strata.md`.
- Within depth strata (9 used, N = 2,277,746): view_frac 0.690 and isolation 0.620 still separate in every stratum but lose 0.10–0.14 AUC; opacity 0.518 has no signal.
- contrib_ratio stays inverted (0.397, below 0.5 in 7 of 9 strata). The label barely fires near the cameras, where floaters usually sit.

## 2026-11-10 · Diagnostic: contrib_ratio inversion · truck · `configs/diag_contrib_ratio.yaml`
- No bug, but a definition problem: opacity cancels (max rel. diff 1.5e-7), so the ratio is pure geometry, and it is capped by view_count (0 violations; Spearman 0.797). Report: `out/reports/diag_contrib_ratio.md`.
- Within view_count strata the AUC is 0.514 (N = 1,834,889, 18 strata), against 0.219 pooled. Rank correlation with a distance-only proxy is 0.849.
- Unsupported Gaussians sit a median 22.3 units from their cameras, against 9.8 for supported. Feature and label are both dominated by camera distance; the laser-scan label is needed to tell which is wrong.

## 2026-11-10 · T3 initialisation confound · truck · `configs/T3_confound.yaml`
- 89.73 % of Gaussians (2,280,369 / 2,541,226) are far from init. The near-init 10.27 % are 0 % unsupported by construction, because the init cloud is the reference cloud. Report: `out/reports/T3_confound.md`.
- On far-init only, the label still separates on view_frac (AUC 0.796) and isolation (0.690); inflation is about 0.035 AUC. Opacity has almost no signal (0.522).
- **contrib_ratio runs opposite to the hypothesis (AUC 0.262).** It is flagged per §8 as contradicting the premise; not flipped and not investigated further.

## 2026-11-10 · T2 sanity checks · truck · `configs/T2_checks.yaml`
- All 5 checks plus an added 5b pass: rotations orthonormal to 1.2e-6, isotropic covariance to 1.1e-6, behind-camera view_count 0 (synthetic N = 40; no real case exists), reruns bitwise identical to T1. Report: `out/reports/T2_checks.md`.
- Frame: the p1–p99 boxes overlap (96.64 % of the reference box). The model's init cloud equals COLMAP points3D exactly (136,029 points, max distance 0).
- So the `unsupported` label is built from the exact seed cloud, and T3 must quantify that confound. The Gaussian box is about 3× the reference box, consistent with background Gaussians that the reference doesn't cover.

## 2026-11-03 · Alignment to T&T laser scan · truck · `configs/align_truck.yaml`
- Inria→scan similarity from 251 camera pairs: centre error RMS 3.69 mm (max 16.22 mm), orientation median 0.086°. Report: `out/reports/align_truck.md`.
- Independent check: sparse points inside the official crop (N = 75,481) sit a median 5.6 mm from the scan. A diagnostic ICP, not applied, shifts the transform by 10 mm and 0.06°.
- Good enough for labels at the 0.29 m scale, not for 5 mm F-scores. The scan covers only the crop (55.5 % of the sparse points), so the background has no laser label.

## 2026-10-20 · T1 feature extraction · truck · `configs/T1_truck.yaml`
- 2,541,226 Gaussians × 22 columns from 40 of 219 training views. All range checks pass (0 violations), nothing clipped. Report: `out/reports/T1_features.md`.
- `unsupported` (τ = 20 × 0.01129 = 0.226 units) flags 1,078,846 / 2,541,226 = 42.45 %. That is too high for a high-precision label, probably because the sparse reference barely covers the background.
- Config changes before any metric: full resolution and the 3DGS eval holdout (from `cfg_args`). pycolmap was replaced by a numpy COLMAP reader because there is no wheel for Python 3.15.
