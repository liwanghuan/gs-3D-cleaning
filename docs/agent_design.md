# Cleaning agent — design draft v0.1

Status: DRAFT 2026-12-02, for discussion with the researcher, then the professor. Nothing here is built yet.

## 1. What the agent is for
The agent takes a trained 3DGS scene and returns **per-Gaussian labels with evidence**: artefact class, how sure, and why. It never deletes anything on its own. Removal is a separate step that a person confirms.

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
 [7] Export (on request)  labelled .ply; optional removal after confirmation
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

### [7] Export
- A labelled .ply with extra properties.
- Optionally, a "cleaned" .ply that drops only the categories the user selects, after an explicit confirmation listing counts per category.
- The original file is never modified.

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
