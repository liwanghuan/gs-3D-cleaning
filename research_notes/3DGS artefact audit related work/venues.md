# Publication venues for a 3DGS artefact-measurement paper and a later open-source tool paper (as of 2026-12-07)

Method note: these notes come from about 16 web searches and fetches done on 2026-12-07. Several WebFetch calls failed with a transient classifier error. Some findings therefore rest on search-engine summaries of the linked pages, not on full-text reads. Those are marked "(search snippet)". Treat them as leads to confirm, not as verified facts. No deadline here was invented. Anything not seen on an official page is marked UNVERIFIED.

## 1. Photogrammetry and remote-sensing venues (ISPRS Archives/Annals, ISPRS Journal, Remote Sensing (MDPI), Photogrammetric Record)

### Takeaway
The ISPRS Archives and Annals are the strongest fit we found. In 2025–2026 they published many papers that evaluate 3DGS or NeRF against TLS or laser-scan references, which is the same genre as our laser-reference measurement study. Remote Sensing (MDPI) also publishes 3DGS-vs-laser-scanning evaluations. I found no confirmed 3DGS evaluation papers in the ISPRS Journal of P&RS or The Photogrammetric Record (see Gaps). The next verifiable ISPRS slot is Geospatial Week 2027 (Warsaw, 19–24 Sep 2027). Its call for papers opened on 1 Dec 2026.

