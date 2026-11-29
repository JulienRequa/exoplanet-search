# v3 (c) pixel check simulation — 2026-11-28

Stars: 1000 planets, 1000 NEBs; errors 1.

| rule | measured | n | target | result |
|---|---|---|---|---|
| 1 planets FAIL | 3.8% | 1000 | ≤ 1% | FAIL |
| 2 NEBs ≥ 0.4 px, S/N ≥ 10 caught | 97.9% | 240 | ≥ 85% | PASS |
| 3 correct source match | 96.9% | 522 | ≥ 80% | PASS |

**Overall: FAIL** (rules pre-registered in sims/pixel_v3_sim.py)

## Status counts

```
status  CANNOT_RUN  ERROR  FAIL  PASS  WEAK
kind                                       
NEB            351      1   522     6   120
planet         392      0    38   174   396
```

## NEBs caught (FAIL) by separation

sep_bin
(0.1, 0.2]      9% of 57
(0.2, 0.4]    17% of 111
(0.4, 0.7]    32% of 165
(0.7, 1.0]    48% of 149
(1.0, 1.5]    61% of 257
(1.5, 2.0]    82% of 261

## NEBs caught (FAIL) by brightness difference ΔT

dT_bin
(0, 2]    57% of 373
(2, 4]    53% of 373
(4, 6]    43% of 254

