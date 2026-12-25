# Do the main results hold with fewer photographs, on another dataset and with another 3DGS implementation?
Run: 2026-12-25 · config: `configs/new_parts_analysis_v1.yaml` (FIXED 2026-12-22, before any number), `configs/view_density_v1.yaml`, `configs/implementations_v1.yaml` · code: a3ad6cb (the commit the lab machine was told to use; the logs do not record it) · tables: `src/new_parts_summary.py`, `src/new_parts_report.py`

## What I did
30 new models were trained on the lab RTX 5090 and measured on its CPU with the unchanged analysis of the five official models: 5 with 40 photographs (`sub40`), 13 ETH3D scenes (`eth3d`), and 6 each with the gsplat presets default (`gsdefault`) and mcmc (`gsmcmc`). Before that, the lab machine reproduced the committed Barn results (largest AUC or interval difference 3.42e-07, identical counts). The two predictions were fixed in advance: P1, the within-depth AUC against the laser label (L2_raw) of isolation, k16 and volume is above 0.5 on every testable scene; P2, isolation beats SplatAudit and REFINE (our re-implementations) on every testable scene, with a 95 % interval of the difference above 0. All 30 runs finished and all have a laser label.

## Numbers
### Predictions (Truck is reported beside, never counted)
<!-- TABLE predictions -->
| part | prediction | scenes | verdict | fails on | not testable |
|---|---|---|---|---|---|
| sub40 | P1 isolation > 0.5 | 4/4 | **holds** | — | Ignatius_sub40 |
| sub40 | P1 tidi_isolation_k16 > 0.5 | 4/4 | **holds** | — | Ignatius_sub40 |
| sub40 | P1 volume > 0.5 | 4/4 | **holds** | — | Ignatius_sub40 |
| sub40 | P2 isolation beats splataudit_confidence | 4/4 | **holds** | — | Ignatius_sub40 |
| sub40 | P2 isolation beats refine_view_weight | 4/4 | **holds** | — | Ignatius_sub40 |
| eth3d | P1 isolation > 0.5 | 12/13 | **fails** | eth3d_electro | — |
| eth3d | P1 tidi_isolation_k16 > 0.5 | 12/13 | **fails** | eth3d_electro | — |
| eth3d | P1 volume > 0.5 | 11/13 | **fails** | eth3d_electro, eth3d_office | — |
| eth3d | P2 isolation beats splataudit_confidence | 11/13 | **fails** | eth3d_electro, eth3d_meadow | — |
| eth3d | P2 isolation beats refine_view_weight | 10/13 | **fails** | eth3d_electro, eth3d_facade, eth3d_meadow | — |
| gsdefault | P1 isolation > 0.5 | 5/5 | **holds** | — | — |
| gsdefault | P1 tidi_isolation_k16 > 0.5 | 5/5 | **holds** | — | — |
| gsdefault | P1 volume > 0.5 | 5/5 | **holds** | — | — |
| gsdefault | P2 isolation beats splataudit_confidence | 4/5 | **fails** | Meetingroom_gsdefault | — |
| gsdefault | P2 isolation beats refine_view_weight | 4/5 | **fails** | Meetingroom_gsdefault | — |
| gsmcmc | P1 isolation > 0.5 | 5/5 | **holds** | — | — |
| gsmcmc | P1 tidi_isolation_k16 > 0.5 | 5/5 | **holds** | — | — |
| gsmcmc | P1 volume > 0.5 | 5/5 | **holds** | — | — |
| gsmcmc | P2 isolation beats splataudit_confidence | 5/5 | **holds** | — | — |
| gsmcmc | P2 isolation beats refine_view_weight | 5/5 | **holds** | — | — |
<!-- END -->