### Cited Findings
**ISPRS Archives / Annals: example 3DGS/NeRF evaluation papers**
- ISPRS Archives XLVIII-M-9-2025, p.1059: Gaussian Splatting for facade orthophoto generation, compared with MVS and TLS, using a TLS-derived reference (search snippet) — [ISPRS Archives XLVIII-M-9-2025-1059](https://isprs-archives.copernicus.org/articles/XLVIII-M-9-2025/1059/2025/)
- ISPRS Annals XI-M-1-2026, p.31: evaluates the spatial accuracy of building Gaussian splats against a TLS point cloud and target points. It reports that 2DGS removed some floaters at a cost in visual quality, and that visual similarity metrics do not fully capture spatial accuracy (search snippet). This is directly relevant because it treats floaters as a geometric-accuracy problem measured against a laser reference — [ISPRS Annals XI-M-1-2026-31](https://isprs-annals.copernicus.org/articles/XI-M-1-2026/31/2026/)
- ISPRS Archives XLIX-B2-2026 (Congress 2026 volume), pp.1363 and 1371: 3DGS on heritage and non-collaborative surfaces, using a TLS reference and M3C2 comparison (FBK work on fusing photogrammetry and 3DGS) (search snippet) — [XLIX-B2-2026-1363](https://isprs-archives.copernicus.org/articles/XLIX-B2-2026/1363/2026/isprs-archives-XLIX-B2-2026-1363-2026.pdf); [XLIX-B2-2026-1371](https://isprs-archives.copernicus.org/articles/XLIX-B2-2026/1371/2026/isprs-archives-XLIX-B2-2026-1371-2026.pdf)
- ISPRS Annals X-G-2025, p.641: real-world 3DGS geometric accuracy and completeness, indoor and outdoor scenes with vegetation occlusion (search snippet) — [ISPRS Annals X-G-2025-641](https://isprs-annals.copernicus.org/articles/X-G-2025/641/2025/)
- ISPRS Annals XI-2-2026, p.403: evaluation of 3DGS for large-scale reconstruction. It finds that SfM-MVS is still robust and that the global consistency of 3DGS "requires further improvement" (search snippet) — [ISPRS Annals XI-2-2026-403](https://isprs-annals.copernicus.org/articles/XI-2-2026/403/2026/isprs-annals-XI-2-2026-403-2026.pdf)
- ISPRS Archives XLVIII-2-W8-2024, p.93: heritage comparison of NeRF, GS and SfM-MVS. It concludes that SfM-MVS remains the most reliable option for accurate geometric documentation (search snippet) — [ISPRS Archives XLVIII-2-W8-2024-93](https://isprs-archives.copernicus.org/articles/XLVIII-2-W8-2024/93/2024/)
- The XLIX-B*-2026 volume series shows that the 2026 ISPRS Congress produced 3DGS papers in the Archives — [XLIX-B2-2026-801 example](https://isprs-archives.copernicus.org/articles/XLIX-B2-2026/801/2026/isprs-archives-XLIX-B2-2026-801-2026.pdf)

**ISPRS Geospatial Week 2027: cadence and dates**
- GSW is "a combination of workshops organised by various ISPRS Working Groups", held every two years in odd years, preferably in September or October (search snippet) — [ISPRS GSW page](https://isprs.org/society/gsw.aspx)
- GSW 2027 runs 19–24 Sep 2027 in Warsaw, Poland. The official site is gsw2027.pl (search snippet) — [ISPRS GSW page](https://isprs.org/society/gsw.aspx); [ISPRS calendar 2027](https://sc.isprs.org/calendar/calendar2027/); [Kongres Magazine](https://kongres-magazine.eu/2025/10/warsaw-to-host-isprs-geospatial-week-2027/)
- An ISPRS news item says the GSW 2027 deadlines were extended: workshop proposals due 30 Oct 2026, workshop selection on 15 Nov 2026, and the call for papers opening on 1 Dec 2026 (search snippet of ISPRS homepage) — [ISPRS News](https://www.isprs.org)
- UNVERIFIED: a full-paper deadline of 15 Apr 2027 for the ISPRS Annals. Only a third-party listing gives this date. I did not see it on an ISPRS or gsw2027.pl page — [Net Zero Compare listing](https://netzerocompare.com/events/isprs-geospatial-week-2027)

**Remote Sensing (MDPI): example papers**
- Remote Sens. 2026, 18, 4113: handheld-LiDAR-supervised Gaussian surfels on building facades, evaluated against a TLS survey (search snippet) — [remotesensing-18-04113 PDF](https://mdpi-res.com/d_attachment/remotesensing/remotesensing-18-04113/article_deploy/remotesensing-18-04113.pdf)
- Remote Sens. 2025, 17, 1520: NeRF and 3DGS dense reconstruction of forest stands, compared with photogrammetric and laser-scanning point clouds (search snippet) — [remotesensing-17-01520 PDF](https://mdpi-res.com/d_attachment/remotesensing/remotesensing-17-01520/article_deploy/remotesensing-17-01520.pdf)
- Remote Sens. 18(11), 1696: a semantically constrained 3DGS framework for forest digital twins that fuses handheld LiDAR and UAV images (search snippet) — [MDPI 2072-4292/18/11/1696](https://www.mdpi.com/2072-4292/18/11/1696)
- Remote Sens. 17(8), 1473: 3DGS reconstruction of leafless landscape trees (search snippet) — [MDPI 2072-4292/17/8/1473](https://www.mdpi.com/2072-4292/17/8/1473)

### Inferences
- The ISPRS community already accepts "3DGS evaluated against TLS" as a paper type, including papers whose main finding is negative or nuanced (for example, "SfM-MVS still more reliable"). Our pre-registered study with a laser reference and negative results fits this community's norms better than a main-track CV conference, which expects method gains.
- The Annals require a full paper with double-blind review. The Archives take an abstract or shorter paper. For a measurement study, the Annals track at GSW 2027 is the natural first target if the deadline falls in spring 2027.
- Remote Sensing (MDPI) is a rolling-submission journal option. I did not research its APC or review speed.

### Gaps
- I found no 3DGS/NeRF evaluation paper confirmed as published in the **ISPRS Journal of Photogrammetry and Remote Sensing**. My searches returned only Archives and Annals papers. That is a search limitation, not proof that none exist. Next step: search ScienceDirect with journal = ISPRS J. P&RS and the term "Gaussian splatting".
- I found no 3DGS/NeRF paper in **The Photogrammetric Record**. Same caveat. Search the Wiley site directly.
- I could not confirm the official GSW 2027 paper deadlines (Annals full paper, Archives abstract). Check https://gsw2027.pl.
- ISPRS Congress: the XLIX-B*-2026 volumes show that a Congress took place in 2026. I did not verify the next Congress date (the cadence is believed to be 4 years, which would mean 2030). UNVERIFIED.
- I did not verify the author names of the ISPRS papers above (they came from search summaries), so cite those papers by volume and page until the PDFs are read.

## 2. Vision workshops (CVPR, ICCV, ECCV, 3DV) with relevant scope

### Takeaway
Every CVPR 2026 workshop with 3D, neural-rendering or digital-twin scope has closed. The CVPR 2027 workshop list is not public yet: workshop decisions are due on 22 Dec 2026, so workshop calls for papers should appear in early 2027. The CVPR 2027 and 3DV 2027 main-conference deadlines have already passed. I found no standing "negative results" workshop at CVPR, ICCV or ECCV in 2025–2026. The closest match is VISIONxFAIL, co-located with ICVGIP 2025, which is not a top-tier venue. The NeurIPS Evaluations & Datasets track (see §4) is the strongest ML-side home for an explicitly negative or measurement paper.

### Cited Findings
**CVPR 2027 timeline (official)**
- Main paper deadline: 16 Nov 2026 AoE (passed). Workshop proposal deadline: 4 Nov 2026. Workshop decisions: 22 Dec 2026. Author metadata for accepted workshop papers: 29 Mar 2027. Workshop camera-ready: 23 Apr 2027. Workshops run 20–21 Jun 2027 in Seattle (search snippet of official pages) — [CVPR 2027 Call for Workshops](https://cvpr.thecvf.com/Conferences/2027/CallForWorkshops); [CVPR 2027 Dates](https://cvpr.thecvf.com/Conferences/2027/Dates)
- Inference from that timeline: individual CVPR 2027 workshop paper deadlines will most likely fall between February and March 2027. None is announced yet (see Gaps).

**3DV 2027**
- Held 6–9 Apr 2027 in Thessaloniki, Greece. Its topics include "Dataset and benchmarking" and "Neural rendering". The CFP does not mention Gaussian splatting or negative results (fetched) — [3DV 2027 CFP](https://3dvconf.github.io/2027/call-for-papers)
- The main paper deadline was 28 Aug 2026 (passed). This date comes from a search snippet of the official CFP and agrees with mldeadlines — [3DV 2027 CFP](https://3dvconf.github.io/2027/call-for-papers); [mldeadlines 3DV](https://mldeadlines.com/conference/3dv/)

**Relevant 2025–2026 workshops (scope evidence; all closed)**
- CVPR 2026 "Third Workshop for Learning 3D with Multi-View Supervision" (3DMV): its accepted papers include NeRF and Gaussian-splatting work, which suggests the series may recur — [CVF open access 3DMV 2026](https://openaccess.thecvf.com/CVPR2026_workshops/3DMV)
- CVPR 2026 "4D World Models: Bridging Generation and Reconstruction": scope covers NeRF, 3DGS and efficient rendering. It took full papers and dataset papers (8 pages). Deadline was 11 Mar 2026 — [4D World Models](https://ivl.cs.brown.edu/4dworldmodels)
- CVPR 2026 "1st Workshop on Generative 3D Reconstruction": 8-page archival papers and 4-page non-archival papers — [GenRecon3D](https://genrecon3d.github.io/); [CVF open access](https://openaccess.thecvf.com/CVPR2026_workshops/GenRecon3d)
- CVPR 2026 "4D Digital Twins: Real-to-Sim-to-Real for Physical AI" (NVIDIA): invited poster presentations of accepted papers — [4DDT 2026](https://research.nvidia.com/labs/amri/projects/4DDT/2026)
- CVPR 2025 "3D Digital Twin: Progress, Challenges, and Future Directions": ran a digital-twin creation benchmark on the Digital Twin Catalog dataset — [CVPR 2025 workshop page](https://cvpr.thecvf.com/virtual/2025/workshop/32303)
- ECCV 2026 "TwinWorld": a digital-twin workshop for built environments, with a challenge on "scalable semantic neural reconstruction for real-world digital twins". Its CFP was listed as "Coming Soon" when indexed — [TwinWorld](https://twin-world.github.io/)
- CVPR 2026 ScanNet++ novel-view-synthesis challenge (benchmark-type venue) — [ScanNet++ CVPR 2026](https://scannetpp.mlsg.cit.tum.de/scannetpp/cvpr2026)

**Negative results and reproducibility**
- VISIONxFAIL: a workshop on negative results, failure analysis and real-world constraints in vision, graphics and multimodal systems. It was co-located with ICVGIP on 17 Dec 2025, used double-blind review via EasyChair, and its page lists no page limits or deadlines (fetched) — [VISIONxFAIL](https://lc4workshop.github.io/visionxfail.html)
- ICPR 2026 workshop on Reproducible Research in Pattern Recognition (RRPR): held 21 Aug 2026, main deadline 30 May 2026 (search snippet) — [RRPR 2026 CFP PDF](https://tc22-team.github.io/rrpr2026/assets/files/callForPapersRRPR2026.pdf)
- Historical precedent: a CVPR 2017 Workshop on Negative Results in Computer Vision; see Borji's perspective "Negative Results in Computer Vision" — [arXiv:1705.04402](https://arxiv.org/pdf/1705.04402)

### Inferences
- For a CV-side venue in H1 2027, the realistic option is a CVPR 2027 workshop on 3D reconstruction, neural rendering or digital twins. Monitor the CVPR 2027 workshop list after 22 Dec 2026. A digital-twin workshop would also match the author's MAE/digital-twin framing.
- If ICCV 2027 follows its usual odd-year cycle, it will have workshops in late 2027. I did not verify its dates.

### Gaps
- No CVPR 2027 workshop CFPs or deadlines are announced yet (workshop decisions are due 22 Dec 2026).
- I did not research ICCV 2027 dates or workshops, or the ECCV 2026 TwinWorld paper outcomes.
- I did not search the 3DV 2027 workshop CFPs.
- I found no CVPR, ICCV or ECCV workshop dedicated to negative results in 2025–2026. That is a search result, not a certainty.

## 3. Construction, digital-twin and engineering venues (Automation in Construction, Advanced Engineering Informatics)

### Takeaway
Both journals have published 3DGS work in 2025–2026, mostly on heritage and infrastructure inspection. One Automation in Construction paper is a workflow evaluation of 3DGS against LiDAR, which is close in spirit to our study. These journals suit a later paper framed around digital twins or inspection (for example, verified repair plus the tool), more than the pure artefact-measurement paper.

### Cited Findings
- Automation in Construction (2025): "From comparison to integration: A workflow evaluation of 3D Gaussian splatting and LiDAR point cloud for modern architectural heritage", Yu et al., DOI 10.1016/j.autcon.2025.106509 (search snippet; TU Delft repository copy) — [TU Delft repository](https://repository.tudelft.nl/file/File_466806c9-8651-47d3-b1d5-64372e2c6411)
- Automation in Construction: Cardiff/Tongji manuscript AUTCON-D-25-05879 (R3) on Gaussian splatting for bridge damage management. It argues that standard GS struggles with large-scale reconstruction and fine defect modelling (search snippet) — [Cardiff ORCA](https://orca.cardiff.ac.uk/id/eprint/188812/1/AUTCON-D-25-05879_R3_Extracted.pdf)
- Advanced Engineering Informatics vol. 76 (2026): Yu et al., "Towards the architectural heritage information infrastructure", which links HBIM/IFC, smart point clouds and "smart 3D Gaussian splatting", DOI 10.1016/j.aei.2026.105042 (search snippet) — [TU Delft record](https://repository.tudelft.nl/record/uuid:6f59a68d-9163-481a-84c4-7624259cfbae)
- Related non-journal work: a preprint on Gaussian-splatting-enabled digital twins for 3D damage visualisation of civil structures — [arXiv 2602.16713](https://www.arxiv.org/pdf/2602.16713); a JSCE paper on hybrid SfM/MVS mesh plus 3DGS for construction digital twins — [J-STAGE JSCE](https://www.jstage.jst.go.jp/article/jsceiii/7/2/7_44/_article/-char/en)
- An industry view: splat accuracy limits make GS better suited to rapid site capture than to survey-grade work — [AEC Magazine](https://aecmag.com/technology/introducing-gaussian-splats-for-aec/)

### Inferences
- An "artefact audit for trustworthy digital twins" framing would carry the measurement results into AutCon or AEI. Those journals usually expect an application case (a construction or infrastructure scene), which the T&T truck scene does not provide.

### Gaps
- I did not verify journal scope statements, review times or APCs from the official Elsevier pages for AutCon or AEI.
- See §2 for CVPR and ECCV digital-twin workshops. I found no ICCV digital-twin workshop for 2025.

## 4. Software, tool, dataset and benchmark venues (JOSS, SoftwareX, NeurIPS E&D)

### Takeaway
JOSS fits the later MIT tool, but it requires about six months of public development history and forbids papers that focus on research results. The repository should therefore become public at least six months before a JOSS submission. SoftwareX takes a paper of up to 3,000 words plus an open-source distribution. The NeurIPS Datasets & Benchmarks track was replaced in 2026 by an **Evaluations & Datasets** track that explicitly welcomes negative results and audits. It is the best ML-side fit for the measurement paper. Its 2026 deadline was 6 May 2026; the 2027 dates are not announced.

### Cited Findings
**JOSS (fetched)** — [JOSS submitting guide](https://joss.readthedocs.io/en/latest/submitting.html)
- The software needs an OSI-approved open-source licence (MIT qualifies).
- No numeric size threshold. The software must be "feature-complete (i.e., no half-baked solutions)" and show about six months of public history with "evidence of releases, public issues and pull requests". "Minor utility" or single-function packages are rejected.
- The paper is a short `paper.md` (title, summary, authors, affiliations, key references), stored in the software's Git repository.
- The software must have tests ("procedures (such as automated tests)"). Single-author projects should show tests, CI, clear documentation and a CONTRIBUTING file.
- Generative AI use is permitted but requires an "AI usage disclosure" that states the tools and versions, and confirms that humans reviewed outputs and made the core design decisions. This matters for an agent-assisted codebase.
- "Your paper must not focus on new research results accomplished with the software."

**SoftwareX** (search snippets of Elsevier pages)
- The journal targets software with impact across research domains, including tools that might otherwise "not have a publication home". A submission is a descriptive paper of up to 3,000 words plus an open-source software distribution. The code must be freely available, and the accepted version is archived in the journal's GitHub repository — [Elsevier SoftwareX page](https://shop.elsevier.com/journals/softwarex/2352-7110); [Elsevier Research Elements](https://www.elsevier.com/authors/tools-and-resources/research-elements)

**NeurIPS 2026 Evaluations & Datasets track** (search snippets of official pages; my direct fetch failed)
- It replaces the Datasets & Benchmarks track and treats evaluation as a research topic. The scope includes evaluation protocols, "reproduction and auditing of prior work, and negative results". A paper need not "beat a baseline" — [NeurIPS 2026 E&D CFP](https://neurips.cc/Conferences/2026/CallForEvaluationsDatasets); [NeurIPS blog announcement](https://blog.neurips.cc/2026/03/23/introducing-the-evaluations-datasets-track-at-neurips-2026/)
- 2026 deadlines: abstract 4 May 2026, full paper 6 May 2026 AoE, notification 24 Sep 2026. Code and data must be public by camera-ready. Dataset papers need Croissant metadata — [NeurIPS 2026 E&D CFP](https://neurips.cc/Conferences/2026/CallForEvaluationsDatasets)
- The track had 3,757 valid submissions and accepted 970 (25.8%) (search snippet) — [NeurIPS blog retrospective](https://blog.neurips.cc/?p=1823)
- Conflict: the search summary said the CFP mentions both single-blind review and the default double-blind template. This is unresolved — [NeurIPS 2026 E&D CFP](https://neurips.cc/Conferences/2026/CallForEvaluationsDatasets)

### Inferences
- Splitting the work as planned (measurement paper first, tool paper later) fits these rules: JOSS forbids research results in the paper, so the measurement must be published elsewhere.
- Going by the 2026 cycle, a NeurIPS 2027 E&D deadline would likely fall in early May 2027. This is UNVERIFIED and not announced.

### Gaps
- NeurIPS 2027 E&D dates are not announced.
- I did not fetch the full SoftwareX Guide for Authors (licence list, review criteria).
- I did not check whether the JOSS six-month rule is strict or advisory beyond the wording quoted above.

## 5. Announced deadlines in H1 2027 (verified only)

### Takeaway
Few deadlines are confirmed. CVPR 2027 workshop camera-ready (23 Apr 2027) and author-metadata (29 Mar 2027) dates are official, but individual workshop paper deadlines are not yet out. The GSW 2027 call for papers opened on 1 Dec 2026, but its paper deadline is UNVERIFIED (a third party says 15 Apr 2027 for the Annals).

### Cited Findings
| Venue | Date | Status | Source |
|---|---|---|---|
| CVPR 2027 workshop acceptance decisions | 22 Dec 2026 | Official (search snippet) | [CVPR 2027 Call for Workshops](https://cvpr.thecvf.com/Conferences/2027/CallForWorkshops) |
| CVPR 2027 workshop papers: author metadata | 29 Mar 2027 | Official (search snippet) | [CVPR 2027 Call for Workshops](https://cvpr.thecvf.com/Conferences/2027/CallForWorkshops) |
| CVPR 2027 workshop camera-ready | 23 Apr 2027 | Official (search snippet) | [CVPR 2027 Call for Workshops](https://cvpr.thecvf.com/Conferences/2027/CallForWorkshops) |
| CVPR 2027 workshops held | 20–21 Jun 2027, Seattle | Official (search snippet) | [CVPR 2027 Dates](https://cvpr.thecvf.com/Conferences/2027/Dates) |
| ISPRS GSW 2027 call for papers opens | 1 Dec 2026 | ISPRS news (search snippet) | [ISPRS News](https://www.isprs.org) |
| ISPRS GSW 2027 Annals full-paper deadline | 15 Apr 2027 | **UNVERIFIED** (third party only) | [Net Zero Compare](https://netzerocompare.com/events/isprs-geospatial-week-2027) |
| ISPRS GSW 2027 event | 19–24 Sep 2027, Warsaw | ISPRS (search snippet) | [ISPRS GSW](https://isprs.org/society/gsw.aspx) |
| 3DV 2027 conference | 6–9 Apr 2027 (main deadline 28 Aug 2026 has passed) | Official | [3DV 2027 CFP](https://3dvconf.github.io/2027/call-for-papers) |
| NeurIPS 2027 E&D | not announced; 2026 cycle was 4/6 May | **UNVERIFIED** for 2027 | [NeurIPS 2026 E&D CFP](https://neurips.cc/Conferences/2026/CallForEvaluationsDatasets) |

### Inferences
- The best-supported H1 2027 plan: (a) a CVPR 2027 3D or digital-twin workshop paper, likely due Feb–Mar 2027 once workshop CFPs appear; and/or (b) an ISPRS GSW 2027 Annals full paper, likely due in spring 2027 (confirm on gsw2027.pl); and (c) NeurIPS 2027 E&D if its timing repeats in May 2027.

### Gaps
- No official GSW 2027 paper deadline was seen. No CVPR 2027 workshop-specific deadline exists yet. ICCV 2027, ECCV, and the ISPRS Journal and Photogrammetric Record (rolling journals with no deadlines) were not checked for special issues.
