# Protocol v2 — cluster-level evidence, five scenes (frozen), plus the v2.1 development run on truck
Run: 2026-12-02 · config: `configs/protocol_v2.yaml` (FROZEN 2026-12-02, researcher; professor review pending) and `configs/protocol_v2_1_dev.yaml` (truck, development) · commit: cc38ae1

> **Note 2026-12-16.** The truck numbers in this report were computed at 1957 × 1091 px. The published photographs are 979 × 546 px. The numbers below are kept as first reported; the corrected ones are in `out/reports/truck_resolution_rerun.md` and in the regenerated files next to this report.

**In one sentence:** grouping Gaussians by a single distance radius does not produce a "main surface" on any scene (the largest component holds 3–25 % of Gaussians at the primary radius), and the one cluster feature that beats both v1 baselines on all five scenes under L1, `union_view_frac`, is `view_frac` re-expressed on four of them (Spearman ρ 0.93–1.00), with gains of +0.004 to +0.029 AUC; playroom (+0.062, ρ 0.29) is the exception. The size-adaptive / feature-based grouping tried on truck (v2.1, option B) did not beat `isolation` against the laser label under any of the four variants.

## What I did
- **Frozen v2 (all five scenes).**
  - Built a graph on Gaussian centres: each Gaussian's 8 nearest neighbours, keeping an edge only if it is no longer than 1 × the median COLMAP spacing (primary radius). Took connected components; the largest one is the "main component".
  - Repeated the clustering at 0.5 × and 2 × spacing; all three radii are reported.
  - Computed five label-free cluster features: size, union view coverage, union parallax, union angular spread, and detachment (distance to the main component). Every Gaussian inherits its cluster's values.
  - Scored each feature with the v1 machinery: depth-stratified AUC against L1 on all scenes, and against L2 raw / wire-excluded on truck.
  - Before any number was reported, view_frac and isolation had to reproduce v1. They did in every run (15 runs: 5 scenes × 3 radii).
- **Redundancy and flags (`src/v2_redundancy.py`).** Spearman ρ between each cluster feature and the per-Gaussian feature it may restate. Every stratum with AUC > 0.98 is listed.
- **v2.1 development on truck (option B, chosen by the researcher after seeing the v2 structure).** Four pre-registered grouping variants, all run and reported. The config and code were committed before running (2e08aa8).
  - An edge survives if the two 3σ ellipsoids overlap along the line between the centres.
  - Optional extra conditions: base colour closer than the scene median over overlapping edges, and/or visibility Jaccard ≥ 0.5.

## Numbers

### Cluster structure, primary radius 1 × spacing (all Gaussians)
| scene | N | clusters | largest component | singletons |
|---|---|---|---|---|
| truck | 2,541,226 | 1,103,738 | 86,056 (3.39 %) | 900,162 |
| bicycle | 6,131,954 | 884,965 | 1,512,487 (24.67 %) | 577,362 |
| garden | 5,834,784 | 885,753 | 1,218,434 (20.88 %) | 629,877 |
| room | 1,593,376 | 411,099 | 48,292 (3.03 %) | 321,590 |
| playroom | 2,546,116 | 261,357 | 507,761 (19.94 %) | 210,886 |

At 0.5 × and 2 × spacing, the largest component holds 0.15–21.28 % and 8.27–86.89 % of Gaussians respectively (`protocol_v2/v2_tables.md`).

**Why it fragments** (truck, `protocol_v2/truck_diag_spacing_stdout.txt`):
- Nearest-neighbour distances between Gaussian centres, in spacing units: p10 0.11, median 0.58, p90 4.75.
- One global radius cannot fit both dense and sparse regions.

Largest-component sizes are `main_size` in `protocol_v2/<scene>_clusters_link1.csv`.

