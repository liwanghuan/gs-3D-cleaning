# Artefact taxonomies, benchmarks and evaluation methodology for 3DGS / NeRF (related work for novelty claim N2)

Research date: 2026-12-07. 16 search/fetch calls. Where only an abstract or a secondary summary was read, this is stated. "Not found" means not found in this search budget. It does not mean the work does not exist.

## Q1. What does ArtifactWorld (arXiv:2604.12251) do, and what other artefact taxonomies and benchmarks exist for 3DGS/NeRF?

### Takeaway
ArtifactWorld is a generative restoration paper. Its 9-class taxonomy (floater, dilation and needle are 3 of the 9) is used to synthesise degraded training videos, and all evaluation is in image space (PSNR/SSIM/LPIPS/FVD). It has no per-Gaussian or geometric evaluation. Other artefact benchmarks (Nerfbusters, GaussFlaw, 3DGS-QA, MUGSQA, 3DGS-IEval-15K) also label or score rendered images or videos, not primitives. The one per-Gaussian diagnostic tool found (Vis4GS) reports no quantitative validation of its scores.

### Cited Findings
**ArtifactWorld (Wang, Shi, Wu; v1 14 Apr 2026, v2 29 Sep 2026; accepted to ACM MM 2026)**
- It is a restoration method for sparse-view 3DGS built on a video diffusion backbone. An "isomorphic predictor" localises defects as an artefact heatmap, and "Artifact-Aware Triplet Fusion" guides the repair. The training set is 107.5K paired video clips. — [arXiv abs](https://arxiv.org/abs/2604.12251)
- The taxonomy has 9 types in 4 domains:
  - Geometric Structure: Floaters (high-opacity primitives in free space), Dilation (oversized, amorphous Gaussian blobs), Needles (spike-like, over-anisotropic Gaussians), Cracks (topological voids).
  - Rendering & Sampling: Aliasing, Blurring.
  - Dynamic & Temporal: Popping, Ghosting.
  - Photometric Radiance: Color Outliers.
  — [arXiv HTML v2](https://arxiv.org/html/2604.12251v2)
- Data comes from two sources:
  - Physics-based simulation: 25,616 paired clips from 16K pristine scenes. Artefacts are induced by sparse frame skipping, early checkpoints (1.5K–12K iterations) and parameter perturbations, e.g. 20% point dropout for Dilation, log-scale compression for Cracks and SH noise for Color Outliers. This yields 24,332 train clips and 1,284 benchmark clips.
  - Generative data flywheel: 4,385 pairs pseudo-labelled by a fine-tuned Q-Align VLM, and 83,188 clips synthesised by LTX-Video-2B from SpatialVID-HQ.
  — [arXiv HTML v2](https://arxiv.org/html/2604.12251v2)
- Evaluation:
  - 3D: DL3DV and Mip-NeRF 360 at 5/10/15% view ratios and 3 views.
  - 2D: the 1,284-clip ArtifactWorld Benchmark.
  - Metrics: PSNR/SSIM/LPIPS, plus CLIP-I and FVD.
  - The heatmap is validated only by Pearson r = 0.578 against an LPIPS-derived pseudo-ground-truth.
  - There is no depth, surface or per-Gaussian evaluation against geometry. The heatmap is frame and latent space, not per primitive.
  — [arXiv HTML v2](https://arxiv.org/html/2604.12251v2)

**Nerfbusters (Warburg et al., ICCV 2023)**
- The paper argues that the standard every-8th-frame hold-out only tests small viewpoint changes. It proposes capturing two trajectories per scene, one for training and one for evaluation. The dataset has 12 scenes. — [arXiv abs](https://arxiv.org/abs/2304.10532); [ICCV paper](https://openaccess.thecvf.com/content/ICCV2023/html/Warburg_Nerfbusters_Removing_Ghostly_Artifacts_from_Casually_Captured_NeRFs_ICCV_2023_paper.html)
- The pseudo-ground-truth depth, normals and visibility come from a NeRF trained on train+eval views combined.
- Visibility is computed by back-projecting each depth pixel and counting the training views that observe it.
- Evaluation is masked to regions co-observed in training views. A depth cutoff of 2× the largest inter-camera distance is applied.
- The metrics are:
  - Coverage (% of pixels kept)
  - Masked PSNR/SSIM/LPIPS
  - Depth MSE and disparity error
  - Normal angular error (mean, median, and % under 30°)
- The visibility loss penalises density in regions not seen by training views. It uses a frustum check that "does not handle occlusions".
- The authors report that hand-crafted regularisers did not remove floaters in this setting. This counts as a published negative finding about baselines.
— [arXiv HTML v3](https://arxiv.org/html/2304.10532v3)

**GaussFlaw (Shen et al., SJTU; arXiv 2611.02767, 2 Nov 2026)**
- It defines 8 flaw categories in 3 groups:
  - Geometric/Topological: Floater, Needle Stretch, Structure Missing.
  - Opacity/Blending: Transparent Haze, Ghosting.
  - Texture/Photometric: Over-smooth, High-frequency Blur, Specular Collapse.
- The dataset has 80,049 pixel-level artefact regions on 14,289 rendered images. The renders come from 3DGS, FastGS and HAC++ over 26 scenes and 468 checkpoints.
- Annotation was model-assisted and human-in-the-loop, with ">95%" expert cross-validation agreement.
- Labels are 2D masks. Gaussians are linked to diagnoses only during rectification, by projecting them into probe views. No ground-truth geometry is used.
— [arXiv HTML](https://arxiv.org/html/2611.02767)

**Perceptual quality-assessment datasets (image or video level)**
- 3DGS-QA (arXiv 2511.08032): 225 degraded reconstructions over 15 object types. It also proposes GSOQA, a no-reference predictor that operates on Gaussian primitives. Its distortions include blur, transparency inconsistency and geometric distortion. — [arXiv HTML](https://arxiv.org/html/2511.08032v1). Read via search snippet only.
- MUGSQA (arXiv 2511.06830): built around multiple input uncertainties, with multi-distance subjective viewing. — [arXiv HTML](https://arxiv.org/html/2511.06830v3). Snippet only.
- 3DGS-IEval-15K (ACM MM 2025): 15,200 images from compressed 3DGS, with 30 IQA metrics benchmarked. — [arXiv PDF](https://arxiv.org/pdf/2506.14642). Snippet only.
- GScomp-QA (arXiv 2605.26880): video-based subjective QA for compressed GS. — [arXiv PDF](https://arxiv.org/pdf/2605.26880). Snippet only.

**Per-Gaussian diagnostic tools**
- Vis4GS (Lin et al., NTHU; arXiv 2606.26985v2, 17 Jul 2026) defines three per-Gaussian scores:
  - View Coverage E_VC(g) = |visible views| / |V|. A low value suggests a floater.
  - Blur Artifact Score: footprint-weighted photometric loss.
  - Needle-like Artifact Score: an entropy-of-scales shape term × loss.
  - These are conceptually close to our `view_frac` and `anisotropy` features.
  - There is no quantitative validation against labels or geometry: no AUC, precision/recall or laser comparison. The only evaluation is a 13-person usability study (SUS 74.38 vs 59.58).
  — [arXiv HTML](https://arxiv.org/html/2606.26985)
- SplatAudit (KDD 2026 Undergraduate Consortium) gives each Gaussian a geometric-confidence value in [0,1], built from surface variation and mutual coverage, for pruning. The repo page says it works "without ground-truth geometry". It is evaluated on held-out PSNR/SSIM/LPIPS and a per-view Floater Artifact Score, on 7 Mip-NeRF 360 scenes with 24 training views. The repo page does not report precision/recall, AUC or depth stratification. — [GitHub](https://github.com/Gearoid522/SplatAudit); [paper PDF](https://kdd2026.kdd.org/wp-content/uploads/2026/09/14-SplatAudit-Reference-Free-Geometric-Auditing-of-Floater-Artifacts-in-3D-Gaussian-Splatting.pdf) (PDF not read).
- Bayes' Rays (Goli et al., CVPR 2024) computes post-hoc spatial uncertainty for a pretrained NeRF via a Laplace approximation, and removes floaters by thresholding the uncertainty field. Uncertainty is validated against depth error with AUSE (sparsification). — [arXiv](https://arxiv.org/pdf/2309.03185); [CVPR paper](https://openaccess.thecvf.com/content/CVPR2024/papers/Goli_Bayes_Rays_Uncertainty_Quantification_for_Neural_Radiance_Fields_CVPR_2024_paper.pdf)

### Inferences
- Our class names (floater, needle, dilation) match ArtifactWorld's "Geometric Structure" domain. ArtifactWorld has 4 geometric classes, though. Cracks is omitted in our project, and that should be stated.
- In every taxonomy found (ArtifactWorld, GaussFlaw), labels live in image space. The data is either synthesised by degradation or annotated on renders. None labels individual primitives against an independent 3D reference.
- Bayes' Rays is the clearest precedent for a post-hoc, no-retraining artefact signal validated against an independent geometric quantity (depth error). It is NeRF-based and per-pixel, not per-Gaussian.

### Gaps
- I did not open the full text of 3DGS-QA, MUGSQA, 3DGS-IEval-15K, GScomp-QA or the SplatAudit PDF. Their claims above come from search snippets or the repo page.
- I did not find a published benchmark called "NVS-QA" or "GS-QA" under those exact names. The closest are 3DGS-QA and MUGSQA.
- There may be other NeRF artefact-detection papers (e.g. NeRF-specific floater detectors) that this search did not surface.

## Q2. Has anyone evaluated individual Gaussians (not renders or meshes) against laser, LiDAR or Tanks and Temples ground truth?

### Takeaway
Geometric evaluation of 3DGS against laser or LiDAR is common, but it is always at the level of an extracted mesh or point cloud. Examples are 2DGS, GOF and others using the T&T F-score, and GauU-Scene V2 using LiDAR Chamfer distance. I found no work that assigns each Gaussian a label from a laser scan and uses it to evaluate per-primitive artefact signals.

### Cited Findings
- Tanks and Temples (Knapitsch, Park, Zhou, Koltun, ACM TOG 2017):
  - Ground truth was "captured using an industrial laser scanner". — [tanksandtemples.org](https://www.tanksandtemples.org/)
  - Secondary sources give the scanner as a FARO Focus 3D X330 with about 2 mm accuracy. — [search summary of 80.lv article](https://80.lv/articles/tanks-and-temples-benchmarking-large-scale-scene-reconstruction). Secondary, not verified in the original paper.
  - Precision is the % of reconstructed points within a threshold of the GT. Recall is the % of GT points within the threshold of the reconstruction. F is their harmonic mean. — [BP-MVSNet (uses the TnT protocol)](https://arxiv.org/pdf/2010.12436)
  - The per-scene thresholds were not verified from the original paper.
- 2DGS (Huang et al., SIGGRAPH 2024) extracts meshes by TSDF fusion of rendered median depth, using Open3D with voxel 0.004 and truncation 0.02. It reports the TnT F1 on Barn, Caterpillar, Courthouse, Ignatius, Meetingroom and Truck: 2DGS mean 0.32 vs 3DGS 0.09 (Table 2). DTU uses Chamfer distance. There is no per-Gaussian evaluation. — [arXiv HTML](https://arxiv.org/html/2403.17888)
- GOF and RaDe-GS are reported at TnT mean F1 0.46 and 0.45 in a later comparison table. — [Geometry-Grounded GS, arXiv 2601.17835](https://arxiv.org/pdf/2601.17835). Secondary table; numbers not checked against the GOF or PGSR originals.
- A later paper notes that TnT uses F1 because GT surfaces are not directly accessible, while DTU uses bidirectional Chamfer. — [2DGS-R, arXiv 2510.16837](https://arxiv.org/pdf/2510.16837)
- GauU-Scene V2 (arXiv 2404.04880) covers more than 6.5 km² of drone imagery with LiDAR GT. It finds that Chamfer-distance results contradict PSNR/SSIM/LPIPS, and concludes that image-based metrics are unreliable for judging geometry. — [arXiv abs](https://arxiv.org/abs/2404.04880). Abstract only.
- PLS-GS (arXiv 2611.10699) follows CityGaussianV2:
  - It uses a visibility-based crop of the LiDAR GT and a 0.35 m voxel downsample.
  - τ = 1.5 × the mean NN distance of the downsampled cloud.
  - It reports P/R/F at τ plus bidirectional Chamfer.
  - This is a scene-statistics-derived threshold, analogous to our median-spacing rule.
  — [arXiv HTML](https://arxiv.org/html/2611.10699). Via search snippet.
- TV-SGS (arXiv 2609.07734) reports precision, recall and F1 of splat centres against GT point clouds. This is the closest to primitive-level geometric scoring I found, but it is an aggregate accuracy metric, not a per-primitive artefact label. — [arXiv PDF](https://arxiv.org/pdf/2609.07734). Via search snippet only.
- ETH3D (Schöps et al., CVPR 2017) uses laser-scan GT, keeps only laser points seen in ≥2 images, and scores accuracy, completeness and F-score at distance thresholds. — [CVPR paper](https://openaccess.thecvf.com/content_cvpr_2017/papers/Schops_A_Multi-View_Stereo_CVPR_2017_paper.pdf); [dataset-pipeline](https://github.com/ETH3D/dataset-pipeline)

### Inferences
- How the standard T&T F-score differs from our per-Gaussian laser label:
  - The F-score is an aggregate set-level metric over points sampled from a fused mesh or depth.
  - It is computed after TSDF fusion, which itself discards low-opacity and isolated primitives.
  - It cannot attribute error to individual primitives, and it gives no labelled set on which to compute a feature's AUC.
- Our label assigns each Gaussian centre supported/unsupported by distance to the laser scan. That turns T&T GT into a classification target. I found no precedent for this.
- TV-SGS's splat-centre precision is the nearest relative. It treats Gaussian centres as a point cloud for an aggregate P/R, and does not use it to validate artefact features.

### Gaps
- I did not read the GOF or PGSR originals, or the Knapitsch 2017 paper (per-scene thresholds, scanner specs).
- I could not confirm whether any 2025–2026 LiDAR-supervised GS paper (driving or aerial) reports per-Gaussian distance distributions as a diagnostic.

## Q3. Is SfM/COLMAP geometry used as pseudo-GT for "supported" geometry, and has that label's precision/recall been quantified?

### Takeaway
SfM points are widely used as initialisation and as distance references for adding points. Monocular depth and NeRFs trained on extra views are used as pseudo-GT. I found no paper that uses distance to COLMAP points as a per-Gaussian "supported" label and measures its precision/recall against laser GT.

### Cited Findings
- CoMapGS (CVPR 2025) adds MASt3R points only where they are far from existing COLMAP points, by NN distance. The distance-to-SfM criterion is used to add points, not to label or prune them. — [CVPR paper](https://openaccess.thecvf.com/content/CVPR2025/papers/Jang_CoMapGS_Covisibility_Map-based_Gaussian_Splatting_for_Sparse_Novel_View_Synthesis_CVPR_2025_paper.pdf)
- SparseGS uses monocular depth as pseudo-GT and prunes floaters with a post-training depth-based heuristic. — [arXiv HTML](https://arxiv.org/html/2312.00206v1)
- Sparse-view COLMAP clouds can be very small, with high non-uniformity and low recall:
  - 1,342 points for a 16-image 360° scene. — [LM-Gaussian](https://arxiv.org/html/2409.03456)
  - 1,028 COLMAP points vs about 1M from a dense alternative. — [Pi-GS](https://arxiv.org/pdf/2602.03327)
- Nerfbusters' pseudo-GT is a NeRF trained on train+eval views, not SfM. — [arXiv HTML v3](https://arxiv.org/html/2304.10532v3)
- SplatAudit explicitly claims to work without ground-truth geometry. — [GitHub](https://github.com/Gearoid522/SplatAudit)

### Inferences
- Our quantified label validation (97.6% precision / 35.2% recall of the SfM-distance label against the laser on truck) appears to have no direct published counterpart. The low recall agrees with the published evidence that SfM clouds are sparse. The init-confound analysis (T3) also addresses a dependence that the papers above do not discuss.

### Gaps
- I found no paper that measures how well SfM sparse points cover laser GT, in an ETH3D- or T&T-style accuracy/completeness evaluation of the sparse cloud itself. Such work may exist in photogrammetry or ISPRS venues outside this search.

## Q4. Do 3D reconstruction or neural rendering papers control for depth or camera-distance confounding in per-element signals? Is there pre-registration or negative-result reporting in 3D vision?

### Takeaway
I found no neural-rendering paper that stratifies per-element signal evaluation by depth or camera distance. Uncertainty work correlates signals with depth error (AUSE) but does not stratify. Pre-registration and negative-result venues exist in ML, with a pilot in computer vision, but I found none specific to 3D reconstruction or 3DGS.

### Cited Findings
- Bayes' Rays validates uncertainty with AUSE against depth error. The supplement notes that AUSE is not influenced by scene scale or absolute variance. That is scale invariance, not stratification by depth. — [arXiv](https://arxiv.org/pdf/2309.03185); [CVPR supplement](https://openaccess.thecvf.com/content/CVPR2024/supplemental/Goli_Bayes_Rays_Uncertainty_CVPR_2024_supplemental.pdf)
- Nerfbusters masks out pixels beyond 2× the max camera-baseline distance. This is depth truncation, not stratified analysis. — [arXiv HTML v3](https://arxiv.org/html/2304.10532v3)
- ProvNeRF states that camera baseline distance and camera placement strongly affect sparse-view reconstruction and are often ignored. — [arXiv 2312.02350](https://www.arxiv.org/abs/2312.02350v1). Via search snippet.
- Pre-registration:
  - NeurIPS 2020 workshop "The pre-registration experiment" (organisers incl. Albanie, Henriques, Varol) was framed as a full pilot that followed a "small-scale trial of pre-registration in computer vision". — [NeurIPS 2020](https://neurips.cc/virtual/2020/workshop/16158)
  - The 2021 edition ran a full pre-registration review cycle, with papers reviewed without results. — [NeurIPS 2021](https://neurips.cc/virtual/2021/workshop/21885)
- Negative results: the "I Can't Believe It's Not Better" workshops target negative or unexpected results.
  - 2020: probabilistic ML. — [ICBINB 2020 CFP](https://i-cant-believe-its-not-better.github.io/neurips2020/cfp)
  - 2022: "Understanding Deep Learning Through Empirical Falsification". — [NeurIPS 2022](https://neurips.cc/virtual/2022/workshop/49960)
- GauU-Scene V2 reports that image metrics contradict geometric ones, a published "the standard metric misleads" finding in GS/NeRF. — [arXiv abs](https://arxiv.org/abs/2404.04880)

### Inferences
- Depth-stratified AUC and a cross-scene sign-stability rule look unprecedented in the 3DGS artefact literature found here. Stratification is standard in statistics and epidemiology, but I have no 3D-vision citation for it.
- Pre-registration is an established ML practice with a CV pilot, so it should be cited as adopted practice, not claimed as new. Its application to 3DGS artefact measurement appears new.

### Gaps
- I did not identify what the "small-scale trial of pre-registration in computer vision" was (possibly a CVPR or BMVC workshop). I found nothing on 2023–2026 editions.
- I did not search ISPRS or photogrammetry literature specifically for depth-stratified accuracy reporting. Accuracy as a function of range is common for laser and photogrammetric products, but no citation was obtained.

---

**Verdict on N2: partially covered, novel as a combination.**
- Already done elsewhere, so cite and do not claim:
  - Laser-GT geometric evaluation of GS (T&T F-score in 2DGS, GOF and others; LiDAR Chamfer in GauU-Scene V2).
  - Evaluating a post-hoc artefact or uncertainty signal against an independent geometric quantity (Bayes' Rays, AUSE vs depth error).
  - Masking or protocol design against viewpoint bias (Nerfbusters).
  - Pre-registration and negative-result reporting as ML practices (NeurIPS pre-registration workshops, ICBINB).
- Not found anywhere:
  - A per-Gaussian laser-derived label used to compute AUCs of artefact features.
  - Quantified precision/recall of an SfM-distance "supported" label against laser.
  - Depth-stratified AUC.
  - A cross-scene sign-stability rule.
- Closest prior work:
  - Vis4GS (arXiv 2606.26985): near-identical per-Gaussian features (view coverage, needle score), but no quantitative validation.
  - SplatAudit (KDD 2026 UC): per-Gaussian confidence, evaluated only by held-out image metrics.
  - Bayes' Rays (CVPR 2024): post-hoc signal validated against geometry, but NeRF and per-pixel.
  - Nerfbusters (ICCV 2023): artefact-focused evaluation protocol in image space.
- This verdict rests on a 16-query search and should be rechecked before submission.
