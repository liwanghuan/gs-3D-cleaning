# Cleaning agent — design draft v0.2

Status: DRAFT v0.2 2026-12-06 (v0.1 2026-12-02; v0.2 adds repair and the rendering feasibility estimate). For discussion with the researcher, then the professor. Nothing here is built yet.

## 1. What the agent is for
The agent takes a trained 3DGS scene and returns **per-Gaussian labels with evidence**: artefact class, how sure, and why. It never deletes or edits anything on its own. Repair (removal or soft edits, §2 [7]) runs only on reviewed units and needs confirmation.

The design follows directly from protocol v1 and v2 (`out/reports/milestone_T1_T8.md`, `out/reports/V2_clusters.md`):

| Finding | Consequence for the agent |
|---|---|
| Only `view_frac` and `isolation` separate stably and independently, and only moderately (within-depth AUC 0.59–0.85). | They can **rank** candidates, not decide them. |
| Cluster-level re-scoring added no independent signal (v2, v2.1). | **Score per Gaussian, review per cluster.** The cluster is the unit of inspection, not of scoring. |
| Human calls on adjacent frames flipped 4 of 4 times on wide views. | Every review uses **wide-baseline views**. |
| Colour consistency fails without occlusion handling. | No colour evidence until occlusion is decided. |
| Wires and needles share a geometric signature (T5: 36–79 % ambiguous). | Thin structures are **always handed to a reviewer**, never auto-labelled. |
| L1 is high-precision / low-recall and tracks camera distance. | L1 is **evidence to show**, never ground truth. |

## 2. Pipeline

```
 trained .ply + COLMAP cameras + training photos
        │
 [0] Ingest & sanity      activations, frame check, view selection          (T1/T2 code)
        │
 [1] Evidence             per-Gaussian view_frac, isolation, + descriptive   (T1, extra_signals)
        │
 [2] Triage               rank within depth strata → suspicious set          (NEW, rule pre-registered)
        │
 [3] Package              group the suspicious set into review units         (v2 clustering, on the subset only)
        │
 [4] Present              wide-baseline overlays + evidence card per unit    (cluster_review code)
        │
 [5] Review               human now; VLM if approved                         (NEW)
        │
 [6] Label & log          per-Gaussian labels, reviewer, evidence pointer    (NEW)
        │
 [7] Repair (on request)  per-class edits of reviewed units → new .ply       (NEW, §2a)
        │
 [8] Verify repair        held-out views before / after                     (NEW, gated: rendering)
        │
 [9] Export               labelled .ply, repaired .ply, repair log; original untouched
```

### [0] Ingest & sanity
Reuse T1 and T2: sigmoid / exp / quaternion activations, the T2 checks including the frame check, training-resolution cameras, and the eval hold-out kept aside. **The agent stops if a check fails.** That is the AGENTS.md rule, applied automatically.

### [1] Evidence
Per Gaussian, compute `view_frac` and `isolation` (the two stable signals), plus descriptive columns for the evidence card (opacity, scale, anisotropy, depth, distance to COLMAP point). These are the same code and constants as protocol v1, so every agent run is comparable with the measured results.

### [2] Triage: from 2.5 M Gaussians to a reviewable set
Both signals are depth-confounded, so suspicion is ranked **within depth strata** (10 equal-count bins, as protocol v1). The proposed rule, still to be pre-registered:

- A Gaussian is **suspicious** if it is in the top X % of `isolation` **or** the bottom X % of `view_frac` within its depth stratum.
- X is a budget fixed in the config before a run (for example 1 %), not tuned to any label.
- Seen-by-no-view Gaussians form their own group: "no evidence at all".

No learned weighting and no trained classifier (AGENTS.md §0).

### [3] Package: review units
Only the suspicious set is clustered, using the v2 kNN + radius code with the radius in spacing units. This avoids v2's failure (one global radius over the whole scene), because the units only need to group nearby suspects for viewing.
- Units are ordered by size × mean suspicion.
- Units below a minimum size go to a "scattered" bin, reviewed by sample, not one by one.

### [4] Present: what a reviewer sees
Per unit, reusing `src/cluster_review.py`:
- three training views chosen by `max_angle` (largest smallest pairwise angle, ≥ 50 % of the unit in frame);
- for each view, a full image, an unmarked zoom and a marked zoom;
- an **evidence card**: N, extent, linearity (descriptive), median view_frac / isolation and their within-depth percentiles, L1 share, depth, and the views' angular spread.
- If the unit is visible only within a narrow cone (no wide views exist), the card says so. Such units cannot be judged reliably; this is what happened to 864 of the 1,495 reviewed Gaussians on truck.

### [5] Review
| Reviewer | Status | Role |
|---|---|---|
| Human (researcher) | available | Decides every unit in mode A; decides escalations in modes B/C. |
| VLM (vision-language model) | **gated**, professor decision | Gives a first judgement on each unit from the same package, with a short reason. Never decides wires or needles. |

