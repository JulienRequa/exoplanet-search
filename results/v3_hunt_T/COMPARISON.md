# v3 hunt, list T — comparison and false-positive fraction (docs/v3_hunt_plan.md §4–5)

Targets 8. v3 classes: {'planet candidate': 6, 'likely false positive': 1, 'needs follow-up': 1}.

## False-positive fraction (blind_v3 rates; same model as paper 1 R4)

r = 1/8 scored targets called likely FP; c = 43/79; planets called likely FP = 9/98.

- f (false-positive fraction of the list) = 0.073 (median 0.184; 68% -0.049–0.510; 95% -0.216–0.898)
- expected false-positive share among v3 planet candidates = 0.016 (median 0.045; 68% 0.000–0.185; 95% 0.000–0.662)
- expected false-positive share among needs follow-up = 0.122 (median 0.277; 68% 0.000–0.650; 95% 0.000–0.941)

Assumption: blind_v3's planets and fakes are TOIs TFOPWG already resolved; open candidates may be harder, so these rates may not carry over.

## Table 1 — v2 hunt class × v3 class (every target that ran)

```
v3         likely false positive  needs follow-up  planet candidate  total
v2                                                                        
FP                             1                0                 0      1
candidate                      0                1                 6      7
total                          1                1                 6      8
```

## Table 1 — v2 hunt class × v3 class (blind-test rule (v2 period mismatches left out))

```
v3         likely false positive  planet candidate  total
v2                                                       
FP                             1                 0      1
candidate                      0                 6      6
total                          1                 6      7
```

## Table 2a — v2 candidate → v3 likely FP (0): v3 strong FAILs

| check | targets | only this check |
|---|---|---|

## Table 2b — v2 FP → v3 planet candidate or needs follow-up (0): v2 FAIL check → v3 status

| v2 FAIL check | targets | v3 status of that check |
|---|---|---|

## Table 2c — needs follow-up (1): reasons

| reason | targets |
|---|---|
| secondary eclipse could not run | 1 |
| tier 3 (too noisy): low confidence, never claimed | 1 |
| 2 or more flags | 1 |

## Consistency — v2 verdict recomputed by the runner (first 2 sectors, MAST order today) vs the v2 hunt

Same verdict 8 of 8; different 0 (expected only where MAST's sector list changed since 2026-11-25; listed in the private table with both sector counts; reported, never fixed).

