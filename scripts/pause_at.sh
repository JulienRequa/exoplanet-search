#!/bin/zsh
# Clean pause before Julien's flight (2026-11-30): at PAUSE_AT ("YYYY-MM-DD HH:MM") ask every simulation to pause
# at a clean checkpoint (results/PAUSE_SIMS), wait for them and for the downloader to stop (it pauses itself at the
# same time via its own PAUSE_AT), then write one SAFE TO EJECT message covering the drive and the simulations:
#   results/allsectors_download_2026-11-30/SAFE_TO_EJECT.txt  (and a copy at ~/code/exoplanet-search/SAFE_TO_EJECT.txt)
# plus a macOS notification. Reads only the system's process list, our own files, and lsof; writes nothing on the drive.
#   nohup zsh scripts/pause_at.sh "2026-12-01 03:15" &
cd ~/code/exoplanet-search
PY=/opt/anaconda3/envs/exoplanet/bin/python
target=$(date -j -f "%Y-%m-%d %H:%M" "$1" +%s)
until [ $(date +%s) -ge $target ]; do sleep 30; done
echo "$(date +%H:%M:%S) pause time reached — asking simulations to pause"
touch results/PAUSE_SIMS
R=results/allsectors_download_2026-11-30
deadline=$(( $(date +%s) + 20 * 60 ))
while [ $(date +%s) -lt $deadline ]; do
  sims=$(ps -axo command | grep -cE "^$PY sims/(verdict_v3_sim.py run|allsectors_revalidation_sim.py (pixel|tier))")
  dl=0; [ -f $R/downloader.pid ] && kill -0 $(cat $R/downloader.pid) 2>/dev/null && dl=1
  [ $sims -eq 0 ] && [ $dl -eq 0 ] && break
  sleep 10
done
sync
$PY scripts/safe_to_eject.py
cp $R/SAFE_TO_EJECT.txt SAFE_TO_EJECT.txt
osascript -e "display notification \"$(head -1 SAFE_TO_EJECT.txt)\" with title \"Exoplanet runs paused\"" 2>/dev/null
echo "$(date +%H:%M:%S) done"; cat SAFE_TO_EJECT.txt
