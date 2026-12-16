# Cleaning agent — design draft v0.4

Status: DRAFT v0.4 2026-12-16 (v0.4 replaces patched OpenSplat by our own program on gsplat, §2c; v0.1 2026-12-02; v0.2 adds repair and the rendering feasibility estimate; v0.3 fixes the toolchain to C2 OpenSplat, splits R3 into local and full refit, adds the compute plan in §2c and the open-source plan in §7). For discussion with the researcher, then the professor. Built so far (2026-12-16): the render, evaluation and refit programs of §2c, tested on synthetic scenes on the CPU only. Nothing else is built.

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
 [7] Repair (on request)  R1/R2 edits on CPU; R3 refit with gsplat         (NEW, §2c)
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
| **R3a Local refit** | after R1/R2, optimise only the Gaussians within a fixed radius of the edited units for a fixed number of steps on the training views; all others frozen; no densification | all classes | our refit program on a CUDA GPU (§2c) and approval to train | the refit can recreate the same artefact; must be checked on held-out views |
| **R3b Full refit** | after R1/R2, resume from the repaired .ply and optimise **all** Gaussians for the same fixed number of steps; no densification | all classes | as R3a | can move real geometry far from the edits; it is the comparison that shows whether freezing matters |

R3a and R3b are always run on the same repaired .ply with the same steps, seeds and backend, so the only difference is what is allowed to move.

**Fixed rules:**
- **Never edited:** `real thin structure`, `real object/surface`, `cannot tell`, and every unit not reviewed. Wires and needles are never separated by a geometric rule (AGENTS.md §2).
- **`dilation` stops at R2 without a refit.** It comes from views disagreeing about the surface (pose error). R3 may reduce it, but a refit with the same poses can rebuild it; held-out views decide.
- **Parameters fixed in the run config before any repair is verified:** the opacity factor, the needle axis cap, the dilation shrink factor, and for R3 the refit radius (in spacing units), the step count and the seeds. One value each, never tuned on held-out results.
- **Every repair writes a log:** unit, class, level, Gaussians touched, before/after attributes. A repair can be undone exactly from the log.

### [8] Verify repair (gated: rendering)
The dataset already contains the right test: every 8th image is held out of training (cfg_args `eval=True`; truck 32 of 251 views).

- Render the held-out views before and after repair and compare with the photographs (PSNR, SSIM; LPIPS only if it can run on CPU).
- Also render the training views. A floater fitted to its training views should, once removed, make **training** views slightly worse and **held-out** views better. Measuring both directly tests the project's premise (§0 of AGENTS.md).
- **Renderer:** our evaluation program on gsplat (§2c, P3). Before / after comparisons always use the same gsplat version and backend.
- **Renderer correctness check before any repair is scored:** render the unmodified model on the held-out views and compare with the published held-out PSNR, within a tolerance fixed in the config. **Resolution (corrected 2026-12-16):** truck is rendered at 979 × 546 px, the size of the published photographs. `cameras.json` says 1957 × 1091 only because 3DGS writes the COLMAP camera size there; with `resolution=1` (cfg_args) it trains at the size of the photographs. That the authors trained on the same files as the published ones is inferred, not confirmed; this PSNR check will test it. If the check fails, stop.
- Report per scene, per repair level, with N views. Regions are not cherry-picked: full images, all held-out views.

Until rendering is approved, a repair can only be reported as "what was changed" (counts per class and level), never as "the scene got better".

### [9] Export
- A labelled .ply with extra properties.
- Repaired .ply files, one per level run, each with its repair log.
- Every export lists counts per class and level and needs explicit confirmation.
- The original file is never modified.

## 2b. Can we render on this machine? (feasibility, 2026-12-06)

> **Correction 2026-12-07.** The estimate below assumed 1957 × 1091 px. The held-out photos available locally are 979 × 546 px, about 4 × fewer pixels, so verification renders cost roughly a quarter of the figures below. The table is kept as measured.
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

**Decision 2026-12-07 (researcher): C2.** Superseded 2026-12-16 by our own program on gsplat, see §2c.

"No GPU" in AGENTS.md means no CUDA. This Mac's Metal GPU is not used yet, and C2 would use it. Both C1 and C2 need the professor's decision on rendering; C2 also needs a decision on the dependency and, for R3, on training.

