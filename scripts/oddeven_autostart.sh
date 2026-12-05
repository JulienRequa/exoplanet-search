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
#   - Then (Julien 2026-12-04): the density v3b simulation (sims/density_v3b_sim.py run, rules FINAL in bdbe7a1)
#     starts right after the evidence-score comparison; when complete its summary runs once, then the dev re-score
#     and adoption decision (scripts/density_v3b_dev.py run) once, and nothing else starts.
#     Odd/even stays held (16-sector stage: Julien decides after the evidence-score result).
#   - Run window (Julien 2026-12-03, late): "only run between 6 pm and 7 am on weekdays (any time on weekends)";
#     "if a stage ends overnight, start the next job straight away". Saturday and Sunday are open all day;
#     Monday–Friday 07:00–18:00 is closed.
#   - START only if: inside the window, lid open, drive mounted, nothing running, job not complete.
#   - A running job is paused at a clean checkpoint when the window closes (weekdays 07:00), and SAFE_TO_CLOSE.txt
#     is written.
#   - Never deletes data; never writes to the drive (neither simulation reads it).
#   - DRY_RUN=1: print what it would do, change nothing.
cd ~/code/exoplanet-search || exit 1
PY=/opt/anaconda3/envs/exoplanet/bin/python
L=results/sim_logs
OE=results/allsectors_oddeven_sim_2026-12-01.csv
HOLD=results/ODDEVEN_HOLD
EV=results/verdict_v3_sim_evtest_2026-12-03.csv
EVRES=results/evidence_score_test_2026-12-03.md
DV=results/density_v3b_sim_2026-12-04.csv
DVRES=results/density_v3b_sim_results_2026-12-04.md
DVDEV=results/density_v3b_dev_2026-12-04/ADOPTION.md
DRIVE="/Volumes/Extreme SSD"
say() { [ -n "$DRY_RUN" ] && echo "DRY: $*" || echo "$(date '+%F %H:%M') autostart: $*" >> $L/overnight.log; }
dry() { [ -n "$DRY_RUN" ] && echo "DRY: $*"; }
note() { /usr/bin/osascript -e "display notification \"$1\" with title \"Exoplanet\"" 2>/dev/null; }
oe_running() { /usr/bin/pgrep -f "allsectors_lc_revalidation_sim.py oddeven" >/dev/null; }
ev_running() { /usr/bin/pgrep -f "verdict_v3_sim.py evtest" >/dev/null; }
dv_running() { /usr/bin/pgrep -f "density_v3b_sim.py run" >/dev/null; }
any_running() { oe_running || ev_running || dv_running; }
pause_and_wait() {   # $1 = label; returns 1 if the job did not stop
  touch results/PAUSE_SIMS
  for i in $(seq 1 90); do any_running || break; sleep 10; done
  if any_running; then say "WARNING: $1 did not stop within 15 min"; return 1; fi
  return 0
}

hm=$(date +%H%M); dow=$(date +%u)   # dow 1 = Monday … 7 = Sunday
in_window() { [ "$dow" -ge 6 ] || [ "$hm" -ge 1800 ] || [ "$hm" -lt 0700 ]; }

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
    fi
    JOB=densv3b
    if [ -f "$DV.complete" ] && ! dv_running; then
      if [ ! -f "$DVRES" ]; then
        [ -n "$DRY_RUN" ] && { echo "DRY: density v3b simulation complete — would write its summary once"; exit 0; }
        $PY sims/density_v3b_sim.py summary > $L/density_v3b_summary.log 2>&1
        say "density v3b summary exit $? — $DVRES"
        note "Density v3b simulation finished. Result in $DVRES"
      fi
      # dev re-score + adoption (A1–A3), once (Julien 2026-12-04); reads the drive read-only → needs it mounted
      if [ -f "$DVRES" ] && [ ! -f "$DVDEV" ]; then
        [ -d "$DRIVE" ] || { dry "dev re-score waiting for the drive"; exit 0; }
        [ -n "$DRY_RUN" ] && { echo "DRY: would run the density v3b dev re-score once"; exit 0; }
        say "density v3b dev re-score starting (once)"
        $PY scripts/density_v3b_dev.py run > $L/density_v3b_dev.log 2>&1
        say "density v3b dev re-score exit $? — $DVDEV"
        note "Density v3b dev re-score finished. Decision in $DVDEV"
      else
        dry "evidence-score test, density v3b simulation and dev re-score done — waiting for Julien"
      fi
      exit 0
    fi
  fi
fi

# ---- 3. running: weekday-morning pause
if any_running; then
  if ! in_window; then
    [ -n "$DRY_RUN" ] && { echo "DRY: would pause $JOB (outside the run window)"; exit 0; }
    say "outside the run window (weekday 07:00–18:00) — pausing $JOB"
    pause_and_wait "$JOB" || exit 1
    last=$(tail -1 results/sim_pause_status.csv)
    printf "SAFE TO CLOSE — %s: %s paused at a clean checkpoint (%s). Nothing else is running.\nIt restarts by itself after 6 pm (any time on weekends) when the lid is open and the drive is plugged in.\n" \
      "$(date '+%F %H:%M')" "$JOB" "$last" > SAFE_TO_CLOSE.txt
    say "paused; SAFE_TO_CLOSE.txt written ($last)"
    note "$JOB paused. Safe to close the laptop."
  else
    dry "$JOB running — leave it"
  fi
  exit 0
fi

# ---- 4. not running: may we start?
in_window || { dry "outside the run window (weekday 07:00–18:00) — no start ($JOB)"; exit 0; }
/usr/sbin/ioreg -r -k AppleClamshellState -d 1 | grep -q '"AppleClamshellState" = No' || { dry "lid closed — no start"; exit 0; }
[ -d "$DRIVE" ] || { dry "drive not plugged in — no start"; exit 0; }

[ -n "$DRY_RUN" ] && { echo "DRY: would START $JOB (7 workers)"; exit 0; }
rm -f results/PAUSE_SIMS SAFE_TO_CLOSE.txt
say "starting $JOB with 7 workers"
if [ "$JOB" = oddeven ]; then
  nohup /usr/bin/caffeinate -dimsu $PY sims/allsectors_lc_revalidation_sim.py oddeven 7 >> $L/lcreval_oddeven.log 2>&1 &
elif [ "$JOB" = evtest ]; then
  nohup /usr/bin/caffeinate -dimsu $PY sims/verdict_v3_sim.py evtest 7 --approved >> $L/evidence_score_testsim.log 2>&1 &
else
  nohup /usr/bin/caffeinate -dimsu $PY sims/density_v3b_sim.py run 7 >> $L/density_v3b_sim.log 2>&1 &
fi
note "$JOB started (7 workers)."
exit 0
