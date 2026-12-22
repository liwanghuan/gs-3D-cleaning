# Lab runbook: view density, Church, ETH3D and gsplat (`configs/view_density_v1.yaml`, `configs/implementations_v1.yaml`)

The researcher types every command. Training runs inside `tmux`, so closing the SSH window
does not stop it. Everything in this runbook uses the environment, the official code and the
data already set up for the five scenes (`$HOME/gs_work_5090`).

## What will be trained (19 + 12 runs, in this order, one at a time)

| Part | Runs | Photographs | Arguments (official `train.py`) | Rendering |
|---|---|---|---|---|
| 1. T&T with 40 photographs | Barn, Caterpillar, Courthouse, Ignatius, Meetingroom | 40 each (fixed stride) | `-r 2 --data_device cpu --iterations 30000` (no `--eval`) | none |
| Church | Church (all photographs), then Church with 40 | all / 40 | full: as the five scenes (`--eval -r 2 ...`); 40: as Part 1 | full model only |
| 2. ETH3D | courtyard, delivery_area, electro, facade, kicker, meadow, office, pipes, playground, relief, relief_2, terrace, terrains | 14–76 | `--eval -r 977 --data_device cpu --iterations 30000` | held-out images |

| 3. gsplat (another implementation) | Barn, Caterpillar, Courthouse, Ignatius, Meetingroom, Truck with preset `default`, then the same six with preset `mcmc` | all (same data as the five scenes) | `simple_trainer.py <preset> --data_factor 2 --disable_viewer --save_ply`, all else the preset's defaults | held-out images (gsplat default) |

**Time.** The five scenes took 7–11 minutes of training each on this card (`manifest.json`,
`seconds.train`: 428–666 s). Expect roughly 3–4 hours for the 19 runs of Parts 1–2 and
2–3 hours for the 12 gsplat runs: about 6–7 hours in one queue, plus the gsplat installation
(about 15–30 minutes, attended) and the ETH3D download.

**Disk.** About 40 GB free in `$WORK`:
- ETH3D archive 5.9 GB (5,887,406,146 bytes), plus its extracted copy;
- 19 models of about 0.3–1.3 GB each;
- gsplat: its own half-size PNG copies of the photographs (a few GB, made once per scene) and
  12 models (MCMC models have at most 1,000,000 Gaussians).

## 0. Get the scripts (once)

    cd ~/gs-3D-cleaning                 # the repository folder on the lab machine
    git checkout main && git pull       # gpu-5090 was merged into main on 2026-12-21
    git log -1 --oneline                # must show "Lab runbook: run from main ..." or a later commit
    git status --short configs cloud    # must print nothing: runs refuse uncommitted changes

## 1. Start a tmux session and set the two variables

    tmux new -s vd                      # later: tmux attach -t vd ; leave with Ctrl-b then d
    export TRAINING_CONFIG=configs/training_v1_5090.yaml WORK=$HOME/gs_work_5090
    export MAMBA_ROOT_PREFIX=$WORK/mamba PYTHONNOUSERSITE=1     # needed by the commands typed by hand; also in every new tmux window
    ls $WORK/download/TNT_GOF.zip $WORK/data    # the archive and the five scenes must still be there

## 2. Check the scripts on this machine (no GPU used, about 10 seconds)

    $WORK/bin/micromamba run -n gs python cloud/test_view_density.py     # must end: ALL 21 CHECKS PASSED
    $WORK/bin/micromamba run -n gs python cloud/test_gsplat.py           # must end: ALL GSPLAT CHECKS PASSED

## 3. Install gsplat (once, attended, about 15–30 minutes)

    bash cloud/setup_gsplat.sh 2>&1 | tee -a $WORK/setup_gsplat.log

- It builds gsplat for this card in its own environment; the official code is not touched.
- It must end with `GSPLAT_SETUP_DONE`. If it prints `STOP` or a build error instead, copy the
  last 30 lines to me and **do not start the queue's gsplat part by hand**: the queue still runs
  Parts 1–2 and reports the gsplat runs as failed.

