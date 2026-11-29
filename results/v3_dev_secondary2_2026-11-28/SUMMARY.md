# v3 (b) secondary2 check on dev data — 2026-11-28

Rows 493; testable (v2 result and prepared light curve) 435: 223 planets, 212 FPs.
Prepared data reproduce the stored v2 secondary2 status on 100.0% of testable rows.

## This check alone
| | v2 FAIL | v3 FAIL | v3 CANNOT_RUN |
|---|---|---|---|
| planets | 0 | 0 | 0 |
| FPs | 26 | 13 | 8 |

## Rule 4 (dev): PASS
Known planets newly FAILed by v3: 0
Must PASS: WASP-18 PASS, KELT-9 PASS, WASP-33 PASS

## Verdict level (all other v2 checks kept)
| | v2 | v3 |
|---|---|---|
| planets lost | 11/223 | 11/223 |
| FPs caught | 110/212 | 104/212 |

- planets: FAIL under v2 only 0 (); under v3 only 0 ()
- FPs: FAIL under v2 only 10 (dev3 FP 5, blind FP 4, dev FP 1); under v3 only 4 (dev3 FP 2, dev FP 1, blind FP 1)

## The 8 blind_v2 planet losses (no names)
| # | v2 failing checks | v2 this check | v3 this check | still lost under v3 |
|---|---|---|---|---|
| 1 | Density | PASS | PASS | yes |
| 2 | Odd/even depths | PASS | PASS | yes |
| 3 | Odd/even depths | PASS | PASS | yes |
| 4 | Density | PASS | PASS | yes |
| 5 | Planet size | PASS | PASS | yes |
| 6 | Odd/even depths | PASS | PASS | yes |
| 7 | Odd/even depths | PASS | PASS | yes |
| 8 | Odd/even depths | PASS | PASS | yes |

## Known planets
| star | v2 | v3 | detail |
|---|---|---|---|
| WASP-18 | PASS | PASS | 417 ± 35 ppm (11.9σ, 44 events, local fit, short-orbit window); planet limit 1250 ppm → detected, within the planet limit |
| WASP-121 | PASS | PASS | 431 ± 28 ppm (15.2σ, 35 events, local fit, short-orbit window); planet limit 1551 ppm → detected, within the planet limit |
| WASP-19 | PASS | PASS | 486 ± 71 ppm (6.8σ, 52 events, local fit, short-orbit window); planet limit 2237 ppm → detected, within the planet limit |
| WASP-43 | PASS | PASS | 147 ± 60 ppm (2.4σ, 45 events, local fit, short-orbit window); planet limit 1183 ppm |
| HD 189733 | PASS | PASS | 17 ± 24 ppm (0.7σ, 20 events, local fit); planet limit 314 ppm |
| HD 209458 | PASS | PASS | 29 ± 15 ppm (2.0σ, 12 events, local fit); planet limit 208 ppm |
| KELT-9 | PASS | PASS | 538 ± 29 ppm (18.3σ, 23 events, local fit, short-orbit window); planet limit 1571 ppm → detected, within the planet limit |
| WASP-33 | PASS | PASS | 622 ± 153 ppm (4.1σ, 35 events, local fit, short-orbit window); planet limit 1483 ppm → detected, within the planet limit |
| HAT-P-7 | PASS | PASS | 97 ± 48 ppm (2.0σ, 19 events, local fit, short-orbit window); planet limit 466 ppm |
| WASP-62 | PASS | PASS | 2 ± 46 ppm (0.0σ, 11 events, local fit); planet limit 139 ppm |
| WASP-100 | PASS | PASS | 79 ± 32 ppm (2.5σ, 15 events, local fit, short-orbit window); planet limit 314 ppm |
| WASP-126 | PASS | PASS | -28 ± 35 ppm (-0.8σ, 14 events, local fit); planet limit 103 ppm |
| pi Men | PASS | PASS | -6 ± 12 ppm (-0.5σ, 7 events, local fit); planet limit 6 ppm |