Answer categories, the same for both reviewers: `floater` · `needle` · `dilation` · `real thin structure` · `real object/surface` · `cannot tell (narrow views)` · `cannot tell (other)`.

Every answer is recorded verbatim with reviewer, date and the views shown, as in the truck cluster review.

### [6] Label & log
The output table has one row per Gaussian:

| column | content |
|---|---|
| `gaussian_id` | Gaussian index |
| `unit_id` | review unit, or none |
| `label` | one of the answer categories, or `not reviewed` |
| `reviewer` | human / vlm / both |
| `confidence` | agree / disagree / single / narrow-views |
| `evidence` | pointer to the package |
| `run_config` | config path and commit |

Untouched Gaussians stay `not reviewed`. A label is a claim with evidence, not a deletion.

### [7] Repair — added in v0.2 (2026-12-06)
Labels say **where** to act; repair says **how**. Repair runs only on reviewed units, never directly on feature scores. With within-depth AUC 0.59–0.85, acting on scores alone would hit many real Gaussians.

**Three levels, from least to most invasive:**

| Level | Operation | Applies to | Needs | Main risk |
|---|---|---|---|---|
| **R1 Remove** | drop the unit's Gaussians from a copy of the .ply | `floater`; `needle` confirmed as artefact | CPU | a floater that fakes a highlight leaves the highlight missing in the training views it served |
| **R2 Soft edit** | change attributes, keep the Gaussian: scale opacity by a fixed factor; cap a needle's long axis at a fixed multiple of its middle axis; shrink an oversized blob's scales | `floater` (opacity); `needle` (axis cap); `dilation` (scale) | CPU | holes or seams where the edited Gaussian used to cover; nothing refills them without optimisation |
| **R3 Local refit** | after R1/R2, optimise only the Gaussians near the edited region for a few hundred steps on the training views, the rest frozen | all classes | a differentiable rasteriser (GPU, or Apple Metal, see §2b) and approval to train | the refit can recreate the same artefact; must be checked on held-out views |

**Fixed rules:**
- **Never edited:** `real thin structure`, `real object/surface`, `cannot tell`, and every unit not reviewed. Wires and needles are never separated by a geometric rule (AGENTS.md §2).
- **`dilation` stops at R2 at most.** It comes from views disagreeing about the surface (pose error); without a refit, shrinking cannot resolve that.
- **Parameters fixed in the run config before any repair is verified:** the opacity factor, the needle axis cap, and the dilation shrink factor. One value each, never tuned on held-out results.
- **Every repair writes a log:** unit, class, level, Gaussians touched, before/after attributes. A repair can be undone exactly from the log.

### [8] Verify repair (gated: rendering)
The dataset already contains the right test: every 8th image is held out of training (cfg_args `eval=True`; truck 32 of 251 views).

- Render the held-out views before and after repair and compare with the photographs (PSNR, SSIM; LPIPS only if it can run on CPU).
- Also render the training views. A floater fitted to its training views should, once removed, make **training** views slightly worse and **held-out** views better. Measuring both directly tests the project's premise (§0 of AGENTS.md).
- **Renderer correctness check before any repair is scored:** the unmodified model must reproduce the published held-out PSNR of the reference implementation within a tolerance fixed in the config. If it does not, stop.
- Report per scene, per repair level, with N views. Regions are not cherry-picked: full images, all held-out views.

Until rendering is approved, a repair can only be reported as "what was changed" (counts per class and level), never as "the scene got better".

### [9] Export
- A labelled .ply with extra properties.
- Repaired .ply files, one per level run, each with its repair log.
- Every export lists counts per class and level and needs explicit confirmation.
- The original file is never modified.

## 2b. Can we render on this machine? (feasibility, 2026-12-06)
Measured with `src/render_cost_estimate.py` (`out/reports/render_cost_truck_stdout.txt`). **No image was rendered.** The script measures the two quantities a tile rasteriser's cost is made of, using the T1 projection code and a synthetic numpy benchmark:

| quantity (truck, 5 training views, 1957 × 1091 px) | value |
|---|---|
| Gaussians in frame per view | 697,443 – 1,141,256 |
| projection time per view (existing T1 code) | median 0.57 s |
| Gaussian–pixel pairs per view, 3σ ellipse area | median 5.15 × 10⁸ (≈ 240 per pixel) |
| Gaussian–pixel pairs per view, 3σ bounding square | median 3.24 × 10⁹ (≈ 1,500 per pixel) |
| numpy cost per pair (synthetic compositing, best of 5) | 14.2 ns |
| **naive product per view** | **0.1 – 0.8 min** |