Then a short trial run on the card (about 5 minutes, attended):

    $WORK/bin/micromamba run -n gsplat python cloud/smoke_gsplat.py 2>&1 | tee -a $WORK/smoke_gsplat.log

- It trains Truck for 1,000 steps with each preset (densification, held-out evaluation, ply
  export and the mapping back to the COLMAP frame all run once). The output is never analysed.
- It must end with `SMOKE_OK`. If it prints `SMOKE_FAILED`, copy the lines above it to me. You can
  still start the queue (step 5) for Parts 1–2; the gsplat runs would then most likely fail too.

## 4. ETH3D: download (5.9 GB), unpack, arrange

    bash cloud/get_eth3d.sh 2>&1 | tee -a $WORK/get_eth3d.log

- It must end with `ETH3D_DATA_DONE`.
- If the download breaks, run the same command again; it resumes.
- The first complete download prints `first download: sha256 ...`; copy that line to me.

## 5. Start the whole queue, then leave

    bash cloud/run_lab_all.sh 2>&1 | tee -a $WORK/run_lab_all.log

Then press `Ctrl-b`, release, press `d`. The queue keeps running; you can close SSH and go home.
The window prints one line per finished run; the progress bar of the current run is in
`$WORK/runs_vd/<run>_partial/train_log.txt` (gsplat: `$WORK/runs_impl/<run>_partial/train_log.txt`).
It trains one model at a time: Part 1 → Church → ETH3D → gsplat default → gsplat mcmc.

Next time, check it (in any shell, no need to attach):

    grep -E "RUN_DONE|RUN_FAILED|STOP|SKIPPED|_DONE" $WORK/run_lab_all.log

- Done when the last line is `LAB_ALL_DONE view_density exit 0, gsplat exit 0`.
- `CHURCH_SKIPPED` after `STOP: the archive has no TNT_GOF/TrainingSet/Church/` is expected
  behaviour, not an error. **Do not try to fix it.** Copy the message to me: Church would then
  need a COLMAP run of our own, which is a new decision.
- A failed training of Parts 1–2 stops those parts (`STOP: train failed ...`); the gsplat part
  still runs. A failed gsplat run prints `RUN_FAILED gsplat ...` and the next one starts.
  In both cases copy the last 30 lines of the named log to me. **Do not change any setting, and
  do not delete the failed folder.** A failure is reported as it is (decision D6); we never
  retry with other settings.

## 6. Pack the results for the Mac

    cd $WORK && tar cf runs_vd.tar runs_vd && ls -l runs_vd.tar && sha256sum runs_vd.tar
    cd $WORK && tar cf runs_impl.tar runs_impl && ls -l runs_impl.tar && sha256sum runs_impl.tar

Copy both tar files to the Mac as you did for `runs_5090.tar`, together with their size and
sha256 lines. Keep the lab copy until I have confirmed the checksum on the Mac.

## If something looks wrong

Stop and send me the message. Never edit the official code, a config, or a script on the lab
machine: every run checks that `configs/` and `cloud/` match a commit, and that the official
code (and gsplat) is unmodified, and refuses to train otherwise.

## Done on 2026-12-21/22
All 30 runs finished, none failed; Church was skipped (`TNT_GOF.zip` has no Church) and is not
added (researcher, 2026-12-22). `RUN_DONE gsplat` lines and the manifests of these runs show the
image metrics of step 7,000 instead of 30,000 (a sorting error in `cloud/train_gsplat.py`, fixed
afterwards); the right values are in `gsplat/stats/val_step29999.json`. The models are not affected.

## Analysis
Changed 2026-12-22: it runs on the CPU of the lab machine, see `cloud/ANALYSIS.md`. The plan
before that change:

- Feature extraction, alignment, labels and all analyses (CPU). For the gsplat models, the
  Mac-side adaptation of the pipeline is written before any number is computed.
- Laser scans to download to the Mac, each after the researcher confirms name and size:
  - the 13 ETH3D `*_scan_clean.7z` files (listed 4.3 GB in total);
  - the Church ground truth from tanksandtemples.org (`Church.ply`, `.json`, `_COLMAP_SfM.log`, `_trans.txt`).
