## Cluster structure (all Gaussians)

| scene × link | N | n_components | main_share | size_2 | size_3 | n_candidates | n_singletons | cand_gaussians |
|---|---|---|---|---|---|---|---|---|
| truck × 1 | 2,541,226 | 1,103,738 | 0.0339 | 63,150 | 21,546 | 1,103,737 | 900,162 | 2,455,170 |
| truck × 0.5 | 2,541,226 | 1,594,995 | 0.0015 | 3,562 | 2,667 | 1,594,994 | 1,380,949 | 2,537,433 |
| truck × 2 | 2,541,226 | 719,899 | 0.0827 | 180,954 | 29,258 | 719,898 | 548,756 | 2,330,961 |
| bicycle × 1 | 6,131,954 | 884,965 | 0.2467 | 120,151 | 25,832 | 884,964 | 577,362 | 4,619,467 |
| bicycle × 0.5 | 6,131,954 | 1,723,483 | 0.2128 | 5,612 | 5,108 | 1,723,482 | 1,262,729 | 4,826,934 |
| bicycle × 2 | 6,131,954 | 381,323 | 0.3030 | 108,455 | 87,684 | 381,322 | 228,596 | 4,273,691 |
| garden × 1 | 5,834,784 | 885,753 | 0.2088 | 319,247 | 36,003 | 885,752 | 629,877 | 4,616,350 |
| garden × 0.5 | 5,834,784 | 2,120,421 | 0.0611 | 60,152 | 45,192 | 2,120,420 | 1,668,214 | 5,478,288 |
| garden × 2 | 5,834,784 | 291,304 | 0.4895 | 173,934 | 145,549 | 291,303 | 187,014 | 2,978,375 |
| room × 1 | 1,593,376 | 411,099 | 0.0303 | 27,284 | 25,097 | 411,098 | 321,590 | 1,545,084 |
| room × 0.5 | 1,593,376 | 834,439 | 0.0034 | 2,989 | 2,597 | 834,438 | 699,232 | 1,587,991 |
| room × 2 | 1,593,376 | 152,724 | 0.2580 | 99,264 | 93,036 | 152,723 | 117,593 | 1,182,318 |
| playroom × 1 | 2,546,116 | 261,357 | 0.1994 | 346,427 | 191,831 | 261,356 | 210,886 | 2,038,355 |
| playroom × 0.5 | 2,546,116 | 785,160 | 0.0190 | 44,808 | 27,481 | 785,159 | 638,497 | 2,497,619 |
| playroom × 2 | 2,546,116 | 71,582 | 0.8689 | 41,144 | 34,779 | 71,581 | 59,928 | 333,711 |

## L1, link 1 × spacing — within-depth AUC

| scene | n_members | union_view_frac | union_max_parallax_deg | union_angular_spread | detachment | view_frac | isolation |
|---|---|---|---|---|---|---|---|
| truck | 0.605 | 0.694 | 0.706 | 0.689 | 0.620 | 0.690 | 0.620 |
| bicycle | 0.633 | 0.710 | 0.659 | 0.622 | 0.705 | 0.703 | 0.587 |
| garden | 0.722 | 0.849 | 0.821 | 0.775 | 0.847 | 0.845 | 0.639 |
| room | 0.727 | 0.864 | 0.793 | 0.781 | 0.755 | 0.835 | 0.715 |
| playroom | 0.759 | 0.765 | 0.595 | 0.501 | 0.789 | 0.703 | 0.659 |

## L1, link 1 × spacing — pooled AUC

| scene | n_members | union_view_frac | union_max_parallax_deg | union_angular_spread | detachment | view_frac | isolation |
|---|---|---|---|---|---|---|---|
| truck | 0.715 | 0.831 | 0.859 | 0.854 | 0.835 | 0.829 | 0.726 |
| bicycle | 0.752 | 0.823 | 0.795 | 0.787 | 0.755 | 0.818 | 0.699 |
| garden | 0.839 | 0.918 | 0.915 | 0.909 | 0.915 | 0.915 | 0.765 |
| room | 0.731 | 0.905 | 0.891 | 0.883 | 0.825 | 0.883 | 0.685 |
| playroom | 0.752 | 0.745 | 0.589 | 0.514 | 0.801 | 0.680 | 0.647 |

## L1, link 1 — stability and improvement test

