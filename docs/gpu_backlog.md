# GPU backlog — work that waits for a GPU

Created 2026-12-14. Updated 2026-12-16: patched OpenSplat replaced by our own program on gsplat (researcher's decision; reasons in `docs/agent_design.md` §2c).

Collects every task that needs rendering, training or CUDA and so cannot run under AGENTS.md §1.5 (CPU and numpy only). Each item states why it needs a GPU, what it produces, what it depends on, and what it serves: the paper, the cleaning agent, or both.

Sources:
- `docs/agent_design.md` §2c, §6;
- `configs/paper_v1.yaml` (`scenes.gated_gpu`, `signals.not_included`);
- `out/reports/paper_v1/A3_benchmark.md`.

---

## Preconditions (nothing below starts before all of these hold)

| # | Precondition | Owner | Status (2026-12-14) |
|---|---|---|---|
| C1 | Google Cloud research credits active | Google | Applied 2026-12-07. A decision is expected 4–6 weeks after applying. Project start 2027-01-01; the credits must be activated within 60 days. |
| C2 | GPU training and rendering allowed. This changes AGENTS.md §1.5; the change is logged with old rule, new rule and reason. | researcher | Lifted by the researcher 2026-12-14: the rule existed only because there was no GPU. Still to be logged in AGENTS.md when GPU work starts |
| C3 | Dependencies PyTorch and gsplat (Apache-2.0). Replaces the OpenSplat / AGPL-3.0 question. | researcher | **Approved 2026-12-16** |
| C4 | Researcher OK for each data download, after the sizes are listed | researcher | Per download |
| C5 | Cost guard on the GCP project: budget alert, VM stopped when idle | researcher + agent | Not set up |

Budget in the credits application: one NVIDIA L4 (g2-standard-4) for about 100 h on demand ($71.68), a 100 GB balanced disk and 50 GB of Cloud Storage. About $131 over 6 months. The per-task GPU hours below are **not yet estimated**; they will be measured during G0 and added here.

---

## Priority 1 — needed for the paper

### G1 · SplatAudit fidelity check (official code vs our re-implementation)
- **Why GPU:** SplatAudit's model loader depends on CUDA (upstream `GaussianModel`). On this Mac we only read their code, and the A3 benchmark rests on our re-implementation (`src/paper_baselines.py`). That re-implementation is checked against a brute-force transcription of the equations, but never against their own code.
- **What:** run the official SplatAudit code, at a pinned commit, on the truck `.ply`. Compare per-Gaussian outputs with ours:
  - neighbour counts `|N_i|`;
  - mutual counts;
  - confidence `C_i`.
  
  Report the exact-match rate, the max |diff| and Spearman ρ, then repeat on the other 4 scenes if truck matches.
- **Pass rule (fix before running):** float32 against float64 allows small differences, so define the tolerance in a config before the run. If it does not pass, re-run A3 with their outputs and report both versions.
- **Safety:** this means running downloaded code. Do it only on the isolated cloud VM, after reading it, with the researcher's OK, and never on this Mac.
- **Serves:** paper. This closes the most obvious reviewer objection ("your re-implementation is wrong").
- **Depends on:** C1, C2, C5, G0.

### G2 · More laser-referenced scenes (L2 on more than one scene)
- **Why GPU:** the 5 Tanks & Temples *training* scenes have laser ground truth but no published pre-trained 3DGS model, so the models must be trained.
- **What:**
  1. Download the scenes: Barn, Caterpillar, Courthouse, Ignatius, Meetingroom. List the images, COLMAP and laser-GT sizes first, and get OK per C4.
  2. Train each with the **unmodified Inria recipe**, as in `configs/paper_v1.yaml` `scenes.gated_gpu`.
  3. Then run the existing CPU pipeline:
     - T1 features;
     - alignment with the T&T alignment file plus `align_reference.py`, checked by the T2 frame test;
     - L2 label with τ_scan = L1 τ × alignment scale;
     - `paper_baselines.py`, `paper_evaluate.py`, `paper_sensitivity.py`.
- **Serves:** paper. This is its largest weakness: today every laser-label number comes from truck alone.
- **Depends on:** C1, C2, C4, C5. The trainer is the Inria reference implementation, not gsplat, so the models match the published ones.
- **Fixed 2026-12-16, before any model exists:** scene order, allowed exclusions, cutoff date, alignment check and hypothesis C are in `configs/laser_scenes_v1.yaml`; the test is `src/near_far_test.py`. Five scenes agreed by the researcher and the professor. The laser scans are already local (downloaded 2026-12-14, not analysed). Image size, COLMAP source, versions and seed are fixed in `configs/training_v1.yaml` (2026-12-16, confirmed by the researcher); scripts in `cloud/`.
- **Open:** whether the Inria trainer or gsplat is used here. The config says Inria. If that changes, log it.

---

## Priority 2 — needed for the cleaning agent (repair and verification)

### G0 · Cloud setup and gsplat install (prerequisite for G1, G3–G5)
- Create a GCP VM: g2-standard-4 with an L4 and a 100 GB balanced disk. Add a budget alert and an auto-stop (C5).
- Install PyTorch and gsplat at pinned versions.
- Our evaluation (P3) and refit (P1, P2, P4) programs are written and tested on the Mac beforehand, on small scenes (agent_design §2c).
- Re-run those tests on the GPU, and compare gsplat with our reference renderer on the same small scene, before any real scene.
- Measure the GPU memory for truck and bicycle.
- Record the GPU hours for one truck training run, so G2–G5 can be costed.

### G3 · B0 calibration run
- Train gsplat from scratch on truck with its unmodified default recipe and the same training split. Score it on the held-out views (every 8th image).
- Repeat over several fixed seeds. This gives the seed-to-seed noise floor.
- **Purpose:** establish whether gsplat-trained and Inria-trained models are comparable, and how big a "real" improvement must be.

### G4 · Verification renders, P3 (pipeline step [8])
- Render the held-out and training views before and after each repair, on the same build and backend. Report per-image PSNR and SSIM.
- Test N6 as a prediction stated in advance: removing a true floater should make **training** views slightly worse and **held-out** views better.
- Warning from the literature: EDC saw both rise after pruning.
- Without G4, repairs are reported only as edits, not as improvements.

### G4b · Label-free comparison of signals by held-out rendering (added 2026-12-14, researcher's decision)
- **Why:** the A3 verdict on SplatAudit and REFINE is open to the challenge "your label is wrong or points the wrong way". Our label measures *geometric support*, not every notion of an artefact. A comparison that uses no label at all answers that challenge directly.
- **What:**
  1. For each signal (ours, simple baselines, SplatAudit, REFINE, TIDI k16), remove the X % most artefact-like Gaussians according to its frozen direction (R1).
  2. Render the held-out views (every 8th image) with P3 and measure the change in PSNR and SSIM against the unedited model. Repeat on the training views.
  3. Compare against a **random removal** of the same X %, the null.
  4. Report every signal at every X, over the same seeds as G3.
- **Fixed before running** (logged in a config):
  - the removal budgets X;
  - the scenes;
  - the views;
  - the metrics;
  - the rule for "signal A beats signal B", which must exceed the seed noise measured in G3.
- **Also in the same GPU session:** a tie diagnostic for SplatAudit. Its confidence is 0 for every Gaussian with fewer than 4 coverers: 52 % truck, 18 % room, 15 % playroom, 49 % garden, 60 % bicycle. This is the AUC among Gaussians with non-zero confidence, reported as exploratory and outside the frozen protocol. It is run together with G1, so that it uses the official implementation.
- **Caveats:**
  - EDC found both training and held-out PSNR rising after pruning, so "held-out improves" is a prediction, not a given.
  - Removing 1 % of Gaussians may change PSNR by less than the seed noise. If so, report that and do not raise X after looking.
- **Serves:** paper (method comparison independent of the label) and agent (choice of triage signal).
- **Depends on:** G0 (P3), G3 (noise floor); G1 for the SplatAudit scores.

### G5 · R3a local refit and R3b full refit
- Both start from the same repaired `.ply` (after R1/R2), with the same steps, seeds and backend.
  - R3a moves only the Gaussians within a fixed radius of the edited units; all others are frozen (P1).
  - R3b moves all Gaussians, with no densification (P2).
- Settings fixed before the first run (decision 11): refit radius in spacing units, step count, seeds.
- Reported over several seeds as mean and range. GPU training is not bitwise deterministic.
- Memory: to be measured with gsplat in G0. The earlier figures (truck about 5 GB, garden and bicycle about 12 GB) came from the OpenSplat README and no longer apply.

---

## Priority 3 — optional, only if time and credits allow

### G6 · Rendering-based baselines (`paper_v1.yaml` `signals.not_included`)
- Candidates:
  - Vis4GS blur and needle scores;
  - TIDI-GS visibility counter and gradient EMA;
  - LightGaussian, Mini-Splatting, EAGLES, RadSplat (alpha-blending contribution);
  - PUP-3DGS, Speedy-Splat (gradients or Fisher);
  - GaussFlaw (learned 2D detector).
- Each is added as a logged change and reported **separately**, never mixed into the frozen A3 table.

### G7 · Occlusion-aware visibility (z-buffer) — decision 5
- `view_frac` has no occlusion test, the critique made by Rogge et al. A depth-buffer or transmittance pass would give an occlusion-aware "seen". It would also unlock colour evidence (rendered vs photo per Gaussian).
- This could partly run on CPU, but it is rendering, so it is gated with C2.

---

## Before any render: truck image size (resolved 2026-12-16)
- The photographs are 979×546 (all 251). The COLMAP camera is 1957×1091, and `cameras.json` repeats the COLMAP size, so it is no evidence of the training size. With `resolution=1`, 3DGS trains at the photograph's size. **Render truck at 979×546**, with the intrinsics scaled.
- `src/views.py` refuses a photo whose size differs from its camera. The scaling rule still has to be added there, as an explicit config setting.
- The `protocol_v1` changes log wrongly says truck is unaffected, and truck's stored features were computed at 1957×1091. Measured effect (`src/diag_truck_resolution.py`, N = 2,541,226): within-depth AUC changes by at most 0.0002 for `view_frac`, `max_parallax_deg` and `refine_view_weight`, and by +0.018 (L1) to +0.046 (L2) for `contrib_ratio`, which stays below 0.5. Recomputed 2026-12-16 with the researcher's approval: `out/reports/truck_resolution_rerun.md`.

---

## Not GPU, listed here so it is not confused
- **VLM as reviewer (decision 4):** API calls, not local GPU, but still gated by the professor.
- Everything in A1–A3, T1–T8 and protocol v2 runs on CPU and stays that way.

## Order once the preconditions hold
G0 → G1 (fast, closes the paper's main objection) → G2 (largest paper gain, most GPU hours) → G3 → G4 → G4b (label-free comparison for the paper) → G5 → G6 / G7 if credits remain.
