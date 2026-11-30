# v3 pixel check (c) on dev stars — 2026-11-29 (run 16:33–21:35, approved by Julien)

448 dev stars (incl. blind_v2, D1; blind_v3 untouched), ≤ 2 SPOC 2-min sectors each, process-and-delete in
25-star batches (pixel files deleted after each star; ≥ 9 GB free throughout). Per star: pixel_v3.csv (status
under version-1 and version-2 rules); per sector: sectors.csv (offset, error, S/N, usable or not, positions,
source match), so any version of the rules can be re-scored without the pixel files; images in <star>.npz.

Technical fix during the run: 3 stars hit dropped network connections while downloading (ConnectionError); the
error rows were also written with shifted columns. Fixed (fixed column order; errored stars are retried), the 3
error rows removed and the 3 stars re-run with the same code and settings. 0 errors remain.

| version-2 status | all | planets (230) | FPs (218) |
|---|---|---|---|
| PASS | 249 | 176 | 73 |
| WEAK | 101 | 34 | 67 |
| FAIL | 37 | 2 | 35 |
| CANNOT_RUN | 61 | 18 | 43 |

## Rule 4 (dev re-check; reported only, not a gate — design (c), sims/pixel_v3_sim.py header)
- Known planets (all 230 dev planets) FAIL ≤ 3%: version 2 **2/230 = 0.9% (met)**; version 1 3/230 = 1.3%.
  The 13 named known planets: 0 FAIL; WASP-19 and KELT-9 WEAK; pi Men CANNOT_RUN; the other 10 PASS.
- NEB controls (the 21 go/no-go controls) caught ≥ 80%: version 2 **8/21 = 38% (not met)**; version 1 15/21 = 71%
  (not met). Version 2: 10 WEAK, 2 CANNOT_RUN, 1 PASS. The version-2 change (single usable sector at most WEAK)
  moves 7 controls from FAIL to WEAK, as the simulation predicted (all-NEB FAIL 52% → 37%).
Recorded as is; nothing changed after seeing these results. Under (e) version 2 a pixel WEAK is a flag only.
