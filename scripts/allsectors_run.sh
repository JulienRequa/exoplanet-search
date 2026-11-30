#!/bin/zsh
# Wrapper for scripts/allsectors_download.py (resumable), Julien 2026-11-30 second SanDisk try.
# Starts the USB reset watcher (scripts/usb_reset_watch.py). The downloader writes to ExoData in gentle mode until
# OUTD/DRIVE_STOPPED exists (a reset while writing, or the drive going missing); after that every restart runs in
# Mac process-and-delete mode and never goes back to the drive (that needs Julien's OK).
# Exit 75 (drive missing) or a kill by the watcher → restart at once (now in Mac mode). Other crashes → up to 5
# restarts, 2 min apart. caffeinate keeps the Mac awake while the downloader runs.
cd ~/code/exoplanet-search
PY=/opt/anaconda3/envs/exoplanet/bin/python
OUTD=${ALLSEC_OUT:-results/allsectors_download_2026-11-30}
mkdir -p $OUTD
$PY scripts/usb_reset_watch.py $OUTD &
WATCH=$!
trap "kill $WATCH 2>/dev/null" EXIT
crashes=0
while true; do
  caffeinate -dimsu $PY scripts/allsectors_download.py
  rc=$?
  if [ $rc -eq 0 ]; then echo "$(date +%H:%M) downloader finished or stopped on space (see its log)"; break; fi
  if [ -f $OUTD/DRIVE_STOPPED ] && [ ! -f $OUTD/.mac_switch_logged ]; then
    echo "$(date +%H:%M) DRIVE STOPPED ($(cat $OUTD/DRIVE_STOPPED)) — restarting in Mac mode"; touch $OUTD/.mac_switch_logged
    sleep 5; continue
  fi
  crashes=$((crashes+1)); echo "$(date +%H:%M) crash (exit $rc), restart $crashes/5"
  [ $crashes -ge 5 ] && { echo "too many crashes — stopping"; exit 1; }
  sleep 120
done
