# A3 — Paper benchmark: our signals vs published geometric baselines — truck, room, playroom, garden, bicycle
Run: 2026-12-14 · config: `configs/paper_v1.yaml` (frozen 3dd48a4; changes log a8122ac) · code commit: a8122ac (+ `src/paper_tables.py`, uncommitted)

> **Corrected 2026-12-16.** All truck rows were recomputed at 979 × 546 px, the size of the published photographs; they had been computed at 1957 × 1091 px. The wire set is now pinned to the 2,103 Gaussians the researcher judged. No paired verdict changed (0 of 330). Old and new values, and the four sensitivity cells that changed side of 0.5: `out/reports/truck_resolution_rerun.md`. The other four scenes are unchanged.

## What I did
For every Gaussian seen by at least 1 of 40 evidence views, I scored 11 signals:
- **ours:** `view_frac`, `isolation`, `contrib_ratio`, `anisotropy`, `max_parallax_deg`;
- **simple:** `opacity`, `volume`, `scale_max`;
- **published:** SplatAudit confidence, REFINE view weight, TIDI-GS k=16 isolation. Vis4GS coverage is `view_frac`, as recorded in the config changes log.

Each signal gets a tie-aware AUC, pooled and within depth strata, against three labels:
- L1 (COLMAP distance > 20 × median spacing) on all 5 scenes;
- L2 (laser, τ = 0.289 m, official crop), raw and with the wire excluded, on truck only.

Confidence intervals are 95 %, from a spatial block bootstrap (cubes of 20 × spacing, 200 resamples, seed 0). The same resamples are used for every signal, so paired ΔAUC values are valid.

Every direction ("artefact if high/low") and every threshold was fixed in the config before any AUC was computed. Before any new number was produced, the protocol-v1 values of `view_frac` and `isolation` had to reproduce exactly. They did on all 5 scenes and on both L2 variants: within 1e-9 for L1 and to 4 decimals for L2.

All tables, with N, are in `out/reports/paper_v1/tables.md`.

## Numbers

### Within-depth AUC vs L1 (10 depth strata, ≥ 1,000 per class)

| scene | N | n_pos | view_frac | isolation | TIDI k16 | SplatAudit | REFINE | contrib_ratio |
|---|---|---|---|---|---|---|---|---|
| truck | 2,531,534 | 1,069,154 | 0.690 [0.679, 0.700] | 0.620 [0.606, 0.636] | 0.637 | 0.515 [0.505, 0.527] | 0.535 | 0.414 |
| room | 1,371,700 | 119,026 | 0.835 [0.818, 0.851] | 0.715 | 0.730 | 0.462 [0.450, 0.479] | 0.605 | 0.328 |
| playroom | 2,545,296 | 187,112 | 0.703 [0.666, 0.732] | 0.659 | 0.670 | 0.553 [0.539, 0.568] | 0.489 | 0.437 |
| garden | 5,701,909 | 529,539 | 0.845 [0.828, 0.856] | 0.639 | 0.674 | 0.461 [0.450, 0.480] | 0.517 | 0.271 |
| bicycle | 6,071,563 | 1,962,278 | 0.703 [0.690, 0.715] | 0.587 | 0.604 | 0.513 [0.509, 0.518] | 0.486 | 0.395 |

The CIs for every cell are in `tables.md`, Table 1.

### Stability rule: same side of 0.5 on all 5 scenes

| result | signals |
|---|---|
| Stable above 0.5 | `view_frac`, `isolation`, `tidi_isolation_k16`, `volume`, `scale_max` |
| Stable below 0.5 (the opposite of the frozen direction) | `contrib_ratio` |
| Not stable | `anisotropy` (0.391–0.613), `max_parallax_deg` (0.491–0.815), `opacity` (0.489–0.602), **SplatAudit (0.461–0.553)**, **REFINE (0.486–0.605)** |

### Paired comparisons, L1 within depth

A "consistently beats" B means that on all 5 scenes the ΔAUC CI excludes 0 in A's favour.

| pair | verdict |
|---|---|
| `view_frac` vs SplatAudit, REFINE, `opacity`, `volume` | `view_frac` consistently beats each |
| `isolation` vs SplatAudit, REFINE, `opacity` | `isolation` consistently beats each |
| TIDI k16 vs `isolation` (k = 8) | TIDI k16 consistently beats `isolation`: the same feature with a larger k |
| `view_frac` vs TIDI k16 | not consistent: CI includes 0 on playroom |
| `view_frac` vs `scale_max` | not consistent: `scale_max` wins on playroom |
| `contrib_ratio` vs every baseline | loses to every baseline on every scene |

### Truck vs L2 (laser), within depth (5 strata, ≥ 100 per class; one scene)

