#!/bin/zsh
# Night-job auto-start (Julien 2026-12-03): "start automatically after 6 pm whenever the laptop is open and the drive
# is plugged in; never before 6 pm."
# Order (Julien 2026-12-03, DEVLOG bbf835c): finish odd/even's 8-sector stage, then pause it and run the
# evidence-score test (rules as committed, once), then report; Julien decides about the 16-sector stage.
# Run by launchd every 5 minutes (~/Library/LaunchAgents/local.exoplanet.oddeven-autostart.plist; it needs
# AbandonProcessGroup = true, or launchd kills the started run when this script exits — found 2026-12-03 18:51).
#   - Night job = odd/even until all 7,000 8-sector stars are saved; then results/ODDEVEN_HOLD is written, odd/even
#     is paused at a clean checkpoint and not restarted while the hold exists. Night job = the evidence-score test
#     simulation (sims/verdict_v3_sim.py evtest, seeds 250M+); when it is complete, the comparison runs once
#     (scripts/evidence_score.py test) and nothing else starts.
#   - START only if: 18:00–23:59, lid open, drive mounted, nothing running, job not complete.
#   - A job started in the evening keeps going overnight. On weekday mornings (Mon–Fri) at 07:00 it pauses (Julien 2026-12-03; was 06:40) at a clean
#     checkpoint and SAFE_TO_CLOSE.txt is written. On Saturday/Sunday mornings it keeps running.
#   - Never deletes data; never writes to the drive (neither simulation reads it).
#   - DRY_RUN=1: print what it would do, change nothing.
cd ~/code/exoplanet-search || exit 1
PY=/opt/anaconda3/envs/exoplanet/bin/python
L=results/sim_logs
OE=results/allsectors_oddeven_sim_2026-12-01.csv
HOLD=results/ODDEVEN_HOLD
EV=results/verdict_v3_sim_evtest_2026-12-03.csv
EVRES=results/evidence_score_test_2026-12-03.md
DRIVE="/Volumes/Extreme SSD"
say() { [ -n "$DRY_RUN" ] && echo "DRY: $*" || echo "$(date '+%F %H:%M') autostart: $*" >> $L/overnight.log; }
dry() { [ -n "$DRY_RUN" ] && echo "DRY: $*"; }
note() { /usr/bin/osascript -e "display notification \"$1\" with title \"Exoplanet\"" 2>/dev/null; }
oe_running() { /usr/bin/pgrep -f "allsectors_lc_revalidation_sim.py oddeven" >/dev/null; }
ev_running() { /usr/bin/pgrep -f "verdict_v3_sim.py evtest" >/dev/null; }
any_running() { oe_running || ev_running; }
pause_and_wait() {   # $1 = label; returns 1 if the job did not stop
  touch results/PAUSE_SIMS
  for i in $(seq 1 90); do any_running || break; sleep 10; done
  if any_running; then say "WARNING: $1 did not stop within 15 min"; return 1; fi
  return 0
}

hm=$(date +%H%M); dow=$(date +%u)   # dow 1 = Monday … 7 = Sunday

# ---- 1. odd/even 8-sector stage finished? → hold odd/even (once)
if [ ! -f "$HOLD" ] && [ -f "$OE" ]; then
  n8=$($PY -c "import pandas as pd; print(int((pd.read_csv('$OE', usecols=['n_sec']).n_sec == 8).sum()))" 2>/dev/null)
  if [ -n "$n8" ] && [ "$n8" -ge 7000 ]; then
    [ -n "$DRY_RUN" ] && { echo "DRY: 8-sector stage complete ($n8) — would pause odd/even and write the hold"; exit 0; }
    if oe_running; then pause_and_wait "odd/even" || exit 1; fi
    echo "$(date '+%F %H:%M') odd/even 8-sector stage complete ($n8/7000); held for the evidence-score test (Julien 2026-12-03)" > $HOLD
    rm -f results/PAUSE_SIMS
    say "odd/even 8-sector stage complete ($n8/7000) — odd/even paused and held; next: evidence-score test"
    note "Odd/even 8-sector stage done. Evidence-score test is next."
  else
    dry "8-sector stage: ${n8:-?}/7000"
  fi
fi

# ---- 2. which job is tonight's?
if [ ! -f "$HOLD" ]; then
  JOB=oddeven
  [ -f "$OE.complete" ] && { dry "odd/even complete — nothing to do"; exit 0; }
else
  JOB=evtest
  if [ -f "$EV" ] && ! ev_running; then
    if [ ! -f "$EVRES" ]; then
      [ -n "$DRY_RUN" ] && { echo "DRY: test simulation complete — would run the comparison once"; exit 0; }
      say "evidence-score test simulation complete — running the comparison once"
      $PY scripts/evidence_score.py test > $L/evidence_score_test.log 2>&1
      say "evidence-score comparison exit $? — $EVRES"
      note "Evidence-score test finished. Result in results/evidence_score_test_2026-12-03.md"
    else
      dry "evidence-score test done — waiting for Julien (16-sector stage is his call)"
    fi
    exit 0
  fi
fi

# ---- 3. running: weekday-morning pause
if any_running; then
  if [ "$dow" -le 5 ] && [ "$hm" -ge 0700 ] && [ "$hm" -lt 1800 ]; then
    [ -n "$DRY_RUN" ] && { echo "DRY: would pause $JOB (weekday morning)"; exit 0; }
    say "weekday 07:00 — pausing $JOB"
    pause_and_wait "$JOB" || exit 1
    last=$(tail -1 results/sim_pause_status.csv)
    printf "SAFE TO CLOSE — %s: %s paused at a clean checkpoint (%s). Nothing else is running.\nIt restarts by itself after 6 pm when the lid is open and the drive is plugged in.\n" \
      "$(date '+%F %H:%M')" "$JOB" "$last" > SAFE_TO_CLOSE.txt
    say "paused; SAFE_TO_CLOSE.txt written ($last)"
    note "$JOB paused. Safe to close the laptop."
  else
    dry "$JOB running — leave it"
  fi
  exit 0
fi

# ---- 4. not running: may we start?
[ "$hm" -ge 1800 ] || { dry "before 18:00 — no start ($JOB)"; exit 0; }
/usr/sbin/ioreg -r -k AppleClamshellState -d 1 | grep -q '"AppleClamshellState" = No' || { dry "lid closed — no start"; exit 0; }
[ -d "$DRIVE" ] || { dry "drive not plugged in — no start"; exit 0; }

[ -n "$DRY_RUN" ] && { echo "DRY: would START $JOB (7 workers)"; exit 0; }
rm -f results/PAUSE_SIMS SAFE_TO_CLOSE.txt
say "starting $JOB with 7 workers"
if [ "$JOB" = oddeven ]; then
  nohup /usr/bin/caffeinate -dimsu $PY sims/allsectors_lc_revalidation_sim.py oddeven 7 >> $L/lcreval_oddeven.log 2>&1 &
else
  nohup /usr/bin/caffeinate -dimsu $PY sims/verdict_v3_sim.py evtest 7 --approved >> $L/evidence_score_testsim.log 2>&1 &
fi
note "$JOB started (7 workers)."
exit 0
