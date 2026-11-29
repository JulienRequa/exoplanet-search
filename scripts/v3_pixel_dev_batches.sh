#!/bin/bash
# Run scripts/v3_pixel_dev.py over all dev targets in batches of 25 stars (~2.4 GB of pixel files per
# batch at ~49 MB per file, 2 sectors per star; each star's files are deleted before the next star).
# Approved by Julien 2026-11-29 for the night run (batches of about 2–3 GB, process and delete, ≥ 8 GB free).
# Watchdog: if the results file does not grow for 25 min, the batch is killed and restarted (the driver
# skips stars already done); at most 3 restarts per batch.
#   bash scripts/v3_pixel_dev_batches.sh PREP_DIR OUTDIR
PREP=$1; OUT=$2; PY=/opt/anaconda3/envs/exoplanet/bin/python
N=$($PY -c "import sys; sys.path[:0]=['.','scripts']; from v3_dev_prep import targets; print(len(targets()))")
mkdir -p "$OUT"
for ((lo=0; lo<N; lo+=25)); do
  hi=$((lo+25)); tries=0
  while :; do
    echo "$(date +%H:%M) batch $lo:$hi try $tries ($(df -g ~ | awk 'NR==2{print $4}') GB free)"
    $PY scripts/v3_pixel_dev.py "$PREP" "$OUT" --batch $lo:$hi --approved >> "$OUT/run.log" 2>&1 &
    pid=$!; last=-1; still=0
    while kill -0 $pid 2>/dev/null; do
      sleep 60
      n=$(wc -l < "$OUT/pixel_v3.csv" 2>/dev/null || echo 0)
      if [ "$n" = "$last" ]; then still=$((still+1)); else still=0; last=$n; fi
      if [ $still -ge 25 ]; then echo "$(date +%H:%M) stalled 25 min — killing batch $lo:$hi"; kill $pid; sleep 5; kill -9 $pid 2>/dev/null; break; fi
    done
    wait $pid; rc=$?
    if grep -q "stopping:" "$OUT/run.log" 2>/dev/null && tail -3 "$OUT/run.log" | grep -q "stopping:"; then echo "disk floor reached — stopping all"; exit 1; fi
    if [ $still -lt 25 ] || [ $tries -ge 3 ]; then break; fi
    tries=$((tries+1))
  done
done
rm -rf "$OUT/_tpf_tmp"
echo "$(date +%H:%M) all batches done"
