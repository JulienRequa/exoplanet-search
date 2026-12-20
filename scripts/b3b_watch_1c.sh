#!/bin/bash
# Idle alarm for the phase-1c eclipsing-binary checks (B-E1, B-E2), as scripts/sibling_watch_1b.sh (Julien 2026-12-13).
# Exits (so Claude is told at once) when:
#  IDLE   no new result for > 1 h of time the run was allowed to go (on power, SSD in)
#  DEAD   the run is not running while allowed and FINISHED is absent
#  DONE   FINISHED or STOPPED appears
R=/Users/julienrequa/code/exoplanet-search; P=$R/private/sibling_b3b_1c; O=$R/results/sibling_b3b_1c
lines(){ echo $(( $(cat $O/eb_e1.jsonl 2>/dev/null | wc -l) + $(ls $P/e2/*.json 2>/dev/null | wc -l) )); }
allowed(){ pmset -g ps | grep -q "AC Power" && [ -d "/Volumes/Extreme SSD/ExoData/lightkurve_cache" ]; }
last=$(lines); idle=0; dead=0
while true; do
  sleep 60
  [ -e $O/FINISHED ] && { echo "DONE FINISHED $(date)"; tail -2 $O/run.log; exit 0; }
  [ -e $O/STOPPED ] && { echo "DONE STOPPED $(date)"; cat $O/STOPPED; exit 0; }
  now=$(lines)
  if [ "$now" != "$last" ]; then last=$now; idle=0; fi
  if allowed; then
    if pgrep -f "caffeinate -i .*b3b_eb.py run" >/dev/null; then dead=0; else dead=$((dead+1)); fi
    [ $dead -ge 3 ] && { echo "DEAD EB checks not running while allowed $(date)"; exit 1; }
    idle=$((idle+1))
    [ $idle -gt 60 ] && { echo "IDLE no new results for >60 allowed minutes $(date); results=$now"; tail -3 $O/run.log; exit 1; }
  fi
done