| feature | min | max | scenes_above_0_5 | verdict | beats_both_baselines |
|---|---|---|---|---|---|
| n_members | 0.605 | 0.759 | 5/5 | stable, as hypothesised | 1/5 |
| union_view_frac | 0.694 | 0.864 | 5/5 | stable, as hypothesised | 5/5 |
| union_max_parallax_deg | 0.595 | 0.821 | 5/5 | stable, as hypothesised | 1/5 |
| union_angular_spread | 0.501 | 0.781 | 5/5 | stable, as hypothesised | 0/5 |
| detachment | 0.620 | 0.847 | 5/5 | stable, as hypothesised | 3/5 |
| view_frac | 0.690 | 0.845 | 5/5 | stable, as hypothesised | — |
| isolation | 0.587 | 0.715 | 5/5 | stable, as hypothesised | — |

## L2 (truck), link 1 × spacing — within-depth AUC

| label | n_members | union_view_frac | union_max_parallax_deg | union_angular_spread | detachment | view_frac | isolation |
|---|---|---|---|---|---|---|---|
| L2_raw | 0.865 | 0.832 | 0.701 | 0.788 | 0.677 | 0.710 | 0.780 |
| L2_wire_excluded | 0.876 | 0.828 | 0.699 | 0.786 | 0.709 | 0.705 | 0.835 |

## L2 (truck), link 1 × spacing — pooled AUC

| label | n_members | union_view_frac | union_max_parallax_deg | union_angular_spread | detachment | view_frac | isolation |
|---|---|---|---|---|---|---|---|
| L2_raw | 0.795 | 0.893 | 0.873 | 0.884 | 0.697 | 0.861 | 0.572 |
| L2_wire_excluded | 0.858 | 0.816 | 0.781 | 0.799 | 0.711 | 0.760 | 0.778 |

AUC > 0.98 flags at link 1: truck/L2_raw/union_view_frac, truck/L2_raw/union_max_parallax_deg, truck/L2_raw/union_angular_spread, truck/L2_raw/view_frac, truck/L2_wire_excluded/union_max_parallax_deg, truck/L2_wire_excluded/union_angular_spread, garden/L1/union_view_frac, garden/L1/union_max_parallax_deg, garden/L1/union_angular_spread, garden/L1/detachment, garden/L1/view_frac, playroom/L1/detachment

## L1, link 0.5 × spacing — within-depth AUC

| scene | n_members | union_view_frac | union_max_parallax_deg | union_angular_spread | detachment | view_frac | isolation |
|---|---|---|---|---|---|---|---|
| truck | 0.565 | 0.691 | 0.704 | 0.689 | 0.618 | 0.690 | 0.620 |
| bicycle | 0.584 | 0.705 | 0.638 | 0.608 | 0.686 | 0.703 | 0.587 |
| garden | 0.610 | 0.845 | 0.816 | 0.773 | 0.851 | 0.845 | 0.639 |
| room | 0.634 | 0.838 | 0.775 | 0.763 | 0.724 | 0.835 | 0.715 |
| playroom | 0.685 | 0.733 | 0.499 | 0.410 | 0.586 | 0.703 | 0.659 |

## L1, link 0.5 × spacing — pooled AUC

| scene | n_members | union_view_frac | union_max_parallax_deg | union_angular_spread | detachment | view_frac | isolation |
|---|---|---|---|---|---|---|---|
| truck | 0.635 | 0.830 | 0.860 | 0.855 | 0.836 | 0.829 | 0.726 |
| bicycle | 0.721 | 0.819 | 0.797 | 0.790 | 0.746 | 0.818 | 0.699 |
| garden | 0.716 | 0.916 | 0.914 | 0.910 | 0.914 | 0.915 | 0.765 |
| room | 0.616 | 0.886 | 0.883 | 0.877 | 0.799 | 0.883 | 0.685 |
| playroom | 0.673 | 0.697 | 0.508 | 0.482 | 0.591 | 0.680 | 0.647 |

## L1, link 0.5 — stability and improvement test

| feature | min | max | scenes_above_0_5 | verdict | beats_both_baselines |
|---|---|---|---|---|---|
| n_members | 0.565 | 0.685 | 5/5 | stable, as hypothesised | 0/5 |
| union_view_frac | 0.691 | 0.845 | 5/5 | stable, as hypothesised | 5/5 |
| union_max_parallax_deg | 0.499 | 0.816 | 4/5 | NOT stable | 1/5 |
| union_angular_spread | 0.410 | 0.773 | 4/5 | NOT stable | 0/5 |
| detachment | 0.586 | 0.851 | 5/5 | stable, as hypothesised | 1/5 |
| view_frac | 0.690 | 0.845 | 5/5 | stable, as hypothesised | — |
| isolation | 0.587 | 0.715 | 5/5 | stable, as hypothesised | — |

