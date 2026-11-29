# v3 (a) oddeven2 check on dev data — 2026-11-28

Rows 493; testable (v2 result and prepared light curve) 435: 223 planets, 212 FPs.
Prepared data reproduce the stored v2 oddeven2 status on 100.0% of testable rows.

## This check alone
| | v2 FAIL | v3 FAIL | v3 CANNOT_RUN |
|---|---|---|---|
| planets | 7 | 0 | 3 |
| FPs | 22 | 15 | 6 |

## Rule 4 (dev): PASS
Known planets newly FAILed by v3: 0


## Verdict level (all other v2 checks kept)
| | v2 | v3 |
|---|---|---|
| planets lost | 11/223 | 4/223 |
| FPs caught | 110/212 | 105/212 |

- planets: FAIL under v2 only 7 (blind planet 5, dev3 planet 2); under v3 only 0 ()
- FPs: FAIL under v2 only 5 (dev3 FP 3, v1 FP 1, dev FP 1); under v3 only 0 ()

## The 8 blind_v2 planet losses (no names)
| # | v2 failing checks | v2 this check | v3 this check | still lost under v3 |
|---|---|---|---|---|
| 1 | Density | PASS | PASS | yes |
| 2 | Odd/even depths | FAIL | PASS | no |
| 3 | Odd/even depths | FAIL | PASS | no |
| 4 | Density | PASS | PASS | yes |
| 5 | Planet size | PASS | PASS | yes |
| 6 | Odd/even depths | FAIL | PASS | no |
| 7 | Odd/even depths | FAIL | PASS | no |
| 8 | Odd/even depths | FAIL | PASS | no |
## (b) and (a) together (v2 secondary and odd/even both replaced by v3)
| | v2 | v3 (a)+(b) |
|---|---|---|
| planets lost | 11/223 | 4/223 |
| FPs caught | 110/212 | 99/212 |
- blind_v2 planet losses still lost with (a)+(b): 3/8


## Known planets
| star | v2 | v3 | detail |
|---|---|---|---|
| WASP-18 | PASS | PASS | odd − even = -0.77% of depth ± 0.49% (-1.7σ, 45 transits, local fits, fake events re-cleaned, short-orbit window) |
| WASP-121 | PASS | PASS | odd − even = +0.01% of depth ± 0.46% (+0.4σ, 34 transits, local fits, fake events re-cleaned, short-orbit window) |
| WASP-19 | PASS | PASS | odd − even = +0.09% of depth ± 0.84% (+0.2σ, 52 transits, local fits, fake events re-cleaned, short-orbit window) |
| WASP-43 | PASS | PASS | odd − even = -0.41% of depth ± 0.64% (-0.9σ, 48 transits, local fits, fake events re-cleaned, short-orbit window) |
| HD 189733 | PASS | PASS | odd − even = +0.32% of depth ± 0.20% (+1.7σ, 18 transits, local fits, fake events re-cleaned) |
| HD 209458 | PASS | PASS | odd − even = -0.02% of depth ± 0.23% (+0.0σ, 15 transits, local fits, fake events re-cleaned) |
| KELT-9 | PASS | PASS | odd − even = -0.12% of depth ± 1.71% (-0.2σ, 22 transits, local fits, fake events re-cleaned, short-orbit window) |
| WASP-33 | PASS | PASS | odd − even = -2.45% of depth ± 1.65% (-1.2σ, 36 transits, local fits, fake events re-cleaned, short-orbit window) |
| HAT-P-7 | PASS | PASS | odd − even = -0.37% of depth ± 1.49% (-0.2σ, 20 transits, local fits, fake events re-cleaned, short-orbit window) |
| WASP-62 | PASS | PASS | odd − even = -0.38% of depth ± 0.61% (-0.6σ, 11 transits, local fits, fake events re-cleaned) |
| WASP-100 | PASS | PASS | odd − even = -0.58% of depth ± 1.09% (-0.4σ, 17 transits, local fits, fake events re-cleaned, short-orbit window) |
| WASP-126 | PASS | PASS | odd − even = +1.75% of depth ± 1.30% (+1.4σ, 15 transits, local fits, fake events re-cleaned) |
| pi Men | PASS | PASS | odd − even = -4.01% of depth ± 9.69% (-0.4σ, 7 transits, local fits, fake events re-cleaned) |
