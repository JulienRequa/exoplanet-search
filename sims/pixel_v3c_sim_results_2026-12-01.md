# Pixel check version 3 (combined offset) — one attempt — 2026-12-01

Rules: sims/pixel_v3c_sim.py header (committed before any run).

Stars: 8000; errors 8.

| N | rule | measured | n | target | result |
|---|---|---|---|---|---|
| 2 | P1 | 1.70% | 1000 | ≤ 1% | FAIL |
| 2 | P2 | 99.54% | 218 | ≥ 85% | PASS |
| 2 | P3 | 99.25% | 401 | ≥ 80% | PASS |
| 4 | P1 | 3.20% | 1000 | ≤ 1% | FAIL |
| 4 | P2 | 99.15% | 355 | ≥ 85% | PASS |
| 4 | P3 | 98.29% | 525 | ≥ 80% | PASS |
| 8 | P1 | 4.00% | 1000 | ≤ 1% | FAIL |
| 8 | P2 | 97.19% | 427 | ≥ 85% | PASS |
| 8 | P3 | 98.64% | 587 | ≥ 80% | PASS |
| 16 | P1 | 5.30% | 1000 | ≤ 1% | FAIL |
| 16 | P2 | 90.85% | 492 | ≥ 85% | PASS |
| 16 | P3 | 99.37% | 635 | ≥ 80% | PASS |

Status shares by N (reported, no rule):
```
status        CANNOT_RUN  ERROR   FAIL   PASS   WEAK
n_sec kind                                          
2     NEB          0.362  0.000  0.401  0.018  0.219
      planet       0.398  0.000  0.017  0.348  0.237
4     NEB          0.272  0.000  0.525  0.018  0.185
      planet       0.295  0.002  0.032  0.416  0.255
8     NEB          0.203  0.000  0.587  0.021  0.189
      planet       0.244  0.000  0.040  0.425  0.291
16    NEB          0.148  0.002  0.635  0.021  0.194
      planet       0.155  0.004  0.053  0.355  0.433
```

Median combined offset error (px) by N: 2: 0.088, 4: 0.070, 8: 0.054, 16: 0.040

**N_max (pixel, version 3): 2** — version 3 NOT adopted; the pixel check stays at version 2 with 2 sectors
