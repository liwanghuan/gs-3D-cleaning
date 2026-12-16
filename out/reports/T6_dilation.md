# T6 Dilation — truck (with the four protocol-v1 scenes for comparison)
Run: 2026-12-01 · config: `configs/protocol_v1.yaml` (`dilation_T6`) + `configs/T1_truck.yaml` · commit: e2fa1b3

> **Note 2026-12-16.** The truck numbers in this report were computed at 1957 × 1091 px. The published photographs are 979 × 546 px. The numbers below are kept as first reported; the corrected ones are in `out/reports/truck_resolution_rerun.md` and in the regenerated files next to this report.

**In one sentence:** on truck, L1-unsupported Gaussians are larger (median volume +0.728 decades, scale_max +0.209 decades) while anisotropy barely moves (−0.010 decades), which is the pattern dilation predicts. But anisotropy does move on 4 of the 5 scenes, and this comparison is correlational.

## What I did
`src/t6_t7_scene.py` compares Gaussians the L1 label calls `unsupported` with the rest, restricted to Gaussians seen by at least 1 of the 40 sampled views (as for every label comparison in protocol v1). For each attribute it reports:
- the median shift, unsupported minus supported;
- for log10(volume), log10(scale_max) and log10(anisotropy) in decades, and for planarity in raw units;
- a 95 % percentile bootstrap CI (1,000 resamples, seed 0; all fixed in the protocol before running).

The figure overlays the log-volume distributions of both groups.

The numbers are the protocol-v1 run (commit 52cab86). This task re-ran truck only to add `--canonical`, which writes the checkpoint figure `out/figures/3_dilation.png`. Stdout and CSVs are byte-identical to the 52cab86 outputs.

## Numbers

**Truck.** Gaussians: N = 2,541,226. Seen: 2,530,829 (10,397 unseen, excluded). Unsupported (L1+, distance to nearest COLMAP point > 20 × median spacing = 0.2259): N = 1,068,450. Supported: N = 1,462,379.

| attribute | unit | median supported | median unsupported | shift (unsup − sup) | 95 % CI |
|---|---|---|---|---|---|
| volume | log10 | −8.076 | −7.348 | **+0.728** | [+0.721, +0.734] |
| scale_max | log10 | −1.650 | −1.441 | **+0.209** | [+0.208, +0.210] |
| anisotropy | log10 | 1.858 | 1.847 | **−0.010** | [−0.014, −0.007] |
| planarity | raw | 0.1346 | 0.1019 | **−0.033** | [−0.033, −0.032] |

Figure: `out/figures/3_dilation.png` (7.4 × 4.3 in, 200 dpi), the same as `out/figures/protocol_v1/truck_3_dilation.png`.

**Same comparison on all five scenes.** Values are median shift with 95 % bootstrap CI; volume, scale_max and anisotropy are in decades, planarity is raw. Source: `out/reports/protocol_v1/<scene>_T6.csv`. Group sizes N are the L1+ and L1− seen counts in `out/reports/T8_cross_scene.md`.

| scene | volume | scale_max | anisotropy | planarity |
|---|---|---|---|---|
| truck | +0.728 [+0.721, +0.734] | +0.209 [+0.208, +0.210] | −0.010 [−0.014, −0.007] | −0.033 [−0.033, −0.032] |
| bicycle | +1.280 [+1.276, +1.283] | +0.223 [+0.223, +0.224] | −0.368 [−0.370, −0.366] | +0.089 [+0.089, +0.090] |
| garden | +1.774 [+1.769, +1.780] | +0.314 [+0.313, +0.316] | −0.564 [−0.567, −0.560] | +0.041 [+0.040, +0.042] |
| room | +1.170 [+1.161, +1.179] | +0.220 [+0.218, +0.222] | −0.207 [−0.212, −0.203] | +0.108 [+0.105, +0.110] |
| playroom | +0.413 [+0.404, +0.422] | +0.259 [+0.258, +0.261] | +0.289 [+0.283, +0.294] | −0.062 [−0.063, −0.062] |

## What this does and does not show
- **This is correlational.** Without retraining we cannot inject pose error and watch dilation appear. The causal version needs a pose-perturbation retrain, which is out of scope (no GPU, no training). What is shown is only that the label groups differ in size.
- **Truck fits the dilation pattern, the other scenes do not.**
  - On truck, volume and scale_max move clearly and anisotropy moves by only 0.010 decades. Its CI excludes zero because N is above 10⁶, but the effect is about 2 % in ratio.
  - On bicycle, garden and room, anisotropy shifts by −0.21 to −0.56 decades, and on playroom by +0.29.
  - By the T6 rule, that means other things (floaters, background) are leaking into the comparison on those four scenes. The size shift there cannot be read as dilation.
- **Depth is a likely confound that is not tested here.**
  - L1+ is weighted towards far background on truck: the L1+ rate rises from 0.1 % to 93.9 % across depth strata (`T8_tables.md`). Gaussians far from the cameras are larger for reasons unrelated to pose error.
  - A within-depth version of the shift would separate the two, but it is not in the frozen protocol, so it is not computed here.
- **The distributions overlap heavily.** The figure shows a shift of the bulk plus a heavier left tail (very small volumes) for L1+. A median shift says nothing about separability per Gaussian.
- **The label is weak supervision, not ground truth.** L1 is high-precision / low-recall: on truck, against the laser scan inside the official crop, it has precision 97.57 % and recall 35.23 % (`out/reports/L2_scan_label.md`). On this scene it has two specific failure modes:
  - The real overhead wire is labelled unsupported.
  - COLMAP points follow texture, so weakly textured real surface counts as unsupported.

  So L1+ here mixes artefacts, background and missed real geometry.
- Remaining confounds: no transmittance (occluded Gaussians count as seen); 40 of 219 views sampled.

## What broke
- Nothing in the computation. The checkpoint figure path `out/figures/3_dilation.png` did not exist, because protocol v1 writes per-scene figures under `out/figures/protocol_v1/`, so `src/t6_t7_scene.py` gained `--canonical`. Re-run time on truck: 2 min 35 s (CPU).
