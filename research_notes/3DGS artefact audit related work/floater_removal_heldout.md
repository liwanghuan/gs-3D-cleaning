# Floater / artefact removal in 3DGS and NeRF, and how removal is evaluated (train vs held-out)

Scope note: research done 2026-12-07 with about 14 web search/fetch calls. Several statements below come from search-result summaries rather than a full read of each paper. These are marked "(search summary)" and should be checked against the PDF before they are cited in a paper. Details I could not verify are listed under Gaps, not stated as fact.

## Q1. Training-time regularisers that target floaters

### Takeaway
Most floater work changes training: the gradient, densification, depth or geometry priors, appearance modelling, or extra models trained together. Every method is evaluated by held-out-view PSNR/SSIM/LPIPS plus qualitative video. None of the training-time methods I found reports training-view metrics alongside held-out metrics as its main evidence.

### Cited Findings
- **Gradient scaling ("Floaters No More", Philip & Deschaintre, EGSR 2023).** The paper says floaters and background collapse come from near-camera regions receiving too many samples, and so too much gradient. It scales the gradient by a clamped function of depth during backprop. It reports fewer floaters "while preserving or improving" quantitative measures, and the authors give no convergence analysis — [arXiv 2305.02756](https://arxiv.org/abs/2305.02756); [EG digital library](https://diglib.eg.org/handle/10.2312/sr20231122)
- **Mip-NeRF 360 distortion regulariser (Barron et al.).** The abstract introduces "a novel distortion-based regularizer" for unbounded scenes and says existing models "may exhibit artifacts". The abstract itself does not use the word "floaters" — [arXiv 2111.12077](https://arxiv.org/abs/2111.12077). StableGS argues that NeRF-style distortion losses do not handle 3DGS floaters well, because they wrongly raise outlier opacity (search summary) — [arXiv 2503.18458](https://arxiv.org/pdf/2503.18458v3)
- **StableGS: floaters as a spurious local minimum (a framing that competes with ours).** It says floaters get "trapped in a spurious local minimum" and blames a conflict between colour and geometry optimisation in 3DGS (search summary) — [arXiv 2503.18458](https://arxiv.org/pdf/2503.18458v3)
- **AbsGS.** Densification fix. Per-pixel view-space gradients cancel when summed, so large over-reconstructed Gaussians never split. AbsGS sums absolute values instead — [arXiv 2404.10484](https://arxiv.org/html/2404.10484v1). An unofficial implementation is named "floater-free-gaussian-splatting" — [GitHub ingra14m](https://github.com/ingra14m/floater-free-gaussian-splatting)
- **Pixel-GS.** Weights the densification gradient by pixel coverage. It is related to the absolute-gradient line of work (search summary) — [arXiv 2503.18458 related work](https://arxiv.org/pdf/2503.18458v3)
- **3DGS-MCMC.** Recasts densification and pruning as MCMC (SGLD) state transitions, replacing the clone/split/prune heuristics (search summary) — [arXiv 2404.09591](https://arxiv.org/html/2404.09591v2)
- **Efficient Density Control (EDC), Deng et al., Zhejiang U.** Defines "overfitted Gaussians" as those that help some views but hurt rendering in others, and notes they can have high opacity. Recovery-Aware Pruning (RAP) finds them by how their opacity recovers after a reset: overfitted ones fluctuate. It prunes Gaussians with opacity < 0.05 300 iterations after each reset — [arXiv 2411.10133v4](https://arxiv.org/html/2411.10133v4). (The v4 page says this version "has been abandoned" in favour of an improved one.)
- **Bilateral grids (Wang et al., "Bilateral Guided Radiance Field Processing").** Per-view ISP effects (exposure, tone mapping) break multi-view consistency and produce floaters. The method learns one bilateral grid per training view, so those effects are absorbed outside the 3D field — [arXiv 2406.00448](https://arxiv.org/abs/2406.00448); [project page](https://bilarfpro.github.io). Follow-up work reports that multi-scale bilateral grids reduce floaters caused by photometric inconsistency — [arXiv 2506.05280](https://arxiv.org/html/2506.05280v1)
- **SparseGS.** Says 3DGS "overfit[s] to training views", which causes background collapse and floaters. It adds a floater-pruning step for Gaussians at false depth modes along training rays. Reported gain is +0.28 dB, and about 1 dB in an ablation; both measured on held-out views (search summary) — [arXiv 2312.00206](https://arxiv.org/pdf/2312.00206)
- **CoR-GS (ECCV 2024).** Trains two 3DGS fields and uses their point and rendering disagreement as an unsupervised proxy for reconstruction error. Co-pruning removes Gaussians with no nearby match in the other field. Motivation: with sparse views 3DGS "is prone to overfit the training views" — [arXiv 2405.12110](https://arxiv.org/abs/2405.12110v2); [ECCV paper](https://www.ecva.net/papers/eccv_2024/papers_ECCV/html/139_ECCV_2024_paper.php)
- **FSGS.** Few-shot 3DGS with Gaussian unpooling that grows Gaussians into unseen regions — [arXiv 2312.00451](https://arxiv.org/abs/2312.00451)
- **DNGaussian (CVPR 2024).** Sparse-view 3DGS with global-local depth-normalised monocular depth regularisation — [CVF paper](https://openaccess.thecvf.com/content/CVPR2024/papers/Li_DNGaussian_Optimizing_Sparse-View_3D_Gaussian_Radiance_Fields_with_Global-Local_Depth_CVPR_2024_paper.pdf). Another paper reports that its geometry is still inaccurate because monocular depth is scale-inconsistent across views (search summary) — [arXiv 2411.03637](https://arxiv.org/html/2411.03637v1)
- **Self-Ensembling GS (ICCV 2025), FewViewGS (NeurIPS 2024).** Further sparse-view regularisers that appeared in the search. I did not read them in detail — [ICCV 2025](https://openaccess.thecvf.com/content/ICCV2025/papers/Zhao_Self-Ensembling_Gaussian_Splatting_for_Few-Shot_Novel_View_Synthesis_ICCV_2025_paper.pdf); [NeurIPS 2024](https://proceedings.neurips.cc/paper_files/paper/2024/file/e6209a02394269f14c29e049f4e05c42-Paper-Conference.pdf)
- **EGSplat (arXiv, 3 Dec 2026).** Sparse-view 3DGS. An "Angular Support Score" (scaffold-consistent visibility, pairwise parallax, baseline-to-depth) scales geometry updates and drives densify/prune and opacity attenuation. It says sparse-view primitives "can overfit the training images while remaining poorly constrained in 3D", and that such errors "may remain hidden near the training cameras". It reports held-out metrics only. Support-based pruning raises Mip-NeRF 360 PSNR from 19.68 to 19.91 dB in a sequential ablation — [arXiv 2612.05541](https://arxiv.org/html/2612.05541)
- **TIDI-GS.** Periodic floater clean-up inside the training loop for indoor scenes — [arXiv 2601.09291](https://arxiv.org/html/2601.09291)
- **Spec-Gaussian.** Links overfitting and novel-view floaters to a sparse COLMAP initialisation and uses coarse-to-fine training (search summary) — [arXiv 2402.15870](https://arxiv.org/pdf/2402.15870)

### Inferences
- The idea that floaters come from fitting the training views (overfitting) is common, but it shows up mainly as a *motivation* in sparse-view papers (SparseGS, CoR-GS, EGSplat). It is rarely tested as a hypothesis.
- StableGS's "spurious local minimum" view and EDC's "overfitted Gaussian" view are the two closest competing framings. A local minimum that lowers training loss is close to our "converged solution" premise. Our claim should be worded to set it apart: floaters are low-training-loss solutions that fail cross-view validation.
- Training-time cross-view-evidence scores already exist (EGSplat's Angular Support Score, CoR-GS disagreement, EDC's recovery dynamics). They overlap conceptually with our per-Gaussian `view_frac`/angular-diversity features, but they are applied during training, not as a post-hoc audit.

### Gaps
- I did not verify the exact FreeNeRF mechanism (frequency regularisation plus an occlusion regulariser on near-camera density) from a primary source in this session. Its arXiv ID needs checking before citation.
- I did not check DNGaussian's or FSGS's own text about floaters.
- I did not check whether the newer EDC version (which replaces v4) still contains the train/test table.

## Q2. Post-hoc cleaning methods and tools

### Takeaway
Post-hoc cleaning is mostly manual editing (SuperSplat selection tools) or heuristics: kNN statistical outliers, mask voting, uncertainty thresholds, diffusion priors. Recent automatic post-hoc methods (CleanGS, Bayes' Rays, Nerfbusters, distractor filtering for feed-forward 3DGS) are judged on held-out or second-capture views, never on the training split.

### Cited Findings
- **SuperSplat (PlayCanvas).** Manual editor. Flood Selection grows a selection from a clicked point and is "particularly useful" for isolated floaters. Sphere/box volumes plus invert-and-delete is the documented floater-removal recipe — [SuperSplat manual: editing splats](https://developer.playcanvas.com/user-manual/supersplat/editing-splats/); [PlayCanvas editing docs](https://developer.playcanvas.com/user-manual/gaussian-splatting/editing/); [community tutorial](https://smartdatascan-site.pages.dev/tutorials/gaussian-splatting-windows/supersplat)
- **Scaniverse community.** Users ask for floater cropping tools, which shows clean-up is manual in practice — [Scaniverse forum](https://community.scaniverse.com/t/crop-floaters-floating-shapes-for-splats/1161)
- **kNN statistical outlier removal.** ROODI prunes Gaussians that are statistical outliers by distance to their k nearest neighbours — [arXiv 2503.10256](https://arxiv.org/html/2503.10256v2)
- **CleanGS (arXiv 2601.00913).** Post-hoc clean-up of a trained 3DGS scene "without retraining". It picks three views by mask reliability, baseline, viewing-direction diversity and sparse 3D support. A Gaussian is kept if it is visible and its centre projects inside the target mask in at least two selected views (README). It reports the best result on 5 of 6 photometric metrics (abstract) — [arXiv 2601.00913](https://arxiv.org/abs/2601.00913); [GitHub clean-gs](https://github.com/W-OK-E/clean-gs)
- **Training-free distractor filtering for feed-forward 3DGS (arXiv 2608.26951).** Removes Gaussian subsets only when rendering shows that removal improves agreement with the *other* input views. This is a leave-view-out style validation test applied to removal (search summary) — [arXiv 2608.26951](https://arxiv.org/pdf/2608.26951)
- **PhGS.** Post-hoc pruning and refinement for single-view feed-forward 3DGS — [arXiv 2609.20623](https://arxiv.org/pdf/2609.20623)
- **Nerfbusters (Warburg et al., ICCV 2023).** Post-hoc NeRF clean-up using a local 3D diffusion prior and a visibility mask. It introduces the two-capture evaluation (Q4) — [CVF](https://openaccess.thecvf.com/content/ICCV2023/html/Warburg_Nerfbusters_Removing_Ghostly_Artifacts_from_Casually_Captured_NeRFs_ICCV_2023_paper.html); [arXiv 2304.10532](https://arxiv.org/abs/2304.10532v1); [nerfstudio docs](https://docs.nerf.studio/nerfology/methods/nerfbusters.html)
- **Bayes' Rays (Goli et al., CVPR 2024).** Post-hoc uncertainty field for any pre-trained NeRF (Laplace approximation over spatial perturbations). Floaters are removed by thresholding uncertainty at render time. The comparison with Nerfbusters is qualitative — [CVF paper](https://openaccess.thecvf.com/content/CVPR2024/papers/Goli_Bayes_Rays_Uncertainty_Quantification_for_Neural_Radiance_Fields_CVPR_2024_paper.pdf); [arXiv 2309.03185](https://arxiv.org/pdf/2309.03185)
- **Optimize the Unseen.** Fast NeRF clean-up with a free-space prior. It notes that per-frame uncertainty filtering (Bayes' Rays) adds inference overhead — [arXiv 2412.12772](https://arxiv.org/html/2412.12772v3)
- **SpotLessSplats.** Distractor-robust 3DGS. It notes that PSNR and LPIPS may not show floaters as clearly as a rendered video does — [arXiv 2406.20055](https://arxiv.org/html/2406.20055v2)

### Inferences
- Visibility and multi-view checks in post-hoc tools (CleanGS) are used to *select* what to keep. They are not used to measure whether a removed primitive was fitted to the training views.
- The feed-forward distractor-filtering paper (2608.26951) is the closest in *logic* to N6: removal is accepted when it improves agreement with views other than the one that produced the primitive. But it is a filtering criterion in feed-forward 3DGS, not a measured train/held-out gap in per-scene optimised 3DGS.

### Gaps
- **Postshot.** No documentation on its clean-up tools came up. I cannot say what it offers.
- I did not find a widely used, named "Splat cleaning" script repository. Only CleanGS (GitHub) and SuperSplat came up.
- I did not read CleanGS's full experiments. I do not know whether it reports any training-view metrics.

## Q3. Does anyone measure train vs held-out PSNR after removing primitives, and is "floaters are overfitting" explicit?

### Takeaway
"Floaters / extra Gaussians come from overfitting the training views" is stated explicitly in several papers, especially sparse-view ones. Reporting **both** train and test PSNR with and without a *pruning* step exists in one place: EDC (arXiv 2411.10133v4) Table 5, one scene, during training. There train and test PSNR **both rose**, so it does not show the opposite-sign pattern N6 predicts. I found no paper that removes primitives *post hoc* from a converged model and reports training-view PSNR falling while held-out PSNR rises.

### Cited Findings
- **EDC (arXiv 2411.10133v4), Table 5, bicycle scene, Clone & Split rows.** Base 25.257 test / 25.128 train. With RAP 25.597 test / 25.368 train. The authors say RAP "significantly enhances generalization performance but does not notably improve training performance". It is one scene, one run, and the pruning happens during optimisation, not post hoc — [arXiv 2411.10133v4](https://arxiv.org/html/2411.10133v4)
- **Explicit overfitting framing:**
  - SparseGS: 3DGS overfits training views, which causes floaters and background collapse — [arXiv 2312.00206](https://arxiv.org/pdf/2312.00206)
  - CoR-GS: 3DGS "is prone to overfit the training views" — [arXiv 2405.12110](https://arxiv.org/abs/2405.12110v2)
  - EGSplat: primitives "can overfit the training images while remaining poorly constrained in 3D" — [arXiv 2612.05541](https://arxiv.org/html/2612.05541)
  - EDC: the "overfitted Gaussians" definition above — [arXiv 2411.10133v4](https://arxiv.org/html/2411.10133v4)
- **Train/test gap measured (but not via primitive removal).**
  - Dynamic 3DGS on D-NeRF: average train-test gap of 6.18 dB (up to about 11 dB), attributed to incoherent deformation rather than capacity. The authors found pruning "neither prevents nor exacerbates overfitting" in their experiments (search summary) — [arXiv 2604.16747](https://arxiv.org/html/2604.16747v2)
  - A non-peer-reviewed GitHub write-up: aggressive densification at 4 views raised train PSNR by 6.99 dB and lowered held-out PSNR by 1.34 dB (adding, not removing, Gaussians) — [GitHub bkuangs/gsplat](https://github.com/bkuangs/gsplat)
  - An MDPI Sensors paper uses the train-test gap as an overfitting signal (e.g. D²GS 28.44 train / 15.00 test) — [PMC12656154](https://pmc.ncbi.nlm.nih.gov/articles/PMC12656154/)
- **Contrary framing.** StableGS describes floaters as a spurious local minimum caused by colour–geometry conflict, an optimisation pathology (search summary) — [arXiv 2503.18458](https://arxiv.org/pdf/2503.18458v3). The gradient-scaling paper attributes floaters to gradient imbalance near cameras — [arXiv 2305.02756](https://arxiv.org/abs/2305.02756)

### Inferences
- Unlike N6's prediction, EDC's pruning made *both* splits better. A plausible reason is that pruning during training lets the remaining Gaussians re-fit. That means EDC is not a test of the "remove a converged floater → train worse, held-out better" prediction. It is also a warning: if R3 refit is used, the train-side drop may vanish.
- N6's prediction requires post-hoc removal from a converged model with no refit, measured on both splits. I found no paper doing exactly that.

### Gaps
- My search covered titles, abstracts and search snippets. A paper reporting this pattern could still be buried in a supplementary table, for example in compression/pruning papers such as LightGaussian, PUP-3DGS or Speedy-Splat, which I did not check. A targeted check of those supplements is recommended before claiming novelty.
- I did not verify ArtifactWorld (arXiv 2604.12251, cited in AGENTS.md) in this session for any train/test reporting.

## Q4. Standard train/test protocols and their known problems

### Takeaway
The de facto protocol holds out every 8th image of the capture trajectory (Mip-NeRF 360 and the 3DGS line of work). Nerfbusters argues this only tests small viewpoint changes, so floaters visible away from the trajectory go unmeasured. It proposes a second, independent capture for evaluation.

### Cited Findings
- Nerfbusters: current NeRF evaluation (e.g. Mip-NeRF 360) measures quality "at every 8th frame of the captured (training) trajectory", which only tests small viewpoint changes. It proposes two captures per scene (train and evaluate), 12 scenes, and metrics computed only in regions the training sequence covered — [arXiv 2304.10532](https://ar5iv.labs.arxiv.org/html/2304.10532); [CVF PDF](https://openaccess.thecvf.com/content/ICCV2023/papers/Warburg_Nerfbusters_Removing_Ghostly_Artifacts_from_Casually_Captured_NeRFs_ICCV_2023_paper.pdf)
- PSNR and LPIPS can under-report floaters compared with rendered videos — [SpotLessSplats arXiv 2406.20055](https://arxiv.org/html/2406.20055v2)
- Mip-NeRF 360 paper — [arXiv 2111.12077](https://arxiv.org/abs/2111.12077) (the abstract page does not state the hold-out rule; the every-8th attribution above comes from Nerfbusters)

### Inferences
- For N6, every-8th held-out views lie close to the training trajectory. A floater fitted to one training view may also be partly "supported" by a nearby test view, which biases toward finding a *small* held-out gain. Report this as a limitation, and if possible add a far-from-trajectory or second-capture split, as in Nerfbusters.
- Because floaters are under-measured by PSNR, a null held-out improvement would not by itself refute the premise. Pre-register this in the config.

### Gaps
- I did not confirm from the 3DGS paper (Kerbl et al. 2023) text in this session that it uses the every-8th split for Mip-NeRF 360, Tanks & Temples and Deep Blending.
- I found no source quantifying test-view leakage or pose-refinement issues in the every-8th protocol beyond Nerfbusters.

## Verdict on N6 (included in the notes for the report writer)

**Partially covered.**
- **Already in prior work:** the framing ("floaters / overfitted Gaussians come from fitting the training views") is explicit in SparseGS, CoR-GS, EGSplat and EDC. Reporting train and test PSNR with and without pruning exists in EDC (arXiv 2411.10133v4, Table 5, one scene).
- **Not found in prior work:** using post-hoc removal from a *converged* 3DGS model, without refit, as a *falsification test* of the overfitting premise. The prediction is opposite-sign effects (train PSNR down, held-out PSNR up), measured per removed set, and reported across scenes. EDC's single data point shows both splits rising, so it does not test this.
- **Closest prior work:** EDC / Recovery-Aware Pruning (Deng et al., [arXiv 2411.10133](https://arxiv.org/html/2411.10133v4)). Next closest in logic: training-free distractor filtering that accepts removals only if they improve agreement with other views ([arXiv 2608.26951](https://arxiv.org/pdf/2608.26951)). Next closest in framing: EGSplat ([arXiv 2612.05541](https://arxiv.org/html/2612.05541)).
- **Recommended wording:** claim the *test* (opposite-sign train/held-out effect of post-hoc removal as evidence for the overfitting mechanism), not the *framing*. Cite EDC, SparseGS and EGSplat for the framing, and StableGS as the competing optimisation-pathology view. Check the pruning/compression papers' supplements before finalising.