## L2 (truck), link 0.5 × spacing — within-depth AUC

| label | n_members | union_view_frac | union_max_parallax_deg | union_angular_spread | detachment | view_frac | isolation |
|---|---|---|---|---|---|---|---|
| L2_raw | 0.696 | 0.729 | 0.711 | 0.790 | 0.592 | 0.710 | 0.780 |
| L2_wire_excluded | 0.731 | 0.724 | 0.709 | 0.788 | 0.634 | 0.705 | 0.835 |

## L2 (truck), link 0.5 × spacing — pooled AUC

| label | n_members | union_view_frac | union_max_parallax_deg | union_angular_spread | detachment | view_frac | isolation |
|---|---|---|---|---|---|---|---|
| L2_raw | 0.545 | 0.865 | 0.874 | 0.878 | 0.608 | 0.861 | 0.572 |
| L2_wire_excluded | 0.691 | 0.767 | 0.782 | 0.790 | 0.677 | 0.760 | 0.778 |

AUC > 0.98 flags at link 0.5: truck/L2_raw/union_view_frac, truck/L2_raw/union_max_parallax_deg, truck/L2_raw/union_angular_spread, truck/L2_raw/view_frac, truck/L2_wire_excluded/union_max_parallax_deg, truck/L2_wire_excluded/union_angular_spread, garden/L1/union_view_frac, garden/L1/union_max_parallax_deg, garden/L1/union_angular_spread, garden/L1/detachment, garden/L1/view_frac

## L1, link 2 × spacing — within-depth AUC

| scene | n_members | union_view_frac | union_max_parallax_deg | union_angular_spread | detachment | view_frac | isolation |
|---|---|---|---|---|---|---|---|
| truck | 0.649 | 0.703 | 0.707 | 0.692 | 0.639 | 0.690 | 0.620 |
| bicycle | 0.713 | 0.732 | 0.678 | 0.650 | 0.699 | 0.703 | 0.587 |
| garden | 0.799 | 0.842 | 0.830 | 0.803 | 0.833 | 0.845 | 0.639 |
| room | 0.797 | 0.912 | 0.831 | 0.830 | 0.838 | 0.835 | 0.715 |
| playroom | 0.707 | 0.708 | 0.704 | 0.703 | 0.710 | 0.703 | 0.659 |

## L1, link 2 × spacing — pooled AUC

| scene | n_members | union_view_frac | union_max_parallax_deg | union_angular_spread | detachment | view_frac | isolation |
|---|---|---|---|---|---|---|---|
| truck | 0.775 | 0.834 | 0.858 | 0.853 | 0.837 | 0.829 | 0.726 |
| bicycle | 0.789 | 0.836 | 0.782 | 0.773 | 0.758 | 0.818 | 0.699 |
| garden | 0.919 | 0.939 | 0.931 | 0.923 | 0.927 | 0.915 | 0.765 |
| room | 0.814 | 0.941 | 0.898 | 0.886 | 0.853 | 0.883 | 0.685 |
| playroom | 0.690 | 0.691 | 0.686 | 0.685 | 0.697 | 0.680 | 0.647 |

## L1, link 2 — stability and improvement test

| feature | min | max | scenes_above_0_5 | verdict | beats_both_baselines |
|---|---|---|---|---|---|
| n_members | 0.649 | 0.799 | 5/5 | stable, as hypothesised | 2/5 |
| union_view_frac | 0.703 | 0.912 | 5/5 | stable, as hypothesised | 4/5 |
| union_max_parallax_deg | 0.678 | 0.831 | 5/5 | stable, as hypothesised | 2/5 |
| union_angular_spread | 0.650 | 0.830 | 5/5 | stable, as hypothesised | 1/5 |
| detachment | 0.639 | 0.838 | 5/5 | stable, as hypothesised | 2/5 |
| view_frac | 0.690 | 0.845 | 5/5 | stable, as hypothesised | — |
| isolation | 0.587 | 0.715 | 5/5 | stable, as hypothesised | — |

## L2 (truck), link 2 × spacing — within-depth AUC

| label | n_members | union_view_frac | union_max_parallax_deg | union_angular_spread | detachment | view_frac | isolation |
|---|---|---|---|---|---|---|---|
| L2_raw | 0.958 | 0.904 | 0.669 | 0.703 | 0.939 | 0.710 | 0.780 |
| L2_wire_excluded | 0.963 | 0.903 | 0.667 | 0.702 | 0.939 | 0.705 | 0.835 |

