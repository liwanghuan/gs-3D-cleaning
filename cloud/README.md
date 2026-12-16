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
