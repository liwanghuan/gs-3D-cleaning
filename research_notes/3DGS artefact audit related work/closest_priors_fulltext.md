# Closest prior work, read in full: Vis4GS, GaussFlaw, TIDI-GS, SplatAudit (+ REFINE, Rogge et al.)

Compiled 2026-12-07. This file supersedes the earlier notes in this folder that were written from abstracts or search summaries. Those notes are `pruning_importance_scores.md`, `thin_structures_needles.md`, `interactive_editing_refit.md` and `artefact_benchmarks_evaluation.md`.

**Reading status**

| Paper | What I read | How |
|---|---|---|
| Vis4GS (arXiv 2606.26985v2) | Full text | arXiv HTML, two passes, plus the abs page |
| GaussFlaw (arXiv 2611.02767v1) | Full main text | arXiv PDF extracted locally with macOS PDFKit, plus the HTML |
| TIDI-GS (arXiv 2601.09291v2) | Full text | arXiv HTML. The fetch tool paraphrased much of it, so formula wording is restated, not quoted |
| SplatAudit (KDD 2026 UC) | Full 8-page paper, including the reproducibility supplement | PDF extracted locally, plus the GitHub README |
| REFINE (arXiv 2606.09074v4) | Full HTML for the weight definition and evaluation | arXiv HTML. The supplement was not read |
| Rogge et al. (arXiv 2610.27108v1) | First ~100k of 188k characters of the HTML (method and evaluation), plus the abs page | Appendix not read |

**GaussFlaw supplement: not available.** The arXiv PDF ends at the references, with no appendix, and the HTML has no appendix section. Its "supplementary material" is referenced but not posted on arXiv. I found no project page or GitHub repository. So the per-class statistics and any per-class agreement figures were **not** read.

