First calibration run (2026-12-04 ~21:00) had a bug: Gaia source ids were converted through float, so 210 of 313
FLAME error rows were not found. Only `median_stat_sigma` was affected (0.0766 vs 0.0761 after the fix); the TIC and
FLAME σ values (design §2c) were identical. Fixed in scripts/density_v3b.py (Int64 ids), snapshot re-fetched, and the
calibration re-run before any simulation. Kept here for the record.