Sources: [OpenSplat README](https://github.com/pierotofy/OpenSplat/blob/main/README.md) (CPU and Metal backends, CPU ~100 × slower); [OpenSplat adds Mac GPU acceleration](https://radiancefields.com/opensplat-adds-mac-gpu-acceleration); [gsplat-mps](https://github.com/iffyloop/gsplat-mps); [msplat](https://github.com/rayanht/msplat); [gsplat paper](https://arxiv.org/html/2409.06765v1) (pure-PyTorch reference implementation).

## 2c. Toolchain: our own program on the gsplat library (v0.4, 2026-12-16)
**Decision (researcher, 2026-12-16):** repair and verification are a small Python program of our own that calls **gsplat** for rasterisation and gradients. New dependencies approved by the researcher: **PyTorch** and **gsplat**. This replaces the OpenSplat plan of 2026-12-07, which is kept below as §2c-old.

**Why the change**

| | OpenSplat (old) | own program + gsplat (new) |
|---|---|---|
| Why it was attractive | runs on this Mac, and is renderer and trainer in one | refit was always going to run on a CUDA GPU in the cloud, where gsplat runs |
| What we have to do | switch off parts of somebody else's C++ training loop (patches P1–P4) | write only the loop we need, in Python, next to our other code |
| Recipe | densification differs from Inria's (multi-view scores, edge weighting, 5 M cap), so it needs its own calibration | its README states that its script reproduces the official results; we still check this ourselves (G3) |
| Licence | AGPL-3.0; patches must live in a separate fork | Apache-2.0 |

Two problems found while writing P1 also counted: OpenSplat's load/save round trip shifts positions and scales at float32 rounding level (B2 report), and a resumed run with a low step number silently drops to low SH degrees.

**What becomes of P1–P4.** The functions stay, but as ordinary code in our program instead of patches:

| function | how |
|---|---|
| **P1 Freeze** | only the free rows are given to the optimiser; frozen rows are constants in the render. On save, frozen rows are copied from the original file bytes, after a check that they did not move. "Frozen" = **bitwise identical in the saved .ply** (researcher, 2026-12-16). |
| **P2 No densification** | our loop has no clone, split, prune or opacity reset. The number and order of Gaussians cannot change. |
| **P3 Evaluation** | render a fixed list of cameras, write the images and per-image PSNR and SSIM. |
| **P4 Update every step** | our loop steps the optimiser every iteration, at full SH degree, with learning rates fixed in the config. |

**Status 2026-12-16: written, tested on the CPU with synthetic scenes; not yet run on a GPU or on a real scene.**

| file | content |
|---|---|
| `src/splat_io.py` | read and write .ply, freeze check (P1) |
| `src/render.py` | backends `gsplat` (GPU; never run so far) and `reference` (tests only, at most 50,000 Gaussians) |
| `src/views.py` | COLMAP cameras, photographs, hold-out split |
| `src/evaluate_views.py`, `src/image_metrics.py` | P3 |
| `src/refit.py` | P1, P2, P4; every setting must be given in the config, there are no defaults |
| `src/checks_repair.py`, `src/checks_render.py` | 14 and 18 checks, all pass (`out/reports/checks_*_stdout.txt`). The reference renderer agrees with OpenSplat's CPU image to within one grey level of 255 on 300 Gaussians, 2 views |

Environment: `.venv-torch` (Python 3.12, PyTorch 2.7.1, `requirements-torch.txt`), separate from the numpy environment.

**Metric definitions:** PSNR over all pixels and channels of one image, values in [0, 1]; SSIM with an 11 × 11 Gaussian window, σ = 1.5, zero padding, C1 = 0.01², C2 = 0.03², averaged over pixels and channels. These are the Inria definitions. The mean over images is reported with N and the per-image values.

**Where it runs**
- **Real scenes: NVIDIA GPU only.** gsplat needs CUDA. Its "PyTorch" reference function (`_rasterization`) also calls the CUDA backend, so it does not run on this Mac either (checked in its source, 2026-12-16).
- **This Mac: synthetic and very small scenes only**, through a slow reference renderer of our own in plain PyTorch, with the same conventions (EWA projection, 0.3 px² low-pass). It exists to test our code without a GPU and later to cross-check gsplat on the same small scenes. It is not used for any reported result.

**Checks before any repair is scored**
1. Synthetic tests: a one-Gaussian image computed by hand; frozen rows bitwise identical; the Gaussian count unchanged; a deliberately broken freeze is caught.
2. On the GPU: gsplat against our reference renderer on the same small scene.
3. On the GPU: the unmodified published model on the held-out views, against its published PSNR ([8]).

**Not settled yet**
- gsplat version to pin. The last release is v1.5.3 (2025-07-04); the main branch is newer and needs PyTorch ≥ 2.7. Decided at G0.
- Memory. The table in §2c-old uses OpenSplat's figure and does not carry over; gsplat is measured at G0.
- Refit learning rates, radius, steps and seeds (decision 11), fixed before the first R3 run.

**Reproducibility:** GPU training is not bitwise deterministic. Every R3 result is reported over several fixed seeds as mean and range, never as a single run. The gsplat and PyTorch versions and all configs are committed.

## 2c-old. SUPERSEDED 2026-12-16 — C2 plan: OpenSplat for verification and refit (v0.3, 2026-12-07)
> Replaced by §2c above and kept for the record. P1 was written and tested as an OpenSplat patch (12 / 12 tests, CPU only) in `~/Documents/opensplat/patches/`, outside this repository. It is kept as a fallback and is not used. P2–P4 were never written as patches.

The researcher chose C2 for the whole repair stage (R3a, R3b) and for verification ([8]). R1 and R2 stay numpy edits of the .ply on CPU.

**What OpenSplat already has** (read from its source, main branch, 2026-12-07):
- reads and writes the Inria .ply layout (`savePly` matches it; `loadPly` was checked only from a summary, so a round-trip test is the first task);
- `--resume <ply>` to continue from a trained model;
- COLMAP input; CUDA, HIP, Metal (MPS) and CPU backends; one Adam per parameter tensor.

**What it lacks, and the patches we need** (kept as small patch files against a pinned commit):

| patch | why |
|---|---|
| **P1 Freeze mask** | load a per-Gaussian mask; zero the gradients (and Adam updates) of frozen rows. Needed for R3a; OpenSplat has no freezing. **Definition of "frozen" (researcher, 2026-12-16): bitwise identical in the saved .ply.** Frozen rows are written back from the original file bytes, after a check that they did not move in memory during training. |
| **P2 No densification** | one switch that disables clone / split / prune, opacity reset and the final pruning at multiples of 3000 steps. Today these can only be partly switched off with options. |
| **P3 Evaluation mode** | render a given list of cameras from a .ply without training, write the images and per-image PSNR / SSIM. Today it evaluates one random held-out image, once. |
| **P4 Constant optimiser cadence** | after the densification phase OpenSplat updates parameters only every 32 or 64 steps; a short refit needs an update every step. |

Each patch gets a synthetic test before use (as `checks_v2.py`): a frozen row must not move; a model with densification off must keep its Gaussian count; the evaluation mode must reproduce the image of a one-Gaussian scene computed by hand.

**Memory and where each step runs** (`src/c2_memory_estimate.py`, arithmetic from the OpenSplat README figure of ~2,000 bytes per Gaussian during training; not measured):

| scene | Gaussians | training (README figure) |
|---|---|---|
| room | 1,593,376 | 3.19 GB |
| truck | 2,541,226 | 5.08 GB |
| playroom | 2,546,116 | 5.09 GB |
| garden | 5,834,784 | 11.67 GB |
| bicycle | 6,131,954 | 12.26 GB |

- **R3a, R3b, and any retraining: CUDA GPU on Google Cloud** (one NVIDIA L4, 24 GB). This Mac (Apple M3, 8 GB shared with the CPU) cannot hold truck training. R3a still keeps Adam state for all rows in OpenSplat, so it needs about the full training memory. A research-credit application was submitted on 2026-12-07; no GPU work starts before the credits are active.
- **Verification renders (P3):** on the same cloud build as the repair they check, so before and after use one backend. Running P3 on the Mac (Metal) is optional and only for development.
- **Calibration run B0:** before any repair, train OpenSplat from scratch on the same training split (unmodified recipe) and score it on the held-out views. This tells us whether OpenSplat-trained and Inria-trained models are comparable, and gives the noise level between seeds.

**Reproducibility:** GPU training is not bitwise deterministic (atomic adds in the backward pass). Every R3 result is reported over several fixed seeds as mean and range, never as a single run. Pinned OpenSplat commit, patch files, build flags and configs are committed.

**License:** OpenSplat is AGPL-3.0. Our patches to it are AGPL as well and are kept separate from this repository's own code, which only calls the binary. To be confirmed with the professor before any public release.

**Open risks:** `--resume` sets the starting step from `loadPly`, so learning-rate schedules may start mid-way. P4 and a fixed learning rate per tensor in the refit config avoid that. The Metal and CUDA backends may differ numerically, so we never mix backends within one comparison.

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
| 8 | Renderer and trainer | researcher (2026-12-16) | **decided: our own program on gsplat** (Apache-2.0) and PyTorch (§2c). Replaces the 2026-12-07 decision for patched OpenSplat; the AGPL question no longer arises |
| 9 | R3a / R3b refit and B0 retraining on a cloud GPU (changes AGENTS.md §1.5, to be logged) | professor | gated; needs the research credits |
| 10 | Repair parameters: opacity factor, needle axis cap, dilation shrink | researcher | fixed before the first verified repair |
| 11 | R3 settings: refit radius (spacing units), step count, seeds | researcher | fixed before the first R3 run |

## 7. Open-source release plan (v0.3, 2026-12-07)

**License:** MIT for this repository (researcher's decision, 2026-12-07; `LICENSE`). gsplat (Apache-2.0) is used as a library and is credited. No AGPL code is used since 2026-12-16 (§2c). Check NTU's software / IP rules with the professor before the first tagged release.

### 7.1 What the tool is, and is not
A tool to **audit and repair a trained 3DGS scene**: per-Gaussian evidence → triage → review units → labels → graded, reversible repair → verification on held-out views. It is not a one-click cleaner. The measured signals can rank candidates, not decide them, and the tool says so in its output.

### 7.2 Where the novelty is
Claims below are "to our knowledge". A systematic related-work search (3DGS pruning and compaction, floater removal, artefact taxonomies such as ArtifactWorld) has **not** been done yet and is required before any of them goes into a paper.

| # | Contribution | Why it is new or different | Evidence we already have |
|---|---|---|---|
| N1 | **Per-primitive, observation-only evidence.** Each Gaussian gets evidence computed from camera geometry alone (view coverage, isolation, footprint ratios), on CPU, without retraining or rendering. | Pruning methods usually score Gaussians by their contribution inside a renderer or training loop, to make the model smaller. We score them to **explain** them, so the evidence can be shown to a reviewer. | T1–T8; `view_frac` and `isolation` stable on 5 / 5 scenes (within-depth AUC 0.59–0.85). |
| N2 | **An honest measurement protocol for artefact signals.** AUC within depth strata (removes the camera-distance confound), a cross-scene stability rule, pre-registered configs, a per-Gaussian laser-scan reference (L2, truck), and full reporting of negative results. | Cleaning papers usually report image metrics after cleaning. We measure **how well each signal separates artefacts from real geometry**, and how much the reference label itself can be trusted (L1 vs laser: precision 97.57 %, recall 35.23 %). | protocol v1 / v2 reports; negatives: cluster-level features add no independent signal, colour consistency fails without occlusion handling. |
| N3 | **Sizing the needle / wire ambiguity.** The tool does not try to separate real thin structures from needle artefacts by geometry. It measures how large the ambiguous set is and always sends it to a reviewer. | Methods that delete by geometric thresholds remove real thin structures silently. We make the limit explicit and measured. | T5: 36–79 % of the top-2 % anisotropy set is ambiguous, depending on scene, with the band fixed in the config. |
| N4 | **Review design based on measured reviewer failure.** Score per Gaussian, review per cluster; every unit is shown from wide-baseline views, and units with no wide views are flagged as not judgeable. | Interactive editors show the scene from whatever view the user picks. We found adjacent-frame judgements flip, and design around it. | truck review: calls on adjacent frames flipped 4 of 4 times; 864 of 1,495 reviewed Gaussians were visible only within a narrow cone. |
| N5 | **Label first, then graded and reversible repair.** R1 remove, R2 soft edit, R3a local refit (rest frozen), R3b full refit; every edit logged and exactly undoable; real structure and unreviewed units never edited. | Most cleaning is a one-way deletion. Graded repair lets the effect of each level be measured separately; R3a vs R3b isolates whether freezing matters. | design only (§2 [7], §2c); not built. |
| N6 | **Verification that tests the premise.** Removing a floater should make **training** views slightly worse and **held-out** views better, because the floater was fitted to the training views. Measuring both directly tests why floaters exist. | Cleaning results are usually reported on one split, or visually. | design only (§2 [8]); needs rendering (gated) and the cloud GPU. |

What is **not** ours and must be credited: 3DGS itself, the reference rasteriser conventions we follow (EWA projection, 0.3 low-pass), gsplat, COLMAP, the ArtifactWorld taxonomy, and the public datasets.

### 7.3 Package layout
- `gscleaning/` (MIT, numpy, CPU only): a CLI with `extract`, `triage`, `package`, `review` (local web page), `repair` (R1 / R2), `verify` (calls the renderer), `export`. Input: a 3DGS `.ply` plus a COLMAP `sparse/0`.
- `experiments/`: the current research scripts (T1–T8, protocol v2), kept as the reproducible record behind every number in the reports.
- `tests/`: the synthetic checks from `checks.py` and `checks_v2.py` turned into unit tests.
- No separate fork: the render and refit code is part of this repository (changed 2026-12-16; was an OpenSplat fork).
- Outputs stay in common formats: labels as extra `.ply` properties, plus a removal mask other 3DGS editors can load.

### 7.4 Release milestones
| version | content | depends on |
|---|---|---|
| v0.1 | extract → triage → package → review → label on truck, mode A; R1 / R2 with repair log; no verification claims | decisions 1–3, 6, 10 |
| v0.2 | `verify` with our gsplat program (P3); B0 calibration; R1 / R2 verified on held-out views | decisions 7–9; research credits |
| v0.3 | R3a / R3b; results over 5 scenes and several seeds | v0.2 |
| paper | measurement + tool paper (for example a software journal or a workshop) | related-work search (§7.2) |

Data, features and models are never committed; examples download the public scenes.
