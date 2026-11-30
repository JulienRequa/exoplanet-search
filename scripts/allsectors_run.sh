#!/bin/zsh
# Overnight wrapper for scripts/allsectors_download.py (resumable). Exit 75 = drive missing → wait 5 min and
# retry while the drive is out (never downloads to the Mac). Other crashes → retry up to 5 times, 2 min apart.
# caffeinate keeps the Mac awake while this runs.
cd ~/code/exoplanet-search
PY=/opt/anaconda3/envs/exoplanet/bin/python
crashes=0
while true; do
  caffeinate -dimsu $PY scripts/allsectors_download.py
  rc=$?
  if [ $rc -eq 0 ]; then echo "$(date +%H:%M) finished"; break; fi
  if [ $rc -eq 75 ]; then echo "$(date +%H:%M) drive missing — waiting 5 min"; sleep 300; continue; fi
  crashes=$((crashes+1)); echo "$(date +%H:%M) crash (exit $rc), restart $crashes/5"
  [ $crashes -ge 5 ] && { echo "too many crashes — stopping"; exit 1; }
  sleep 120
done