## L2 (truck), link 2 × spacing — pooled AUC

| label | n_members | union_view_frac | union_max_parallax_deg | union_angular_spread | detachment | view_frac | isolation |
|---|---|---|---|---|---|---|---|
| L2_raw | 0.946 | 0.949 | 0.872 | 0.889 | 0.930 | 0.861 | 0.572 |
| L2_wire_excluded | 0.960 | 0.911 | 0.778 | 0.807 | 0.938 | 0.760 | 0.778 |

AUC > 0.98 flags at link 2: truck/L2_raw/n_members, truck/L2_raw/union_view_frac, truck/L2_raw/union_max_parallax_deg, truck/L2_raw/union_angular_spread, truck/L2_raw/detachment, truck/L2_raw/view_frac, truck/L2_wire_excluded/n_members, truck/L2_wire_excluded/union_view_frac, truck/L2_wire_excluded/union_max_parallax_deg, truck/L2_wire_excluded/union_angular_spread, truck/L2_wire_excluded/detachment, bicycle/L1/union_view_frac, bicycle/L1/detachment, garden/L1/view_frac, room/L1/union_view_frac

## Where the label's positives sit (seen Gaussians in scope)

| scene × link / label | N_scope | n_pos | cand_share_of_scope | share_of_pos_in_cand | pos_rate_in_cand | pos_rate_in_main |
|---|---|---|---|---|---|---|
| truck × 1 / L1 | 2,530,829 | 1,068,450 | 0.9660 | 1.0000 | 0.4370 | 0.0000 |
| truck × 1 / L2_raw | 516,491 | 4,985 | 0.8334 | 1.0000 | 0.0116 | 0.0000 |
| truck × 1 / L2_wire_excluded | 514,388 | 2,882 | 0.8327 | 1.0000 | 0.0067 | 0.0000 |
| truck × 0.5 / L1 | 2,530,829 | 1,068,450 | 0.9985 | 1.0000 | 0.4228 | 0.0000 |
| truck × 0.5 / L2_raw | 516,491 | 4,985 | 0.9927 | 1.0000 | 0.0097 | 0.0000 |
| truck × 0.5 / L2_wire_excluded | 514,388 | 2,882 | 0.9926 | 1.0000 | 0.0056 | 0.0000 |
| truck × 2 / L1 | 2,530,829 | 1,068,450 | 0.9169 | 1.0000 | 0.4604 | 0.0000 |
| truck × 2 / L2_raw | 516,491 | 4,985 | 0.5929 | 1.0000 | 0.0163 | 0.0000 |
| truck × 2 / L2_wire_excluded | 514,388 | 2,882 | 0.5912 | 1.0000 | 0.0095 | 0.0000 |
| bicycle × 1 / L1 | 6,071,563 | 1,962,278 | 0.7509 | 1.0000 | 0.4304 | 0.0000 |
| bicycle × 0.5 / L1 | 6,071,563 | 1,962,278 | 0.7851 | 1.0000 | 0.4117 | 0.0000 |
| bicycle × 2 / L1 | 6,071,563 | 1,962,278 | 0.6939 | 0.9933 | 0.4626 | 0.0071 |
| garden × 1 / L1 | 5,701,909 | 529,539 | 0.7863 | 1.0000 | 0.1181 | 0.0000 |
| garden × 0.5 / L1 | 5,701,909 | 529,539 | 0.9375 | 1.0000 | 0.0991 | 0.0000 |
| garden × 2 / L1 | 5,701,909 | 529,539 | 0.4991 | 0.9912 | 0.1844 | 0.0016 |
| room × 1 / L1 | 1,371,700 | 119,026 | 0.9648 | 1.0000 | 0.0899 | 0.0000 |
| room × 0.5 / L1 | 1,371,700 | 119,026 | 0.9961 | 1.0000 | 0.0871 | 0.0000 |
| room × 2 / L1 | 1,371,700 | 119,026 | 0.7003 | 1.0000 | 0.1239 | 0.0000 |
| playroom × 1 / L1 | 2,545,296 | 187,112 | 0.8005 | 0.9475 | 0.0870 | 0.0193 |
| playroom × 0.5 / L1 | 2,545,296 | 187,112 | 0.9809 | 1.0000 | 0.0749 | 0.0000 |
| playroom × 2 / L1 | 2,545,296 | 187,112 | 0.1308 | 0.4797 | 0.2696 | 0.0440 |