### Every run, within-depth AUC against L2_raw [95 % block-bootstrap interval]
Strata: number of the 5 depth strata with at least 100 Gaussians of each class. n/a: none.
<!-- TABLE scenes -->
| run | N | positives | strata | isolation | k16 | volume | isolation − SplatAudit | isolation − REFINE |
|---|---|---|---|---|---|---|---|---|
| Barn_sub40 | 478,000 | 2,551 (0.53 %) | 5 | 0.992 [0.987, 0.997] | 0.994 [0.990, 0.998] | 0.535 [0.488, 0.580] | 0.383 [0.371, 0.397] | 0.353 [0.326, 0.387] |
| Caterpillar_sub40 | 292,887 | 9,305 (3.18 %) | 4 | 0.865 [0.836, 0.920] | 0.877 [0.849, 0.928] | 0.533 [0.476, 0.593] | 0.289 [0.256, 0.348] | 0.382 [0.337, 0.428] |
| Courthouse_sub40 | 432,588 | 19,543 (4.52 %) | 5 | 0.813 [0.791, 0.838] | 0.833 [0.811, 0.858] | 0.685 [0.667, 0.706] | 0.242 [0.225, 0.261] | 0.373 [0.344, 0.405] |
| Ignatius_sub40 | 142,845 | 169 (0.12 %) | 0 | n/a [n/a, n/a] | n/a [n/a, n/a] | n/a [n/a, n/a] | n/a [n/a, n/a] | n/a [n/a, n/a] |
| Meetingroom_sub40 | 865,039 | 31,186 (3.61 %) | 5 | 0.771 [0.725, 0.829] | 0.790 [0.743, 0.849] | 0.554 [0.507, 0.617] | 0.183 [0.140, 0.233] | 0.176 [0.106, 0.270] |
| eth3d_courtyard | 3,563,043 | 97,979 (2.75 %) | 5 | 0.623 [0.589, 0.673] | 0.641 [0.603, 0.693] | 0.634 [0.606, 0.664] | 0.161 [0.129, 0.204] | 0.071 [0.022, 0.135] |
| eth3d_delivery_area | 2,398,150 | 132,826 (5.54 %) | 5 | 0.717 [0.669, 0.768] | 0.733 [0.685, 0.785] | 0.577 [0.526, 0.631] | 0.151 [0.119, 0.197] | 0.270 [0.204, 0.334] |
| eth3d_electro | 2,256,030 | 611,305 (27.10 %) | 5 | 0.476 [0.434, 0.545] | 0.483 [0.443, 0.556] | 0.456 [0.426, 0.505] | −0.041 [−0.081, 0.024] | −0.054 [−0.116, 0.047] |
| eth3d_facade | 4,826,550 | 826,167 (17.12 %) | 5 | 0.603 [0.583, 0.622] | 0.637 [0.615, 0.658] | 0.593 [0.577, 0.610] | 0.117 [0.097, 0.140] | −0.033 [−0.058, −0.008] |
| eth3d_kicker | 928,552 | 9,756 (1.05 %) | 5 | 0.785 [0.728, 0.855] | 0.808 [0.752, 0.873] | 0.734 [0.709, 0.777] | 0.243 [0.206, 0.298] | 0.281 [0.218, 0.352] |
| eth3d_meadow | 1,934,418 | 125,619 (6.49 %) | 4 | 0.525 [0.458, 0.628] | 0.526 [0.454, 0.638] | 0.537 [0.484, 0.644] | 0.037 [−0.037, 0.145] | 0.025 [−0.041, 0.122] |
| eth3d_office | 479,779 | 193,126 (40.25 %) | 4 | 0.645 [0.592, 0.703] | 0.655 [0.598, 0.714] | 0.451 [0.405, 0.518] | 0.074 [0.041, 0.127] | 0.236 [0.155, 0.318] |
| eth3d_pipes | 445,041 | 74,027 (16.63 %) | 5 | 0.697 [0.658, 0.744] | 0.707 [0.665, 0.755] | 0.622 [0.596, 0.656] | 0.182 [0.146, 0.226] | 0.232 [0.188, 0.284] |
| eth3d_playground | 3,310,209 | 303,100 (9.16 %) | 5 | 0.683 [0.658, 0.716] | 0.701 [0.674, 0.735] | 0.623 [0.585, 0.660] | 0.182 [0.152, 0.215] | 0.224 [0.188, 0.269] |
| eth3d_relief | 940,264 | 86,630 (9.21 %) | 5 | 0.775 [0.742, 0.810] | 0.795 [0.760, 0.829] | 0.702 [0.678, 0.730] | 0.286 [0.253, 0.315] | 0.263 [0.214, 0.310] |
| eth3d_relief_2 | 825,006 | 63,812 (7.73 %) | 5 | 0.877 [0.850, 0.900] | 0.895 [0.869, 0.915] | 0.787 [0.771, 0.803] | 0.359 [0.338, 0.379] | 0.311 [0.273, 0.340] |
| eth3d_terrace | 1,127,781 | 46,848 (4.15 %) | 5 | 0.710 [0.668, 0.784] | 0.722 [0.680, 0.797] | 0.586 [0.549, 0.640] | 0.191 [0.148, 0.267] | 0.196 [0.145, 0.270] |
| eth3d_terrains | 1,226,391 | 116,371 (9.49 %) | 5 | 0.763 [0.746, 0.787] | 0.782 [0.764, 0.807] | 0.727 [0.711, 0.745] | 0.273 [0.255, 0.294] | 0.173 [0.143, 0.207] |
| Barn_gsdefault | 880,165 | 1,929 (0.22 %) | 3 | 0.968 [0.943, 0.988] | 0.986 [0.970, 0.998] | 0.741 [0.710, 0.774] | 0.312 [0.280, 0.342] | 0.462 [0.429, 0.495] |
| Caterpillar_gsdefault | 629,624 | 30,052 (4.77 %) | 5 | 0.758 [0.726, 0.796] | 0.772 [0.741, 0.809] | 0.539 [0.498, 0.593] | 0.104 [0.072, 0.142] | 0.304 [0.245, 0.356] |
| Courthouse_gsdefault | 740,923 | 14,080 (1.90 %) | 5 | 0.944 [0.933, 0.955] | 0.950 [0.940, 0.962] | 0.882 [0.867, 0.902] | 0.444 [0.430, 0.461] | 0.478 [0.463, 0.494] |
| Ignatius_gsdefault | 293,439 | 4,638 (1.58 %) | 3 | 0.520 [0.455, 0.743] | 0.539 [0.474, 0.766] | 0.901 [0.875, 0.955] | 0.308 [0.247, 0.447] | 0.154 [0.049, 0.558] |
| Meetingroom_gsdefault | 1,997,584 | 23,877 (1.20 %) | 5 | 0.711 [0.639, 0.933] | 0.713 [0.639, 0.942] | 0.702 [0.657, 0.783] | 0.047 [−0.009, 0.189] | 0.042 [−0.040, 0.288] |
| Truck_gsdefault | 741,748 | 4,424 (0.60 %) | 5 | 0.841 [0.805, 0.887] | 0.857 [0.822, 0.902] | 0.755 [0.706, 0.810] | 0.278 [0.240, 0.329] | 0.320 [0.254, 0.407] |
| Barn_gsmcmc | 452,923 | 3,353 (0.74 %) | 5 | 0.993 [0.991, 0.995] | 0.997 [0.996, 0.998] | 0.920 [0.907, 0.933] | 0.566 [0.538, 0.596] | 0.527 [0.506, 0.550] |
| Caterpillar_gsmcmc | 336,211 | 26,825 (7.98 %) | 5 | 0.656 [0.632, 0.702] | 0.677 [0.651, 0.732] | 0.555 [0.513, 0.615] | 0.131 [0.096, 0.192] | 0.178 [0.152, 0.245] |
| Courthouse_gsmcmc | 713,471 | 31,112 (4.36 %) | 5 | 0.903 [0.884, 0.921] | 0.923 [0.904, 0.942] | 0.779 [0.763, 0.793] | 0.382 [0.363, 0.399] | 0.390 [0.375, 0.404] |
| Ignatius_gsmcmc | 155,257 | 208 (0.13 %) | 1 | 0.972 [0.952, 0.999] | 0.994 [0.990, 0.999] | 0.976 [0.958, 0.990] | 0.634 [0.534, 0.695] | 0.663 [0.550, 0.731] |
| Meetingroom_gsmcmc | 902,007 | 3,732 (0.41 %) | 5 | 0.979 [0.970, 0.987] | 0.990 [0.985, 0.995] | 0.802 [0.780, 0.823] | 0.348 [0.331, 0.368] | 0.514 [0.494, 0.533] |
| Truck_gsmcmc | 500,487 | 2,340 (0.47 %) | 5 | 0.876 [0.848, 0.923] | 0.900 [0.875, 0.942] | 0.763 [0.724, 0.807] | 0.397 [0.351, 0.455] | 0.444 [0.401, 0.501] |
<!-- END -->

