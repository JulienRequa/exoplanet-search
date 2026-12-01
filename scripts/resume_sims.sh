#!/bin/zsh
# Resume every simulation that is not finished (Julien 2026-11-30: "give me the one command that resumes the
# simulations"):   zsh scripts/resume_sims.sh
# Each simulation saves its progress atomically every 50 stars and skips finished stars on restart (same seeds,
# so the results are the same as an uninterrupted run). Already running or finished → left alone.
#   (e)/(f) simulation      sims/verdict_v3_sim.py run 6 --approved   done when results/verdict_v3_sim_2026-11-30.csv exists
#   pixel re-validation     sims/allsectors_revalidation_sim.py pixel 2  done when results/allsectors_pixel_sim_2026-11-30.csv.complete exists
#   tier re-validation      sims/allsectors_revalidation_sim.py tier 6   starts after the (e)/(f) simulation has finished
# Logs: results/sim_logs/*.log (not in git). caffeinate keeps the Mac awake while each runs.
cd ~/code/exoplanet-search
PY=/opt/anaconda3/envs/exoplanet/bin/python
mkdir -p results/sim_logs
rm -f results/PAUSE_SIMS
running() { ps -axo command | grep -qE "^$PY sims/$1"; }       # the python process itself, not a waiter

if [ -f results/verdict_v3_sim_2026-11-30.csv ]; then echo "(e)/(f) simulation: finished"
elif running "verdict_v3_sim.py run"; then echo "(e)/(f) simulation: already running"
else
  nohup caffeinate -dimsu $PY sims/verdict_v3_sim.py run 6 --approved >> results/sim_logs/ef.log 2>&1 &
  echo "(e)/(f) simulation: resumed (log results/sim_logs/ef.log)"
fi

if [ -f results/allsectors_pixel_sim_2026-11-30.csv.complete ]; then echo "pixel re-validation: finished"
elif running "allsectors_revalidation_sim.py pixel"; then echo "pixel re-validation: already running"
else
  nohup caffeinate -dimsu $PY sims/allsectors_revalidation_sim.py pixel 2 >> results/sim_logs/reval_pixel.log 2>&1 &
  echo "pixel re-validation: resumed (log results/sim_logs/reval_pixel.log)"
fi

if [ -f results/allsectors_tier_sim_2026-11-30.csv.complete ]; then echo "tier re-validation: finished"
elif running "allsectors_revalidation_sim.py tier"; then echo "tier re-validation: already running"
elif pgrep -f "tier re-validation waiter" >/dev/null; then echo "tier re-validation: already queued"
else
  nohup zsh -c '# tier re-validation waiter
    while ps -axo command | grep -qE "^'$PY' sims/verdict_v3_sim.py run"; do sleep 120; done
    [ -f results/PAUSE_SIMS ] && { echo "$(date +%H:%M) pause requested — tier not started"; exit 0; }
    echo "$(date +%H:%M) starting tier re-validation"
    caffeinate -dimsu '$PY' sims/allsectors_revalidation_sim.py tier 6' >> results/sim_logs/reval_tier.log 2>&1 &
  echo "tier re-validation: queued — starts when the (e)/(f) simulation has finished (log results/sim_logs/reval_tier.log)"
fi
