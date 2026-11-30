#!/bin/bash
# Start the full v3 dev rerun (scripts/v3_dev_rerun.py) as soon as the pixel dev run has finished.
# Only to be started after Julien's OK. Waits for "all batches done" in the pixel batch log; stops if the
# pixel run stopped at the disk floor instead (nothing is rerun automatically then).
#   bash scripts/v3_overnight_rerun.sh PIXEL_BATCH_LOG PREPDIR [DATE]
LOG=$1; PREP=$2; DATE=${3:-2026-11-30}; PY=/opt/anaconda3/envs/exoplanet/bin/python
until grep -q "all batches done\|stopping all" "$LOG" 2>/dev/null; do sleep 120; done
if grep -q "stopping all" "$LOG"; then echo "$(date +%H:%M) pixel run stopped at the disk floor — rerun NOT started"; exit 1; fi
echo "$(date +%H:%M) pixel run done — starting v3 dev rerun"
$PY scripts/v3_dev_rerun.py "$PREP" --date "$DATE" --approved
echo "$(date +%H:%M) v3 dev rerun finished (exit $?)"