### AUC above 0.98: shared-input check
<!-- TABLE suspicious -->
| run | signal | pooled | within depth | strata | positives | positives 1–2 τ vs all | 1–2 τ vs 0.5–1 τ |
|---|---|---|---|---|---|---|---|
| Barn_sub40 | isolation | 0.9901 | 0.9924 | 5 | 2,551 | 0.963 | 0.854 |
| Barn_sub40 | tidi_isolation_k16 | 0.9928 | 0.9940 | 5 | 2,551 | 0.965 | 0.870 |
| Barn_sub40 | dist_to_reference | 0.9963 | 0.9948 | 5 | 2,551 | n/a | n/a |
| Ignatius_sub40 | dist_to_reference | 1.0000 | n/a | 0 | 169 | n/a | n/a |
| Barn_gsdefault | tidi_isolation_k16 | 0.9807 | 0.9863 | 3 | 1,929 | 0.998 | 0.922 |
| Barn_gsdefault | dist_to_reference | 0.9802 | 0.9711 | 3 | 1,929 | n/a | n/a |
| Ignatius_gsdefault | view_frac | 0.9975 | 0.9906 | 3 | 4,638 | 0.992 | 0.952 |
| Ignatius_gsdefault | max_parallax_deg | 0.9997 | 0.9999 | 3 | 4,638 | n/a | n/a |
| Ignatius_gsdefault | dist_to_reference | 1.0000 | 1.0000 | 3 | 4,638 | n/a | n/a |
| Barn_gsmcmc | isolation | 0.9931 | 0.9929 | 5 | 3,353 | 0.989 | 0.728 |
| Barn_gsmcmc | tidi_isolation_k16 | 0.9978 | 0.9973 | 5 | 3,353 | 0.995 | 0.815 |
| Barn_gsmcmc | dist_to_reference | 0.9855 | 0.9867 | 5 | 3,353 | n/a | n/a |
| Ignatius_gsmcmc | isolation | 0.9828 | 0.9725 | 1 | 208 | 0.959 | n/a |
| Ignatius_gsmcmc | max_parallax_deg | 0.9998 | 0.9994 | 1 | 208 | n/a | n/a |
| Ignatius_gsmcmc | scale_max | 0.9944 | 0.9955 | 1 | 208 | n/a | n/a |
| Ignatius_gsmcmc | tidi_isolation_k16 | 0.9966 | 0.9939 | 1 | 208 | 0.991 | n/a |
| Ignatius_gsmcmc | dist_to_reference | 0.9999 | 0.9998 | 1 | 208 | n/a | n/a |
| Meetingroom_gsmcmc | tidi_isolation_k16 | 0.9895 | 0.9903 | 5 | 3,732 | 0.987 | 0.733 |
| Meetingroom_gsmcmc | dist_to_reference | 0.9854 | 0.9854 | 5 | 3,732 | n/a | n/a |
<!-- END -->
No signal shares an input column with L2_raw except the Gaussian centres: isolation, k16 and scale_max use only the model, view_frac and max_parallax the cameras, dist_to_reference the COLMAP points; L2_raw uses the scan. The threshold tau_scan is 20 × the COLMAP point spacing, so dist_to_reference and L2_raw share the source of one number. The last two columns ask whether the value comes from positives far beyond the threshold. Against all negatives, the closest positives (1–2 τ) still reach 0.959 or more wherever this was computed. Against the closest negatives (0.5–1 τ) the values fall to 0.728–0.952. So the high values are real for clear outliers and overstate what happens at the threshold. For max_parallax, scale_max and dist_to_reference this second check was not run; their values above 0.98 are reported, not used. The two Ignatius runs use 3 and 1 strata.

