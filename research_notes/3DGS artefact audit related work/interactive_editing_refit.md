# Interactive / semi-automatic 3DGS editing and cleaning, review interfaces, and local refit after edits

Research date: 2026-12-07. About 17 search/fetch calls. Every claim carries a URL. Where a detail came only from a search-engine snippet and not from a fetched page, that is marked "(snippet only)". Items I could not verify are listed under Gaps.

## Q1. Which tools and papers support interactive 3DGS cleaning or selection, and how does the user decide what to delete?

### Takeaway
Interactive 3DGS selection is mature, but every tool frames it as selection by **user intent** (an object, or a region a person draws), not as **artefact adjudication**. The user decides what to delete by looking at renders from viewpoints they pick freely. None of the tools I found requires wide-baseline views, measures whether a reviewer's call depends on the viewpoint, or flags a selection as "not judgeable".

### Cited Findings
- **SuperSplat (PlayCanvas), manual editor.**
  - Selection uses 2D tools (rectangle, brush, lasso/polygon) and 3D tools (sphere, box). Shift adds to a selection, Ctrl subtracts, and Shift+Ctrl intersects. Delete or Backspace removes the selection, and Select > Invert followed by delete isolates a region. — [PlayCanvas docs: Editing splats](https://developer.playcanvas.com/user-manual/supersplat/editor/editing-splats/); [Keyboard shortcuts](https://developer.playcanvas.com/user-manual/supersplat/editor/keyboard-shortcuts/)
  - Locking (H) protects Gaussians from being selected or deleted. Lock, unlock, delete and reset are recorded in the edit history and can be undone. Removing a whole Scene Manager row cannot be undone. — [PlayCanvas docs: Editing splats](https://developer.playcanvas.com/user-manual/supersplat/editor/editing-splats/)
  - PlayCanvas positions the editor for manual cleanup, noting that generated splats often contain floaters. — [PlayCanvas: Gaussian splatting editing](https://developer.playcanvas.com/user-manual/gaussian-splatting/editing/)
  - SuperSplat 3.0 was rebuilt on WebGPU, so older documentation may not match the current UI. — [PlayCanvas blog](https://blog.playcanvas.com/new-in-supersplat-editor-3-0-rebuilt-on-webgpu)
  - In SuperSplat, the reviewer chooses what to delete purely by eye, from any orbit viewpoint. The docs mention no view guidance.
- **ArtisanGS (Fuji Tsang et al., NVIDIA / U. Toronto, arXiv 2602.10173, Feb 2026).**
  - Tools: SAM click masks, manual painting, bounding boxes, and New/Add/Subtract/Intersect modes. Masks are lifted to 3D by frustum projection or by depth projection. — [arXiv 2602.10173](https://arxiv.org/html/2602.10173)
  - A 2D mask is auto-tracked across about 50 views with the Cutie tracker and aggregated into a 3D Gaussian mask. Users browse the propagated masks across views, add corrective masks in any view, and can "diagnose the cause of error in the 3d aggregation". — [arXiv 2602.10173](https://arxiv.org/html/2602.10173)
  - The paper compares training views with automatically generated turnaround views as annotation sources. — [arXiv 2602.10173](https://arxiv.org/html/2602.10173)
  - Evaluation: NVOS benchmark against FlashSplat, GaussianCut, SAGA and others, plus qualitative comparison with GaussianEditor, GARField and SuperSplat. **No user study** is reported, and undo or logging is not mentioned. — [arXiv 2602.10173](https://arxiv.org/html/2602.10173)
  - Floater or artefact cleanup is not addressed. — [arXiv 2602.10173](https://arxiv.org/html/2602.10173)
- **GaussianEditor (Chen et al., CVPR 2024).**
  - "Gaussian semantic tracing" unprojects 2D segmentation masks onto Gaussians as semantic tags, which follow the Gaussians through editing. — [CVPR 2024 paper](https://openaccess.thecvf.com/content/CVPR2024/html/Chen_GaussianEditor_Swift_and_Controllable_3D_Editing_with_Gaussian_Splatting_CVPR_2024_paper.html); [arXiv 2311.14521](https://arxiv.org/html/2311.14521v4)
  - Hierarchical GS groups Gaussians into "generations" by densification order to stabilise editing under generative guidance. — [arXiv 2311.14521](https://arxiv.org/html/2311.14521v4)
  - The authors report a 5–10 minute edit, and the method includes 3D inpainting for object removal and addition. — [arXiv 2311.14521](https://arxiv.org/html/2311.14521v4)
- **Gaussian Grouping (Ye et al., ECCV 2024, arXiv 2312.00732).** Each Gaussian carries an Identity Encoding, so Gaussians are grouped by object or stuff membership. Edits (removal, inpainting, colorization, style transfer, recomposition) target whole groups. — [arXiv 2312.00732](https://arxiv.org/abs/2312.00732)
- **SAGA, Segment Any 3D Gaussians (arXiv 2312.00860).** Promptable segmentation: 2D visual prompts return the matching 3D Gaussians in about 4 ms. Each Gaussian carries an affinity feature, and a scale-gate (inspired by GARField) handles granularity. — [arXiv 2312.00860](https://arxiv.org/html/2312.00860v3)
- **Feature 3DGS (Zhou et al., arXiv 2312.03203).** Distils features from 2D foundation models into arbitrary-dimension per-Gaussian feature fields, which enables promptable or semantic selection. — [arXiv 2312.03203](https://arxiv.org/abs/2312.03203); [project page](https://feature-3dgs.github.io/)
- **GaussCtrl (Wu et al., ECCV 2024, arXiv 2403.08733).** Text-driven editing that edits all training images together, with depth-conditioned ControlNet and attention-based latent alignment. The authors say it struggles with large geometry edits. It is a generative editor, not a cleanup or selection tool. — [arXiv 2403.08733](https://arxiv.org/html/2403.08733v4); [ECCV 2024 poster](https://eccv2024.ecva.net/virtual/2024/poster/2050)
- **REALM (arXiv 2510.16410).** An MLLM-agent framework for reasoning segmentation and editing on 3DGS (removal, replacement, style transfer). It renders novel views for the MLLM to reason over. It targets objects, not reconstruction artefacts. — [arXiv 2510.16410](https://arxiv.org/html/2510.16410v2)
- **Automated cleanup methods, which have no human in the loop:**
  - TIDI-GS removes floaters periodically during training, using multi-view consistency, spatial relations and a learned importance score, and states that it protects thin structures. — [arXiv 2601.09291](https://arxiv.org/html/2601.09291v2)
  - Clean-GS applies whitelist filtering, depth-buffered colour validation and neighbour outlier removal in sequence. — [arXiv 2601.00913](https://arxiv.org/html/2601.00913v1)
  - PCAsplat reports that manual pruning (e.g. filtering Gaussians beneath the ground) can degrade surface opacity and introduce transparency. — [arXiv 2610.11011](https://arxiv.org/pdf/2610.11011)

### Inferences
- In all of these tools, the unit of review is an object, segment or region chosen by user intent. The question "is this primitive real or an artefact?" does not appear as an interface task anywhere I looked.
- ArtisanGS is the closest to a structured multi-view review: masks are propagated across about 50 views and inspected by the user. Even there, the views serve to propagate a segmentation. They are not selected for baseline width and are not used to test whether a judgement is stable.
- SAGA and Gaussian Grouping already score each Gaussian and act per cluster (affinity features, identity encodings). "Score per Gaussian, review per cluster" is therefore not new as a structural idea. Applying it to artefact adjudication is new, as far as I found.

### Gaps
- **Point-SAM.** My search returned nothing for it, so I cannot cite its arXiv ID or describe it.
- **Other SAM-for-Gaussians papers** (e.g. "Segment Any Gaussians" variants and GARField) were not fetched individually.
- **Venues not confirmed.**
  - Feature 3DGS: the arXiv page I fetched did not confirm CVPR 2024.
  - ArtisanGS: the arXiv page names no peer-reviewed venue.
- **GaussianEditor's inpainting.** I did not fetch details on whether it freezes non-target Gaussians.

## Q2. Which object removal or inpainting methods freeze unaffected Gaussians and optimise only local ones, and how do they evaluate?

### Takeaway
"Delete, then add new Gaussians near the hole and fine-tune only those, with the rest frozen" is standard practice. Gaussian Grouping states it explicitly, and later inpainting work repeats the pattern. Evaluation is mostly qualitative or uses CLIP directional similarity, FID or LPIPS. Held-out ground truth exists only on dedicated benchmarks (SPIn-NeRF-style, and the new Dröge et al. multi-object scene). I found **no paper that ablates frozen-local against full refit** as its own question.

### Cited Findings
- **Gaussian Grouping, removal.**
  - The target's Gaussians are deleted, plus any Gaussians inside the convex hull of the object. Removal needs no parameter tuning. — [arXiv 2312.00732v2 HTML](https://arxiv.org/html/2312.00732v2)
  - Evaluation is qualitative against Distilled Feature Fields on Tanks & Temples, plus CLIP text-image direction similarity on "Truck" (0.183 against 0.166 for DFFs). — [arXiv 2312.00732v2 HTML](https://arxiv.org/html/2312.00732v2)
- **Gaussian Grouping, inpainting (the clearest frozen-local refit precedent).**
  - Procedure: detect "regions which are invisible in all views after deletion", get 2D masks from Grounding-DINO plus DEVA, use LaMa-inpainted views as targets, and "clone 200K new Gaussians near the deletion region".
  - Only the new Gaussians are optimised: the method "only finetune[s] the newly introduced 3D Gaussians" while the original Gaussians stay fixed.
  - Loss: L1 outside the object mask and LPIPS inside its bounding box.
  - Evaluation: CLIP direction similarity on Mip-NeRF360 Kitchen (0.153 against 0.126 for SPIn-NeRF) plus qualitative figures. No user study and no held-out-view metric.
  - All of the above: [arXiv 2312.00732v2 HTML](https://arxiv.org/html/2312.00732v2)
- **Dröge, Curreli, Saroha, Cremers, "Benchmarking Single-Step Inpainting Methods for Multi-Object 3DGS Scenes" (arXiv 2605.30987, CVEU workshop at CVPR 2026, extended abstract).**
  - They report that "initializing a scene from scratch yields better results than finetuning an existing one". — [arXiv 2605.30987](https://arxiv.org/abs/2605.30987)
  - They introduce a multi-object scene with recorded ground truth and occluded views. — [arXiv 2605.30987](https://arxiv.org/abs/2605.30987)
  - In their fine-tuning variant they "freeze the weights of the Gaussians from the original scene and only optimize over the new ones" — [search snippet of arXiv 2605.30987 HTML](https://arxiv.org/html/2605.30987) (snippet only; not confirmed by fetch).
- **3DGIC (arXiv 2502.11801).** Uses depth-guided inpainting masks and optimises new Gaussians of the object-removed scene for cross-view-consistent inpainting. — [arXiv 2502.11801](https://ar5iv.labs.arxiv.org/html/2502.11801) (snippet only)
- **SplatFill (arXiv 2509.07809).** Optimises Gaussians in the missing region with photometric, depth and object-aware supervision, kept consistent with the unmasked scene. — [arXiv 2509.07809](https://arxiv.org/html/2509.07809v1) (snippet only)
- **InFusion (Liu et al., arXiv 2404.11613).**
  - Method: image-conditioned depth completion, trained from latent-diffusion priors, places new Gaussians in the hole. — [arXiv 2404.11613](https://www.arxiv.org/abs/2404.11613); [code](https://github.com/ali-vilab/infusion)
  - Independent evaluations:
    - RePaintGS reports that InFusion looks plausible near the reference view but that depth errors become visible as the viewpoint moves away. — [arXiv 2507.08434](https://arxiv.org/pdf/2507.08434)
    - 3D-GIMP reports 13.19 PSNR, 0.481 LPIPS and 175.52 FID for InFusion, and notes that its runtime excludes the depth-inpainting step. — [arXiv 2607.20789](https://arxiv.org/pdf/2607.20789)
- **GScream (Wang et al., ECCV 2024, arXiv 2404.13679).**
  - Built on Scaffold-GS. It samples Gaussians from both masked and unmasked regions and exchanges features between them through cross-attention, instead of supervising with 2D-inpainted pseudo-GT. Online monocular-depth alignment handles geometry.
  - Evaluation: novel-view-synthesis metrics, plus ablations without cross-attention and without depth.
  - Sources: [arXiv 2404.13679](https://arxiv.org/html/2404.13679v1); [ECCV PDF](https://www.ecva.net/papers/eccv_2024/papers_ECCV/papers/00294.pdf); [code](https://github.com/W-Ted/GScream)

### Inferences
- The R3a mechanism (frozen original, optimise local) has direct precedent in Gaussian Grouping and in Dröge et al.'s fine-tune variant. Our use differs in two ways:
  - (a) we refit **existing** neighbours of an artefact edit, rather than only newly cloned fill Gaussians;
  - (b) the trigger is an artefact label, not object removal.
- Dröge et al.'s finding that from-scratch beats fine-tuning is the closest published evidence on the "does freezing help?" question that R3a vs R3b is meant to isolate. It concerns inpainting, though, not artefact repair.
- Evaluation in this literature leans on CLIP similarity, FID and LPIPS, or GT benchmarks with the object physically removed. A held-out-training-view protocol for a cleanup edit is not standard in what I read.

### Gaps
- **3DGIC and SplatFill.** I did not confirm whether they freeze the original Gaussians; my only information is search snippets.
- **InFusion's own protocol.** I did not confirm whether it freezes non-hole Gaussians or how it is evaluated (only third-party evaluations were seen).
- **User studies.** None was found in the removal or inpainting papers checked. I did not exhaustively check supplementary material.

## Q3. Is there work on graded or soft repair of artefacts, or on reversible, logged edits for 3DGS?

### Takeaway
Yes for graded repair, and very close to R2: **GaussFlaw (arXiv 2611.02767, Nov 2026)** maps diagnosed artefact regions back to Gaussians and applies class-specific multiplicative attribute corrections (opacity down-weighting, capping the largest scale for needles, damping high-order SH), with conservative pruning reserved for verified detached outliers. It runs inside training, though, and does not discuss reversibility or frozen-local refit. For reversible edits I found only SuperSplat's session undo history. No logged, exactly-invertible edit record for 3DGS cleanup turned up.

### Cited Findings
- **GaussFlaw (Shen et al., arXiv 2611.02767, 2 Nov 2026).**
  - **Taxonomy:** eight flaw labels, including Floater, Needle Stretch, Structure Missing, Transparent Haze, Ghosting, Over-smooth, High-frequency Blur and Specular Collapse. — [arXiv 2611.02767 HTML](https://arxiv.org/html/2611.02767)
  - **Mask-to-Gaussian mapping:** primitives are projected into multiple probe views, and class-specific responses are aggregated under visibility, depth-consistency and surface-support constraints. — [arXiv 2611.02767 HTML](https://arxiv.org/html/2611.02767)
  - **Attribute correction (graded repair):**
    - Opacity ×0.65 for haze, ghosting and non-detached floaters.
    - Largest scale ×0.75 for needle stretch and ×0.90 for anisotropic ghosting.
    - Higher-order SH ×0.70 for specular collapse.
    - "Gaussian positions and unrelated attributes remain unchanged", and optimiser states are reset.
    - Source: [arXiv 2611.02767 HTML](https://arxiv.org/html/2611.02767)
  - **Pruning:** only Gaussians verified as detached outliers are removed, "under a conservative pruning budget". — [arXiv 2611.02767 HTML](https://arxiv.org/html/2611.02767)
  - **Densification:** at most 12,000 surface seeds per scene, at 0.35 scale and 0.15 opacity. — [arXiv 2611.02767 HTML](https://arxiv.org/html/2611.02767)
  - **Training schedule:** the diagnosis model is invoked at 8K, 15K and 23K iterations of a 30K-iteration training run. The paper does not say whether optimisation is local with other parameters frozen, and does not discuss reversibility. — [arXiv 2611.02767 HTML](https://arxiv.org/html/2611.02767)
  - **Evaluation:** Mip-NeRF 360 and Tanks & Temples, with 3DGS, Scaffold-GS and Octree-GS backbones. Metrics are PSNR, SSIM, LPIPS and DISTS, plus crop-level LPIPS and DISTS on diagnosed regions. The page I read did not state whether evaluation uses held-out views. — [arXiv 2611.02767 HTML](https://arxiv.org/html/2611.02767)
- **SuperSplat undo.** Lock, unlock, delete and reset are recorded in an edit history and can be undone. — [PlayCanvas docs](https://developer.playcanvas.com/user-manual/supersplat/editor/editing-splats/)
- **GaussianEditor semantic tracing** keeps per-Gaussian tags through edits. This is provenance for the edit target, not an undo log. — [arXiv 2311.14521](https://arxiv.org/html/2311.14521v4)
- **The risk of hard deletion is documented.** PCAsplat reports that manual pruning can damage surface opacity. — [arXiv 2610.11011](https://arxiv.org/pdf/2610.11011)
- **Thin structures.** TIDI-GS explicitly tries to protect thin structures during floater removal. — [arXiv 2601.09291](https://arxiv.org/html/2601.09291v2)

### Inferences
- R2 (scale opacity, cap the long axis, shrink) is **already done** in spirit by GaussFlaw. Its parameters are fixed multipliers per class. GaussFlaw also uses a floater/needle taxonomy that overlaps with ArtifactWorld's.
- What GaussFlaw does not do, on the evidence I read:
  - (i) post-hoc repair of a finished model without retraining;
  - (ii) an exactly invertible log;
  - (iii) a guarantee that real structure is never edited;
  - (iv) separating frozen-local from full refit.
- The relationship to SuperSplat undo needs care. Session undo in an interactive editor is common in tools generally. A persisted, per-primitive, exactly invertible edit log tied to labels was not found in the 3DGS literature I searched. That is weak evidence of absence, because I ran only one targeted query on it.

### Gaps
- **Edit logs.** Not found: any 3DGS paper with an exact, persisted edit log or provenance record for cleanup. The search may have been too narrow, and tool repos (e.g. nerfstudio viewer plugins, Postshot, Polycam) were not checked.
- **GaussFlaw details.** The page did not show whether GaussFlaw evaluates on held-out views, or how many annotators it used.

## Q4. Is there work on reviewer reliability or view selection for judging 3D primitives?

### Takeaway
View-selection work exists for point-cloud **labelling efficiency** (minimising lasso time), and agreement statistics exist for **image-region** artefact annotation. I found nothing that measures whether a human's judgement of a 3D primitive changes with viewpoint, or that requires wide-baseline views and flags units as not judgeable.

### Cited Findings
- **Zhang, Zhao, Bi, Chen, "Viewpoint Recommendation for Point Cloud Labeling through Interaction Cost Modeling" (arXiv 2602.10871, accepted to IEEE TVCG).** Models lasso-selection time with an adapted Fitts' law and recommends "the viewpoint that minimizes the lasso selection time cost". The page reports an ablation showing reduced labelling time. It reports no accuracy or agreement across views and no user-study N. — [arXiv 2602.10871](https://arxiv.org/abs/2602.10871)
- **GaussFlaw annotation.**
  - Workflow: 17,444 manually seeded regions, then 62,510 model proposals, of which annotators kept 52,359, corrected 15.3% of labels and added 10,246 missed regions. — [arXiv 2611.02767 HTML](https://arxiv.org/html/2611.02767)
  - Agreement: "Expert cross-validation achieved over 95% annotation agreement". — [arXiv 2611.02767 HTML](https://arxiv.org/html/2611.02767)
  - Annotation is per rendered-image region. The page does not describe how views were chosen, beyond sampling multiple novel views per scene. — [arXiv 2611.02767 HTML](https://arxiv.org/html/2611.02767)
- **ArtisanGS** compares training views with generated turnaround views as annotation inputs for segmentation. It does not frame this as reviewer reliability. — [arXiv 2602.10173](https://arxiv.org/html/2602.10173)
- **Eval3D** reports pairwise agreement of 86.8% (97.2% excluding uncertain answers) for a 3D asset-quality rating task on rendered views. — [arXiv 2504.18509](https://arxiv.org/pdf/2504.18509)
- **Campus3D** annotated by 2D polygon partitions in three orthogonal views. — [arXiv 2008.04968](https://arxiv.org/pdf/2008.04968)

### Inferences
- Our observation that a reviewer's calls flipped on adjacent frames 4 of 4 times does not appear to have a counterpart in the literature I found. The closest agreement figure (GaussFlaw, >95%) is per image region and says nothing about viewpoint dependence.
- With N = 4, our evidence is anecdotal. It should be reported as such, not as a measured reliability rate.

### Gaps
- **Searches not run:**
  - next-best-view for inspection or verification (as distinct from reconstruction);
  - viewpoint-dependent annotator disagreement in LiDAR or medical 3D labelling.
- **Unfetched lead:** "Automating Multi-View Quality Assessment of 3D Annotation Layouts" (arXiv 2611.27621) appeared in results but was not fetched. — [arXiv 2611.27621](https://arxiv.org/pdf/2611.27621)

## Q5. Is there work on per-primitive labelling of 3DGS by humans or by VLMs for quality control?

### Takeaway
Quality-control work on 3DGS works at the image-region level (GaussFlaw), the scene level (SpatialQ) or the whole-model level (GSOQA). GaussFlaw is the only one I found that maps artefact labels back to individual Gaussians, and it does so automatically through probe-view projection, not through human per-primitive labels. VLM agents on 3DGS (REALM) target object editing, not artefacts. GaussFlaw states that general VLMs lack 3DGS artefact priors.

### Cited Findings
- **GaussFlaw.**
  - The GeoCritic model localises and classifies artefacts in rendered images (AUC-J 0.9507, Acc@1 80.08%), and labels are mapped back to Gaussians for repair. — [arXiv 2611.02767](https://arxiv.org/abs/2611.02767); [HTML](https://arxiv.org/html/2611.02767)
  - The paper notes that general VLMs lack 3DGS-specific artefact priors, so their spatial grounding is unreliable. — [arXiv 2611.02767](https://arxiv.org/pdf/2611.02767) (snippet only)
- **SpatialQ (arXiv 2607.26595).** Scene-level 3DGS quality assessment with a visual MLLM, using point clouds and camera parameters. — [arXiv 2607.26595](https://arxiv.org/pdf/2607.26595) (snippet only)
- **GSOQA (arXiv 2511.08032).** No-reference quality prediction that works directly on Gaussian primitives. It outputs a global quality score and does not localise artefacts. — [arXiv 2511.08032](https://arxiv.org/pdf/2511.08032) (snippet only)
- **3DGS-IEval-15K (arXiv 2506.14642).** An image-quality database for 3DGS that benchmarks 30 metrics. — [arXiv 2506.14642](https://arxiv.org/html/2506.14642v1)
- **REALM (arXiv 2510.16410).** An MLLM agent performing segmentation and removal/replacement on 3DGS, not artefact QC. — [arXiv 2510.16410](https://arxiv.org/html/2510.16410v2)
- **WorldAct (arXiv 2605.15843).** An agent that decomposes scenes and inpaints, not artefact QC. — [arXiv 2605.15843](https://arxiv.org/html/2605.15843v1) (snippet only)

### Inferences
- GaussFlaw is now the single most important prior work for this project. It:
  - shares the floater/needle taxonomy;
  - attributes labels to Gaussians;
  - performs graded attribute repair.
- The axes on which our project differs from GaussFlaw:
  - post-hoc, CPU-only, no retraining;
  - observational per-primitive features rather than a learned image critic;
  - a weak-label audit;
  - wide-view human review with a not-judgeable flag;
  - a reversible log and the R3a/R3b comparison.

### Gaps
- **Human per-primitive labelling of Gaussians.** Not found anywhere (as opposed to image-region labelling).
- **Unconfirmed details.** I did not verify whether SpatialQ or GSOQA expose per-Gaussian attributions.

---

## Verdicts

**N4 (score per Gaussian, review per cluster; wide-baseline training views; units with no wide views flagged not judgeable; reviewer flips on adjacent frames): partially covered.**
- **Already exists:**
  - Per-Gaussian features grouped into clusters for selection: SAGA affinity features ([arXiv 2312.00860](https://arxiv.org/html/2312.00860v3)) and Gaussian Grouping identity encodings ([arXiv 2312.00732](https://arxiv.org/abs/2312.00732)).
  - Multi-view review of a propagated 3D selection across about 50 views, including a training-view versus turnaround-view comparison: ArtisanGS ([arXiv 2602.10173](https://arxiv.org/html/2602.10173)).
  - Viewpoint recommendation for 3D labelling, though it optimises time, not reliability: Zhang et al. TVCG ([arXiv 2602.10871](https://arxiv.org/abs/2602.10871)).
- **Not found:**
  - a wide-baseline requirement on review views;
  - an explicit "not judgeable" flag for units that lack such views;
  - any measurement of viewpoint-dependent reviewer flips for 3D primitives.
- **Closest prior work:** ArtisanGS for the interface, and Zhang et al. (2602.10871) for view selection.
- **Caveat:** the 4/4 flip observation is N = 4 and should be presented as motivation, not as a result.

**N5 (label first; graded, reversible repair R1/R2/R3a/R3b; exact undo log; real structure never edited; R3a vs R3b isolates freezing): partially covered.**
- **Already done:**
  - Graded attribute repair: GaussFlaw ([arXiv 2611.02767](https://arxiv.org/html/2611.02767)) applies opacity ×0.65, largest scale ×0.75 for needles and SH ×0.70, with pruning only of verified detached outliers. This is effectively R1 plus R2, driven by labels mapped to Gaussians.
  - Frozen-local refit after deletion: Gaussian Grouping inpainting ([arXiv 2312.00732v2](https://arxiv.org/html/2312.00732v2)) fine-tunes only 200K newly cloned Gaussians with the rest frozen.
  - Frozen fine-tune versus from-scratch: Dröge et al. ([arXiv 2605.30987](https://arxiv.org/abs/2605.30987)) find that from-scratch beats fine-tuning for inpainting. This is the nearest published evidence on the freezing question.
  - Session undo: SuperSplat ([docs](https://developer.playcanvas.com/user-manual/supersplat/editor/editing-splats/)).
- **Not found:**
  - post-hoc (no retraining) graded repair with a persisted, exactly invertible per-primitive edit log;
  - an explicit "never edit labelled-real structure" constraint;
  - a controlled R3a-versus-R3b ablation on artefact repair that refits existing neighbours.
- **Closest prior work:** GaussFlaw for R2. Gaussian Grouping and Dröge et al. for R3a vs R3b.
- **Recommendation:** narrow the N5 claim to the reversible/logged, post-hoc, label-gated combination and the freezing ablation, and cite GaussFlaw as prior art for graded attribute correction.
