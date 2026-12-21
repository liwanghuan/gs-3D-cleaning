# Lab runbook: view density, Church and ETH3D (`configs/view_density_v1.yaml`)

The researcher types every command. Training runs inside `tmux`, so closing the SSH window
does not stop it. Everything in this runbook uses the environment, the official code and the
data already set up for the five scenes (`$HOME/gs_work_5090`).

## What will be trained (19 runs, in this order)

| Part | Runs | Photographs | Arguments (official `train.py`) | Rendering |
|---|---|---|---|---|
| 1. T&T with 40 photographs | Barn, Caterpillar, Courthouse, Ignatius, Meetingroom | 40 each (fixed stride) | `-r 2 --data_device cpu --iterations 30000` (no `--eval`) | none |
| Church | Church (all photographs), then Church with 40 | all / 40 | full: as the five scenes (`--eval -r 2 ...`); 40: as Part 1 | full model only |
| 2. ETH3D | courtyard, delivery_area, electro, facade, kicker, meadow, office, pipes, playground, relief, relief_2, terrace, terrains | 14–76 | `--eval -r 977 --data_device cpu --iterations 30000` | held-out images |

**Time.** The five scenes took 7–11 minutes of training each on this card (`manifest.json`,
`seconds.train`: 428–666 s). Expect roughly 3–4 hours for all 19 runs, plus the ETH3D download.

**Disk.** About 25 GB free in `$WORK`:
- ETH3D archive 5.9 GB (5,887,406,146 bytes), plus its extracted copy;
- 19 models of about 0.3–1.3 GB each.

## 0. Get the scripts (once)

    cd ~/gs-3D-cleaning                 # the repository folder on the lab machine
    git checkout gpu-5090 && git pull
    git log -1 --oneline                # must show the commit that adds cloud/VIEW_DENSITY.md
    git status --short configs cloud    # must print nothing: runs refuse uncommitted changes

## 1. Start a tmux session and set the two variables

    tmux new -s vd                      # later: tmux attach -t vd ; leave with Ctrl-b then d
    export TRAINING_CONFIG=configs/training_v1_5090.yaml WORK=$HOME/gs_work_5090
    ls $WORK/download/TNT_GOF.zip $WORK/data    # the archive and the five scenes must still be there

## 2. Check the scripts on this machine (no GPU used, about 10 seconds)

    $WORK/bin/micromamba run -n gs python cloud/test_view_density.py     # must end: ALL 21 CHECKS PASSED

## 3. Part 1 and Church (no download needed)

    ONLY=sub40  bash cloud/run_view_density.sh 2>&1 | tee -a $WORK/run_vd.log
    ONLY=church bash cloud/run_view_density.sh 2>&1 | tee -a $WORK/run_vd.log

- Each run prints `RUN_DONE ...`.
- If the Church archive check prints `STOP: the archive has no TNT_GOF/TrainingSet/Church/`
  followed by `CHURCH_SKIPPED`, that is expected behaviour, not an error. **Do not try to fix it.**
  Copy the message to me: Church would then need a COLMAP run of our own, which is a new
  decision.

## 4. ETH3D: download (5.9 GB), unpack, arrange

    bash cloud/get_eth3d.sh 2>&1 | tee -a $WORK/get_eth3d.log

- It must end with `ETH3D_DATA_DONE`.
- If the download breaks, run the same command again; it resumes.
- The first complete download prints `first download: sha256 ...`; copy that line to me.

## 5. ETH3D training

    ONLY=eth3d bash cloud/run_view_density.sh 2>&1 | tee -a $WORK/run_vd.log

- It must end with `VD_ALL_DONE`.
- A run that fails stops the script, with `STOP: train failed ...` and the log path. Copy the
  last 30 lines of that log to me. **Do not change any setting, and do not delete the failed folder.**
  A failure is reported as it is (decision D6); we never retry with other settings.

## 6. Pack the results for the Mac

    cd $WORK && tar cf runs_vd.tar runs_vd && ls -l runs_vd.tar && sha256sum runs_vd.tar

Copy `runs_vd.tar` to the Mac as you did for `runs_5090.tar`, together with the size and
sha256 line. Keep the lab copy until I have confirmed the checksum on the Mac.

## If something looks wrong

Stop and send me the message. Never edit the official code, a config, or a script on the lab
machine: every run checks that `configs/` and `cloud/` match a commit, and that the official
code is unmodified, and refuses to train otherwise.

## Not done in the lab (Mac, afterwards)

- Feature extraction, alignment, labels and all analyses (CPU).
- Laser scans to download to the Mac, each after the researcher confirms name and size:
  - the 13 ETH3D `*_scan_clean.7z` files (listed 4.3 GB in total);
  - the Church ground truth from tanksandtemples.org (`Church.ply`, `.json`, `_COLMAP_SfM.log`, `_trans.txt`).