### Within-depth AUC against L1, primary radius (seen Gaussians; N per scene as in `T8_cross_scene.md`)
| scene | n_members | union_view_frac | union_max_parallax | union_angular_spread | detachment | view_frac (v1) | isolation (v1) |
|---|---|---|---|---|---|---|---|
| truck | 0.605 | 0.694 | 0.706 | 0.689 | 0.620 | 0.690 | 0.620 |
| bicycle | 0.633 | 0.710 | 0.659 | 0.622 | 0.705 | 0.703 | 0.587 |
| garden | 0.722 | 0.849 | 0.821 | 0.775 | 0.847 | 0.845 | 0.639 |
| room | 0.727 | 0.864 | 0.793 | 0.781 | 0.755 | 0.835 | 0.715 |
| playroom | 0.759 | 0.765 | 0.595 | 0.501 | 0.789 | 0.703 | 0.659 |

**Pre-registered rules at the primary radius:**
- **Stability:** all five cluster features point the same way on 5/5 scenes.
- **Improvement test** (beats both baselines within depth):
  - union_view_frac: 5/5 scenes;
  - detachment: 3/5;
  - n_members and union_max_parallax: 1/5 each;
  - union_angular_spread: 0/5.

Sensitivity: union_view_frac beats both baselines on 5/5 scenes at 0.5 × and 4/5 at 2 ×. At 0.5 ×, union_max_parallax and union_angular_spread lose stability (playroom 0.499 and 0.410).

### Against the laser label on truck, within-depth AUC
Scope: in crop and seen. Raw: N = 516,491, of which 4,985 positive. Wire-excluded: N = 514,388, of which 2,882 positive.

| radius | label | n_members | union_view_frac | union_max_parallax | union_angular_spread | detachment | view_frac | isolation |
|---|---|---|---|---|---|---|---|---|
| 0.5 × | wire-excluded | 0.731 | 0.724 | 0.709 | 0.788 | 0.634 | 0.705 | 0.835 |
| **1 ×** | raw | 0.865 | 0.832 | 0.701 | 0.788 | 0.677 | 0.710 | 0.780 |
| **1 ×** | wire-excluded | **0.876** | 0.828 | 0.699 | 0.786 | 0.709 | 0.705 | 0.835 |
| 2 × | wire-excluded | 0.963 | 0.903 | 0.667 | 0.702 | 0.939 | 0.705 | 0.835 |

### Redundancy (Spearman ρ, random 500,000 seen Gaussians per scene, seed 0, radius 1 ×)
| pair | truck | bicycle | garden | room | playroom |
|---|---|---|---|---|---|
| union_view_frac ~ view_frac | 0.996 | 0.971 | 0.977 | 0.928 | 0.293 |
| n_members ~ isolation | −0.865 | −0.750 | −0.552 | −0.731 | −0.425 |
| detachment ~ dist_to_reference | 0.748 | 0.674 | 0.725 | 0.524 | 0.327 |

### Where the label's positives sit (radius 1 ×)
Every L1-positive Gaussian falls outside the largest component on truck, bicycle, garden and room. On playroom, 94.75 % do. Truck's L2 positives also all fall outside it, raw and wire-excluded. The L1-positive rate inside the largest component is 0.0000 on four scenes and 0.0193 on playroom.

### v2.1 development, truck only (`protocol_v2_1_dev/`)
| variant | clusters | alone | largest | median cluster size seen by a Gaussian | best cluster feature vs L2 wire-excluded (within depth) |
|---|---|---|---|---|---|
| A_overlap | 14,956 | 0.24 % | 77.95 % | 1,980,763 | 0.588 (n_members) |
| B_overlap_colour | 480,275 | 12.46 % | 11.74 % | 33 | 0.671 (union_max_parallax) |
| B_overlap_visibility | 16,898 | 0.28 % | 77.20 % | 1,961,774 | 0.694 (n_members) |
| B_all | 482,942 | 12.54 % | 11.72 % | 33 | 0.740 (union_view_frac) |

- Baselines on the same Gaussians: view_frac 0.705, isolation 0.835. No variant beats isolation.
- 91.12 % of candidate edges pass the 3σ overlap test.
- 99.72 % of candidate edges pass Jaccard ≥ 0.5, so the visibility condition removes almost nothing.
- The colour threshold (scene median) is |ΔRGB| = 0.13689.

