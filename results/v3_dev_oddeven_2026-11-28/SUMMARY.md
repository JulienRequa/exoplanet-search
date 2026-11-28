# v3 (a) oddeven check on dev data — 2026-11-28

Rows 493; testable (v2 result and prepared light curve) 448: 230 planets, 218 FPs.
Prepared data reproduce the stored v2 oddeven status on 100.0% of testable rows.

## This check alone
| | v2 FAIL | v3 FAIL | v3 CANNOT_RUN |
|---|---|---|---|
| planets | 8 | 8 | 33 |
| FPs | 24 | 16 | 73 |

## Rule 4 (dev): PASS
Known planets newly FAILed by v3: 0


## Verdict level (all other v2 checks kept)
| | v2 | v3 |
|---|---|---|
| planets lost | 18/230 | 18/230 |
| FPs caught | 115/218 | 111/218 |

- planets: FAIL under v2 only 6 (dev3 planet 3, blind planet 3); under v3 only 6 (dev3 planet 4, blind planet 2)
- FPs: FAIL under v2 only 7 (dev3 FP 4, v1 FP 1, dev FP 1, blind FP 1); under v3 only 3 (blind FP 3)

## The 9 blind_v2 planet losses (no names)
| # | v2 failing checks | v2 this check | v3 this check | still lost under v3 |
|---|---|---|---|---|
| 1 | Density | PASS | PASS | yes |
| 2 | Odd/even depths | FAIL | CANNOT_RUN | no |
| 3 | Odd/even depths | FAIL | FAIL | yes |
| 4 | Density | PASS | PASS | yes |
| 5 | Planet size | PASS | PASS | yes |
| 6 | Detection SNR | PASS | PASS | yes |
| 7 | Odd/even depths | FAIL | CANNOT_RUN | no |
| 8 | Odd/even depths | FAIL | FAIL | yes |
| 9 | Odd/even depths | FAIL | PASS | no |
## (b) and (a) together (v2 secondary and odd/even both replaced by v3)
| | v2 | v3 (a)+(b) |
|---|---|---|
| planets lost | 18/230 | 17/230 |
| FPs caught | 115/218 | 102/218 |
- blind_v2 planet losses still lost with (a)+(b): 6/9


## Known planets
| star | v2 | v3 | detail |
|---|---|---|---|
| WASP-18 | PASS | CANNOT_RUN | null too small (0 fake event pairs) |
| WASP-121 | PASS | CANNOT_RUN | null too small (0 fake event pairs) |
| WASP-19 | PASS | CANNOT_RUN | null too small (0 fake event pairs) |
| WASP-43 | PASS | CANNOT_RUN | null too small (0 fake event pairs) |
| HD 189733 | PASS | PASS | odd − even = 0.0% of depth ± 0.0% (1.3σ, 18 transits, local baselines) |
| HD 209458 | PASS | PASS | odd − even = -0.0% of depth ± 0.0% (0.1σ, 15 transits, local baselines) |
| KELT-9 | PASS | CANNOT_RUN | null too small (0 fake event pairs) |
| WASP-33 | PASS | CANNOT_RUN | null too small (0 fake event pairs) |
| HAT-P-7 | PASS | CANNOT_RUN | null too small (0 fake event pairs) |
| WASP-62 | PASS | PASS | odd − even = -0.0% of depth ± 0.0% (-0.5σ, 11 transits, local baselines) |
| WASP-100 | PASS | PASS | odd − even = -0.0% of depth ± 0.0% (-0.5σ, 17 transits, local baselines) |
| WASP-126 | PASS | PASS | odd − even = 0.0% of depth ± 0.0% (1.7σ, 15 transits, local baselines) |
| pi Men | PASS | PASS | odd − even = -0.0% of depth ± 0.0% (-0.6σ, 7 transits, local baselines) |
