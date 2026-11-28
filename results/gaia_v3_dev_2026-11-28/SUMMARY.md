# Gaia v3 checks on dev data — 2026-11-28

Rules: scripts/gaia_v3.py header (committed before the fetch). Dev data only; blind_v3 never queried.
Rows: 493 (233 planets, 260 FPs).

## V1 radius agreement: PASS
385 rows with both radii: median |ln(R_Gaia/R_TIC)| = 0.035 (≤ 0.10), 90th pct = 0.111 (≤ 0.30).
Caveat: TIC v8 radii were themselves derived from Gaia DR2 parallaxes, so this is a consistency check, not an independent one.

## V2 planets lost to density or size: PASS
v2: 5; with the Gaia fallback: 5 (limit 6).

## V3 density coverage (reported)
Density check runs on 79.3% of rows in v2 → 83.6% with the fallback.
Stellar-value source: v2 (header/TIC) 399, none (no fit) 45, none 28, Gaia FLAME 12, v2 radius; density from Gaia FLAME 6, Gaia GSP-Phot + MS mass 3

## V4 flag rates, planets vs FPs (reported)
| Flag | planets | FPs | FP/planet | useful (≥ 2×) |
|---|---|---|---|---|
| RUWE > 1.4 | 5.6% | 27.7% | 5.0 | yes |
| Gaia binary at period (FAIL) | 0.4% | 5.4% | 12.5 | yes |
| Gaia binary, other period | 0.4% | 6.5% | 15.2 | yes |
| TIC/Gaia radius mismatch | 0.0% | 1.2% | inf | yes |

## V5 every check returns a status with a reason: PASS
493 rows × 5 checks; non-status values 0; empty reasons 0.
Status counts:
- G1 RUWE: PASS 401, WEAK 85, CANNOT_RUN 7
- G2 binary: PASS 459, WEAK 18, FAIL 15, CANNOT_RUN 1
- G3 radius: PASS 382, CANNOT_RUN 108, WEAK 3
- v3 density: PASS 251, WEAK 142, CANNOT_RUN 81, FAIL 19
- v3 size: PASS 356, CANNOT_RUN 73, FAIL 62, WEAK 2

## Dev planets failed by the Gaia binary check (reported)
1: known planet 1

## Overall: PASS (V1, V2, V5)
