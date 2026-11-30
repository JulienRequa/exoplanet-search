#!/bin/zsh
# Wrapper for scripts/allsectors_download.py (resumable), Julien 2026-11-30.
# Starts the USB reset watcher (scripts/usb_reset_watch.py, read-only on the system log). The downloader writes to
# ExoData until OUTD/DRIVE_STOPPED exists (a reset while writing, or the drive going missing); after that every
# restart runs in Mac process-and-delete mode and never goes back to the drive (that needs Julien's OK).
#   exit 0  → finished (or stopped on a space limit) → end
#   exit 3  → paused at PAUSE_AT (SAFE_TO_EJECT.txt written). Drive mode: wait until the drive has been ejected and
#             plugged in again (checked every 30 s; marker file must match), wait 60 s for it to settle, resume.
#             Mac mode: resume after RESUME_MAC_AT. PAUSE_AT is cleared, so it does not pause again.
#   exit 75 or killed by the watcher → restart at once (now in Mac mode)
#   other crashes → up to 5 restarts, 2 min apart
# caffeinate keeps the Mac awake only while the downloader runs (not while waiting for the drive).
cd ~/code/exoplanet-search
PY=/opt/anaconda3/envs/exoplanet/bin/python
OUTD=${ALLSEC_OUT:-results/allsectors_download_2026-11-30}
mkdir -p $OUTD
$PY scripts/usb_reset_watch.py $OUTD &
WATCH=$!
trap "kill $WATCH 2>/dev/null" EXIT
drive_here() { $PY -c "import sys; sys.path.insert(0,'scripts'); import exodata; sys.exit(0 if exodata.available() else 1)"; }
crashes=0
while true; do
  caffeinate -dimsu $PY scripts/allsectors_download.py
  rc=$?
  if [ $rc -eq 0 ]; then echo "$(date +%H:%M) downloader finished or stopped on a space limit (see above)"; break; fi
  if [ $rc -eq 3 ]; then
    unset PAUSE_AT
    if [ -f $OUTD/DRIVE_STOPPED ]; then
      echo "$(date +%H:%M) paused (Mac mode); resuming after ${RESUME_MAC_AT:-now}"
      if [ -n "$RESUME_MAC_AT" ]; then
        target=$(date -j -f "%Y-%m-%d %H:%M" "$RESUME_MAC_AT" +%s)
        until [ $(date +%s) -ge $target ]; do sleep 60; done
      fi
    else
      echo "$(date +%H:%M) paused — SAFE TO EJECT (see $OUTD/SAFE_TO_EJECT.txt). Waiting for the drive to be ejected…"
      while drive_here; do sleep 30; done
      echo "$(date +%H:%M) drive ejected. Waiting for it to be plugged in again…"
      until drive_here; do sleep 30; done
      echo "$(date +%H:%M) drive is back; resuming in 60 s"; sleep 60
    fi
    continue
  fi
  if [ -f $OUTD/DRIVE_STOPPED ] && [ ! -f $OUTD/.mac_switch_logged ]; then
    echo "$(date +%H:%M) DRIVE STOPPED ($(cat $OUTD/DRIVE_STOPPED)) — restarting in Mac mode"; touch $OUTD/.mac_switch_logged
    sleep 5; continue
  fi
  crashes=$((crashes+1)); echo "$(date +%H:%M) crash (exit $rc), restart $crashes/5"
  [ $crashes -ge 5 ] && { echo "too many crashes — stopping"; exit 1; }
  sleep 120
done
