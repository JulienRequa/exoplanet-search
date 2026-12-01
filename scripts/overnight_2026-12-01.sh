#!/bin/zsh
# Overnight chain (Julien 2026-12-01: "work through the night without waiting for me ... finish the re-validations →
# start the dev re-run with the approved sector counts → run the odd/even/secondary/density re-validation after the
# pixel one finishes. If a re-validation fails a rule, record it, keep that check at its current validated sector
# count, and keep going. If the drive drops, stop drive reads cleanly and continue with anything that doesn't need it.")
#   1. wait for the pixel re-validation (.complete) → summary → pixel N_max (2 if it failed or is not established)
#   2. start the light-curve re-validation: secondary/density, then odd/even (4 workers; simulated stars only)
#   3. wait for the detection re-run (already running) → if pixel N_max > 2, pixel re-run (2 workers, drive reads)
#   4. verdict + scorecard
# Drive drop (exit 75): drive steps stop; the simulations continue. Logs: results/sim_logs/overnight.log
cd ~/code/exoplanet-search
PY=/opt/anaconda3/envs/exoplanet/bin/python
L=results/sim_logs
say() { echo "$(date '+%F %H:%M') $*"; }
running() { ps -axo command | grep -qE "^(caffeinate -dimsu )?$PY $1"; }

until [ -f results/allsectors_pixel_sim_2026-11-30.csv.complete ]; do sleep 120; done
$PY sims/allsectors_revalidation_sim.py summary > $L/reval_summary.txt 2>&1
NPIX=$(grep -o "N_max (pixel): [0-9]*" $L/reval_summary.txt | grep -o "[0-9]*$"); NPIX=${NPIX:-2}
NDET=$(grep -o "N_max (detection): [0-9]*" $L/reval_summary.txt | grep -o "[0-9]*$"); NDET=${NDET:-4}
say "pixel re-validation finished: pixel N_max $NPIX, detection N_max $NDET"

( caffeinate -dimsu $PY sims/allsectors_lc_revalidation_sim.py secondary 4 >> $L/lcreval_secondary.log 2>&1
  say "secondary/density re-validation exit $?" >> $L/overnight.log
  caffeinate -dimsu $PY sims/allsectors_lc_revalidation_sim.py oddeven 4 >> $L/lcreval_oddeven.log 2>&1
  say "odd/even re-validation exit $?" >> $L/overnight.log
  $PY sims/allsectors_lc_revalidation_sim.py summary > $L/lcreval_summary.txt 2>&1 ) &
say "light-curve re-validation started (secondary/density, then odd/even)"

while running "scripts/allsectors_dev_rerun.py detect"; do sleep 60; done
say "detection re-run finished: $(tail -1 $L/rerun_detect.log)"
if [ "$NPIX" -gt 2 ]; then
  caffeinate -dimsu $PY scripts/allsectors_dev_rerun.py pixel $NPIX 2 > $L/rerun_pixel.log 2>&1
  rc=$?; say "pixel re-run exit $rc"
  [ $rc -eq 75 ] && say "DRIVE MISSING — pixel re-run stopped cleanly; verdict uses the pixel results so far"
else
  say "pixel check stays at its validated 2 sectors — no pixel re-run"
fi
$PY scripts/allsectors_dev_rerun.py verdict --n-det $NDET --n-pix $NPIX > $L/rerun_verdict.log 2>&1
say "verdict exit $? — results/allsectors_dev_rerun_2026-12-01/SUMMARY.md"
