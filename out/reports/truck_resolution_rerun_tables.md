## Feature table, per Gaussian

N = 2,541,226

| column | Gaussians changed | median old | median new |
|---|---|---|---|
| gaussian_id | 0 | 1.2706e+06 | 1.2706e+06 |
| x | 0 | -0.26888 | -0.26888 |
| y | 0 | -1.7283 | -1.7283 |
| z | 0 | 0.96801 | 0.96801 |
| opacity | 0 | 0.054001 | 0.054001 |
| scale_max | 0 | 0.027704 | 0.027704 |
| scale_min | 0 | 0.00030657 | 0.00030657 |
| volume | 0 | 1.5457e-08 | 1.5457e-08 |
| anisotropy | 0 | 70.646 | 70.646 |
| planarity | 0 | 0.1229 | 0.1229 |
| sh_dc_norm | 0 | 1.9755 | 1.9755 |
| knn_mean | 0 | 0.016491 | 0.016491 |
| knn_max | 0 | 0.023776 | 0.023776 |
| isolation | 0 | 1 | 1 |
| view_count | 32,468 | 10 | 10 |
| view_frac | 32,468 | 0.25 | 0.25 |
| cov_sum | 2,531,534 | 25.854 | 13.661 |
| cov_max | 2,531,534 | 4.1069 | 1.9594 |
| radius_max_px | 2,531,532 | 9.6166 | 5.0195 |
| contrib_ratio | 2,531,532 | 1.2594 | 1.2011 |
| dist_to_reference | 0 | 0.17103 | 0.17103 |
| unsupported | 0 | 0 | 0 |

unseen: 10,397 -> 9,692

seen by < 3 views: 197,473 -> 195,210

L2 label identical: True

L2 scope (in crop and seen): 516,491 -> 516,497; membership changed for 6

## Every AUC table

Within-depth AUC unless the file only has one AUC column. 'Crosses 0.5' counts cells that change side.

| file | cells | max abs change | cell with max change | crosses 0.5 |
|---|---|---|---|---|
| protocol_v1/truck_auc.csv | 8 | 0.0172 | truck / contrib_ratio / high auc_within_depth: 0.3970 -> 0.4142 | 0 |
| paper_v1/truck_auc.csv | 35 | 0.0457 | truck / L2_wire_excluded / contrib_ratio / ours / high auc_within_depth: 0.2950 -> 0.3408 | 0 |
| paper_v1/truck_sens_auc.csv | 219 | 0.0586 | truck / L2_wire_excluded_threshold / 0.5 / contrib_ratio auc_within_depth: 0.4595 -> 0.5181 | 4 |
| paper_v1/truck_sens_evidence_views.csv | 24 | 0.0457 | truck / L2_wire_excluded / 40 / contrib_ratio auc_within_depth: 0.2950 -> 0.3408 | 0 |
| protocol_v2/truck_auc_link0p5.csv | 21 | 0.0006 | truck / L2_wire_excluded / detachment / high auc_within_depth: 0.6335 -> 0.6341 | 0 |
| protocol_v2/truck_auc_link1.csv | 21 | 0.0004 | truck / L1 / view_frac / low auc_within_depth: 0.6900 -> 0.6904 | 0 |
| protocol_v2/truck_auc_link2.csv | 21 | 0.0004 | truck / L1 / view_frac / low auc_within_depth: 0.6900 -> 0.6904 | 0 |
| protocol_v2_1_dev/truck_A_overlap_auc.csv | 18 | 0.0004 | A_overlap / L1 / view_frac / low auc_within_depth: 0.6900 -> 0.6904 | 0 |
| protocol_v2_1_dev/truck_B_all_auc.csv | 18 | 0.0006 | B_all / L2_wire_excluded / n_members / low auc_within_depth: 0.6143 -> 0.6137 | 0 |
| protocol_v2_1_dev/truck_B_overlap_colour_auc.csv | 18 | 0.0005 | B_overlap_colour / L2_wire_excluded / union_angular_spread / low auc_within_depth: 0.6700 -> 0.6705 | 0 |
| protocol_v2_1_dev/truck_B_overlap_visibility_auc.csv | 18 | 0.0004 | B_overlap_visibility / L2_wire_excluded / union_view_frac / low auc_within_depth: 0.6835 -> 0.6839 | 0 |

