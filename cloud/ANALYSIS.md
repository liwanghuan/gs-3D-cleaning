# Lab runbook: analysis of the 30 runs (`configs/new_parts_analysis_v1.yaml`)

CPU only; the graphics card is not used. The researcher types every command. Everything happens in
a separate copy of the repository (`$WORK/analysis`), so the training copy stays clean.

**Disk:** about 60 GB free (scans 4.5 GB plus extracted copies, Gaussian tables, 3.8 GB of T&T scans).

## 1. Copy the T&T laser scans from the Mac (once, 3.8 GB)
The folder `data/tnt` of the Mac must end up as `~/gs_work_5090/analysis/data/tnt` (step 2 creates
the empty folder). Step 4 compares every file with the Mac's checksums.

## 2. Scripts and environment (about 5 minutes)

    cd ~/gs-3D-cleaning && git checkout main && git pull
    tmux new -s ana
    export WORK=$HOME/gs_work_5090
    bash cloud/setup_analysis.sh 2>&1 | tee -a $WORK/setup_analysis.log      # must end: ANALYSIS_SETUP_DONE

## 3. ETH3D laser scans (4.5 GB download)

    bash cloud/get_eth3d_scans.sh 2>&1 | tee -a $WORK/get_eth3d_scans.log    # must end: ETH3D_SCANS_DONE

## 4. Does this machine give the same results as the Mac?

    bash cloud/run_analysis.sh check 2>&1 | tee -a $WORK/run_analysis.log    # must end: REPRODUCTION_OK Barn

It repeats the official Barn run and compares every AUC, interval and verdict with the committed
Mac results (tolerance fixed in the config). If it prints `STOP`, send me the message: no new
scene is run on this machine then.

## 5. All 30 runs, then leave

    bash cloud/run_analysis.sh 2>&1 | tee -a $WORK/run_analysis.log

`Ctrl-b`, then `d`. One line per finished run; what a run is doing is in `$WORK/analysis_logs/<name>.log`.
Two runs at a time; `JOBS=1 bash cloud/run_analysis.sh` if memory is short. A failed run
does not stop the others. The same command again continues where it stopped.

    tail -3 $WORK/run_analysis.log                                          # done: ANALYSIS_ALL_DONE

## 6. Copy one small file to the Mac
`$WORK/results_new_parts.tar.gz` (tables, configs, logs; no models, scans or photographs), with
the size and sha256 lines printed at the end. Delete nothing on the lab machine.
