#!/bin/zsh
# Second overnight chain (Julien 2026-12-01, late): "when secondary/density finishes, run the pixel-fix simulation
# first (all 7 workers), then start odd/even. If the pixel fix passes, re-run the pixel check on the dev stars with all
# approved sectors (read-only from the drive) and update the scorecard."
#   1. wait for the secondary/density re-validation to end
#   2. pixel version 3 simulation (sims/pixel_v3c_sim.py, 7 workers) → summary → N_max (16 if every rule passed, else 2)
#   3. odd/even re-validation: 7 workers; 5 workers if the dev pixel re-run runs alongside (2 workers) — total 7
#   4. if N_max = 16: dev pixel re-run, version 3, up to 16 sectors (read-only drive), then verdict + scorecard
#   5. after odd/even: light-curve re-validation summary
# Drive drop (exit 75): drive step stops cleanly; simulations continue. Log: results/sim_logs/overnight.log
cd ~/code/exoplanet-search
PY=/opt/anaconda3/envs/exoplanet/bin/python
L=results/sim_logs
say() { echo "$(date '+%F %H:%M') $*" >> $L/overnight.log; }

while pgrep -f "allsectors_lc_revalidation_sim.py secondary" >/dev/null; do sleep 60; done
say "secondary/density re-validation ended; complete=$( [ -f results/allsectors_secdens_sim_2026-12-01.csv.complete ] && echo yes || echo no )"

say "pixel version 3 simulation started (7 workers)"
caffeinate -dimsu $PY sims/pixel_v3c_sim.py run 7 > $L/pixel_v3c_sim.log 2>&1
say "pixel version 3 simulation exit $?"
$PY sims/pixel_v3c_sim.py summary > $L/pixel_v3c_summary.txt 2>&1
NPIX=$(grep -o "N_max (pixel, version 3): [0-9]*" $L/pixel_v3c_summary.txt | grep -o "[0-9]*$"); NPIX=${NPIX:-2}
say "pixel version 3: N_max $NPIX"

if [ "$NPIX" -gt 2 ]; then OEW=5; else OEW=7; fi
( say "odd/even re-validation started with $OEW workers"
  caffeinate -dimsu $PY sims/allsectors_lc_revalidation_sim.py oddeven $OEW >> $L/lcreval_oddeven.log 2>&1
  say "odd/even re-validation exit $?"
  $PY sims/allsectors_lc_revalidation_sim.py summary > $L/lcreval_summary.txt 2>&1
  say "light-curve re-validation summary written" ) &

if [ "$NPIX" -gt 2 ]; then
  say "dev pixel re-run started: version 3, up to $NPIX sectors, 2 workers (read-only drive)"
  caffeinate -dimsu env PIX_VERSION=3 $PY scripts/allsectors_dev_rerun.py pixel $NPIX 2 > $L/rerun_pixel.log 2>&1
  rc=$?; say "dev pixel re-run exit $rc"
  [ $rc -eq 75 ] && say "DRIVE MISSING — pixel re-run stopped cleanly; verdict uses the pixel results so far"
  $PY scripts/allsectors_dev_rerun.py verdict --n-det 16 --n-pix $NPIX > $L/rerun_verdict.log 2>&1
  say "verdict exit $? — results/allsectors_dev_rerun_2026-12-01/SUMMARY.md"
else
  say "pixel check stays at version 2 with 2 sectors — no dev pixel re-run"
fi
wait