Cells that change side:

- paper_v1/truck_sens_auc.csv: truck / L1_threshold / 40.0 / opacity: 0.4997 -> 0.5245
- paper_v1/truck_sens_auc.csv: truck / L1_threshold / 40.0 / splataudit_confidence: 0.5044 -> 0.4857
- paper_v1/truck_sens_auc.csv: truck / L2_wire_excluded_threshold / 0.5 / contrib_ratio: 0.4595 -> 0.5181
- paper_v1/truck_sens_auc.csv: truck / L2_wire_excluded_depth_strata / 3 / splataudit_confidence: 0.5001 -> 0.4994

## Main benchmark (paper_v1), every signal and label

| label | signal | N old -> new | within-depth old | within-depth new | change |
|---|---|---|---|---|---|
| L1 | view_frac | 2,530,829 -> 2,531,534 | 0.6900 | 0.6904 | +0.0004 |
| L1 | isolation | 2,530,829 -> 2,531,534 | 0.6203 | 0.6201 | -0.0002 |
| L1 | contrib_ratio | 2,530,829 -> 2,531,534 | 0.3970 | 0.4142 | +0.0172 |
| L1 | anisotropy | 2,530,829 -> 2,531,534 | 0.4874 | 0.4871 | -0.0003 |
| L1 | max_parallax_deg | 2,530,829 -> 2,531,534 | 0.7041 | 0.7045 | +0.0004 |
| L1 | opacity | 2,530,829 -> 2,531,534 | 0.5178 | 0.5178 | +0.0001 |
| L1 | volume | 2,530,829 -> 2,531,534 | 0.5594 | 0.5594 | +0.0001 |
| L1 | scale_max | 2,530,829 -> 2,531,534 | 0.5812 | 0.5809 | -0.0003 |
| L1 | splataudit_confidence | 2,530,829 -> 2,531,534 | 0.5151 | 0.5149 | -0.0002 |
| L1 | refine_view_weight | 2,530,829 -> 2,531,534 | 0.5349 | 0.5350 | +0.0001 |
| L1 | tidi_isolation_k16 | 2,530,829 -> 2,531,534 | 0.6371 | 0.6370 | -0.0002 |
| L1 | mean_depth | 2,530,829 -> 2,531,534 | nan | nan | +nan |
| L2_raw | view_frac | 516,491 -> 516,497 | 0.7104 | 0.7106 | +0.0001 |
| L2_raw | isolation | 516,491 -> 516,497 | 0.7801 | 0.7799 | -0.0002 |
| L2_raw | contrib_ratio | 516,491 -> 516,497 | 0.2909 | 0.3351 | +0.0443 |
| L2_raw | anisotropy | 516,491 -> 516,497 | 0.4478 | 0.4478 | -0.0000 |
| L2_raw | max_parallax_deg | 516,491 -> 516,497 | 0.7080 | 0.7081 | +0.0000 |
| L2_raw | opacity | 516,491 -> 516,497 | 0.6145 | 0.6150 | +0.0004 |
| L2_raw | volume | 516,491 -> 516,497 | 0.7195 | 0.7195 | -0.0000 |
| L2_raw | scale_max | 516,491 -> 516,497 | 0.7329 | 0.7326 | -0.0003 |
| L2_raw | splataudit_confidence | 516,491 -> 516,497 | 0.4852 | 0.4850 | -0.0002 |
| L2_raw | refine_view_weight | 516,491 -> 516,497 | 0.6557 | 0.6561 | +0.0004 |
| L2_raw | tidi_isolation_k16 | 516,491 -> 516,497 | 0.7992 | 0.7989 | -0.0003 |
| L2_raw | mean_depth | 516,491 -> 516,497 | nan | nan | +nan |
| L2_raw | dist_to_reference | 516,491 -> 516,497 | 0.9463 | 0.9463 | -0.0000 |
| L2_wire_excluded | view_frac | 514,388 -> 514,394 | 0.7050 | 0.7052 | +0.0002 |
| L2_wire_excluded | isolation | 514,388 -> 514,394 | 0.8345 | 0.8345 | -0.0001 |
| L2_wire_excluded | contrib_ratio | 514,388 -> 514,394 | 0.2950 | 0.3408 | +0.0457 |
| L2_wire_excluded | anisotropy | 514,388 -> 514,394 | 0.4346 | 0.4345 | -0.0001 |
| L2_wire_excluded | max_parallax_deg | 514,388 -> 514,394 | 0.7058 | 0.7058 | +0.0000 |
| L2_wire_excluded | opacity | 514,388 -> 514,394 | 0.6178 | 0.6182 | +0.0004 |
| L2_wire_excluded | volume | 514,388 -> 514,394 | 0.7604 | 0.7604 | +0.0000 |
| L2_wire_excluded | scale_max | 514,388 -> 514,394 | 0.7627 | 0.7624 | -0.0003 |
| L2_wire_excluded | splataudit_confidence | 514,388 -> 514,394 | 0.4927 | 0.4922 | -0.0005 |
| L2_wire_excluded | refine_view_weight | 514,388 -> 514,394 | 0.6608 | 0.6611 | +0.0004 |
| L2_wire_excluded | tidi_isolation_k16 | 514,388 -> 514,394 | 0.8521 | 0.8518 | -0.0002 |
| L2_wire_excluded | mean_depth | 514,388 -> 514,394 | nan | nan | +nan |
| L2_wire_excluded | dist_to_reference | 514,388 -> 514,394 | 0.9655 | 0.9655 | -0.0000 |