| signal | L2 raw (N = 516,497, n_pos = 4,991) | L2 wire-excluded (N = 514,394, n_pos = 2,888) |
|---|---|---|
| `view_frac` | 0.711 [0.644, 0.761] | 0.705 [0.638, 0.758] |
| `isolation` | 0.780 [0.748, 0.845] | 0.834 [0.790, 0.899] |
| TIDI k16 | 0.799 [0.764, 0.863] | 0.852 [0.806, 0.915] |
| `scale_max` | 0.733 [0.707, 0.774] | 0.762 [0.729, 0.802] |
| REFINE | 0.656 [0.629, 0.683] | 0.661 [0.632, 0.687] |
| SplatAudit | 0.485 [0.452, 0.530] | 0.492 [0.460, 0.533] |
| `contrib_ratio` | 0.335 [0.286, 0.390] | 0.341 [0.301, 0.407] |
| control `dist_to_reference` | 0.946 | 0.965 |

### Sensitivity (point estimates; the frozen value in bold)

- **L1 threshold {10, **20**, 40} × spacing and depth strata {5, **10**, 20}.** No stable signal changes side of 0.5 on any scene at any setting, and every unstable signal stays unstable (Table 4).
- **Isolation k {4, **8**, 16}.** The AUC rises monotonically with k on all 5 scenes. Example, garden: 0.612 → 0.639 → 0.674.
- **Truck L2 τ × {0.5, **1**, 2}.**
  - At 2 × τ the label shrinks to 4,041 positives raw (1,938 wire-excluded). `view_frac` then jumps to 0.967 and `max_parallax_deg` to 0.984, while `isolation` drops to 0.662 raw (0.751 wire-excluded).
  - At 0.5 × τ `contrib_ratio` is no longer inverted: 0.496 raw (n_pos 9,391) and 0.518 wire-excluded (n_pos 7,288). Its inversion against the laser therefore **depends on τ**. Before the correction these cells were 0.441 and 0.459.
  - So the ranking of `view_frac` against `isolation` on L2 **depends on τ**.
- **N3 ambiguous needle fraction** (top 2 % by anisotropy, near ≤ 1 ×, far > 20 × spacing):

  | scene | frozen value (n_amb / n_subset) | 27-cell grid range |
  |---|---|---|
  | truck | 36.3 % (18,470 / 50,825) | 9.9–75.6 % |
  | room | 78.8 % (25,105 / 31,868) | 45.2–93.6 % |
  | playroom | 66.7 % (33,958 / 50,923) | 35.4–92.1 % |
  | garden | 73.9 % (86,204 / 116,696) | 40.0–93.2 % |
  | bicycle | 56.7 % (69,497 / 122,640) | 21.2–85.8 % |

  - Which bound matters more differs by scene (corrected 2026-12-16; this line first said that the far bound dominates everywhere). In the top 2 % subset the far bound moves the mean share more on truck and playroom, the near bound on bicycle, garden and room. On truck, far = 10 × gives ~12 % and far = 40 × gives ~72 %, whatever the near bound.
  - The fraction is therefore a function of the band the config fixed, not a scene constant.

### Sensitivity: 40 vs all 219 training views (truck; scope and strata from the 40-view run)

Scope: 2,531,534 Gaussians seen by ≥ 1 of the 40 views; all of them are also seen with 219 views. Another 9,497 Gaussians are seen only with 219 views and stay outside the scope.

| label | signal | within depth, 40 views | within depth, 219 views | pooled, 40 views | pooled, 219 views |
|---|---|---|---|---|---|
| L1 | view_frac | 0.690 | 0.708 | 0.830 | 0.841 |
| L1 | max_parallax_deg | 0.705 | 0.709 | 0.860 | 0.863 |
| L1 | refine_view_weight | 0.535 | 0.526 | 0.658 | 0.639 |
| L1 | contrib_ratio | 0.414 | 0.422 | 0.232 | 0.240 |
| L2 raw | view_frac | 0.711 | 0.692 | 0.861 | 0.854 |
| L2 raw | max_parallax_deg | 0.708 | 0.709 | 0.874 | 0.874 |
| L2 raw | refine_view_weight | 0.656 | 0.647 | 0.659 | 0.645 |
| L2 raw | contrib_ratio | 0.335 | 0.338 | 0.167 | 0.170 |
| L2 wire-excl. | view_frac | 0.705 | 0.686 | 0.760 | 0.748 |
| L2 wire-excl. | max_parallax_deg | 0.706 | 0.707 | 0.781 | 0.783 |
| L2 wire-excl. | refine_view_weight | 0.661 | 0.653 | 0.676 | 0.668 |
| L2 wire-excl. | contrib_ratio | 0.341 | 0.345 | 0.259 | 0.265 |