### Isolation against the baselines by distance of the positives (check B, within depth, Truck excluded)
band_1_2, band_2_5, band_5_inf: positives at 1–2, 2–5, > 5 τ against all negatives. boundary: 1–2 τ against 0.5–1 τ.
<!-- TABLE near -->
| positives | part | vs SplatAudit: wins / loses / testable | vs REFINE: wins / loses / testable |
|---|---|---|---|
| band_1_2 | sub40 | 4 / 0 / 4 | 4 / 0 / 4 |
| band_1_2 | eth3d | 11 / 0 / 13 | 10 / 1 / 13 |
| band_1_2 | gsdefault | 4 / 0 / 5 | 3 / 0 / 5 |
| band_1_2 | gsmcmc | 5 / 0 / 5 | 5 / 0 / 5 |
| band_2_5 | sub40 | 4 / 0 / 4 | 3 / 0 / 4 |
| band_2_5 | eth3d | 12 / 0 / 13 | 11 / 0 / 13 |
| band_2_5 | gsdefault | 5 / 0 / 5 | 5 / 0 / 5 |
| band_2_5 | gsmcmc | 4 / 0 / 4 | 4 / 0 / 4 |
| band_5_inf | sub40 | 4 / 0 / 4 | 4 / 0 / 4 |
| band_5_inf | eth3d | 8 / 0 / 8 | 8 / 0 / 8 |
| band_5_inf | gsdefault | 3 / 0 / 3 | 3 / 0 / 3 |
| band_5_inf | gsmcmc | 3 / 0 / 3 | 3 / 0 / 3 |
| boundary | sub40 | 3 / 0 / 4 | 2 / 0 / 4 |
| boundary | eth3d | 4 / 0 / 13 | 5 / 1 / 13 |
| boundary | gsdefault | 2 / 1 / 5 | 2 / 1 / 5 |
| boundary | gsmcmc | 3 / 1 / 4 | 3 / 1 / 4 |
<!-- END -->

