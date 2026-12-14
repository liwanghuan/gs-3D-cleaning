# Needle artefacts vs real thin structures in 3DGS: related work for novelty claim N3

Scope: how 3DGS/NeRF work handles highly anisotropic "needle"/"spiky" Gaussians, how thin structures (wires, hair, branches) are preserved, whether anyone quantifies the needle-vs-thin-structure ambiguity, and which wire datasets have 3D ground truth. Searched December 2026. About 15 searches and fetches. Where a claim comes only from a search snippet and not from reading the paper, it is marked **[snippet only]**.

## Q1. Which methods regularise anisotropy or scale ratio, and do they report any effect on thin structures?

### Takeaway
Anisotropy regularisers exist: the PhysGaussian scale-ratio hinge (and its reuses) and the effective-rank (erank) regulariser. They are applied during training and give the same penalty to every elongated Gaussian. The erank paper is the only one found that addresses thin structures directly. It claims qualitatively that its regulariser "adaptively preserves" elongated Gaussians where they are needed, and it lists scenes dominated by thin structures as a limitation. None of these papers measures how many real thin structures the regulariser damages. Mip-Splatting is not an anisotropy regulariser: it bounds Gaussian size by sampling rate.

### Cited Findings
- **Original 3DGS.** The authors say anisotropic Gaussians allow modelling of fine structures. The search summary also says the paper mentions elongated or "splotchy" artefacts and applies no shape regularisation by default [snippet only]. — [Kerbl et al., 3DGS, arXiv 2308.04079](https://arxiv.org/pdf/2308.04079)
- **Effective-rank regularisation (Hyung et al., NeurIPS 2024).**
  - Finding: Gaussians in 3DGS, SuGaR and 2DGS converge towards effective rank ≈ 1, i.e. needle-like shapes, which cause spiky artefacts in novel views.
  - Regulariser (Eq. 10): λ_erank · max(−log(erank(G_k) − 1 + ε), 0) + s₃, with λ_erank = 0.01 and ε = 1e-5, applied from iteration 7000. It is active only when erank < 2, and the penalty "increases exponentially as the effective rank nears 1."
  — [arXiv 2406.11672 (HTML v3)](https://arxiv.org/html/2406.11672v3); [NeurIPS 2024 paper](https://proceedings.neurips.cc/paper_files/paper/2024/file/c73052b864497e078db340c9f6fa4ab5-Paper-Conference.pdf)
- **Erank: what it says about thin structures.**
  - Sec. 4.1 says erank < 2 is needed to represent "thin and elongated objects and patterns."
  - Sec. 5.2 says the method "adaptively preserves some elongated Gaussians when necessary."
  - The Fig. 7 caption says the method "effectively represents thin objects."
  - All of this evidence is qualitative.
  — [arXiv 2406.11672v3](https://arxiv.org/html/2406.11672v3)
- **Erank limitation.** The paper says the method "may not be optimal for extreme scenes dominated by thin objects and structures." It also notes that the regulariser acts on individual Gaussians without scene-level structure, and that λ is set by hand. — [arXiv 2406.11672v3](https://arxiv.org/html/2406.11672v3)
- **Erank needle counts.** The only counts are raw numbers in Table 5 (DTU scan 37, threshold erank < 1.04):
  - 3DGS: 3,170 needles at 15k iterations and 16,320 at 30k.
  - 3DGS + erank: 28 at 15k and 23 at 30k.
  - No total Gaussian count is given, so no fraction can be derived.
  - No count separates needles that were artefacts from needles that were real thin structure.
  — [arXiv 2406.11672v3](https://arxiv.org/html/2406.11672v3)
- **PhysGaussian (Xie et al., CVPR 2024), Eq. 12.**
  - Loss: L_aniso = mean over Gaussians of max{max(S_p)/min(S_p), r} − r. It "constrains that the ratio between the major axis length and minor axis length does not exceed r."
  - No numeric r is given in the paper.
  - Targeted artefact: "excessively slender Gaussian kernels can lead to burr-like visual artifacts," and "plush artifacts" under large deformation.
  - The paper does not discuss thin structures.
  — [arXiv 2311.12198v3](https://arxiv.org/html/2311.12198v3)
- **Reuses of the PhysGaussian hinge** [snippet only]:
  - KeyGS uses it "preventing [Gaussians] from becoming spiky." — [arXiv 2412.20767](https://arxiv.org/pdf/2412.20767)
  - A UAV landslide paper sets r = 3. — [arXiv 2605.10715](https://arxiv.org/pdf/2605.10715)
  - An urban-scene paper uses a variant with the median scale in place of the minimum. — [arXiv 2507.23006](https://arxiv.org/pdf/2507.23006)
  - None of these reports effects on thin structures in the snippets.
- **Mip-Splatting (Yu et al., CVPR 2024).** Its 3D smoothing filter limits Gaussian size based on the maximal sampling frequency of the input views, and a 2D Mip filter replaces the dilation step. The abstract does not mention anisotropy or thin structures. — [arXiv 2311.16493](https://arxiv.org/abs/2311.16493)
- **MILo (mesh-in-the-loop).** It adds an anti-erosion loss aimed at preserving thin structures during surface extraction [snippet only]. — [arXiv 2506.24096](https://arxiv.org/html/2506.24096)
- **GaussFlaw.** It "rectifies" Needle Stretch by scaling down the largest Gaussian axis. This is a blanket geometric fix, applied after 2D detection. — [arXiv 2611.02767](https://arxiv.org/html/2611.02767)

### Inferences
- Every regulariser found treats anisotropy as a prior to be imposed during training. None treats it as evidence to be audited after training. Their thin-structure claims are qualitative figure crops, plus one stated limitation (erank).
- PhysGaussian should be cited as a scale-ratio hinge with r left free. Mip-Splatting should not be cited as "scale regularisation against needles": it is a frequency/size bound.

### Gaps
- I found no paper that reports a per-scene count of real thin-structure Gaussians suppressed by an anisotropy regulariser.
- I did not check AbsGS, Mini-Splatting, or the 2DGS/RaDe-GS family for explicit needle discussion.

## Q2. Which methods aim to preserve or reconstruct thin structures (wires, power lines, hair, vegetation)?

### Takeaway
Thin-structure methods change the primitive (curves, strands, cylinders, chained Gaussians) or add domain priors such as segmentation or plant structure. They work on known-category objects (hair, plants, curves/edges, power towers). None of them classifies the anisotropic Gaussians already present in a generic trained scene.

### Cited Findings
- **Curve-Aware Gaussian Splatting (ICCV 2025).** It optimises parametric curves bound to 3D Gaussians in one stage. Code: github.com/zhirui-gao/Curve-Gaussian [snippet only]. — [ICCV 2025 paper](https://openaccess.thecvf.com/content/ICCV2025/papers/Gao_Curve-Aware_Gaussian_Splatting_for_3D_Parametric_Curve_Reconstruction_ICCV_2025_paper.pdf)
- **SGCR.** It uses spherical Gaussians to reconstruct 3D edge curves from 2D supervision only [snippet only]. — [arXiv 2505.04668](https://arxiv.org/pdf/2505.04668)
- **Other curve and wireframe work** [snippet only]:
  - FrameTwin targets curve-anchored Gaussians for wireframe objects. — [arXiv 2605.09362](https://arxiv.org/pdf/2605.09362)
  - EdgeGaussians (WACV 2025) and SeCuRe (TVCG 2025) appear in the reference lists of these papers.
- **Hair.**
  - GaussianHair models each strand as linked cylindrical Gaussians. — [arXiv 2402.10483](https://arxiv.org/abs/2402.10483)
  - Gaussian Haircut (ECCV 2024) uses strand-aligned 3D Gaussians. The search summary says it notes that learned Gaussians tend to align with hair strands without extra supervision [snippet only]. — [ECCV 2024 paper](https://www.ecva.net/papers/eccv_2024/papers_ECCV/papers/02505.pdf)
  - HairGS (BMVC 2025) merges Gaussian segments into strands and proposes a topology metric. It suggests the method could extend to cables and wires, but this is a proposal, not a tested result. — [arXiv 2509.07774](https://arxiv.org/pdf/2509.07774); [BMVC 2025 PDF](https://bmva-archive.org.uk/bmvc/2025/assets/papers/Paper_1220/paper.pdf)
- **Vegetation.** GaussianPlant uses structure-aligned, hierarchical Gaussians for plants [snippet only]. — [arXiv 2512.14087](https://arxiv.org/pdf/2512.14087)
- **NeRF for transmission lines (PL-NeRF, Sensors 2023).** It targets thin conductors that fade or vanish with distance [snippet only]. — [doi:10.3390/s23239537](https://doi.org/10.3390/s23239537)
- **3DGS for power towers from UAV oblique imagery (Sustainability 2026).** It reports good preservation of "angle steel and power lines," and says thin cables are a bottleneck for oblique photogrammetry [snippet only]. — [MDPI 2071-1050/18/2/726](https://www.mdpi.com/2071-1050/18/2/726)
- **Cesium blog (vendor, promotional).** It claims splats handle cables and power lines better than photogrammetry. This is not peer reviewed. — [Cesium blog 2026-04-27](https://cesium.com/blog/2026/04/27/3d-gaussian-splats-lod/)
- **Metric–phase fields (arXiv Oct 2026).** A volume-rendering method for thin structures. I saw only the title. — [arXiv 2610.13088](https://arxiv.org/pdf/2610.13088)

### Inferences
- These methods assume the thin structure's category is known, or they change the representation. They are complementary to N3: N3 works on the vanilla 3DGS output, where wires and needles share one primitive type.

### Gaps
- I found no peer-reviewed 3DGS method that reconstructs overhead power-line conductors specifically from UAV images. The search summary also found none.

## Q3. Has anyone quantified how often pruning, regularisation or cleaning removes real thin structures, or measured the size of the set geometry cannot classify?

### Takeaway
Many pruning and floater papers acknowledge that real thin structures look like artefacts (low opacity, isolation, small scale) and add hand-set "guards." I found none that counts wrongly removed thin structures, and none that defines or measures an ambiguous set. The closest work is TIDI-GS (heuristic guards that protect elongated Gaussians, never validated) and GaussFlaw (human-annotated 2D "Needle Stretch" label, with no discussion of confusion with real wires).

### Cited Findings
- **TIDI-GS (arXiv 2601.09291).**
  - It acknowledges that "aggressive pruning … could unintentionally destroy legitimate fine structures that may share characteristics with floaters."
  - It protects candidates using guards: a very small scale indicates a "wire-like object," and anisotropy indicates planar structure. Guard thresholds are "set adaptively based on the distribution of features," but no values are given.
  - It reports no count or rate of wrongly removed thin-structure Gaussians, and it never checks the guard-protected set (M_detail).
  - Its Table III ablation labelling looks inconsistent.
  — [arXiv 2601.09291](https://arxiv.org/html/2601.09291)
- **GaussFlaw (arXiv 2611.02767, 2 Nov 2026, SJTU, preprint).**
  - GaussFlaw-80K contains 80,049 artefact regions on 14,289 rendered images, with 8 labels including "Needle Stretch" ("thin and elongated spike-like structures").
  - Annotations are 2D image-space masks, not per Gaussian.
  - Only an aggregate agreement figure is reported: "over 95% annotation agreement." Annotators corrected the labels of 15.3% of model-proposed regions.
  - There is no per-class confusion matrix and no discussion of needles vs real wires or branches.
  — [arXiv 2611.02767](https://arxiv.org/html/2611.02767)
- **LightGaussian.** Volume-only importance "tends to overemphasize background Gaussians, leading to excessive pruning of Gaussians modeling fine geometry." This is qualitative [snippet only]. — [arXiv 2311.17245](https://arxiv.org/pdf/2311.17245)
- **Camera-agnostic Beta-evidence pruning.** Descriptor-only pruning causes artefacts in thin structures, and Beta evidence improves "preservation of fine structures." This is qualitative [snippet only]. — [arXiv 2603.21933](https://arxiv.org/html/2603.21933v1)
- **Structure-aware importance pruning (Computers & Graphics 2026).** It says passive schemes remove primitives "critical for reconstructing geometric boundaries and fine details" [snippet only]. — [ScienceDirect S0097849326001743](https://www.sciencedirect.com/science/article/abs/pii/S0097849326001743)
- **Detail preservation is judged by image crops.**
  - GaussianPOP uses crops of the bicycle spokes, and argues for a downsampled-input protocol for detail evaluation (bicycle PSNR 25.6 → 25.2 dB) [snippet only]. — [arXiv 2602.06830](https://arxiv.org/html/2602.06830)
  - PUP 3D-GS compares fine-detail loss against LightGaussian visually [snippet only]. — [CVPR 2025](https://openaccess.thecvf.com/content/CVPR2025/papers/Hanson_PUP_3D-GS_Principled_Uncertainty_Pruning_for_3D_Gaussian_Splatting_CVPR_2025_paper.pdf)
- **Vis4GS.** A visual-analytics tool with a per-Gaussian "View Coverage" measure, used as a proxy for under-constrained Gaussians and possible floaters. It is human-in-the-loop inspection, but the search snippet did not show it measuring a needle/wire ambiguous set [snippet only]. — [arXiv 2606.26985](https://arxiv.org/html/2606.26985)

### Inferences
- The ambiguity is widely acknowledged as a reason for heuristics (guards, structure-aware importance). It is not measured. Reporting the fraction of top-anisotropy Gaussians that fall in an evidence-ambiguous band, per scene, and routing that set to a human, does not appear in any work found.
- GaussFlaw is the nearest human-review precedent. It labels rendered 2D regions, not primitives, and it does not report needle-vs-wire confusion.

### Gaps
- I did not read the full text of LightGaussian, PUP 3D-GS, Vis4GS or the structure-aware pruning paper. A table that counts thin-structure loss could exist in a supplement.
- GaussFlaw's per-class statistics are in its supplementary material, which I did not access.
- I did not read ArtifactWorld (arXiv:2604.12251), the project's taxonomy source, for this question. It should be checked directly for any needle-vs-thin-structure discussion.

## Q4. Are there power-line or wire datasets with 3D ground truth relevant to splats?

### Takeaway
There are 2D image wire-segmentation datasets (TTPLA) and LiDAR power-line benchmarks with conductor references. I found no public dataset that pairs multi-view images, suitable for training 3DGS, with 3D wire ground truth.

### Cited Findings
- **TTPLA (ACCV 2020).** 1,100 aerial images at 3840×2160 with 8,987 instance masks of towers and power lines, in COCO format. The images come from UAV video according to Dataset Ninja. Dataset Ninja lists 1,234 images, which conflicts with the paper. Labels are 2D only. — [arXiv 2010.10032](https://arxiv.org/pdf/2010.10032); [GitHub r3ab/ttpla_dataset](https://github.com/R3ab/ttpla_dataset); [Dataset Ninja](https://datasetninja.com/ttpla)
- **Gaha et al., "Robust Reconstruction of Power Lines from Incomplete Mobile and Aerial LiDAR Data" (arXiv 2611.05197).**
  - Mobile LiDAR: HQ-2025, 154.5M annotated points (train 91.0M, val 24.4M, test 39.1M).
  - Aerial LiDAR: 10,870 spans over 382 km (RIEGL VQ-1460, 1–30 pts/m²), with 23,372 provider-supplied reference conductors, described as "reference annotations rather than error-free ground truth."
  - Release: github.com/varen-project. No license is stated, and no camera images are described.
  — [arXiv 2611.05197](https://arxiv.org/html/2611.05197v1)
- **UAV image-based wire reconstruction for corridor clearance (Remote Sensing 2020)** [snippet only]. — [doi:10.3390/rs12223698](https://doi.org/10.3390/rs12223698)
- **UAV oblique imagery + LiDAR for transmission lines (SPIE 2025)** [snippet only]. — [SPIE 13551](https://www.spiedigitallibrary.org/conference-proceedings-of-spie/13551/135510R/Three-dimensional-reconstruction-of-power-transmission-lines-using-UAV-oblique/10.1117/12.3059705.short)
- **UAV LiDAR power-line extraction.** Reports a 98.18% average extraction rate against manual extraction on six non-public datasets [snippet only]. — [d-nb.info PDF](https://d-nb.info/1195145918/34)

### Inferences
- A paired image and 3D-wire dataset would let someone turn the ambiguous band into a measured precision for thin structures. Building one would mean co-registering UAV imagery with a LiDAR conductor reference, for example from the varen-project data if images exist. That is out of this project's no-training scope, but it is worth naming as future validation.
- The project's own L2 laser labels (see project memory) may already be the closest substitute for its scenes.

### Gaps
- I did not search for WireSegHR, other wire-segmentation sets, or TS40K / other railway-catenary LiDAR sets.
- I did not confirm whether any 3D-GT wire dataset includes calibrated multi-view images.

## Verdict on N3

**Partially covered: the problem is acknowledged, but measuring it is novel as far as this search reached.**

- **Already covered.** The literature knows that real thin structures and needle or floater artefacts share geometric signatures:
  - Erank lists thin-dominated scenes as a limitation.
  - TIDI-GS adds a "wire-like object" guard.
  - LightGaussian and several pruning papers note that fine geometry gets over-pruned.
  - GaussFlaw has humans label "Needle Stretch" in rendered images.

  So "geometry alone is ambiguous" is not a new observation.
- **Apparently novel** (no prior work found):
  1. Explicitly declining to resolve the ambiguity geometrically.
  2. Measuring, per scene, the size of the ambiguous set among top-anisotropy Gaussians, using evidence-band bounds fixed before looking at the outcome (36–79% across 5 scenes).
  3. Routing that whole set to human review at the primitive level.
- **Closest prior work:**
  - **TIDI-GS** ([arXiv 2601.09291](https://arxiv.org/html/2601.09291)): per-Gaussian floater signals with thin-structure guards. It resolves the ambiguity heuristically and never measures it.
  - **GaussFlaw** ([arXiv 2611.02767](https://arxiv.org/html/2611.02767)): human-annotated Needle Stretch, but in 2D image space and without needle/wire confusion analysis.
  - **Effective-rank regularisation** ([arXiv 2406.11672](https://arxiv.org/html/2406.11672v3)): the canonical needle paper. It acknowledges thin structures and claims adaptive preservation, but only qualitatively.
- **Recommended wording.** Do not claim to be "the first to note the ambiguity." Claim instead "first to quantify the size of the geometrically unresolvable set and route it to review." Before finalising, check ArtifactWorld, Vis4GS and the GaussFlaw supplement.