- **Every change is at most 0.02, and no signal changes side of 0.5.**
- **No conclusion depends on using 40 instead of 219 views.**
  - `view_frac` moves +0.017 on L1 and −0.019 on L2 wire-excluded. Both changes lie inside the 40-view bootstrap CIs on L2; on L1 the 219-view value (0.708) is above the CI upper bound of 0.700.
  - `contrib_ratio` stays inverted.
  - REFINE stays near 0.5 on L1.
- These are point estimates; no CI was computed for the 219-view cell.

## What this does and does not show

**What it shows.**
- Under this protocol, two published geometry-only signals carry no stable information about either label:
  - SplatAudit confidence: within-depth AUC 0.461–0.553 on L1, and 0.485 / 0.492 on L2;
  - REFINE's view weight: 0.486–0.605.
- The view-coverage and neighbour-distance signals (`view_frac` = Vis4GS coverage, kNN isolation = TIDI-GS) are stable, and they beat SplatAudit and REFINE on every scene.

**What it does not show.**
- **SplatAudit is a fidelity question.** We re-implemented SplatAudit from its paper and its released code; that code was read but not run. It matches a brute-force transcription exactly. Even so, "SplatAudit does not separate" means "our re-implementation, on these labels". SplatAudit was designed to flag low-confidence regions for rendering audits, not to match a COLMAP or laser distance label.
- **REFINE is missing a factor.** The REFINE weight omits the λᵏ factors, as written in the config.
- **The "TIDI beats isolation" result is not a separate method winning.** It is the same feature with a larger k. The sensitivity grid shows the AUC rising with k on every scene, so k = 8 (fixed in protocol v1) was not the best value for this label. We do not re-tune k.
- **`contrib_ratio` is stable, but in the opposite direction to the one frozen.** The project's original premise ("the discriminator the whole project rests on", AGENTS.md T1) is not supported. This repeats the v1 finding with tighter CIs.

**Label failure modes, scene by scene.**
- **L1** is high-precision, low-recall weak supervision: precision 97.57 % and recall 35.23 % against the laser on the truck crop. COLMAP points are dense on texture and absent on blank surfaces. "Unsupported" therefore partly means "untextured" on:
  - truck: the white truck panels;
  - room and playroom: plain walls and ceilings;
  - garden and bicycle: sky-adjacent background.
  
  L1 and the 3DGS model also share their initialisation (T3).
- **L2** comes from one scene and only from the official crop. Surfaces the scanner missed count as unsupported.
  - The raw label includes a real overhead wire (2,103 Gaussians). This is why the wire-excluded variant exists.
  - The L2 ranking of `view_frac` against `isolation` reverses between τ and 2τ, so no L2 statement about that pair should be made without the τ.

**Flagged AUCs above 0.98, all single depth strata** (`tables.md`, last section). None shares an input with its label.
- **`view_frac` and `max_parallax_deg`** reach 0.989 / 0.995 in truck L2 stratum 5 (n_pos = 3,063, mostly the wire) and 0.993 / 0.995 in garden L1 stratum 3 (n_pos = 1,409).
  - Both were already flagged and inspected in v1 (`T4_floaters.md`; `protocol_v1/garden_suspicious_stratum3.txt`): positives there are seen by a median of 1 view.
  - The L1 label uses only COLMAP point positions, not view counts. COLMAP points come from the same photos, so poorly seen regions both lack points and have low `view_frac`: a shared cause, not a shared input.
- **TIDI k16** reaches 0.993 in truck L2 stratum 1, with only 219 positives.
- **`dist_to_reference`** is the control, and is expected to agree with the laser.

**Remaining confounds.**
- **No occlusion test.** View coverage still has no transmittance term (Rogge et al.'s critique applies).
- **Bootstrap scope.** The CIs cover spatial resampling within a scene, not scene-to-scene variation. Five scenes is a small sample for "consistently".

## What broke

- **The 0.98 flag fired** on 11 single-stratum values; see above. No script stopped.
- **One flagged AUC was new in this run:** TIDI k16 in truck L2 stratum 1 (n_pos = 219). It is noted here, not investigated further.
- **The `evidence_views` axis ran after the rest** (`src/paper_evidence_views.py`, commit 348a678). Scope and strata are held at the 40-view values; this was logged in the config before computation. The script recomputed the 40-view cell with its own code first: the stored signals were reproduced exactly (max_parallax |diff| = 0) and all three main-table AUC sets were reproduced. Run time: 17 min. Peak memory: 2.1 GB.
- **A config error was found and logged before any AUC was computed:** the draft said `view_frac` used the footprint centre; it already used the 3σ footprint. Details are in the changes log, a8122ac.
- **Order of runs.** The truck main-table run started a few minutes before the commit that holds the identical code. No output was read before the commit, as stated in the commit message.
