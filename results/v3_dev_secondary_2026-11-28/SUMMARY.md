# v3 (b) secondary check on dev data — 2026-11-28

Rows 493; testable (v2 result and prepared light curve) 448: 230 planets, 218 FPs.
Prepared data reproduce the stored v2 secondary status on 100.0% of testable rows.

## This check alone
| | v2 FAIL | v3 FAIL | v3 CANNOT_RUN |
|---|---|---|---|
| planets | 1 | 0 | 30 |
| FPs | 26 | 11 | 67 |

## Rule 4 (dev): FAIL
Known planets newly FAILed by v3: 0
Must PASS: WASP-18 CANNOT_RUN, KELT-9 CANNOT_RUN, WASP-33 CANNOT_RUN

## Verdict level (all other v2 checks kept)
| | v2 | v3 |
|---|---|---|
| planets lost | 18/230 | 17/230 |
| FPs caught | 115/218 | 106/218 |

- planets: FAIL under v2 only 1 (dev planet 1); under v3 only 0 ()
- FPs: FAIL under v2 only 12 (dev3 FP 6, blind FP 5, dev FP 1); under v3 only 3 (dev3 FP 2, blind FP 1)

## The 9 blind_v2 planet losses (no names)
| # | v2 failing checks | v2 this check | v3 this check | still lost under v3 |
|---|---|---|---|---|
| 1 | Density | PASS | PASS | yes |
| 2 | Odd/even depths | PASS | CANNOT_RUN | yes |
| 3 | Odd/even depths | PASS | PASS | yes |
| 4 | Density | PASS | PASS | yes |
| 5 | Planet size | PASS | PASS | yes |
| 6 | Detection SNR | PASS | PASS | yes |
| 7 | Odd/even depths | PASS | CANNOT_RUN | yes |
| 8 | Odd/even depths | PASS | PASS | yes |
| 9 | Odd/even depths | PASS | PASS | yes |

## Known planets
| star | v2 | v3 | detail |
|---|---|---|---|
| WASP-18 | PASS | CANNOT_RUN | null too small (0 fake windows; duration too long for the orbit) |
| WASP-121 | PASS | CANNOT_RUN | null too small (0 fake windows; duration too long for the orbit) |
| WASP-19 | PASS | CANNOT_RUN | null too small (0 fake windows; duration too long for the orbit) |
| WASP-43 | PASS | CANNOT_RUN | null too small (0 fake windows; duration too long for the orbit) |
| HD 189733 | PASS | PASS | 17 ± 12 ppm (1.5σ, 20 events, local baseline); planet limit 314 ppm |
| HD 209458 | PASS | PASS | 27 ± 13 ppm (2.1σ, 11 events, local baseline); planet limit 208 ppm |
| KELT-9 | PASS | CANNOT_RUN | null too small (0 fake windows; duration too long for the orbit) |
| WASP-33 | PASS | CANNOT_RUN | null too small (0 fake windows; duration too long for the orbit) |
| HAT-P-7 | PASS | CANNOT_RUN | null too small (0 fake windows; duration too long for the orbit) |
| WASP-62 | PASS | PASS | -7 ± 38 ppm (-0.2σ, 11 events, local baseline); planet limit 139 ppm |
| WASP-100 | PASS | PASS | 68 ± 10 ppm (6.8σ, 15 events, local baseline); planet limit 314 ppm → detected, within the planet limit |
| WASP-126 | PASS | PASS | -2 ± 31 ppm (-0.1σ, 14 events, local baseline); planet limit 103 ppm |
| pi Men | PASS | PASS | -3 ± 12 ppm (-0.2σ, 7 events, local baseline); planet limit 6 ppm |
