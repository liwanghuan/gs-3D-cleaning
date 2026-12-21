# Cloud runs: training the laser-referenced scenes

Trains Truck (control) and the five scenes of `configs/laser_scenes_v1.yaml` with the
pinned official 3DGS code. Every setting is in `configs/training_v1.yaml`.

**Not yet run on a GPU.** `cloud/test_cloud.py` checks the logic with a fake trainer on
any machine; installation, GPU memory and run time are unknown until the pilot.

## Before the first run
1. Research credits active, GPU quota for one L4 granted, budget alert set (researcher).
2. `training_v1.yaml` is FIXED (2026-12-16) and committed. The scripts refuse to train with uncommitted configs.

## Create the VM (researcher, on a machine with `gcloud`)
Choose an Ubuntu 22.04 image with an NVIDIA driver (`gcloud compute images list --project deeplearning-platform-release`), then:

    gcloud compute instances create gs-train --zone=<zone> --machine-type=g2-standard-8 \
      --image=<image> --image-project=deeplearning-platform-release \
      --boot-disk-size=100GB --boot-disk-type=pd-balanced --maintenance-policy=TERMINATE \
      --max-run-duration=12h --instance-termination-action=STOP

`--max-run-duration` stops the VM after 12 hours even if something hangs. A stopped VM still costs its disk.

## Run (on the VM, from the repository root)

    bash cloud/setup.sh                 # environment and official code at pinned versions
    bash cloud/get_data.sh              # 8.0 GB, checksum verified
    ONLY=pilot bash cloud/run_all.sh    # Truck control and Barn: read time, memory and PSNR first
    nohup bash cloud/run_all.sh > ~/gs_work/run_all.log 2>&1 &    # the rest; finished runs are skipped

Each run ends in `~/gs_work/runs/<scene>_run<k>/` with logs, held-out metrics and `manifest.json`
(commits, command lines, versions, time, peak memory, checksum of the model).

## Lab RTX 5090 instead of the cloud (branch `gpu-5090`, merged into `main` on 2026-12-21)

The RTX 5090 (Blackwell) cannot run the CUDA 11.8 environment of `training_v1.yaml`.
`configs/training_v1_5090.yaml` changes only the environment (torch 2.7.1+cu128, CUDA 12.8)
and the machine; data, code commit, arguments, seed and scene order are the same
(`cloud/test_cloud.py` checks this). All runs must use one config: whichever is FIXED
first is used for every run, the Truck control included.

1. Confirm the machine (GPU memory, main memory >= 32 GB, ~100 GB disk, Linux) and fill
   in `machine` in the config.
2. Install and check, in a work directory of its own (several GPUs: pick one with `CUDA_VISIBLE_DEVICES`):

       export TRAINING_CONFIG=configs/training_v1_5090.yaml WORK=$HOME/gs_work_5090
       bash cloud/setup.sh                 # must end with SETUP_DONE

   If the two CUDA extensions do not compile, stop and report the log: the official code
   must not be edited, so any fix is a decision to record first.
3. Researcher: set `status: FIXED` and the date in the config, and commit, before any training.
4. With the same two variables exported: `bash cloud/get_data.sh`, then `ONLY=pilot bash cloud/run_all.sh`,
   then the rest as above. Copy `$WORK/runs/*` to `data/models_laser/` on the Mac.

## Fetch, then stop the VM

    mkdir -p data/models_laser
    gcloud compute scp --recurse 'gs-train:~/gs_work/runs/*' data/models_laser/ --zone=<zone>
    gcloud compute instances stop gs-train --zone=<zone>

Compare each model with `ply_sha256` in its manifest before deleting anything on the VM.

## Analyse (CPU, on the Mac)

    source .venv/bin/activate
    bash src/run_laser_scene.sh Barn          # or Truck_run1, Truck_run2
    python src/near_far_test.py --summary     # hypothesis C, after the planned scenes

The alignment check runs before any AUC is computed and stops the scene if it fails.
`src/test_laser_pipeline.py` sends the published truck model through the same steps and
requires the existing truck results exactly.

## View density, Church and ETH3D (`configs/view_density_v1.yaml`)

19 further runs on the lab RTX 5090 with the same environment and official code: the five
scenes with 40 photographs, Church, and the 13 ETH3D training scenes. Step-by-step commands:
[`cloud/VIEW_DENSITY.md`](VIEW_DENSITY.md). Local test without a GPU: `python cloud/test_view_density.py`.