- Source: [arXiv HTML](https://arxiv.org/html/2611.02767)
- Source: [arXiv PDF](https://arxiv.org/pdf/2611.02767)

---

## Q1. Vis4GS: how are View Coverage, the needle score and the blur score defined, what does it need, and how is it evaluated?

### Takeaway

- **Scores.** Vis4GS's per-Gaussian View Coverage is essentially our `view_frac`: the fraction of training views whose frustum, in front of the camera, receives the projected footprint. Its needle and blur scores, however, are weighted sums of the **rendered-vs-training-image loss** inside each Gaussian's footprint, so they need rendering.
- **Dependencies.** The tool depends on training logs and genealogy records exported from a modified training framework, and runs on a GPU.
- **Evaluation.** It is evaluated only with a 13-person user study (SUS and Likert scores) and a case study. There is no ground truth, no AUC, and no quantitative accuracy for any score.

### Cited Findings

**Bibliographic**
- Kai-Yuan Lin, Aryabima Mandala Putra, Jui-Chi Lee and Shih-Hsuan Hung, National Tsing Hua University. arXiv 2606.26985: v1 25 Jun 2026, v2 17 Jul 2026. Comment: "Accepted to IEEE VIS 2026 Short Papers". — [arXiv abs](https://arxiv.org/abs/2606.26985)
- No code or project URL is given. — [arXiv abs](https://arxiv.org/abs/2606.26985)

**View Coverage**
- E_VC(g) = |Ṽ_g| / |V|. — [arXiv HTML](https://arxiv.org/html/2606.26985)
  - The footprint Ω_{g,v} is projected into each training view v ∈ V.
  - A visible training view is one in which "at least one pixel of Ωg,v lies inside the valid image region".
  - The checks are "basic visibility checks, such as being in front of the camera and within the view frustum". There is no occlusion test.
  - The paper does not say whether the footprint comes from the rasteriser or is computed analytically.
- The paper itself calls View Coverage "only a proxy for training-view support". — [arXiv HTML](https://arxiv.org/html/2606.26985)

**Blur score**
- Pixel loss: L(v) = (1−λ)·L1(v) + λ·L_edge(v), with λ = 0.2.
  - L1 is the "pixel-wise L1 error map between the rendered image and the training image".
  - L_edge compares Laplacian-filtered responses (Marr–Hildreth) of the same two images.
- Per-Gaussian, per-view loss: L′(g,v) = Σ_{p∈Ω_{g,v}} L(v)[p].
- Normalised coverage: ω(g,v) = |Ω_{g,v}| / max_{h∈G̃_v} |Ω_{h,v}|.
- Blur Artifact Score: E_B(g) = (1/|Ṽ_g|) Σ_{v∈Ṽ_g} ω(g,v)·L′(g,v).
- Source for all of the above: [arXiv HTML](https://arxiv.org/html/2606.26985)

**Needle score**
- q_k = σ_k² / Σ_ℓ σ_ℓ² and s(g) = (3 − exp(−Σ_k q_k log q_k)) / 2. This is an entropy-based shape term: s → 1 when one axis dominates and → 0 when the axes are similar.
- Needle-like Artifact Score: E_N(g) = (s(g)/|Ṽ_g|) Σ_{v∈Ṽ_g} L′(g,v).
- Source: [arXiv HTML](https://arxiv.org/html/2606.26985)

**What it needs**
- A logging module inside the 3DGS training framework records training progress, Gaussian properties, iteration states and densification events (clone, split, prune). The Gaussian Densification Tree is built from these "exported training records". — [arXiv HTML](https://arxiv.org/html/2606.26985)
- It renders in real time. Benchmarks ran on an AMD Ryzen 9950X, an NVIDIA 5070 GPU and 32 GB RAM. — [arXiv HTML](https://arxiv.org/html/2606.26985)
- Table 1:
  - Bicycle: 4.89M Gaussians, 30 FPS, 435 s load.
  - Bonsai: 1.06M, 80 FPS, 53 s.
  - Figurine (the authors' own scene): 1.07M, 85 FPS, 58 s.
  - Source: [arXiv HTML](https://arxiv.org/html/2606.26985)

**Interface**
- Four coordinated views:
  - (A) Interactive Gaussian Analysis View.
  - (B) Gaussian Densification Tree View.
  - (C) Log and Control Panel.
  - (D) Property Timeline View, which plots artifact scores, opacity and View Coverage over training.
- Selection modes are Single, Brush, Frame and Ray, implemented with framebuffer picking, screen-space selection and octree ray casting.
- Source: [arXiv HTML](https://arxiv.org/html/2606.26985)

**Evaluation**
- User study: 13 participants with prior 3DGS experience, sessions of about 30–40 minutes. — [arXiv HTML](https://arxiv.org/html/2606.26985)
  - Q1: find the root Gaussian of a selected floater.
  - Q2: explain a PSNR drop at iteration 9000.
  - Q3: free exploration.
- SUS: 74.38 ± 9.24 for Vis4GS versus 59.58 ± 18.06 for the original viewer. — [arXiv HTML](https://arxiv.org/html/2606.26985)
- Artifact-understanding Likert (1–5): 4.27 ± 0.79 versus 2.67 ± 1.86. — [arXiv HTML](https://arxiv.org/html/2606.26985)
- A qualitative case study traces a persistent floater to a weakly constrained ancestor Gaussian. — [arXiv HTML](https://arxiv.org/html/2606.26985)
- Not reported: ground truth, AUC, held-out-view metrics, or any quantitative accuracy of E_VC, E_B or E_N. — [arXiv HTML](https://arxiv.org/html/2606.26985)

**Stated limitations and scope**
- "Vis4GS currently focuses on diagnosis rather than correction". — [arXiv HTML](https://arxiv.org/html/2606.26985)
- Localised re-optimisation, pruning and re-splatting "remain manual". — [arXiv HTML](https://arxiv.org/html/2606.26985)
- The paper does not mention thin structures or wires. "Needle-like" refers only to highly anisotropic Gaussians. — [arXiv HTML](https://arxiv.org/html/2606.26985)

### Inferences

- **Run timing.** The tool appears to run post-hoc on exported records ("Tree construction dominates startup cost"). However, the records must be generated during training by an instrumented trainer, so it **cannot audit an arbitrary published .ply** such as the INRIA pre-trained models. Our N1 can.
- **Rendering.** E_B and E_N both require rendered images compared against training images, which means GPU rendering. Only E_VC is geometry-only.
- **The entropy shape term s(g).** It is a close relative of our `anisotropy`. Vis4GS multiplies it by photometric loss, whereas our pipeline keeps shape and evidence as separate features.
- **Overlap with N1.** E_VC overlaps directly with our `view_frac`, and both lack occlusion handling. Our pipeline is distinct in its camera-geometry-only set: no rendering, no training logs, CPU only. That set includes the EWA max/mean footprint ratio, kNN isolation and SfM distance, and Vis4GS computes none of these.
- **Overlap with N2.** None: Vis4GS has no quantitative validation of its scores.
- **Overlap with N3.** None.
- **Overlap with N5.** None: repair is explicitly left as future work.

### Gaps

- Whether Ω_{g,v} is the rasteriser's tile/radius footprint or an analytic ellipse is not stated in the paper.
- No code is available, so the implementation could not be checked.

---

## Q2. GaussFlaw: label-to-Gaussian mapping, repair multipliers, timing, evaluation, supplement

### Takeaway

- **What it is.** GaussFlaw is an image-space system: humans and a model annotate 2D regions on renders, and a learned RGB+depth network (GeoCritic) predicts those regions.
- **Mapping to Gaussians.** It is described in **one sentence, with no formulas or thresholds**.
- **Repair.** The multipliers are confirmed (opacity ×0.65, largest scale ×0.75, SH ×0.70, plus largest scale ×0.90 for anisotropic ghosting). They are applied **during training**, at 8K, 15K and 23K iterations of a 30K run, and training then continues.
- **Evaluation.** Pixel-saliency metrics against 2D masks, plus PSNR/SSIM/LPIPS/DISTS. There is no per-Gaussian evaluation and no geometric evaluation.
- **Supplement.** Not posted, so per-class statistics and per-class agreement were unobtainable.

### Cited Findings

**Bibliographic**
- Shaocheng Shen, Zihan Zheng, Kejin Li, Lu Liu, Xiaoyun Zhang, Qiang Hu and Wenjun Zhang (Shanghai Jiao Tong University). arXiv 2611.02767v1, 2 Nov 2026, preprint. — [arXiv PDF](https://arxiv.org/pdf/2611.02767)

**Taxonomy (eight classes in three groups)**
- Geometric and topological distortions:
  - Floater: "detached or foreground-like blobs".
  - Needle Stretch: "thin and elongated spike-like structures".
  - Structure Missing.
- Opacity and blending artifacts: Transparent Haze; Ghosting.
- Texture and photometric flaws: Over-smooth; High-frequency Blur; Specular Collapse.
- Source: [arXiv HTML](https://arxiv.org/html/2611.02767)

**Data sources**
- Three methods (vanilla 3DGS, FastGS, HAC++) on 26 scenes from five datasets.
- Images are rendered at six checkpoints starting at 5K, in 5K steps, giving 468 checkpoint models. Multiple novel views are sampled per scene.
- Source: [arXiv PDF](https://arxiv.org/pdf/2611.02767)

**Annotation**
- Four-stage human-in-the-loop pipeline: pre-annotation alignment, manual seed annotation, GeoCritic-v1 proposals with human correction, then "majority voting and cross-validation by experts". — [arXiv PDF](https://arxiv.org/pdf/2611.02767)
- Quality-control numbers:
  - 17,444 manually annotated seed regions.
  - 62,510 candidates proposed, of which 52,359 were retained.
  - Among the retained masks: boundaries refined for 92.9%, area changed by more than 10% for 39.99%, labels corrected for 15.3%.
  - 10,246 missed regions added.
  - "Expert cross-validation achieved over 95% annotation agreement."
  - Final dataset: 80,049 regions on 14,289 images, about 5.6 per image.
  - Source: [arXiv PDF](https://arxiv.org/pdf/2611.02767)
- The number of annotators and the agreement statistic (raw %, kappa or IoU) are not stated. — [arXiv PDF](https://arxiv.org/pdf/2611.02767)
- Only two per-class shares appear in the main text: High-frequency Blur 23.7% and Ghosting 23.2%. The text adds "with further statistics provided in the supplementary material". — [arXiv PDF](https://arxiv.org/pdf/2611.02767)

**Mapping labels to Gaussians (complete description in the paper)**
- Region selection extracts connected components from the predicted maps.
- "Region lifting then associates the selected regions with the underlying Gaussians by projecting the primitives into multiple probe views and aggregating their class-specific responses across views under visibility, depth-consistency, and surface-support constraints."
- No probe-view count, formula or threshold is given.
- Source: [arXiv PDF](https://arxiv.org/pdf/2611.02767)

**Pruning**
- Floater and needle-stretch regions are projected back, evidence is aggregated across views, and projected depths are compared with the rendered surfaces.
- Gaussians that "consistently appear as foreground outliers without sufficient surface support" are removed "under a conservative pruning budget". The budget is not quantified.
- Source: [arXiv PDF](https://arxiv.org/pdf/2611.02767)

**Repair multipliers (Implementation Details)**
- Opacity ×0.65 for transparent haze, ghosting and non-detached floaters.
- Largest scale dimension ×0.75 for needle stretching and ×0.90 for anisotropic ghosting.
- Higher-order SH ×0.70 for specular collapse.
- Positions and unrelated attributes are unchanged, and "the corresponding optimizer states are reset to preserve the corrections during subsequent training".
- Source: [arXiv PDF](https://arxiv.org/pdf/2611.02767)

**Densification**
- A short preliminary reconstruction yields seeds by triangulating depth-consistent observations.
- At most 12,000 seeds per scene are added, with a 0.35 scale multiplier and 0.15 opacity, to "augment the original initialization before re-optimization".
- Source: [arXiv PDF](https://arxiv.org/pdf/2611.02767)

**When it runs, and hardware**
- "The final reconstruction is optimized for 30K iterations, with GeoCritic invoked at iterations 8K, 15K, and 23K." — [arXiv PDF](https://arxiv.org/pdf/2611.02767)
- GeoCritic uses SigLIP 2 and Depth Anything 3 encoders with LoRA rank 16. It was trained for 60 epochs on 2× A100. — [arXiv PDF](https://arxiv.org/pdf/2611.02767)

**Diagnosis evaluation (2D)**
- Localisation metrics: CC, SIM, KLD, AUC-Judd and NSS against Gaussian-blurred human masks. Classification metrics: Acc@1, Acc@3, Macro-Recall and Macro-F1.
- Best results: AUC-J 0.9507, CC 0.7062, SIM 0.6201, KLD 1.0898, Acc@1 80.08%, Acc@3 97.60%.
- The RGB-only variant scores AUC-J 0.9493 and Acc@1 78.97%.
- Source: [arXiv PDF](https://arxiv.org/pdf/2611.02767)

**Repair evaluation**
- Mip-NeRF 360 and TandT, with 3DGS, Scaffold-GS and Octree-GS backbones. Metrics are PSNR, SSIM, LPIPS and DISTS on full renders, plus LPIPSc and DISTSc on diagnosed-region crops.
- Example, vanilla 3DGS on Mip-NeRF 360: PSNR 27.749 → 27.895 and LPIPSc 0.231 → 0.206.
- Source: [arXiv PDF](https://arxiv.org/pdf/2611.02767)
- Table 5 (per-operation, Mip-NeRF 360, vanilla 3DGS, crops), LPIPSc / DISTSc — [arXiv PDF](https://arxiv.org/pdf/2611.02767):

  | Operation | LPIPSc | DISTSc |
  |---|---|---|
  | Baseline | 0.231 | 0.148 |
  | Densification | 0.212 | 0.138 |
  | Correction | 0.225 | 0.144 |
  | Pruning | 0.229 | 0.146 |

- The paper does not say whether these renders are held-out test views. — [arXiv PDF](https://arxiv.org/pdf/2611.02767)
- There is no per-Gaussian evaluation, no evaluation against 3D geometry, no limitations section, and no discussion of needle versus real thin structures. — [arXiv PDF](https://arxiv.org/pdf/2611.02767)

### Inferences

- **"AUC" here is not a per-Gaussian AUC.** GaussFlaw's AUC-Judd is a saliency-map AUC over pixels against human 2D masks, not a per-Gaussian classifier AUC against a 3D label. It must not be cited as prior per-Gaussian AUC work.
- **The repair is not post-hoc.** Diagnosis feeds back into continued optimisation, and optimizer states are reset. Our R2 is applied to a frozen trained model with an undo log.
- **The repair is not human-gated.** Labels come from GeoCritic, a learned model.
- **The repair is not graded per Gaussian.** The multipliers are fixed per class, not scaled by evidence strength.
- **No reversibility and no refit-freezing comparison.** Neither appears in the paper.
- **Needle handling.** Every lifted Needle Stretch Gaussian has its largest scale multiplied by 0.75, with no wire or thin-structure exception discussed. This is the "geometry resolves it" stance that our N3 explicitly measures instead.
- **Overlap.**
  - N5 (R1/R2): partial; the most important overlap.
  - N1: none. GaussFlaw needs rendering plus a learned 2D model on GPU.
  - N2: none at the per-Gaussian level.
  - N3: none.

### Gaps

- **Supplement.** Per-class region counts, per-class agreement and the agreement statistic type (kappa/IoU/%) are in a supplement not posted on arXiv. I found no project page or repository. A search turned up only an aggregator page, [radiancefields.com](https://radiancefields.com/papers/gaussflaw-fine-grained-perceptual-diagnosis-for-3d-gaussian-splatting).
- **Undisclosed parameters.** The number of probe views, the mapping thresholds and the pruning budget are not disclosed.

---

## Q3. TIDI-GS: floater signals, thin-structure guard, thresholds, evaluation

### Takeaway

- **How it works.** TIDI-GS is a **training-time** cleanup, run every 400 steps after a 500-step warm-up, on a GPU with rendering.
- **Candidates.** A Gaussian becomes a floater candidate when it is low on all four of: a rendered-contribution visibility counter, a position-gradient EMA, a learnable importance and opacity. Isolated candidates (mean 16-NN distance) are removed.
- **Guards.** Candidates are exempted by appearance guards (SH energy, colour variance) or a thinness guard (min scale ≤ τ_s).
- **Thresholds.** They were picked by a sensitivity sweep on one scene (Room). The guard thresholds are not given numerically.
- **Evaluation.** Image metrics only. Thin-structure preservation and floater-detection accuracy are never measured.

### Cited Findings

The fetch tool paraphrased this paper, so formulas are restated rather than quoted.

**Bibliographic**
- Sooyeun Yang, Cheyul Im, Jee Won Lee and Jongseong Brad Choi (SUNY Korea / Stony Brook). arXiv 2601.09291v2, 19 Jan 2026. No venue stated. — [arXiv HTML](https://arxiv.org/html/2601.09291)

**Floater signals (§III-B, §IV-A, §IV-C, Alg. 1)**
- **Visibility counter v_i:** the number of training iterations in which g_i makes a non-trivial contribution to a rendered pixel. Candidate if v_i ≤ τ_vis.
  - §III-B says "training views", which is inconsistent with §IV-A.
- **Gradient EMA:** g_i^(t) = β·g_i^(t−1) + (1−β)·‖∇_{x_i}L‖₂, with β = 0.99. Candidate if the EMA is ≤ τ_grad.
- **Learnable importance:** ω_i, gated by σ(ω_i) ≤ τ_ω.
- **Opacity:** α_i ≤ τ_α.
- **Isolation:** the mean distance to the k = 16 nearest neighbours. Alg. 1 removes candidates with d_i ≥ τ_iso·extent.
- A composite pruning score combining isolation, opacity and importance is described only in words, with no formula.
- Source for all of the above: [arXiv HTML](https://arxiv.org/html/2601.09291)

**Detail guards (§IV-B)**
- A candidate is exempt if any of these holds:
  - Non-DC SH energy ‖f_rest‖₂ ≥ τ_H.
  - Local colour variance V_i ≥ τ_V.
  - Thinness: min(s_i) ≤ τ_s.
- An anisotropy ratio s_{i,3}/s_{i,1} is defined for flat structures but is not used in Alg. 1.
- The thresholds are "adaptive", set from non-candidate Gaussians, and no numbers are given for τ_H, τ_V, τ_s or τ_iso.
- Source: [arXiv HTML](https://arxiv.org/html/2601.09291)

**Thresholds (Table II, Room scene)**
- Chosen values: τ_vis = 2.0, τ_grad = 5e-4, τ_α = 0.04, τ_ω = 0.35.
- Sweep grids:
  - τ_vis ∈ {1, 2, 3}
  - τ_grad ∈ {1e-4, 5e-4, 1e-3}
  - τ_α ∈ {0.01, 0.04, 0.08}
  - τ_ω ∈ {0.2, 0.35, 0.5}
- Removal caps: 1.0% per cell and 0.2% per scene per cleanup.
- Source: [arXiv HTML](https://arxiv.org/html/2601.09291)

**Timing and hardware**
- 30K iterations, cleanup every 400 steps after 500. Depth priors from MiDaS-DPT and Depth Anything V2 are added by a curriculum. Runs on one RTX 4080. — [arXiv HTML](https://arxiv.org/html/2601.09291)

**Evaluation**
- Scenes: T&T Auditorium, Ballroom, Church and Museum, plus Mip-NeRF 360 Room.
- Metrics: PSNR, SSIM and LPIPS, with leakage, depth-stability and background-consistency measures defined around "validation viewpoints". The split is unspecified.
- Ablations: Table III.
- Thin-structure preservation is shown qualitatively only (Fig. 6). There is no floater-detection accuracy.
- Source: [arXiv HTML](https://arxiv.org/html/2601.09291)

**Internal inconsistencies noted on reading**
- Table III lacks the leakage and stability metrics that §V-E says it reports.
- Full-model LPIPS is 0.0100 in Table III but 0.016 in Tables I and II.
- In Table I, PSNR is ≤ 3DGS in all five scenes, although the text says the method exceeds 3DGS "in several cases".
- Source: [arXiv HTML](https://arxiv.org/html/2601.09291)

### Inferences

- **N1 overlap.** kNN isolation as a floater signal is prior art (TIDI-GS, k = 16). Its visibility counter is a rendered contribution count accumulated during training, not a post-hoc frustum fraction.
- **N3 overlap.** The thinness guard is exactly the kind of geometric "resolve the wire/needle ambiguity" heuristic that AGENTS.md §2 forbids claiming. TIDI-GS asserts the guard protects wires but never measures how many thin primitives are protected or wrongly removed. That supports N3's novelty: they resolve the ambiguity, while we measure it.
- **N2 contrast.** Thresholds were selected by a sweep on one scene and then reported on all scenes. That is the opposite of pre-registered configs, and a useful contrast for N2.
- **N5 overlap.** Partial only: removal happens inside training, not as label-gated, reversible repair.

### Gaps

- The values of τ_iso, τ_H, τ_V and τ_s, and the composite score formula, are not given.
- No code was found.

---

## Q4. SplatAudit: per-Gaussian confidence and evaluation

### Takeaway

- **What it is.** SplatAudit is the **closest prior work in framing** ("post-hoc, reference-free geometric audit of pretrained 3DGS scenes"). It computes a per-Gaussian confidence C_i = (1 − v̂_i)·R_i purely from the primitive field: surface variation over a 3σ support neighbourhood, times mutual (reciprocal) coverage.
- **Rendering and hardware.** The audit uses no cameras and no rendering. It does, however, need CUDA. Rendering is used for its Floater Artifact Score (FAS) and for evaluation.
- **Evaluation.** Pruning followed by 5K/10K-iteration refinement on 7 sparse 24-view Mip-NeRF 360 scenes. Measured by held-out PSNR/SSIM/LPIPS and by FAS, which is derived from its own confidence.
- **What it explicitly does not do.** It does "not connect this internal evidence to reference geometry or independently annotated artifacts".

### Cited Findings

**Bibliographic**
- Ian Wai Si (Tsinghua University) and Elaine Huang (Mission San Jose High School). KDD UC '26, August 2026, Jeju.
  - Source: [paper PDF](https://kdd2026.kdd.org/wp-content/uploads/2026/09/14-SplatAudit-Reference-Free-Geometric-Auditing-of-Floater-Artifacts-in-3D-Gaussian-Splatting.pdf)
  - Source: [GitHub](https://github.com/Gearoid522/SplatAudit)

**Support neighbourhood (Eq. 3)**
- N_i = { j ≠ i : (μ_i − μ_j)ᵀ Σ_j⁻¹ (μ_i − μ_j) < 9 }: the primitives whose 3σ ellipsoid contains μ_i.
- The relation is directed, and there is "no separately chosen k or spatial radius".
- Source: [paper PDF](https://kdd2026.kdd.org/wp-content/uploads/2026/09/14-SplatAudit-Reference-Free-Geometric-Auditing-of-Floater-Artifacts-in-3D-Gaussian-Splatting.pdf)

**Surface variation (Eqs. 4–6)**
- For |N_i| ≥ 4, L_i is the opacity-weighted covariance of the covering centres about their opacity-weighted centroid.
- s_i = λ_{i,3} / (λ_{i,1} + λ_{i,2} + λ_{i,3}) ∈ [0, 1/3].
- s_i is attributed to every covering j. Then v_j = (1/|I_j|) Σ_{i∈I_j} s_i and v̂_j = 3v_j ∈ [0, 1].
- Source: [paper PDF](https://kdd2026.kdd.org/wp-content/uploads/2026/09/14-SplatAudit-Reference-Free-Geometric-Auditing-of-Floater-Artifacts-in-3D-Gaussian-Splatting.pdf)

**Mutual coverage (Eq. 7)**
- d_i = |N_i| and m_i = |{ j ∈ N_i : i ∈ N_j }|.
- R_i = m_i / (d_i + 1) ∈ [0, 1).
- Source: [paper PDF](https://kdd2026.kdd.org/wp-content/uploads/2026/09/14-SplatAudit-Reference-Free-Geometric-Auditing-of-Floater-Artifacts-in-3D-Gaussian-Splatting.pdf)

**Confidence (Eq. 8)**
- C_i = (1 − v̂_i)·R_i. "A primitive without sufficient surface evidence receives zero confidence."
- Source: [paper PDF](https://kdd2026.kdd.org/wp-content/uploads/2026/09/14-SplatAudit-Reference-Free-Geometric-Auditing-of-Floater-Artifacts-in-3D-Gaussian-Splatting.pdf)

**Floater Artifact Score (Eqs. 9–10)**
- H(p) = Σ T_i(p)α_i(p)(1 − C_i) / Σ T_i(p)α_i(p). This composites 1 − C through the 3DGS rasteriser.
- FAS = (1/|M|) Σ_{p∈M} H(p) over the foreground domain M of the unpruned model. Pixels that lose all support after pruning get H = 1.
- Source: [paper PDF](https://kdd2026.kdd.org/wp-content/uploads/2026/09/14-SplatAudit-Reference-Free-Geometric-Auditing-of-Floater-Artifacts-in-3D-Gaussian-Splatting.pdf)

**Hybrid pruning score (Eqs. 11–12)**
- PointSplat importance P_i = λ·z(α_i) + (1−λ)·z(V_i), with λ = 0.3.
- H_prune = 2A_iG_i / (A_i + G_i), where A_i and G_i are percentile ranks.
- Source: [paper PDF](https://kdd2026.kdd.org/wp-content/uploads/2026/09/14-SplatAudit-Reference-Free-Geometric-Auditing-of-Floater-Artifacts-in-3D-Gaussian-Splatting.pdf)

**Setup**
- Seven Mip-NeRF 360 scenes. Every 8th camera is held out, and 24 evenly spaced cameras are used for training.
- One-pass retention of 20% or 10% of primitives, followed by 5,000 or 10,000 refinement iterations with densification disabled. Run on an RTX 4090.
- Source: [paper PDF](https://kdd2026.kdd.org/wp-content/uploads/2026/09/14-SplatAudit-Reference-Free-Geometric-Auditing-of-Floater-Artifacts-in-3D-Gaussian-Splatting.pdf)

**Results at 20% retention (mean over 7 scenes)**
- FAS: SplatAudit 0.8876 versus PointSplat 0.9458 and PUP 0.9500.
- SplatAudit image metrics: PSNR 22.315, SSIM 0.7356, LPIPS 0.4293.
- Hybrid image metrics: 22.517 / 0.7444 / 0.4085.
- Source: [paper PDF](https://kdd2026.kdd.org/wp-content/uploads/2026/09/14-SplatAudit-Reference-Free-Geometric-Auditing-of-Floater-Artifacts-in-3D-Gaussian-Splatting.pdf)

**Ablation (20% retention, mean FAS)**
- Fixed-k (k = 50): 0.9478.
- Surface variation only: 0.9458.
- Mutual coverage only: 0.8880.
- Full SplatAudit: 0.8876.
- Source: [paper PDF](https://kdd2026.kdd.org/wp-content/uploads/2026/09/14-SplatAudit-Reference-Free-Geometric-Auditing-of-Floater-Artifacts-in-3D-Gaussian-Splatting.pdf)

**Cost and requirements**
- Mean scoring time is 109.3 s for a mean of 1.670M primitives (Table 3). — [paper PDF](https://kdd2026.kdd.org/wp-content/uploads/2026/09/14-SplatAudit-Reference-Free-Geometric-Auditing-of-Floater-Artifacts-in-3D-Gaussian-Splatting.pdf)
- The README states an NVIDIA GPU and CUDA 11.8 are required, "even for CPU geometry mode". — [GitHub](https://github.com/Gearoid522/SplatAudit)

**Self-stated limits**
- Only sparse-view Mip-NeRF 360 was tested. Dense observations and other domains are "open".
- "The current study does not connect this internal evidence to reference geometry or independently annotated artifacts."
- Targeted refinement instead of binary removal is listed as future work.
- No mention of thin structures, wires or needles.
- Source: [paper PDF](https://kdd2026.kdd.org/wp-content/uploads/2026/09/14-SplatAudit-Reference-Free-Geometric-Auditing-of-Floater-Artifacts-in-3D-Gaussian-Splatting.pdf)

### Inferences

- **Framing overlap with N1.** SplatAudit already claims the "post-hoc, no retraining, per-Gaussian audit of a pretrained scene" framing for floaters. N1 must not claim that framing as new. What remains different:
  - **Different evidence.** Our evidence is camera geometry (frustum view fraction, EWA footprint max/mean, SfM distance). Its evidence is intra-field neighbourhood geometry only, with no cameras.
  - **CPU only.** Ours runs CPU-only with no CUDA.
- **Circular evaluation.** SplatAudit's evaluation is circular in a way our N2 is not. FAS is computed from 1 − C, so "SplatAudit obtains the lowest FAS" partly measures its own score. It has no independent per-Gaussian label, no AUC, no laser reference and no precision/recall of any label. This is a direct citation for N2's gap.
- **N3 overlap.** None.
- **N5 overlap.** Partial: a post-hoc R1 (prune) plus a full-refit refinement, close to our R3b. It is not label-gated by a human, not graded, has no local-refit (R3a) comparison and no undo log.

### Gaps

- The KDD UC proceedings listing was not checked separately. The PDF header "KDD UC '26, August 2026, Jeju" was taken as the venue.

---

## Q5. Brief checks: REFINE and Rogge et al.

### Takeaway

- **REFINE.** Its importance weight is rendering-free and post-hoc (zero-shot on a pretrained model): it averages α_i/((z_i^v)²+η) over "sampled camera viewpoints" under a zero-occlusion assumption. It is a compression-pruning score evaluated by image metrics only.
- **Rogge et al.** (ACCV 2026 Oral) argue that the standard frustum-based view count used in 3DGS densification is "blind to occlusion" because fully occluded Gaussians still count as observed. This critique applies directly to our `view_frac` and to Vis4GS's E_VC.

### Cited Findings

**REFINE**
- Zhang Chen, Shuai Wan, Mengting Yu, Fuzheng Yang and Junhui Hou. arXiv 2606.09074v4, 17 Aug 2026, no venue listed. — [arXiv HTML](https://arxiv.org/html/2606.09074)
- Score: D(G_i) = Σ_k w_i^k·G̃_i^k over k ∈ {geometry, colour, opacity}. — [arXiv HTML](https://arxiv.org/html/2606.09074)
- Weight: w_i^k = λ^k·(1/|V|)·Σ_{v∈V} α_i/((z_i^v)² + η), with η = 0.05. — [arXiv HTML](https://arxiv.org/html/2606.09074)
  - T_i ≈ 1 is assumed ("conservative zero-occlusion approximation").
  - λ^k is normalised from scale anisotropy, luma variance and α(1−α).
- The method "relies solely on O(N) parameter space algebraic operations". It is zero-shot, with no fine-tuning in the main comparisons; a fine-tuned 70% pruning variant appears in the supplement. — [arXiv HTML](https://arxiv.org/html/2606.09074)
- V is described only as "a set of sampled camera viewpoints", with no frustum test described. CPU versus GPU is not stated. — [arXiv HTML](https://arxiv.org/html/2606.09074)
- Runtime is 1.36–5.90 s per scene (Table 2). — [arXiv HTML](https://arxiv.org/html/2606.09074)
- Evaluation: PSNR/SSIM/LPIPS, time and GFLOPs on Mip-NeRF 360, T&T truck/train and Deep Blending. No held-out split is described on the page. — [arXiv HTML](https://arxiv.org/html/2606.09074)

**Rogge et al.**
- Marcel Rogge, René Schuster and Didier Stricker (RPTU / DFKI). "Counting Contributions, Not Views: Occlusion-Aware Densification for 3D Gaussian Splatting". arXiv 2610.27108v1, 19 Oct 2026. Comment: "Accepted at ACCV 2026 (Oral)". Code: [github.com/MarcelRogge/occlusion-aware-3dgs](https://github.com/MarcelRogge/occlusion-aware-3dgs). — [arXiv abs](https://arxiv.org/abs/2610.27108)
- The critique:
  - "fully occluded Gaussians still count as observed".
  - "A fully occluded Gaussian yields zero gradients, yet the filter still counts its view in the criterion's denominator", which puts "downward pressure" on densification.
  - Source: [arXiv HTML](https://arxiv.org/html/2610.27108)
- The fix replaces the (1/M)·Σ_v‖g_{i,v}‖ view-count normaliser with Σ_v‖g_{i,v}‖ / (1 + Σ_v w̄_{i,v}), where w̄_{i,v} is the mean blending weight α·T over the pixels the Gaussian touches. — [arXiv HTML](https://arxiv.org/html/2610.27108)
- This is used during training, in adaptive density control. — [arXiv HTML](https://arxiv.org/html/2610.27108)
- Evaluation covers Mip-NeRF 360, T&T, Deep Blending and Zip-NeRF (occlusion rate 0.63), with image metrics averaged over three runs. — [arXiv HTML](https://arxiv.org/html/2610.27108)

### Inferences

- **REFINE.** It is the nearest rendering-free post-hoc per-Gaussian score. It is built for compression and has no artefact semantics and no per-Gaussian validation. Its 1/z² term encodes the same depth dependence that motivates our depth-stratified AUC (N2).
- **Rogge et al.** This is the published citation for our known limitation that "transmittance is absent" (AGENTS.md §7). `view_frac` and E_VC both overcount occluded views. Our pipeline cannot fix this without rendering, so it must be stated as a limitation of N1.

### Gaps

- REFINE: whether V equals the training cameras, and the CPU/GPU question, remain unverified. Its supplement was not read.
- Rogge et al.: the last ~88k characters of the HTML (appendix and further results) were not read.

---

## Q6. Updated verdicts on N1, N2, N3 and N5

### Takeaway

| Claim | Verdict | What remains ours |
|---|---|---|
| N1 | Partially covered | A specific evidence set, computed with no GPU and no training logs |
| N2 | Novel | The whole protocol; no prior work measures per-Gaussian separation |
| N3 | Novel | Measuring the needle/wire ambiguous set and routing it to review |
| N5 | Partially covered | The post-hoc, human-gated, reversible combination plus the R3a vs R3b comparison |

- **N1** is covered piecewise by prior work: the audit framing (SplatAudit), frustum View Coverage (Vis4GS), kNN isolation (TIDI-GS) and rendering-free camera-depth scoring (REFINE).
- **N2** is novel. None of the four papers evaluates per-Gaussian separation against an independent 3D label.
- **N3** is novel as a measurement.
- **N5** is partially covered by GaussFlaw (class-wise ×0.65 / ×0.75 / ×0.70, in-training) and SplatAudit (post-hoc prune plus full refinement).

### Cited Findings (basis for each verdict)

**N1: partially covered**
- "Post-hoc, reference-free geometric audit of pretrained 3DGS scenes" is SplatAudit's own wording. — [SplatAudit PDF](https://kdd2026.kdd.org/wp-content/uploads/2026/09/14-SplatAudit-Reference-Free-Geometric-Auditing-of-Floater-Artifacts-in-3D-Gaussian-Splatting.pdf)
- View Coverage = |Ṽ_g|/|V| with frustum and in-front checks. — [Vis4GS](https://arxiv.org/html/2606.26985)
- kNN isolation with k = 16. — [TIDI-GS](https://arxiv.org/html/2601.09291)
- α/(z²+η) averaged over views, rendering-free. — [REFINE](https://arxiv.org/html/2606.09074)
- The remaining gap that is ours:
  - None of these papers computes the EWA footprint max/mean ratio (`contrib_ratio`) or SfM-point distance as per-Gaussian evidence.
  - None combines camera-frustum evidence with kNN, shape and SfM distance as an explanation table for a human reviewer.
  - None runs on an arbitrary published .ply on CPU without CUDA. Vis4GS needs instrumented training logs and rendering for its needle and blur scores. SplatAudit needs CUDA and uses no camera evidence.
- Must acknowledge: the frustum-count occlusion critique ([Rogge et al.](https://arxiv.org/html/2610.27108)).

**N2: novel**
- Vis4GS: user study only, no score accuracy. — [arXiv HTML](https://arxiv.org/html/2606.26985)
- GaussFlaw: pixel-saliency AUC-Judd against 2D masks, image metrics, no per-Gaussian or 3D evaluation. — [arXiv PDF](https://arxiv.org/pdf/2611.02767)
- TIDI-GS: thresholds swept on one scene, image metrics only. — [arXiv HTML](https://arxiv.org/html/2601.09291)
- SplatAudit: FAS derived from its own confidence, and explicitly no link "to reference geometry or independently annotated artifacts". — [PDF](https://kdd2026.kdd.org/wp-content/uploads/2026/09/14-SplatAudit-Reference-Free-Geometric-Auditing-of-Floater-Artifacts-in-3D-Gaussian-Splatting.pdf)
- The remaining gap that is ours: the full set listed below in Inferences.

**N3: novel**
- Vis4GS never mentions thin structures. — [arXiv HTML](https://arxiv.org/html/2606.26985)
- GaussFlaw applies a blanket ×0.75 largest-scale contraction to all lifted Needle Stretch Gaussians. — [arXiv PDF](https://arxiv.org/pdf/2611.02767)
- TIDI-GS exempts min(s) ≤ τ_s as thin and never measures the effect. — [arXiv HTML](https://arxiv.org/html/2601.09291)
- SplatAudit does not discuss thin structures. — [PDF](https://kdd2026.kdd.org/wp-content/uploads/2026/09/14-SplatAudit-Reference-Free-Geometric-Auditing-of-Floater-Artifacts-in-3D-Gaussian-Splatting.pdf)
- The remaining gap that is ours: measuring the size of the geometrically unresolvable needle/wire set, with N and with config-fixed bands, and routing it to human review rather than resolving it by rule.

**N5: partially covered**
- GaussFlaw: R1 (conservative pruning) plus R2-like class-wise multipliers, applied during training with optimizer reset and continued optimisation, driven by learned 2D diagnoses. No undo, no freeze comparison. — [arXiv PDF](https://arxiv.org/pdf/2611.02767)
- SplatAudit: post-hoc one-pass prune followed by full 5K/10K-iteration refinement (≈ R1 + R3b). It lists "targeted refinement rather than binary removal" as future work. — [PDF](https://kdd2026.kdd.org/wp-content/uploads/2026/09/14-SplatAudit-Reference-Free-Geometric-Auditing-of-Floater-Artifacts-in-3D-Gaussian-Splatting.pdf)
- Vis4GS: repair is manual and future work. — [arXiv HTML](https://arxiv.org/html/2606.26985)
- The remaining gap that is ours:
  - **Post-hoc** on a frozen published model.
  - **Gated by a per-Gaussian label** (human or laser-validated), not by a learned 2D detector.
  - **Graded edits** (opacity scaling, needle axis cap, shrink) chosen per Gaussian.
  - **R3a local refit with the rest frozen versus R3b full refit**, compared on held-out views.
  - **An exact undo log.**

### Inferences

- **Citations to add.** SplatAudit should be added as a must-cite closest prior for N1's framing. Before reading it in full, it had only been noted from the README.
- **Contrast for N2.** SplatAudit's self-referential FAS evaluation and GaussFlaw's 2D-only evaluation together make the cleanest argument for N2's per-Gaussian, independent-label protocol.
- **Wording for N2.** Phrase N2 as "first per-Gaussian separation measurement against an independent 3D reference". That includes the laser label, precision/recall of the COLMAP-distance label, depth-stratified AUC, cross-scene stability, pre-registered configs and negative results.
- **Wording for N5.** Do not claim "graded attribute repair" as new; GaussFlaw has it. Claim the post-hoc, label-gated, reversible combination and the R3a/R3b freezing comparison.
- **Wording for N1.** Claim the camera-geometry evidence set, CPU-only, on unmodified published models, for explanation. Do not claim "post-hoc per-Gaussian audit" in general.

### Gaps

- **GaussFlaw supplement unavailable.** Its per-class Floater and Needle Stretch statistics might bear on N3. This should be rechecked if the authors post the supplement or code.
- **Search coverage.** I did not search beyond the six papers assigned here. Other closest-prior candidates are covered, or not, by the sibling notes in this folder.
