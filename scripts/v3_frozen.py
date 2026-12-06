"""v3 frozen run settings — the one place the blind_v3 runner (scripts/v3_blind_run.py) takes its settings from.
Every value here is listed in docs/v3_rules.md and checked against this file and the check code by
scripts/v3_rules_check.py (tests/test_v3_rules.py). Change nothing here after the v3-freeze tag.

Each value is the one that produced the final dev scorecard (results/allsectors_dev_rerun_2026-12-06/, abb1217).
"""

# ---- sectors -------------------------------------------------------------------------------------------------
# "first 2" = the first two distinct sectors in MAST's search order (pipeline.download, keep[:2]); this is how the
# frozen v2 fit, its vetting row, the 2-sector prepared light curve and the pixel files were chosen for the dev
# baseline. "coverage" = allsectors_dev_rerun.choose: the N sectors with the most transits covered, ties lower
# sector number, from coverage only, never from results.
N_V2 = 2          # v2 fit + v2 vetting row (grazing, neighbour depth, centroid, b upper limit), Gaia/size inputs,
                  # label measures (lc_measures), pixel-check planet inputs — first 2
N_PIX = 2         # pixel check: target pixel files of the first 2 distinct TPF sectors (MAST order), version 2
N_DET = 16        # detection SNR and noise tier: coverage, up to 16
N_SEC = 4         # secondary (b): coverage, up to 4
N_DENS = 16       # density: coverage, up to 16 (same sectors as detection)
N_OE = 8          # odd/even (a): coverage, up to 8 (16-sector stage skipped, 98941b0)

# ---- versions ------------------------------------------------------------------------------------------------
PIX_VERSION = 2       # v3_pixel_check.combine(single_fail=False)
VERDICT_VERSION = 3   # v3_verdict.verdict(s, 3)
LABEL_VERSION = 3     # v3_verdict.fp_label(s, 3)

# ---- blind_v3 lock -------------------------------------------------------------------------------------------
BLIND_FILE = "data/blind_v3.csv"
BLIND_MD5 = "1cfefce0177c29f144b6cf3d08a256eb"   # data/blind_v3.fingerprint.txt, locked 3fea7cb
BLIND_ROWS = 200                                  # 100 FP + 100 CP/KP

# ---- run safety ----------------------------------------------------------------------------------------------
DISK_FLOOR_GB = 8.0       # Julien: keep at least ~8 GB free
DISK_MARGIN_GB = 1.0      # stop launching new stars below floor + margin
STAR_TIMEOUT_S = 2700     # one star (download + all checks); killed and retried once with twice the time
NET_TIMEOUT_S = 120       # socket timeout for every network call
