#!/bin/zsh
# Odd/even auto-start (Julien 2026-12-03): "start automatically after 6 pm whenever the laptop is open and the drive
# is plugged in; never before 6 pm."
# Run by launchd every 5 minutes (~/Library/LaunchAgents/local.exoplanet.oddeven-autostart.plist; it needs
# AbandonProcessGroup = true, or launchd kills the started run when this script exits — found 2026-12-03 18:51).
#   - START only if: 18:00–23:59, lid open, drive mounted, not already running, run not complete.
#   - A run started in the evening keeps going overnight. On weekday mornings (Mon–Fri) at 06:40 it pauses at a clean
#     checkpoint and SAFE_TO_CLOSE.txt is written. On Saturday/Sunday mornings it keeps running.
#   - Never deletes data; never writes to the drive (the odd/even simulation does not read it).
#   - DRY_RUN=1: print what it would do, change nothing.
cd ~/code/exoplanet-search || exit 1
PY=/opt/anaconda3/envs/exoplanet/bin/python
L=results/sim_logs
OUT=results/allsectors_oddeven_sim_2026-12-01.csv
DRIVE="/Volumes/Extreme SSD"
say() { [ -n "$DRY_RUN" ] && echo "DRY: $*" || echo "$(date '+%F %H:%M') autostart: $*" >> $L/overnight.log; }
running() { /usr/bin/pgrep -f "allsectors_lc_revalidation_sim.py oddeven" >/dev/null; }

hm=$(date +%H%M); dow=$(date +%u)   # dow 1 = Monday … 7 = Sunday

if [ -f "$OUT.complete" ]; then
  [ -n "$DRY_RUN" ] && echo "DRY: odd/even already complete — nothing to do"; exit 0
fi

if running; then
  if [ "$dow" -le 5 ] && [ "$hm" -ge 0640 ] && [ "$hm" -lt 1800 ]; then
    [ -n "$DRY_RUN" ] && { echo "DRY: would pause odd/even (weekday morning)"; exit 0; }
    say "weekday 06:40 — pausing odd/even"
    touch results/PAUSE_SIMS
    for i in $(seq 1 90); do running || break; sleep 10; done
    if running; then say "WARNING: odd/even did not stop within 15 min"; exit 1; fi
    last=$(tail -1 results/sim_pause_status.csv)
    printf "SAFE TO CLOSE — %s: odd/even paused at a clean checkpoint (%s). Nothing else is running.\nIt restarts by itself after 6 pm when the lid is open and the drive is plugged in.\n" \
      "$(date '+%F %H:%M')" "$last" > SAFE_TO_CLOSE.txt
    say "paused; SAFE_TO_CLOSE.txt written ($last)"
    /usr/bin/osascript -e 'display notification "Odd/even paused. Safe to close the laptop." with title "Exoplanet"' 2>/dev/null
  else
    [ -n "$DRY_RUN" ] && echo "DRY: odd/even running — leave it"
  fi
  exit 0
fi

# not running: may we start?
[ "$hm" -ge 1800 ] || { [ -n "$DRY_RUN" ] && echo "DRY: before 18:00 — no start"; exit 0; }
/usr/sbin/ioreg -r -k AppleClamshellState -d 1 | grep -q '"AppleClamshellState" = No' || { [ -n "$DRY_RUN" ] && echo "DRY: lid closed — no start"; exit 0; }
[ -d "$DRIVE" ] || { [ -n "$DRY_RUN" ] && echo "DRY: drive not plugged in — no start"; exit 0; }

[ -n "$DRY_RUN" ] && { echo "DRY: would START odd/even (7 workers)"; exit 0; }
rm -f results/PAUSE_SIMS SAFE_TO_CLOSE.txt
say "starting odd/even with 7 workers"
nohup /usr/bin/caffeinate -dimsu $PY sims/allsectors_lc_revalidation_sim.py oddeven 7 >> $L/lcreval_oddeven.log 2>&1 &
/usr/bin/osascript -e 'display notification "Odd/even re-validation started (7 workers)." with title "Exoplanet"' 2>/dev/null
exit 0
