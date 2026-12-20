#!/bin/bash
# Idle alarm for the phase-1b re-test (B3) and its EB checks (as scripts/sibling_watch.sh, Julien 2026-12-13).
# Exits (so Claude is told at once) when:
#  IDLE   no new result line for > 1 h of time the run was allowed to go (on power, SSD in, before the hold)
#  DEAD   the re-test driver, or the EB checks before they finished, is not running while the run is allowed
#  HOLD   the travel hold time is reached (Claude then confirms safe to eject)
#  DONE   FINISHED or STOPPED appears
R=/Users/julienrequa/code/exoplanet-search; P=$R/private/sibling_injtest_1b; O=$R/results/sibling_injtest_1b
lines(){ cat $P/*/*.jsonl $P/eb_e2.jsonl $O/eb_e1.jsonl 2>/dev/null | wc -l | tr -d ' '; }
allowed(){ pmset -g ps | grep -q "AC Power" && [ -d "/Volumes/Extreme SSD/ExoData/lightkurve_cache" ] && ! held; }
held(){ [ -f $P/HOLD_AT ] && [ "$(date '+%Y-%m-%d %H:%M')" \> "$(cat $P/HOLD_AT)" -o "$(date '+%Y-%m-%d %H:%M')" = "$(cat $P/HOLD_AT)" ]; }
last=$(lines); idle=0; dead=0; ebdead=0
while true; do
  sleep 60
  [ -e $O/FINISHED ] && { echo "DONE FINISHED $(date)"; exit 0; }
  [ -e $O/STOPPED ] && { echo "DONE STOPPED $(date)"; cat $O/STOPPED; exit 0; }
  if held; then echo "HOLD reached $(date)"; exit 0; fi
  now=$(lines)
  if [ "$now" != "$last" ]; then last=$now; idle=0; fi
  if allowed; then
    if pgrep -f "caffeinate -i .*sibling_injtest_1b.py run" >/dev/null; then dead=0; else dead=$((dead+1)); fi
    [ $dead -ge 3 ] && { echo "DEAD re-test driver not running while allowed $(date)"; exit 1; }
    if ! grep -q "EB checks finished" $O/run.log 2>/dev/null; then
      if pgrep -f "caffeinate -i .*sibling_b3_eb.py run" >/dev/null; then ebdead=0; else ebdead=$((ebdead+1)); fi
      [ $ebdead -ge 3 ] && { echo "DEAD EB checks not running while allowed $(date)"; exit 1; }
    fi
    idle=$((idle+1))
    [ $idle -gt 60 ] && { echo "IDLE no new results for >60 allowed minutes $(date); lines=$now"; tail -3 $O/run.log; exit 1; }
  fi
done
