# Density v3b simulation — results (2026-12-04)

Rules: sims/density_v3b_sim.py header and docs/design_density_v3b.md §3 (FINAL, committed in bdbe7a1 before any run). Nothing changed after seeing results.

Stars: 8000; errors 0.

| N | rule | measured | result |
|---|---|---|---|
| 2 | R1 planets v3b density FAIL ≤ 0.2% (≤ 0.5% per subgroup) | 9/1000 = 0.90% ✗ quiet 4/499 = 0.80% ✗ spotted 5/501 = 1.00% ✗ short orbit 7/163 = 4.29% ✗ e > 0.2 4/310 = 1.29% | FAIL |
| 2 | R2 density cannot be computed ≤ 5% | 0/2000 = 0.00% | PASS |
| 2 | R3 (honesty) current rule, same planets, R1 test | 68/1000 = 6.80% ✗ quiet 36/499 = 7.21% ✗ spotted 32/501 = 6.39% ✗ short orbit 4/163 = 2.45% ✗ e > 0.2 61/310 = 19.68% | current FAILS R1 |
| 2 | R4 EB density FAIL: current 11.6% vs v3b 0.1% (drop ≤ 5 points) | +11.5 points | FAIL |
| 2 | S1 planets v3b size FAIL ≤ 0.2% (≤ 0.5% for R > 1.5) | 0/1000 = 0.00%; R>1.5: 0/194 = 0.00% | PASS |
| 2 | (reported) planets WEAK v3b / current | 126/1000 = 12.60% / 126/1000 = 12.60% | |
| 2 | (reported) EB size FAIL v3b / current | 473/1000 = 47.30% / 580/1000 = 58.00% | |
| 4 | R1 planets v3b density FAIL ≤ 0.2% (≤ 0.5% per subgroup) | 5/1000 = 0.50% ✗ spotted 3/501 = 0.60% ✗ short orbit 2/145 = 1.38% ✗ e > 0.2 3/324 = 0.93% | FAIL |
| 4 | R2 density cannot be computed ≤ 5% | 0/2000 = 0.00% | PASS |
| 4 | R3 (honesty) current rule, same planets, R1 test | 79/1000 = 7.90% ✗ quiet 35/499 = 7.01% ✗ spotted 44/501 = 8.78% ✗ short orbit 2/145 = 1.38% ✗ e > 0.2 75/324 = 23.15% | current FAILS R1 |
| 4 | R4 EB density FAIL: current 11.2% vs v3b 0.1% (drop ≤ 5 points) | +11.1 points | FAIL |
| 4 | S1 planets v3b size FAIL ≤ 0.2% (≤ 0.5% for R > 1.5) | 0/1000 = 0.00%; R>1.5: 0/208 = 0.00% | PASS |
| 4 | (reported) planets WEAK v3b / current | 90/1000 = 9.00% / 90/1000 = 9.00% | |
| 4 | (reported) EB size FAIL v3b / current | 473/1000 = 47.30% / 591/1000 = 59.10% | |
| 8 | R1 planets v3b density FAIL ≤ 0.2% (≤ 0.5% per subgroup) | 2/1000 = 0.20% | PASS |
| 8 | R2 density cannot be computed ≤ 5% | 0/2000 = 0.00% | PASS |
| 8 | R3 (honesty) current rule, same planets, R1 test | 76/1000 = 7.60% ✗ quiet 44/499 = 8.82% ✗ spotted 32/501 = 6.39% ✗ e > 0.2 72/312 = 23.08% | current FAILS R1 |
| 8 | R4 EB density FAIL: current 8.6% vs v3b 0.1% (drop ≤ 5 points) | +8.5 points | FAIL |
| 8 | S1 planets v3b size FAIL ≤ 0.2% (≤ 0.5% for R > 1.5) | 0/1000 = 0.00%; R>1.5: 0/187 = 0.00% | PASS |
| 8 | (reported) planets WEAK v3b / current | 57/1000 = 5.70% / 57/1000 = 5.70% | |
| 8 | (reported) EB size FAIL v3b / current | 471/1000 = 47.10% / 592/1000 = 59.20% | |
| 16 | R1 planets v3b density FAIL ≤ 0.2% (≤ 0.5% per subgroup) | 3/1000 = 0.30% ✗ short orbit 1/163 = 0.61% | FAIL |
| 16 | R2 density cannot be computed ≤ 5% | 0/2000 = 0.00% | PASS |
| 16 | R3 (honesty) current rule, same planets, R1 test | 86/1000 = 8.60% ✗ quiet 45/520 = 8.65% ✗ spotted 41/480 = 8.54% ✗ short orbit 1/163 = 0.61% ✗ e > 0.2 79/314 = 25.16% | current FAILS R1 |
| 16 | R4 EB density FAIL: current 12.0% vs v3b 0.4% (drop ≤ 5 points) | +11.6 points | FAIL |
| 16 | S1 planets v3b size FAIL ≤ 0.2% (≤ 0.5% for R > 1.5) | 0/1000 = 0.00%; R>1.5: 0/241 = 0.00% | PASS |
| 16 | (reported) planets WEAK v3b / current | 28/1000 = 2.80% / 28/1000 = 2.80% | |
| 16 | (reported) EB size FAIL v3b / current | 478/1000 = 47.80% / 603/1000 = 60.30% | |

**N_max (R1, R2, R4) = None**
**R3:** the current rule fails R1 at some N — v3b has a simulation case
**S1:** PASS at every N
**A1 (R1, R2, R4 and S1 pass at the N_max used):** FAIL
**Simulation verdict:** v3b NOT adopted (A1 or R3)

A2 and A3 (dev scorecard) are decided by the dev re-score, not here.