What the product leaves out: tile binning, per-tile depth sort, per-pair gathers of Gaussian parameters, and padding of unequal per-pixel lists. Early termination (transmittance < 10⁻⁴) cuts work the other way. A realistic expectation is **a few × the naive figure: roughly 0.5–5 min per truck view on one core.** That puts all 32 held-out views of one model state in **hours, not days**. The larger Mip-NeRF 360 scenes have 2–2.4 × the Gaussians. This is an estimate; only a working renderer gives the real number.

**Options:**

| option | what | new dependency | also enables R3 refit | notes |
|---|---|---|---|---|
| **C1 numpy renderer in repo** | forward-only tile rasteriser reusing the T1 projection code | none | no | slow but transparent; must pass the published-PSNR check |
| **C2 OpenSplat on Apple Metal** | existing C++ 3DGS implementation with Metal (MPS) and CPU backends | yes (C++ build, Xcode Metal toolchain; AGPL-3.0) | yes (it is a trainer) | the CPU backend is reported as ~100 × slower than GPU |
| C3 other Apple-silicon ports | e.g. gsplat-mps, msplat | yes | possibly | not checked beyond their READMEs |

"No GPU" in AGENTS.md means no CUDA. This Mac's Metal GPU is not used yet, and C2 would use it. Both C1 and C2 need the professor's decision on rendering; C2 also needs a decision on the dependency and, for R3, on training.

Sources: [OpenSplat README](https://github.com/pierotofy/OpenSplat/blob/main/README.md) (CPU and Metal backends, CPU ~100 × slower); [OpenSplat adds Mac GPU acceleration](https://radiancefields.com/opensplat-adds-mac-gpu-acceleration); [gsplat-mps](https://github.com/iffyloop/gsplat-mps); [msplat](https://github.com/rayanht/msplat); [gsplat paper](https://arxiv.org/html/2409.06765v1) (pure-PyTorch reference implementation).

## 3. Operating modes

| Mode | Who decides | When to use |
|---|---|---|
| **A — Assist** (default) | The human decides every unit. The agent triages, packages and records. | Now. VLM not approved; evidence supports ranking only. |
| **B — Co-review** | The VLM judges every unit. The human sees disagreements, all thin structures, all narrow-view units, and a random sample of agreements. | After VLM approval and an agreement check against the existing human truck judgements. |
| **C — Audit** | The agent re-checks an already-cleaned scene and reports units that look like remaining artefacts or wrongly removed structure. | For comparing cleaning methods, later. |

There is no fully automatic mode. Under the current evidence, automatic deletion is not justified (milestone summary, last slide).

## 4. How the agent is evaluated (no new annotation)
- **Truck, against L2 (laser):**
  - Recall at budget: the share of L2-positive Gaussians that land in the reviewed units, at the pre-registered X.
  - Unit precision: the share of units judged `floater` whose members are mostly L2-positive.
  - Both reported raw and wire-excluded.
- **All scenes, against L1:** the same, with L1's failure modes restated.
- **Review effort:** units per scene, minutes per unit (logged), and the share of narrow-view units.
- **Human / VLM agreement (mode B only):** measured on the existing 12 truck clusters and on new units as they are reviewed. This is a check, not training data.

## 5. Implementation sketch
- **Tools** are the existing, tested scripts behind a thin interface: `extract`, `score`, `package`, `present`, `record`, `export`. Each reads and writes files and is reproducible from a config, as now.
- **Orchestrator:** a small Python driver for modes A and C. For mode B, an LLM agent (Claude, vision) that calls the same tools and the VLM review step.
- **Review UI:** a web page showing one unit at a time (images, evidence card, answer buttons) that stores answers in a shared table. This replaces the CSV sheets used on truck.
- **CPU only**, as now. Overlays are projections of centres onto the published training photos. This is not rendering, but it is listed for the professor together with the z-buffer question.

## 6. Decisions needed

| # | Decision | Owner | Proposal |
|---|---|---|---|
| 1 | Triage rule: "top X % isolation OR bottom X % view_frac within depth", and the budget X | researcher | 1 % each, fixed before the first run |
| 2 | Minimum unit size and the "scattered" bin sampling rate | researcher | 20 Gaussians (truck review value); review 50 scattered at random |
| 3 | Answer categories (§2 [5]) | researcher | as listed |
| 4 | VLM as reviewer (mode B) | professor | gated |
| 5 | z-buffer for occlusion-aware visibility (better "seen", unlocks colour evidence) | professor | gated |
| 6 | First scene for an end-to-end run | researcher | truck (has L2 and existing human judgements) |
| 7 | Rendering allowed **for verification only** (held-out and training views, before / after repair) | professor | gated; without it repairs are reported as changes, not improvements |
| 8 | Renderer: C1 numpy in repo, or C2 OpenSplat on Metal (new dependency, AGPL) | professor + researcher | C1 first: no dependency, transparent; C2 if R3 refit is wanted |
| 9 | R3 local refit (training on Metal) | professor | after 7 and 8 |
| 10 | Repair parameters: opacity factor, needle axis cap, dilation shrink | researcher | fixed before the first verified repair |
