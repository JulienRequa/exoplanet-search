#!/bin/bash
# Idle alarm + pause watcher for the EB search (as scripts/sibling_watch_search.sh). Exits — so Claude is told at
# once — on the first of:
#  PAUSED   results/eb_search/PAUSED appears (power / SSD / services); once, no hourly repeat (Julien 2026-12-30)
#  RESUMED  the pause is over (started with 1 during a pause)
#  IDLE     no new star record for > 60 min while the run is allowed (on power, SSD in, stage-B window open)
#  DEAD     the driver is not running while allowed
#  EVENT    a new marker file: TESTS_PASS, TESTS_FAIL, FINISHED_*, PILEUP_PAUSE, STORAGE_PROCESS_AND_DELETE,
#           B_CUTOFF_REPORT, B_WAITING, STOPPED
R=/Users/julienrequa/code/exoplanet-search; P=$R/private/eb_search; O=$R/results/eb_search
n(){ find $P -path "*/stars/*.json" 2>/dev/null | wc -l | tr -d " "; }   # find, not ls: ls fails on too many files
markers(){ ls $O 2>/dev/null | grep -E '^(TESTS_PASS|TESTS_FAIL|FINISHED_|PILEUP_PAUSE|STORAGE_PROCESS_AND_DELETE|B_CUTOFF_REPORT|B_WAITING|STOPPED)' | sort | tr '\n' ' '; }
allowed(){ pmset -g ps | grep -q "AC Power" && [ -f "/Volumes/Extreme SSD/ExoData/.exodata_marker" ] && [ ! -e $O/B_WAITING ]; }
last=$(n); m0=$(markers); idle=0; dead=0; paused=${1:-0}   # restart during a pause with 1: quiet until it ends
while true; do
  sleep 60
  m=$(markers); [ "$m" != "$m0" ] && { echo "EVENT $(date '+%F %T') markers: $m"; tail -3 $O/run.log; exit 0; }
  if [ -e $O/PAUSED ]; then
    paused=$((paused+1)); [ $paused -eq 1 ] && { echo "PAUSED $(date '+%F %T') $(cat $O/PAUSED)"; exit 0; }
    if pgrep -f "(eb_run.py (auto|run)|eb_retry.py run)" >/dev/null; then dead=0; else dead=$((dead+1)); fi
    [ $dead -ge 3 ] && { echo "DEAD driver gone while paused $(date '+%F %T')"; tail -3 $O/run.log; exit 1; }
    continue
  fi
  [ $paused -gt 0 ] && { echo "RESUMED $(date '+%F %T')"; tail -3 $O/run.log; exit 0; }
  now=$(n); [ "$now" != "$last" ] && { last=$now; idle=0; }
  if allowed; then
    if pgrep -f "(eb_run.py (auto|run)|eb_retry.py run)" >/dev/null; then dead=0; else dead=$((dead+1)); fi
    [ $dead -ge 3 ] && { echo "DEAD driver not running while allowed $(date '+%F %T')"; tail -3 $O/run.log; exit 1; }
    idle=$((idle+1))
    [ $idle -gt 60 ] && { echo "IDLE no new star for >60 allowed minutes $(date '+%F %T'); records=$now"; tail -3 $O/run.log; exit 1; }
  fi
done
