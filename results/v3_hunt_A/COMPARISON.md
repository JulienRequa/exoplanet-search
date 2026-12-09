# v3 hunt, list A — comparison and false-positive fraction (docs/v3_hunt_plan.md §4–5)

Targets 2896. v3 classes: {'planet candidate': 1512, 'needs follow-up': 527, 'NOT_TESTABLE': 493, 'likely false positive': 364}.

## False-positive fraction (blind_v3 rates; same model as paper 1 R4)

r = 364/2403 scored targets called likely FP; c = 43/79; planets called likely FP = 9/98.

- f (false-positive fraction of the list) = 0.132 (median 0.121; 68% 0.051–0.178; 95% -0.041–0.228)
- expected false-positive share among v3 planet candidates = 0.030 (median 0.028; 68% 0.011–0.047; 95% 0.000–0.070)
- expected false-positive share among needs follow-up = 0.210 (median 0.188; 68% 0.081–0.286; 95% 0.000–0.383)

Assumption: blind_v3's planets and fakes are TOIs TFOPWG already resolved; open candidates may be harder, so these rates may not carry over.

## Table 1 — v2 hunt class × v3 class (every target that ran)

```
v3            NOT_TESTABLE  likely false positive  needs follow-up  planet candidate  total
v2                                                                                         
FP                       0                    263               74                77    414
candidate                0                    100              450              1433   1983
not testable           493                      1                3                 2    499
total                  493                    364              527              1512   2896
```

## Table 1 — v2 hunt class × v3 class (blind-test rule (v2 period mismatches left out))

```
v3            NOT_TESTABLE  likely false positive  needs follow-up  planet candidate  total
v2                                                                                         
FP                       0                    258               66                77    401
candidate                0                     99              441              1433   1973
not testable           493                      1                3                 2    499
total                  493                    358              510              1512   2873
```

## Table 2a — v2 candidate → v3 likely FP (100): v3 strong FAILs

| check | targets | only this check |
|---|---|---|
| size FAIL | 38 | 29 |
| density FAIL | 28 | 19 |
| secondary eclipse FAIL | 24 | 22 |
| pixel check FAIL | 14 | 14 |
| Gaia orbit at the period FAIL | 4 | 3 |
| odd/even FAIL | 3 | 2 |

## Table 2b — v2 FP → v3 planet candidate or needs follow-up (151): v2 FAIL check → v3 status

| v2 FAIL check | targets | v3 status of that check |
|---|---|---|
| Detection SNR | 13 | {'normal': 7, 'strict': 6} |
| Odd/even depths | 87 | {'PASS': 82, 'CANNOT_RUN': 5} |
| Secondary eclipse | 37 | {'PASS': 36, 'CANNOT_RUN': 1} |
| Density | 11 | {'PASS': 9, 'WEAK': 2} |
| Planet size | 1 | {'PASS': 1} |
| Centroid | 12 | {'WEAK': 6, 'PASS': 3, 'CANNOT_RUN': 3} |

## Table 2c — needs follow-up (527): reasons

| reason | targets |
|---|---|
| 2 or more flags | 441 |
| strict tier: SNR below the tier's level | 70 |
| odd/even could not run | 50 |
| tier 3 (too noisy): low confidence, never claimed | 36 |
| normal tier: SNR below the tier's level | 35 |
| secondary eclipse could not run | 8 |
| Gaia orbit: brown-dwarf mass | 4 |

## Pre-named subgroups — v3 classes

- v2 odd/even-only FAILs (95): {'planet candidate': 47, 'needs follow-up': 34, 'likely false positive': 14}
- v2 strong fakes (105): {'likely false positive': 62, 'needs follow-up': 24, 'planet candidate': 19}
- v2 clean candidates (854): {'planet candidate': 790, 'needs follow-up': 39, 'likely false positive': 25}
- v2 no-data (499): {'NOT_TESTABLE': 493, 'needs follow-up': 3, 'planet candidate': 2, 'likely false positive': 1}

## Consistency — v2 verdict recomputed by the runner (first 2 sectors, MAST order today) vs the v2 hunt

Same verdict 2878 of 2896; different 18 (expected only where MAST's sector list changed since 2026-11-25; listed in the private table with both sector counts; reported, never fixed).