## What this does and does not show
- **The main-surface assumption fails everywhere.**
  - At the primary radius the largest component is 3–25 % of each scene, and it is moved a lot by the radius: truck 0.15 % at 0.5 ×, 8.27 % at 2 ×.
  - "Detachment" therefore measures distance to whichever piece happens to be largest, not distance to the scene's surfaces.
  - That piece contains almost no L1 positives, so detachment is partly a restatement of the label's own input (ρ 0.33–0.75 with dist_to_reference). Treat its AUCs against L1 as inflated.
- **The only feature that passes the improvement test on all scenes is mostly the old feature.**
  - union_view_frac beats view_frac and isolation on 5/5 scenes under L1, but its ρ with view_frac is 0.93–1.00 on truck, bicycle, garden and room. There the gain is +0.0043, +0.0075, +0.0047 and +0.0289: smoothing view coverage over a few neighbours.
  - Playroom is different: ρ 0.29, gain +0.0622. One scene does not make a finding; it is a hypothesis.
  - Like view_frac, it shares a cause with L1 (camera coverage).
- **n_members on truck is mostly isolation.**
  - Against the laser label (wire-excluded) n_members reaches 0.876 against isolation's 0.835, but ρ(n_members, isolation) = −0.865 on truck.
  - With most clusters of size 1–3, "cluster size" is local density, which is what isolation measures.
  - Its value also depends strongly on the radius: 0.731 / 0.876 / 0.963 at 0.5 × / 1 × / 2 ×. The 2 × numbers are not used to choose a radius.
- **Smarter grouping did not help on truck.**
  - Overlap alone joins 78 % of the scene into one component, and floaters go with it.
  - Adding colour brings the structure to a plausible middle (median cluster size 33), but the best cluster feature (0.740) stays below isolation (0.835).
  - The visibility condition as pre-registered (Jaccard ≥ 0.5) is almost inert.
  - These are development numbers on one scene, not a test.
- **The labels' failure modes still apply.**
  - **L1** is high-precision / low-recall: 97.57 % / 35.23 % against the laser scan in the truck crop. It tracks camera distance and coverage, it labels the real overhead wire unsupported, and it misses real but textureless surface.
  - **L2** covers the truck body only (20.33 % of truck's Gaussians, depth deciles 1–3).
- **Shared-input check (AUC > 0.98 strata, `protocol_v2/redundancy_and_flags.txt`):**

  | Where | Positives | Explanation |
  |---|---|---|
  | truck, L2 stratum 5 | 3,060 raw / 962 wire-excluded | the overhead layer seen by few views; same cause as v1 view_frac 0.989 there |
  | garden, L1 stratum 3 | 1,409 | outside the camera ring, seen by ≤ 2 views; the v1 shared cause |
  | bicycle, 2 × stratum 3 | 51,161 | not examined |
  | room, 2 × stratum 2 | 1,065 | not examined |
  | **playroom, 1 × stratum 1, detachment** | 5,449 | **0.9998; new and not examined**; detachment is partly the label's distance (above), the most likely shared input |

- No occlusion test anywhere: "seen" is overcounted. 40 sampled views per scene.

## What broke
- **Design assumption failed:** the main component is not a main surface (above). Reported under the frozen protocol, not patched. v2.1 was set up as a logged development run instead.
- **Memory:** the four-scene run swapped heavily on the 8 GB machine (swap up to 12.2 GB). Bicycle's step peaked at about 2.7 GB in a crowded system. I also ran the truck v2.1 job at the same time, which added pressure; I should not have. No result changed. The run finished after the researcher closed other applications.
- **Test bug:** my first synthetic check used the wrong expected detachment (vertical distance instead of 3D distance to the nearest grid point). Fixed in the test to a brute-force expectation; the code under test was unchanged.
- **Formatting:** the first cross-scene table printed counts as floats. Fixed in `src/v2_cross_scene.py`; values unchanged.
- **Log filtering:** progress-bar lines were not stripped from the first truck log. Cleaned after the run and the filter fixed in `src/run_scene_v2.sh`.
