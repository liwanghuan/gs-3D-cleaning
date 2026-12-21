# Measuring artefacts in trained 3D Gaussian Splatting scenes

A 3D Gaussian Splatting (3DGS) scene is made of millions of small, coloured, semi-transparent
blobs ("Gaussians"). Training only asks that the blobs reproduce the photographs. Nothing checks
that every blob sits on a real surface. So a trained scene contains blobs floating in the air
(**floaters**), thin spikes stretched along a viewing ray (**needles**) and oversized blobs
across a surface (**dilations**). They are not training failures: they make the training
photographs look right.

Because each artefact is one numbered Gaussian, it can in principle be **found and labelled one
by one**. This repository tests how far that works:

1. score every Gaussian of a trained model with simple signals computed from the model and its
   cameras only (how many views see it, how far it is from its neighbours, its size, shape and
   opacity, plus several published scores);
2. compare those scores with independent geometry: **terrestrial laser scans** of the scenes, and
   the COLMAP points used to start training;
3. report how well each signal separates Gaussians far from the real surface from the rest,
   including where it fails.

It is a measurement study, not a new cleaning method. Negative results are reported in full.

## What it looks like

![Truck: where the laser label and the SfM label put their positives](out/figures/readme/1_truck_labels.png)

Every dot is the centre of one Gaussian of the published *truck* model, inside the official
Tanks and Temples crop, after aligning the model to the laser scan.

- **Grey:** within 0.289 m of the laser scan, i.e. on a scanned surface.
- **Coloured:** farther away, the candidates for artefacts. A band of floaters hangs about 4 m above the ground,
  over the truck; others sit under the ground.
- **Blue vs orange:** the cheaper label, distance to the COLMAP points (the "SfM label"), finds only
  the blue ones. The orange ones are missed.
- **The overhead wire** is orange too, but it is a real object that the scanner missed. The laser
  label has its own blind spots. Every report says which ones.

## How it works

```mermaid
flowchart LR
  A["Trained 3DGS model<br/>+ COLMAP cameras"] --> B["Signals per Gaussian<br/>numpy, CPU"]
  C["Laser scan<br/>(aligned to the model)"] --> D["Labels per Gaussian<br/>L2: far from the scan<br/>L1: far from COLMAP points"]
  A --> D
  B --> E["AUC within camera-depth strata<br/>spatial block bootstrap<br/>stability rule fixed in advance"]
  D --> E
  E --> F["Report: numbers with N,<br/>what it does and does not show"]
```

- **Signals** are computed in numpy on the CPU. GPUs are used only to train models for new
  scenes, with fixed settings (`configs/training_v1_5090.yaml`).
- **Depth strata:** most signals and both labels change with distance from the cameras. AUCs are
  therefore computed inside bins of camera depth (five for the laser label) and then averaged. Otherwise a signal could
  win simply by measuring depth.
- **Fixed in advance:** thresholds, tests and the "stable" rule are written into `configs/`
  before results are seen. Every later change is logged there with the old value, the new value
  and the reason.

## Main results so far

![Within-depth AUC of every signal against the laser label on five scenes](out/figures/readme/2_laser_benchmark.png)

Five Tanks and Temples scenes with laser scans: Barn, Caterpillar, Courthouse, Ignatius and
Meetingroom. Models were trained with the official 3DGS code. AUC 0.5 means "no better than
chance"; a signal counts as stable only if it lands on the same side of 0.5 on all five scenes.