## Paired comparisons: verdicts that change

0 of 330 comparisons change verdict.


## T5, T6, T7 tables

T5: identical
T6: changed

```
old
   scene     feature     unit  median_supported  median_unsupported     shift     ci_lo     ci_hi  n_unsupported  n_supported
0  truck      volume  decades         -8.075538           -7.347564  0.727973  0.721335  0.734168        1068450      1462379
1  truck   scale_max  decades         -1.650402           -1.441296  0.209106  0.207986  0.210340        1068450      1462379
2  truck  anisotropy  decades          1.857505            1.847063 -0.010442 -0.013894 -0.007220        1068450      1462379
3  truck   planarity      raw          0.134632            0.101903 -0.032730 -0.033490 -0.031901        1068450      1462379
new
   scene     feature     unit  median_supported  median_unsupported     shift     ci_lo     ci_hi  n_unsupported  n_supported
0  truck      volume  decades         -8.075538           -7.347206  0.728332  0.721736  0.734408        1069154      1462380
1  truck   scale_max  decades         -1.650402           -1.441460  0.208942  0.207846  0.210128        1069154      1462380
2  truck  anisotropy  decades          1.857503            1.846432 -0.011071 -0.014441 -0.007961        1069154      1462380
3  truck   planarity      raw          0.134632            0.102026 -0.032606 -0.033385 -0.031810        1069154      1462380
```

T7: changed

```
old
   scene        N  few_views_threshold   n_few   pct_few  n_unseen  spread_p10  spread_p25  spread_p50  spread_p75  spread_p90  parallax_p10  parallax_p25  parallax_p50  parallax_p75  parallax_p90   n_many  n_many_narrow
0  truck  2541226                    3  197473  7.770777     10397    0.000496    0.001421    0.005298    0.051387      0.6633      5.723684     10.038226     19.840246     87.568203    166.902533  1317986           1642
new
   scene        N  few_views_threshold   n_few   pct_few  n_unseen  spread_p10  spread_p25  spread_p50  spread_p75  spread_p90  parallax_p10  parallax_p25  parallax_p50  parallax_p75  parallax_p90   n_many  n_many_narrow
0  truck  2541226                    3  195210  7.681725      9692    0.000498    0.001424    0.005302    0.051354    0.663261      5.724985     10.044661     19.842056     86.700909     166.89342  1320267           1642
```

