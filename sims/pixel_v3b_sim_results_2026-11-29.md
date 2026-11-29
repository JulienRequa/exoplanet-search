# v3 (c) pixel check simulation, VERSION 2 (final) — 2026-11-29

Stars: 1000 planets, 1000 NEBs; errors 0.

| rule | measured | n | target | result |
|---|---|---|---|---|
| 1 planets FAIL | 0.4% | 1000 | ≤ 1% | PASS |
| 2 NEBs ≥ 0.4 px, S/N ≥ 10 caught | 98.7% | 224 | ≥ 85% | PASS |
| 3 correct source match | 99.7% | 372 | ≥ 80% | PASS |

**Overall: PASS** (rules pre-registered in sims/pixel_v3_sim.py)

## Status counts

```
status  CANNOT_RUN  FAIL  PASS  WEAK
kind                                
NEB            378   372     8   242
planet         372     4   193   431
```

## NEBs caught (FAIL) by separation

sep_bin
(0.1, 0.2]      4% of 57
(0.2, 0.4]     6% of 111
(0.4, 0.7]    25% of 167
(0.7, 1.0]    34% of 158
(1.0, 1.5]    36% of 238
(1.5, 2.0]    68% of 269

## NEBs caught (FAIL) by brightness difference ΔT

dT_bin
(0, 2]    44% of 382
(2, 4]    42% of 340
(4, 6]    22% of 278


Rules: sims/pixel_v3b_sim.py header (same 3 rules as version 1). if v2 fails any rule, the pixel check is left out of the v3 verdict and appears only as supporting evidence on candidate reports; no further attempts.
