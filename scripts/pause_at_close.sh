#!/bin/zsh
# Clean pause before Julien leaves (2026-12-02 instruction: "At 6:40 am: pause everything at a clean checkpoint and
# leave a 'SAFE TO CLOSE' message with progress on each job"). At PAUSE_AT ("YYYY-MM-DD HH:MM"):
#   1. results/PAUSE_SIMS → every resumable simulation saves a clean checkpoint and exits (exit 3)
#   2. the dev re-run (one star per job, results appended per star) is stopped if still running (resumable)
#   3. the USB watcher (kernel-log reader) is stopped; lsof confirms no open file on the drive
#   4. SAFE_TO_CLOSE.txt (repo root) with each job's progress + a macOS notification. Nothing written on the drive.
#   nohup zsh scripts/pause_at_close.sh "2026-12-03 06:40" &
cd ~/code/exoplanet-search
PY=/opt/anaconda3/envs/exoplanet/bin/python
target=$(date -j -f "%Y-%m-%d %H:%M" "$1" +%s)
until [ $(date +%s) -ge $target ]; do sleep 30; done
echo "$(date '+%F %H:%M') pause time reached" >> results/sim_logs/overnight.log
touch results/PAUSE_SIMS
deadline=$(( $(date +%s) + 20 * 60 ))
while [ $(date +%s) -lt $deadline ]; do
  n=$(pgrep -f "sims/.*\.py (run|oddeven|secondary|pixel|tier)" | wc -l | tr -d ' ')
  [ "$n" -eq 0 ] && break
  sleep 10
done
pkill -TERM -f "allsectors_dev_rerun.py" 2>/dev/null
pkill -TERM -f "usb_reset_watch.py" 2>/dev/null
sleep 5; sync
left=$(pgrep -fl "python" | grep -v grep)
openf=$(lsof +D "/Volumes/Extreme SSD" 2>/dev/null | tail -n +2 | wc -l | tr -d ' ')
oe=$(grep "odd/even" results/sim_pause_status.csv | tail -1)
lcd=$($PY -c "import pandas as pd; d=pd.read_csv('results/allsectors_dev_rerun_2026-12-02/lc.csv'); print(d.status.value_counts().to_dict())" 2>/dev/null)
{
  if [ -z "$left" ] && [ "$openf" -eq 0 ]; then echo "SAFE TO CLOSE — $(date '+%F %H:%M'): nothing running, no file open on the drive. You can close the lid and unplug the drive."
  else echo "NOT SAFE YET — $(date '+%F %H:%M'): still running: $left; open drive files: $openf"; fi
  echo ""
  echo "Odd/even re-validation: paused at a clean checkpoint — $oe (time, job, done, total). Resumes where it stopped."
  echo "Dev re-run (secondary 4, density 16): lc.csv $lcd; scorecard: results/allsectors_dev_rerun_2026-12-02/SUMMARY.md"
  echo "Evidence score: design + code only (no simulation) — see results/morning_report_2026-12-03.md"
  echo "results/PAUSE_SIMS stays in place until the next 'go'."
} > SAFE_TO_CLOSE.txt
osascript -e "display notification \"$(head -1 SAFE_TO_CLOSE.txt | cut -c1-120)\" with title \"Exoplanet runs paused\"" 2>/dev/null
echo "$(date '+%F %H:%M') SAFE_TO_CLOSE.txt written" >> results/sim_logs/overnight.log