### Where the positives lie (check A v2, majority of the valid views; shares of Gaussians with a valid view)
<!-- TABLE position -->
| run | positives | with a valid view | in front | behind | no scan point | control: negatives at the surface | control |
|---|---|---|---|---|---|---|---|
| Barn_sub40 | 2,551 | 2,352 | 6.4 % | 20.5 % | 72.2 % | 94.3 % | pass |
| Caterpillar_sub40 | 9,305 | 9,279 | 0.2 % | 5.4 % | 93.6 % | 92.8 % | pass |
| Courthouse_sub40 | 19,543 | 18,579 | 20.3 % | 16.6 % | 56.4 % | 89.7 % | pass |
| Ignatius_sub40 | 169 | 168 | 0.0 % | 5.4 % | 94.6 % | 99.1 % | pass |
| Meetingroom_sub40 | 31,186 | 29,529 | 67.1 % | 24.1 % | 3.9 % | 86.7 % | pass |
| eth3d_courtyard | 97,979 | 90,149 | 51.0 % | 6.0 % | 26.0 % | 89.0 % | pass |
| eth3d_delivery_area | 132,826 | 40,917 | 88.3 % | 8.8 % | 1.2 % | 87.9 % | pass |
| eth3d_electro | 611,305 | 514,652 | 11.0 % | 3.2 % | 83.5 % | 69.1 % | pass |
| eth3d_facade | 826,167 | 688,202 | 24.7 % | 15.1 % | 41.3 % | 82.0 % | pass |
| eth3d_kicker | 9,756 | 9,575 | 17.0 % | 21.7 % | 55.3 % | 88.3 % | pass |
| eth3d_meadow | 125,619 | 75,958 | 21.4 % | 14.2 % | 53.2 % | 57.3 % | pass |
| eth3d_office | 193,126 | 135,469 | 90.6 % | 0.4 % | 5.6 % | 76.4 % | pass |
| eth3d_pipes | 74,027 | 34,489 | 86.5 % | 1.2 % | 3.5 % | 68.8 % | pass |
| eth3d_playground | 303,100 | 289,194 | 47.3 % | 9.3 % | 28.7 % | 74.5 % | pass |
| eth3d_relief | 86,630 | 75,562 | 65.9 % | 17.2 % | 7.4 % | 92.0 % | pass |
| eth3d_relief_2 | 63,812 | 59,361 | 58.8 % | 18.6 % | 9.3 % | 93.2 % | pass |
| eth3d_terrace | 46,848 | 46,332 | 71.9 % | 3.9 % | 15.3 % | 83.9 % | pass |
| eth3d_terrains | 116,371 | 108,572 | 32.5 % | 20.3 % | 39.7 % | 80.5 % | pass |
| Barn_gsdefault | 1,929 | 1,281 | 3.0 % | 50.5 % | 44.7 % | 96.4 % | pass |
| Caterpillar_gsdefault | 30,052 | 28,692 | 0.1 % | 6.0 % | 93.2 % | 91.9 % | pass |
| Courthouse_gsdefault | 14,080 | 13,412 | 17.4 % | 45.8 % | 28.2 % | 91.9 % | pass |
| Ignatius_gsdefault | 4,638 | 627 | 0.0 % | 0.6 % | 99.2 % | 99.7 % | pass |
| Meetingroom_gsdefault | 23,877 | 23,509 | 71.7 % | 9.0 % | 7.6 % | 94.7 % | pass |
| Truck_gsdefault | 4,424 | 3,452 | 3.1 % | 18.8 % | 71.0 % | 97.4 % | pass |
| Barn_gsmcmc | 3,353 | 2,885 | 1.8 % | 68.4 % | 27.8 % | 96.6 % | pass |
| Caterpillar_gsmcmc | 26,825 | 26,709 | 0.0 % | 5.6 % | 93.3 % | 86.3 % | pass |
| Courthouse_gsmcmc | 31,112 | 29,861 | 16.5 % | 51.0 % | 24.7 % | 93.8 % | pass |
| Ignatius_gsmcmc | 208 | 189 | 0.0 % | 50.8 % | 40.7 % | 99.3 % | pass |
| Meetingroom_gsmcmc | 3,732 | 3,169 | 7.4 % | 88.6 % | 2.2 % | 96.7 % | pass |
| Truck_gsmcmc | 2,340 | 2,176 | 3.5 % | 67.3 % | 22.4 % | 96.4 % | pass |
<!-- END -->

