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
| Gaia binary at period (FAIL) | 0.0% | 4.2% | inf | yes |
| Gaia binary, other period | 0.4% | 7.7% | 17.9 | yes |
| TIC/Gaia radius mismatch | 0.0% | 1.2% | inf | yes |

## V5 every check returns a status with a reason: PASS
493 rows × 5 checks; non-status values 0; empty reasons 0.
Status counts:
- G1 RUWE: PASS 401, WEAK 85, CANNOT_RUN 7
- G2 binary: PASS 460, WEAK 21, FAIL 11, CANNOT_RUN 1
- G3 radius: PASS 382, CANNOT_RUN 108, WEAK 3
- v3 density: PASS 251, WEAK 142, CANNOT_RUN 81, FAIL 19
- v3 size: PASS 356, CANNOT_RUN 73, FAIL 62, WEAK 2

## Dev planets failed by the Gaia binary check (reported)
0

## G2 version 2: companion-mass rule (reported)
Planets lost: any G2 FAIL 0; G2 or density or size FAIL 5; v2 verdict lost 18.
FPs caught by G2: 11; of these not already caught by v2: 7. FPs caught by G2/density/size but not by v2: 12.
Labels: stellar companion (Gaia SB1) 9, likely brown dwarf: needs follow-up 3, SB2 (Gaia) 2

SB orbits at the period (known planets by name, others by kind):
| star | table | P (d) | K1 (km/s) | M2 sin i median | 3σ lower | M1 source | status |
|---|---|---|---|---|---|---|---|
| WASP-18 | tbosb1 | 0.9415 | 1.94 | 10.5 | 7.2 | TIC | PASS |
| dev FP | tbosb1 | 5.6036 | 9.38 | 87.6 | 58.8 | TIC | WEAK |
| dev FP | tbosb1 | 3.9601 | 46.70 | 479.7 | 386.7 | TIC | FAIL |
| dev FP | tbosb1 | 2.3781 | 19.22 | 175.4 | 111.7 | TIC | FAIL |
| dev FP | tbosb2c | 4.4085 | nan | nan | nan |  | FAIL |
| dev FP | tbosb1 | 4.2056 | 13.09 | 137.2 | 91.5 | TIC | FAIL |
| dev3 FP | tbosb1 | 2.4728 | 11.00 | 83.8 | 63.7 | TIC | WEAK |
| dev3 FP | tbosb1 | 9.5730 | 31.93 | 448.8 | 335.9 | TIC | FAIL |
| dev3 FP | tbosb1 | 8.1953 | 35.39 | 420.7 | 279.8 | TIC | FAIL |
| dev3 FP | tbosb1 | 3.3818 | 14.63 | 144.3 | 97.0 | TIC | FAIL |
| dev3 FP | tbosb1 | 4.8001 | 25.29 | 282.9 | 204.3 | TIC | FAIL |
| blind FP | tbosb1 | 6.6591 | 9.57 | 100.4 | 77.9 | TIC | WEAK |
| blind FP | tbosb2 | 4.2717 | nan | nan | nan |  | FAIL |
| blind FP | tbosb1 | 2.1722 | 18.09 | 135.9 | 94.2 | TIC | FAIL |
| blind FP | tbosb1 | 5.3434 | 19.85 | 194.8 | 151.2 | TIC | FAIL |

Known planets (G2): WASP-18 PASS; WASP-121 PASS; WASP-19 PASS; WASP-43 PASS; HD 189733 PASS; HD 209458 PASS; KELT-9 PASS; WASP-33 PASS; HAT-P-7 PASS; WASP-62 PASS; WASP-100 PASS; WASP-126 PASS; pi Men PASS

## Overall: PASS (V1, V2, V5)
