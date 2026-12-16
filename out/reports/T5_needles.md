# T5 Needles — truck (with the four protocol-v1 scenes for comparison)
Run: 2026-12-01 · config: `configs/protocol_v1.yaml` (`needles_T5`) + `configs/T1_truck.yaml` · commit: 2879582

> **Note 2026-12-16.** The truck numbers in this report were computed at 1957 × 1091 px. The published photographs are 979 × 546 px. The numbers below are kept as first reported; the corrected ones are in `out/reports/truck_resolution_rerun.md` and in the regenerated files next to this report.

**In one sentence:** of the 50,825 most anisotropic Gaussians on truck (top 2 %), 18,470 (36.34 %) sit between 1 and 20 median COLMAP spacings from the nearest sparse point, so distance to verified geometry places them neither on a surface nor in free space. On the other four scenes the same share is 56.7–78.8 %. That share depends on the band width the protocol fixed.

## What I did
`src/t5_needles.py` takes the top 2 % of **all** Gaussians by anisotropy (s_max / s_min) and splits them by `dist_to_reference`, using bounds fixed in `configs/protocol_v1.yaml` before T5 ran on any scene (option B, the researcher's choice, logged in `changes`):
- **near:** ≤ 1 × median COLMAP spacing (the T3 near-init radius);
- **far:** > 20 × spacing. This is the L1 `unsupported` threshold, so "far" is identical to L1+, and the script asserts that;
- **ambiguous:** everything in between.

It then draws 20 ambiguous Gaussians (seed 0) and dumps their raw attributes for later human inspection. Per AGENTS.md §2 they are **not classified**.

The truck numbers are the protocol-v1 run (commit 52cab86). This task re-ran the script on all five scenes only to add the checkpoint figure path and a markdown copy of the sample. Stdout and sample CSVs are byte-identical to the 52cab86 outputs.

## Numbers

**Truck.**
- Gaussians: N = 2,541,226.
- Median COLMAP spacing: 0.011295 scene units, giving near ≤ 0.01129 and far > 0.2259.
- Top 2 % threshold: anisotropy ≥ 4.769e4, subset n = 50,825.
- None of the subset is unseen by all 40 sampled views.

| Band | Bound | N | % of subset (n = 50,825) | median view_count | median isolation | median opacity | median anisotropy |
|---|---|---|---|---|---|---|---|
| near | ≤ 1 × spacing | 312 | 0.61 % | 31 | 0.275 | 0.035 | 9.07e4 |
| **ambiguous** | 1 – 20 × spacing | **18,470** | **36.34 %** | 12 | 0.745 | 0.026 | 1.01e5 |
| far (= L1+) | > 20 × spacing | 32,043 | 63.05 % | 8 | 0.854 | 0.023 | 1.16e5 |

Figure: `out/figures/2_needle_split.png` (7.4 × 4.3 in, 200 dpi), a copy of `out/figures/protocol_v1/truck_2_needle_split.png`.

**Same protocol on the other scenes** (from `out/reports/protocol_v1/<scene>_T5.csv`; details in `out/reports/T8_cross_scene.md`):

| scene | subset n | anisotropy threshold | near | **ambiguous** | far (= L1+) |
|---|---|---|---|---|---|
| truck | 50,825 | 4.77e4 | 312 (0.61 %) | **18,470 (36.34 %)** | 32,043 (63.05 %) |
| bicycle | 122,640 | 3,643 | 37,523 (30.60 %) | **69,497 (56.67 %)** | 15,620 (12.74 %) |
| garden | 116,696 | 9,089 | 21,311 (18.26 %) | **86,204 (73.87 %)** | 9,181 (7.87 %) |
| room | 31,868 | 1,761 | 5,069 (15.91 %) | **25,105 (78.78 %)** | 1,694 (5.32 %) |
| playroom | 50,923 | 2,347 | 3,289 (6.46 %) | **33,958 (66.68 %)** | 13,676 (26.86 %) |

**Sample for human inspection.** 20 ambiguous truck Gaussians, seed 0, raw attributes, **not classified**. Distances and scales are in scene units; `dist_in_spacing` is the distance in median spacings. The source is `out/reports/protocol_v1/truck_T5_sample.csv`, and the other scenes are in `<scene>_T5_sample.csv` / `.md`.

| gaussian_id | x | y | z | opacity | scale_max | scale_min | anisotropy | planarity | volume | sh_dc_norm | isolation | view_count | dist_to_reference | dist_in_spacing | max_parallax_deg |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2067817 | -1.934 | 1.2 | 0.4679 | 0.01077 | 0.08958 | 3.819e-07 | 2.34e+05 | 0.007412 | 2.272e-11 | 3.023 | 0.08427 | 30 | 0.04757 | 4.211 | 137.7 |
| 2074584 | 8.591 | -2.478 | 5.574 | 0.004888 | 0.07931 | 8.024e-07 | 9.871e+04 | 4.333e-05 | 2.187e-13 | 1.114 | 0.7447 | 11 | 0.1034 | 9.157 | 26.58 |
| 2378985 | 1.337 | 1.08 | 2.073 | 0.04248 | 0.03702 | 1.753e-07 | 2.1e+05 | 0.0001159 | 2.786e-14 | 1.084 | 0.0781 | 38 | 0.02435 | 2.156 | 148.3 |
| 2429229 | 10.27 | -0.9999 | 4.262 | 0.009749 | 0.1379 | 3.293e-07 | 4.176e+05 | 7.776e-06 | 4.873e-14 | 3.119 | 1.11 | 12 | 0.1433 | 12.69 | 23.6 |
| 577728 | 10.81 | -0.06523 | 3.764 | 0.1929 | 0.03556 | 6.432e-07 | 5.52e+04 | 6.674e-05 | 5.427e-14 | 2.995 | 0.6755 | 11 | 0.07542 | 6.678 | 21.85 |
| 1506209 | 9.132 | -1.124 | 5.265 | 0.009004 | 0.04576 | 1.682e-07 | 2.705e+05 | 1.069e-05 | 3.766e-15 | 3.452 | 0.5501 | 12 | 0.2179 | 19.29 | 25.81 |
| 2502682 | -13.55 | -6.851 | 16.13 | 0.1134 | 0.3246 | 4.749e-06 | 6.833e+04 | 0.01058 | 5.293e-09 | 1.382 | 5.04 | 13 | 0.143 | 12.66 | 15.07 |
| 1463615 | 11.38 | -2.016 | 2.515 | 0.003849 | 0.04456 | 6.765e-07 | 6.577e+04 | 8.279e-05 | 1.112e-13 | 1.968 | 0.8665 | 10 | 0.1741 | 15.41 | 25.83 |
| 1156953 | 12.08 | 0.8522 | 2.32 | 0.01306 | 0.02798 | 1.224e-07 | 2.267e+05 | 8.234e-06 | 7.891e-16 | 1.82 | 0.5303 | 13 | 0.1524 | 13.49 | 26.74 |
| 859397 | 12.48 | 0.9481 | 1.968 | 0.8216 | 0.04328 | 2.216e-07 | 1.945e+05 | 2.279e-05 | 9.46e-15 | 0.7023 | 2.044 | 13 | 0.2222 | 19.67 | 25.86 |
| 2290893 | 12.12 | 0.5624 | 2.383 | 0.003805 | 0.03865 | 3.658e-07 | 1.054e+05 | 1.07e-05 | 5.847e-15 | 1.46 | 0.1168 | 13 | 0.1714 | 15.17 | 26.72 |
| 994745 | 12.4 | -1.406 | 1.705 | 0.003546 | 0.02292 | 4.133e-07 | 5.533e+04 | 3.766e-05 | 8.179e-15 | 2.88 | 0.3891 | 10 | 0.1915 | 16.96 | 24.38 |
| 655831 | 11.69 | 0.416 | 2.781 | 0.02039 | 0.07782 | 8.964e-07 | 8.672e+04 | 2.114e-05 | 1.148e-13 | 2.867 | 1.842 | 14 | 0.1797 | 15.91 | 31.68 |
| 1477068 | 8.984 | -1.42 | 5.279 | 0.05199 | 0.02417 | 3.303e-09 | 5.616e+06 | 2.27e-07 | 4.379e-19 | 2.696 | 0.7341 | 12 | 0.08176 | 7.239 | 26.1 |
| 2205598 | 8.896 | -0.2172 | 5.509 | 0.04724 | 0.03579 | 1.466e-07 | 2.425e+05 | 8.803e-06 | 1.653e-15 | 1.167 | 0.8159 | 12 | 0.1788 | 15.83 | 26.18 |
| 2105430 | 2.806 | 0.7214 | 4.731 | 0.674 | 0.01362 | 2.183e-07 | 6.211e+04 | 0.03028 | 1.226e-12 | 0.6875 | 4.776 | 21 | 0.04337 | 3.84 | 75.38 |
| 1112350 | 8.699 | -0.287 | 5.672 | 0.3925 | 0.05291 | 4.93e-07 | 1.071e+05 | 1.016e-05 | 1.402e-14 | 0.7024 | 1.339 | 12 | 0.2252 | 19.94 | 26.53 |
| 1261435 | 8.732 | -2.495 | 5.418 | 0.003835 | 0.03125 | 4.908e-07 | 6.355e+04 | 0.001298 | 6.221e-13 | 1.312 | 0.9796 | 10 | 0.03946 | 3.494 | 26.38 |
| 845365 | 8.367 | -0.201 | 6.075 | 0.007592 | 0.05897 | 8.642e-07 | 6.816e+04 | 3.696e-05 | 1.111e-13 | 4.441 | 1.248 | 12 | 0.1729 | 15.31 | 26.97 |
| 2410678 | 8.298 | -3.044 | 5.657 | 0.06041 | 0.05216 | 9.101e-07 | 5.725e+04 | 0.001404 | 3.477e-12 | 3.099 | 0.228 | 7 | 0.1472 | 13.04 | 26.94 |

Directly from the table, as a description, not a classification:
- 16 of the 20 have x between 8.3 and 12.5. In those rows view_count is 7–14 and max parallax is 21.8–31.7°.
- 3 of the 20 have opacity above 0.3.

N = 20 is a sample for a human to look at. It does not estimate the spatial distribution of the ambiguous band.

## What this does and does not show
- **The headline depends on the band.** 36.34 % (truck) is the share between 1× and 20× spacing. Those bounds come from two thresholds already in the protocol (the T3 near-init radius and the L1 τ). They were not chosen from the T5 data, but a different, equally defensible band would give a different number. The fraction measures how much of the most anisotropic set lies in that gap, not some intrinsic "needle ambiguity" of the scene.
- **"Far" is the label, by construction.** The 63.05 % far share is the L1+ rate inside the subset, so it is not independent evidence that these Gaussians are artefacts. **The reference label is weak supervision, not ground truth.** L1 is high-precision / low-recall: on truck, scored against the laser scan inside the official crop, L1 has precision 97.57 % and recall 35.23 % (`out/reports/L2_scan_label.md`). On this scene it fails in two specific ways:
  - Real thin structures get no COLMAP points and land in "far". The human-confirmed overhead electric wire (2,103 Gaussians; see `out/reports/T4_floaters_wire_excluded.md`) is L2-positive, i.e. unsupported, although it is real.
  - COLMAP density follows texture, so real but weakly textured surface is pushed outwards in distance. That inflates both the ambiguous and the far bands.
- **"Near" is not "real".** A Gaussian within one spacing of a sparse point can still be a needle artefact lying along a real surface. Distance cannot tell.
- **The subset is mostly near-transparent.** The top 2 % by anisotropy on truck have ratios ≥ 4.8e4 and median opacity 0.023–0.035 across the three bands. Many are degenerate, almost invisible Gaussians rather than the visible spikes AGENTS.md describes as needles. A visibility-weighted definition (for example anisotropy among Gaussians above some opacity) would select a different set. That would be a protocol change, so this report does not try it.
- **Wires and needle artefacts both sit in this set, and nothing here separates them** (AGENTS.md §2). The sample is for later human inspection.
- Remaining confounds: no transmittance (an occluded Gaussian counts as seen); 40 of 219 training views sampled; L1 uses the same COLMAP cloud the model was initialised from (T3).

## What broke
- The checkpoint asks for `out/figures/2_needle_split.png`. Until now only per-scene figures existed under `out/figures/protocol_v1/`. `src/t5_needles.py` gained `--fig-also` (save the same figure to a second path) and now also writes the sample as markdown. Re-running on all five scenes reproduced stdout and sample CSVs byte for byte.
- The first re-run attempt called `python`, which does not exist on this machine (the project uses `.venv/bin/python`). It wrote no outputs; I restored the overwritten stdout file and repeated the run with the venv interpreter.
- Earlier history, already logged in `configs/protocol_v1.yaml` `changes`: the original band (35th–65th percentile of distance within the subset) fixed the ambiguous share at about 30 % by construction. It was replaced by option B before T5 ran.
