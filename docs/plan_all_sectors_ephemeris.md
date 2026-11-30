# Plan: all-sectors upgrade (not started) — 2026-11-30

Planning only; nothing downloaded. Sector counts: results/sector_census_2026-11-30/sectors_available.csv
(MAST metadata, SPOC 2-min; each sector has both a light curve and a pixel file).

## What exists versus what we use (448 scored dev stars)
| SPOC 2-min sectors available | false positives | planets | all |
|---|---|---|---|
| 0 (none found by TIC in MAST; see note) | 3 | 0 | 3 |
| 1 | 60 | 26 | 86 |
| 2 | 18 | 9 | 27 |
| 3–5 | 73 | 77 | 150 |
| 6–10 | 39 | 85 | 124 |
| > 10 | 25 | 33 | 58 |

Used now: 2 sectors for 362 stars, 1 for 86 (light curves and pixel files alike): 810 sectors of 2,879
available. 332 stars have more than we use; 2,075 extra sectors in all (median 5 per star, maximum 43).
Note: 3 stars show 0 SPOC 2-min sectors by TIC in this query although 1–2 were used; to check before the run.

## Disk (one star at a time, process and delete)
- Pixel file ≈ 49 MB per sector (tonight's run); light curve ≈ 2 MB per sector.
- A star with 43 sectors would need ≈ 2.1 GB at once. With ~11 GB free and the 9 GB stop line, that does not fit:
  process each star in chunks of ≤ 15 sectors (≈ 0.75 GB), keeping only the per-sector measurements
  (as sectors.csv already does), then delete. Light curves (≈ 4 GB for all 2,879 sectors) also processed and
  deleted, keeping the cleaned, binned arrays the checks need (≈ 100 MB).
- Peak use ≈ 1 GB; nothing large kept.

## Download time
- Tonight's pixel run: 810 pixel files in 5.0 h including processing → ≈ 22 s per file.
- 2,075 extra pixel files ≈ 12.7 h; 2,075 extra light curves ≈ 1–1.5 h; refits and checks on longer light curves
  ≈ 2–4 h. Total ≈ 16–18 h: about two nights.

## Which checks benefit
- Pixel check (c): the biggest gain. Its FAIL needs 2 usable sectors that agree; today 86 stars have only one
  sector and 61 could not run. With more sectors many WEAK/CANNOT_RUN stars get a real answer, and the NEB-control
  catch rate (38%) should rise.
- Odd/even (a) and secondary (b): error bars shrink about as 1/√(number of transits).
- Density and size: better transit fits → fewer "density too uncertain" (the most common flag) and better b
  (fewer "size large but b poorly measured" cases).
- Detection SNR and noise tier: SNR grows about as √(sectors); beta is measured with more bins (smaller
  conservative bump).
- Labels: single-sector systematics become testable on most stars.

## What must be re-validated (before using more sectors)
- The pixel FAIL rule "off target in ≥ 2 sectors" gets easier to trigger by chance as sectors grow. It needs an
  N-sector rule (for example a majority, or a combined offset significance) with its own simulation.
- Tier thresholds (R2) were calibrated on 2 and 4 sectors; odd/even and secondary were validated on 2 sectors.
  Each needs a run at more sectors (their nulls are measured per star, so the change should be small).

## Ephemeris matching
Built and scored tonight as an extra check (scripts/v3_ephem_match.py; rules in its header, committed first).
See the morning report.