| Finding | Numbers | Report |
|---|---|---|
| **Distance to neighbours ("isolation") is stable against the laser.** Volume also passes the stability rule. | Within-depth AUC: isolation 0.757–0.999; k = 16 variant 0.789–1.000; volume 0.565–0.946 | [`A_main_line.md`](out/reports/laser_v1/A_main_line.md) |
| **Isolation beats both published geometry-only scores** (SplatAudit, our re-implementation; REFINE) | On 5 of 5 scenes; paired difference +0.125 to +0.512, CI excludes 0 | [`A_main_line.md`](out/reports/laser_v1/A_main_line.md) |
| **The cheap SfM label is not a safe stand-in for the laser.** Its agreement with the laser label varies by scene. | Precision 48.03–100.00 %, recall 9.46–98.51 % | [`B_finding.md`](out/reports/laser_v1/B_finding.md) |
| **View coverage looks good against the SfM label but reverses against the laser** | View fraction 0.543–0.724 on the SfM label; 0.234–0.458 on the laser label on 4 of 5 scenes | [`A_main_line.md`](out/reports/laser_v1/A_main_line.md) |
| **A hypothesis fixed in advance (near vs far artefacts) was inconclusive** | Positive on 4 scenes, negative on Courthouse (−0.229) | [`C_hypothesis.md`](out/reports/laser_v1/C_hypothesis.md) |
| **Retraining the same scene moves the numbers** | Two trainings of truck: AUC changes median 0.027, max 0.082 (N = 22); no comparison verdict changes | [`seed_replicate.md`](out/reports/laser_v1/seed_replicate.md) |
| **Real thin structures and needle artefacts cannot be told apart by geometry.** We measure the size of that ambiguous set rather than resolve it. | First five scenes (SfM label): ambiguous fraction among the most elongated 2 %, 36.3–78.8 % (depends on the fixed band width) | [`A3_benchmark.md`](out/reports/paper_v1/A3_benchmark.md) |

**Limits that apply to all of the above:**
- The laser label counts surfaces the scanner missed as errors (the wire above).
- The SfM label is missing on textureless surfaces.
- Five scenes come from one dataset and were trained with one 3DGS implementation, mostly once
  each.

Runs that test the last point are prepared:
- 40-photograph subsets;
- ETH3D;
- a second implementation, gsplat, with two densification schemes.

See [`cloud/VIEW_DENSITY.md`](cloud/VIEW_DENSITY.md).

## Where to start

| To see | Open |
|---|---|
| A three-line summary of every experiment, newest first | [`RESULTS.md`](RESULTS.md) |
| The five laser scenes: main result, label comparison, hypothesis | [`out/reports/laser_v1/`](out/reports/laser_v1/) |
| The benchmark of eleven signals on the first five scenes (SfM label) | [`out/reports/paper_v1/A3_benchmark.md`](out/reports/paper_v1/A3_benchmark.md) |
| How the laser label is built | [`out/reports/L2_scan_label.md`](out/reports/L2_scan_label.md) |
| An overview of the first phase (T1–T8) | [`out/reports/milestone_T1_T8.md`](out/reports/milestone_T1_T8.md) |
| The rules every analysis follows | [`AGENTS.md`](AGENTS.md) |
| The planned cleaning agent (design only) | [`docs/agent_design.md`](docs/agent_design.md) |

Every report has the same four parts:
1. what was done;
2. the numbers, with sample sizes;
3. what the result does and does not show;
4. what broke.

## Layout

```
src/       analysis code (numpy on CPU; src/composite.c for exact compositing)
configs/   one YAML per run, with its change log
out/       reports/ (markdown and CSV) and figures/
cloud/     training scripts and runbooks for the lab GPU (official 3DGS code, gsplat)
docs/      design notes for later work
```

Scene data (`data/`) and per-Gaussian feature tables (`out/features/`) are not included: together
they are over 16 GB. Models, photographs and laser scans come from their public sources:
- the Inria pre-trained 3DGS models;
- Mip-NeRF 360;
- Tanks and Temples, with the photographs and COLMAP models as prepared by GOF.

They are not redistributed here.

## Running

```
python -m venv .venv && .venv/bin/pip install -r requirements.txt
bash src/run_scene.sh truck          # features and evaluation for one scene
bash src/run_laser_scene.sh <scene>  # full pipeline for a laser-scanned scene
python src/readme_figures.py         # the two figures above (needs the truck feature tables)
```

Paths and settings for each scene are in `configs/T1_<scene>.yaml`.

## Licence

MIT, see [`LICENSE`](LICENSE). This covers our code only; the datasets and the 3DGS code keep
their own licences.