### ETH3D: size, frame check and image quality
The limit of the frame check is 0.1 × tau_scan.
<!-- TABLE eth3d -->
| scene | photographs | tau_scan (m) | median sparse point to scan (m) | share of the limit | principal point offset (px) | held-out PSNR (dB) |
|---|---|---|---|---|---|---|
| eth3d_courtyard | 38 | 1.206 | 0.014 | 12 % | [2.793, -0.312] | 20.58 |
| eth3d_delivery_area | 44 | 0.978 | 0.012 | 12 % | [2.084, -0.539] | 18.84 |
| eth3d_electro | 45 | 1.549 | 0.154 | 99 % | [3.405, -0.76] | 16.67 |
| eth3d_facade | 76 | 1.353 | 0.032 | 24 % | [2.154, -0.843] | 20.75 |
| eth3d_kicker | 31 | 0.379 | 0.007 | 17 % | [2.488, -0.225] | 23.49 |
| eth3d_meadow | 15 | 1.853 | 0.022 | 12 % | [2.724, -0.258] | 14.97 |
| eth3d_office | 26 | 0.371 | 0.004 | 11 % | [2.621, -0.945] | 17.07 |
| eth3d_pipes | 14 | 0.389 | 0.006 | 15 % | [1.445, -2.001] | 13.39 |
| eth3d_playground | 38 | 1.000 | 0.015 | 15 % | [1.105, 1.599] | 15.71 |
| eth3d_relief | 31 | 0.297 | 0.003 | 10 % | [2.354, -1.305] | 26.47 |
| eth3d_relief_2 | 31 | 0.377 | 0.003 | 9 % | [2.35, -0.782] | 27.76 |
| eth3d_terrace | 23 | 1.328 | 0.015 | 12 % | [1.853, -1.256] | 21.18 |
| eth3d_terrains | 42 | 0.182 | 0.002 | 13 % | [1.647, -1.856] | 23.12 |
<!-- END -->

