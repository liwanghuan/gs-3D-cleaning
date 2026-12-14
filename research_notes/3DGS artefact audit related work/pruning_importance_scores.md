# 3DGS pruning, compaction and importance scoring: what each score is computed from (prior work for novelty claim N1)

Compiled 2026-12-07. Verification levels: "full text" means the formula was checked in the arXiv HTML of the paper. "Abstract" means only the abstract or project page was read. "Survey" means the description comes from a survey, not from the paper itself. Anything not checked is listed under Gaps.

## Q1. Which importance score does each named method use, and what does it need?

### Takeaway
Every named method scores Gaussians from one of these: rendering or alpha-blending contribution over training rays, gradients or Fisher sensitivity from backpropagating through the renderer, or masks and sparsity constraints learned during training. All of them need a rasteriser, and in practice a GPU. Reduced3DGS is the exception in mechanism only. It scores redundancy from the closest training camera's pixel footprint plus a kNN overlap count, with no rendering, but it runs inside the training loop and its purpose is pruning.

### Cited Findings

**Per-method table**

| Method (venue) | What the score is computed from | Needs rendering / training / GPU | Level |
|---|---|---|---|
| **LightGaussian** (Fan et al.; arXiv 2311.17245) | Global Significance GS_j = Σ over all M·H·W training rays of 1(G_j hits ray) · σ_j · T · γ(Σ_j). γ = (V_norm)^β, V_norm = min(V/V_max90, 1), β = 0.1. This combines rendering hit count, opacity, transmittance and a clipped volume term. Pruned Gaussians are followed by about 5k iterations of "co-adaptation" fine-tuning. The authors say "using Gaussian volume alone tends to overemphasize background Gaussians". Algorithm 2 omits transmittance and clipping, which is inconsistent with Eq. 3. | Post-hoc on a trained model. Needs a ray pass over all training pixels plus fine-tuning, so a GPU. | full text — [arXiv](https://arxiv.org/html/2311.17245) |
| **Mini-Splatting** (Fang & Wang; arXiv 2403.14166) | "Intersection preserving" keeps only the per-pixel argmax-blending-weight Gaussian, i_max(x) = argmax_i w_i. Importance sampling uses I¹_i = Σ of blending weights over the rays that intersect i (indoor scenes). Outdoor scenes use I²_i, which divides blending weights by projected area S_i to limit sky and distant background. The authors call the metric choice "case-dependent and hand-crafted". | During training (15K and 20K). Rendering-based. | full text — [arXiv](https://arxiv.org/html/2403.14166v3) |
| **EAGLES** (Girish et al.; arXiv 2312.04564) | Influence W_i = Σ_p α_i T_i, the alpha-blending weight summed over pixels and accumulated over N iterations to cover all views. Removes the lowest 15% every 5k iterations until 25k. | During training. Weights come from the rasterisation pass. | full text — [arXiv](https://arxiv.org/html/2312.04564) |
| **Compact3DGS** (Lee et al., CVPR 2024; arXiv 2311.13681) | A learnable per-Gaussian binary mask applied to volume (scale) and opacity, trained with the photometric loss. Masked Gaussians are removed. | During training. | survey — [3DGS.zip survey](https://arxiv.org/html/2407.09510); [w-m compression survey](https://w-m.github.io/3dgs-compression-survey/) |
| **Compressed 3DGS** (Niedermayr et al., CVPR 2024; arXiv 2401.02436) | Not a pruning score. A sensitivity measure (each parameter's contribution to the training images, gradient-based) guides vector clustering and quantization. | Needs rendering and gradients. | survey — [w-m survey](https://w-m.github.io/3dgs-compression-survey/) |
| **PUP-3DGS** (Hanson, Tu et al.; arXiv 2406.10219) | U_i = log det(∇_{x_i,s_i} I_G ∇_{x_i,s_i} I_G^T). This is a Fisher/Hessian approximation of the L2 error, using only mean and scale, summed as gradient outer products over training poses on 4×4 patches. It is independent of ground-truth images. | Post-hoc on a pretrained model, but needs rendering plus backprop and then two prune-refine rounds of 5k iterations. Run on RTX A4000/A5000. | full text — [arXiv](https://arxiv.org/html/2406.10219v3) |
| **RadSplat** (Niemeyer et al., 3DV 2025 oral; arXiv 2403.13806) | h(p_i) = max over all training rays of α_i^r τ_i^r, the maximum (not sum) blending contribution, so the score does not depend on image count. Pruned if h < t_prune (0.01 default, 0.25 lightweight on Mip-NeRF360). | During training (about 16k and 24k). Rendering-based. | full text — [arXiv](https://arxiv.org/html/2403.13806v2) |
| **Taming 3DGS** (Mallick et al.; arXiv 2406.15643) | Budgeted score-based densification, not pruning. The score combines gradient, pixel coverage, per-view saliency and core attributes (opacity, depth, scale). | During training. | survey — [3DGS.zip survey](https://arxiv.org/html/2407.09510) |
| **Speedy-Splat** (Hanson et al.; arXiv 2412.00578) | A reparameterised PUP score: Ũ_i = (∇_{g_i} I_G)², the squared gradient of the rendered image w.r.t. the Gaussian's 2D projected value g_i, aggregated over pixels. This reuses the existing backward pass and needs 36× less memory than PUP. Soft pruning removes 80% before each opacity reset (6k/9k/12k). Hard pruning removes 30% every 3k iterations from 15k. | During training. Rendering plus backprop. | full text — [arXiv](https://arxiv.org/html/2412.00578) |
| **GaussianSpa** (Zhang et al., CVPR 2025; arXiv 2411.06019) | An ℓ0 constraint on the opacity vector, ‖a‖₀ ≤ κ, solved by alternating "optimizing" (gradient descent) and "sparsifying" (projection keeping the top-κ of a+λ) steps. Zero-opacity Gaussians are removed at 25k. | During training. | full text — [arXiv](https://arxiv.org/html/2411.06019v3) |
| **MaskGaussian** (Liu et al., CVPR 2025; arXiv 2412.20522) | A probabilistic "existence" mask per Gaussian. Masked rasterisation lets unsampled Gaussians still receive gradients, so the existence probability is learned from rendering gradients. | During training. | abstract — [arXiv](https://arxiv.org/abs/2412.20522) |
| **Trimming the Fat** (Ali, Qamar, Bae, Tartaglione; arXiv 2406.18214) | A binary keep rule: keep if opacity ≥ γ_iter quantile OR gradient magnitude ≥ γ_iter quantile. The gradient parameter and its aggregation are not specified. Pruning every 500 iterations from 30k to 35k, then fine-tuning. The text says 10k iterations and the Fig. 2 caption says 20k, which is inconsistent. | Post-hoc on a 30k model, with gradients and fine-tuning. | full text — [arXiv](https://arxiv.org/html/2406.18214) |
| **ELMGS** (Ali, Bae, Tartaglione; arXiv 2410.23213) | "Gradient and Opacity Aware Pruning": pruned only if both opacity and gradient magnitude fall below quantile thresholds. Iterative from the 30k model every 500 iterations to 35k, then 5k fine-tuning plus 5k quantisation-aware training. | Gradients and fine-tuning. | full text — [arXiv](https://arxiv.org/html/2410.23213) |
| **Reduced3DGS** (Papantonakis, Kopanas, Kerbl, Lanvin, Drettakis; I3D 2024; arXiv 2406.17074) | Redundancy: for each Gaussian, take the smallest pixel footprint a_min among the **input cameras whose frustum contains it** (the "closest view"). Sphere radius = a_min·√3/2. Count the other Gaussians intersecting the sphere, using kNN with k = 30 and a point-in-scaled-ellipsoid test. Each primitive takes the minimum score over the spheres it touches. Candidates are those above τ = max(μ+σ, 3), and 50% of them, lowest opacity first, are deleted. This is combined with an opacity cull. | **No rendering for the redundancy score** (camera geometry, kNN and opacity only). Runs every 1000 iterations during training. | full text — [arXiv](https://arxiv.org/html/2406.17074v1); [project](https://repo-sam.inria.fr/fungraph/reduced_3dgs/) |

**Other relevant 2024–2026 methods**
- **REFINE** (Chen, Wan, Yu, Yang, Hou; arXiv 2606.09074, June 2026, no venue listed). Rendering-free pruning. D(G_i) = Σ_k w_i^k · G̃_i^k over the geometry, colour and opacity attribute subsets. The Hessian weight is w_i^k = λ^k · (1/|V|) Σ_v α_i / ((z_i^v)² + η), with η = 0.05. It assumes zero occlusion (T ≈ 1) and describes no frustum test. Scene-level λ^k come from colour variance, opacity ambiguity and scale anisotropy. It is zero-shot, with no fine-tuning in the main results, and reports about 3000× less pruning compute than prior methods. The metric explicitly favours near primitives over distant ones. — [arXiv abs](https://arxiv.org/abs/2606.09074); [arXiv html](https://arxiv.org/html/2606.09074)
- **PointSplat** (Tran & Kosecka; CVPRW 2026, arXiv 2604.09903). Ranks Gaussians "based solely on their 3D attributes". The pruning stage does not depend on 2D images. The formula was not checked. — [arXiv](https://arxiv.org/abs/2604.09903)
- **Mip-Splatting 3D smoothing filter** (Yu et al.; arXiv 2311.16493). Not pruning, but a per-Gaussian quantity computed from camera geometry alone: ν̂_k = max_n 1_n(p_k) · f_n/d_n, where 1_n is a frustum-contains-centre indicator, f_n the focal length and d_n the centre depth. Occlusion is ignored. The authors state it "depends solely on the camera poses and intrinsics". — [arXiv](https://arxiv.org/html/2311.16493)
- **Original 3DGS ADC** prunes by opacity < ε and by an over-large world-space or screen-space size. Taming and other ADC variants use gradients, pixel coverage and saliency. — [3DGS.zip survey](https://arxiv.org/html/2407.09510)
- **SUNDAE** builds a spatial graph and downsamples with a band-limited graph filter, with a CNN to recover detail. **RDO-Gaussian** and **HAC** use Compact3DGS-style learnable masks. — [3DGS.zip survey](https://arxiv.org/html/2407.09510)
- **TIDI-GS** (Yang et al.; arXiv 2601.09291, Jan 2026). Floater suppression during training. Floater candidates must be low on all four of: a running *visibility counter* (iterations with a non-trivial pixel contribution), EMA of position-gradient norm, a learnable importance weight, and opacity. Candidates are exempted by "detail guards" for high non-DC SH energy, high local colour variance, or thin/anisotropic shape. They are then ranked by a composite score that includes kNN (k = 16) isolation. — [arXiv](https://arxiv.org/html/2601.09291v2)
- **Counting Contributions, Not Views** (Rogge, Schuster, Stricker; ACCV 2026 oral, arXiv 2610.27108). Argues that the standard 3DGS frustum visibility filter ignores occlusion, so "fully occluded Gaussians still count as observed". Replaces the raw view-count normaliser with an average-contribution normaliser. This is densification, not pruning. — [arXiv](https://arxiv.org/abs/2610.27108)
- **Object-Centric 2DGS** (arXiv 2501.08174). Separates "actually visible" from "in the field of view" and prunes by tracking alpha-blending participation. — [arXiv](https://arxiv.org/pdf/2501.08174) (search snippet only)

### Inferences
- Families: (a) rendering contribution — LightGaussian, Mini-Splatting, EAGLES, RadSplat. (b) Gradient/Fisher sensitivity — PUP, Speedy-Splat, Compressed3DGS, and in part Trimming the Fat and ELMGS. (c) Learned masks or sparsity during training — Compact3DGS, MaskGaussian, GaussianSpa, RDO, HAC. (d) Camera geometry plus neighbourhood, no rendering — Reduced3DGS (inside training), REFINE (post-hoc), Mip-Splatting (filter, not pruning).
- Except REFINE (and possibly PointSplat), every method fine-tunes or trains after or around pruning. That removes the "post-hoc, no retraining" property N1 relies on.

### Gaps
- Compact3DGS mask equation, Compressed3DGS sensitivity formula and Taming's exact score weights were not checked in full text (survey descriptions only).
- MaskGaussian's parameterisation and sampling of the existence probability were not checked.
- The PointSplat scoring formula is unknown.
- I did not check whether REFINE's sampled viewpoints are the training cameras, or whether it runs on CPU.

## Q2. Does any method score Gaussians from camera geometry or visibility counts alone, without rendering?

### Takeaway
Yes, in parts, though always for pruning, filtering or densification rather than for explanation. Reduced3DGS uses the frustum-containing closest training view to set a pixel-footprint radius, then counts kNN overlaps. Mip-Splatting computes a per-Gaussian max of f/d over cameras whose frustum contains the centre. REFINE averages α/z² over viewpoints with no rendering. No method found uses N1's specific max/mean projected-footprint ratio or a frustum-coverage fraction as a reported per-Gaussian score.

### Cited Findings
- Reduced3DGS uses "the closest view" in which the Gaussian is inside the camera frustum to get a_min. It then counts kNN overlaps (k = 30). No rendering pass is involved, but the score runs every 1000 iterations during training. — [arXiv 2406.17074](https://arxiv.org/html/2406.17074v1)
- Mip-Splatting: ν̂_k = max_n 1_n(p_k) f_n/d_n, computed from "camera poses and intrinsics" alone and recomputed every 100 iterations. — [arXiv 2311.16493](https://arxiv.org/html/2311.16493)
- REFINE: visibility ≈ α (T ≈ 1), projection term 1/(z²+η) averaged over |V| viewpoints, "bypasses forward rendering passes entirely". — [arXiv 2606.09074](https://arxiv.org/html/2606.09074)
- LightGaussian's "hit count" is not camera-geometry-only. It traverses every training ray and includes transmittance. — [arXiv 2311.17245](https://arxiv.org/html/2311.17245)
- Frustum view counts are criticised because occluded Gaussians count as observed. — [Rogge et al., ACCV 2026](https://arxiv.org/abs/2610.27108)
- TIDI-GS's "visibility counter" counts actual rendered contribution, not frustum membership, and runs during training. — [arXiv 2601.09291](https://arxiv.org/html/2601.09291v2)

### Inferences
- N1's frustum `view_frac` closely parallels the Mip-Splatting indicator and the Reduced3DGS closest-view selection. Its kNN isolation parallels the Reduced3DGS kNN step and TIDI-GS isolation. Its EWA footprint is the standard projection. The individual ingredients are not new. The combination, the max/mean `contrib_ratio`, and the post-hoc CPU audit setting were not found.
- The occlusion critique (Rogge et al.) applies directly to `view_frac`. It matches the "transmittance is absent" trap in AGENTS.md §7 and should be cited as a known limitation.

### Gaps
- No exhaustive search of CPU tools such as SuperSplat's statistical outlier removal or nerfstudio filters was done. These may compute kNN or opacity-only scores but are not papers.

## Q3. Does any work use such scores to explain or label Gaussians for a human, rather than to prune?

### Takeaway
Two 2026 works target human diagnosis at the primitive level. Vis4GS is a visual analytics tool with needle/blur scoring and "View Coverage", built on the 3DGS training framework. GaussFlaw has human-annotated, image-space artefact labels back-projected to Gaussians. Neither, as far as could be verified, computes geometry-only per-Gaussian evidence post-hoc on CPU from a finished model.

### Cited Findings
- **Vis4GS** (Lin, Putra, Lee, Hung; IEEE VIS 2026 Short Papers; arXiv 2606.26985). A multi-view visual analytics system for "diagnosing reconstruction artifacts at the primitive level". It offers Gaussian selection, "blur and needle-like artifact scoring", "View Coverage analysis", and genealogy tracking of clone/split/prune events. It is built on the original 3DGS viewer and training framework. A user study is reported. The abstract does not say how the scores or view coverage are computed, or whether training logs are required. — [arXiv](https://arxiv.org/abs/2606.26985)
- **GaussFlaw** (arXiv 2611.02767). A dataset of 80,049 artefact regions with pixel masks and eight flaw labels, built human-in-the-loop. Floater and needle-stretch regions are back-projected to the responsible Gaussians. A GeoCritic model uses RGB and depth. — [arXiv](https://arxiv.org/abs/2611.02767) (search summary only; full text not read)
- REFINE gives a qualitative intuition for its weights ("proximal, highly salient primitives" score high) but is a pruning method. — [arXiv](https://arxiv.org/html/2606.09074)
- VCURF (arXiv 2610.04076) does post-hoc floater localisation on a pretrained 3DGS via pixel-wise uncertainty from virtual cameras. It is pixel-level, not per Gaussian, and is compared against FisherRF. — [arXiv](https://arxiv.org/pdf/2610.04076) (search summary only)

### Inferences
- Vis4GS is the closest prior work on **purpose** (per-Gaussian artefact explanation for humans, including view coverage and needle scores). It differs in being tied to the training framework and its history. Whether its scores need rendering is unknown.

### Gaps
- Vis4GS score definitions were not checked. Its full text should be read before finalising N1. GaussFlaw's full text was not read.

## Q4. Do papers report that pruning removes real thin structures, or that importance scores are confounded with depth or camera distance?

### Takeaway
Yes. TIDI-GS states that opacity-based cleanup removes wires and edges, and adds explicit thin-shape guards. PUP-3DGS documents that LightGaussian's score favours large and background Gaussians, while PUP degrades sparsely observed background. REFINE's weight explicitly decreases with camera depth. Mini-Splatting divides by projected area specifically to counter sky and distant-background bias.

### Cited Findings
- TIDI-GS: cleanup can "accidentally remove genuine thin structures such as wires or edges". Opacity-based pruning can "preserve unsupported floaters in empty space while incorrectly removing legitimate thin structures". Very small minimum scale is treated as wire-like and exempted. — [arXiv 2601.09291](https://arxiv.org/html/2601.09291v2)
- PUP-3DGS: LightGaussian "loses substantially more fine details". The authors speculate its visibility score favours larger Gaussians visible in more pixels (log-volume histograms). Appendix A.9 says LightGaussian favours background while PUP can degrade background observed from fewer views. At high compression, scenes lose "foreground details". — [arXiv 2406.10219](https://arxiv.org/html/2406.10219v3)
- LightGaussian authors: volume alone "overemphasize[s] background Gaussians", hence the 90th-percentile clip. — [arXiv 2311.17245](https://arxiv.org/html/2311.17245)
- Mini-Splatting: outdoor importance divides by projected area to limit "sky or distant objects". — [arXiv 2403.14166](https://arxiv.org/html/2403.14166v3)
- REFINE: weight ∝ α/(z²+η), so distant primitives are systematically down-weighted. The failure case is blurring in dense, occluded scenes at 70% pruning. — [arXiv 2606.09074](https://arxiv.org/html/2606.09074)
- Speedy-Splat: quality drops after hard pruning (bicycle SSIM 0.747→0.704, LPIPS 0.244→0.333). Thin structures are not discussed explicitly. — [arXiv 2412.00578](https://arxiv.org/html/2412.00578)

### Inferences
- Rendering-contribution scores scale with projected pixel area, so they mix with camera distance and Gaussian size. Geometry-only scores (REFINE's 1/z², Mip-Splatting's f/d) carry depth explicitly. N1's footprint ratio is a ratio across views, which cancels the absolute-scale factor in principle, though this is not tested. The literature supports treating depth/footprint as a confound to report.
- The wire/needle ambiguity (AGENTS.md §2) is recognised: TIDI-GS resolves it with a heuristic guard, the kind of rule AGENTS.md says not to claim as a solution.

### Gaps
- No paper was found that quantifies how many genuine thin structures a pruning method removes, for example as a measured fraction against annotations.

## Verdict on N1

**Partially covered.**
- **Already done (mechanism):**
  - Per-Gaussian scores from camera geometry without rendering exist:
    - Reduced3DGS: frustum-containing closest view, pixel footprint, kNN overlap. [arXiv](https://arxiv.org/html/2406.17074v1)
    - Mip-Splatting: frustum indicator and f/d over training cameras. [arXiv](https://arxiv.org/html/2311.16493)
    - REFINE: rendering-free, α/z² averaged over views, post-hoc and zero-shot. [arXiv](https://arxiv.org/html/2606.09074)
  - kNN isolation plus visibility counting for floater identification exists in TIDI-GS, but during training and with rendered visibility. [arXiv](https://arxiv.org/html/2601.09291v2)
- **Already done (purpose):** per-primitive artefact explanation for humans with view coverage and needle scoring exists in Vis4GS (IEEE VIS 2026). [arXiv](https://arxiv.org/abs/2606.26985)
- **Not found (the remaining novel part):**
  - The combination: post-hoc on a finished model, CPU only, no rendering or training, a feature table per Gaussian for human audit rather than compression.
  - The specific max/mean EWA footprint ratio (`contrib_ratio`) and frustum-coverage fraction as reported features.
  - The measured separation against an SfM-distance label.
- **Closest prior work:**
  - Vis4GS, on purpose.
  - Reduced3DGS and REFINE, on mechanism. REFINE is the closest rendering-free post-hoc scorer. Reduced3DGS is the closest camera-footprint + kNN scorer.
- **Recommended rewording:** claim the post-hoc, CPU-only, human-audit setting and the specific feature set, not "camera-geometry-only per-Gaussian scoring" itself. Cite Reduced3DGS, Mip-Splatting, REFINE, TIDI-GS and Vis4GS. Acknowledge the occlusion critique of frustum counts (Rogge et al., ACCV 2026).
- Caveat: Vis4GS and GaussFlaw were judged from abstracts or search summaries only. Read them in full before finalising.