## What this does and does not show
- **Fewer photographs (`sub40`): both predictions hold, on 4 testable scenes.** Ignatius has 169 positives and no stratum with 100, so it says nothing. Volume holds only narrowly on Barn, Caterpillar and Meetingroom (0.533–0.554; the intervals of the first two include 0.5).
- **ETH3D: both predictions fail.** Isolation is above 0.5 on 12 of 13 scenes and beats SplatAudit on 11 and REFINE on 10. The exceptions are electro, meadow and facade; on facade REFINE is significantly better. No scene is dropped. ETH3D differs from Tanks and Temples in the number of photographs, scene type, scan coverage, image quality and the principal-point error of the official code, so no single cause can be named.
- **gsplat: P1 holds with both presets. P2 holds with mcmc and fails with default** (4 of 5; no difference on Meetingroom). Isolation on Ignatius with default is only 0.520 [0.455, 0.743].
- **Consequence, by the table written before the results** (kept with the paper draft, not in this repository): the claim that isolation beats the two baselines is restricted to Tanks and Temples, and to the official implementation and the mcmc preset. The weaker statement, isolation above 0.5, holds on every testable Tanks and Temples run and on 12 of 13 ETH3D scenes.
- **The label is weak supervision: L2_raw counts surfaces the scanner missed as positive.** This is largest on electro, where 83.5 % of the positives with a valid view have no scan point at their pixel, and on the Caterpillar runs (93.2–93.6 %). Electro also passed the frame check at 99 % of the limit, and a quarter of its sparse points lie more than 2.78 m from the scan. This may explain its failure; it was not tested, and electro stays in the count.
- On 8 of 13 ETH3D scenes the largest position group lies in front of the scanned surface (47.3–90.6 % of the positives with a valid view). They are not classified as floaters.
- One training run per model. Training again moved within-depth AUCs by a median of 0.027 on Truck (`out/reports/laser_v1/seed_replicate.md`), so values within a few hundredths of 0.5 could change side.

## What broke
- The first start on 2026-12-22 stopped after 3 runs because the connection closed; the rest ran on 2026-12-25. Finished runs were kept.
- `eth3d_relief` had to be downloaded again (two copies of the script wrote the same file).
- Before this report, a progress command showed three near-threshold AUCs of eth3d_office. The rules were already FIXED and were not changed.
