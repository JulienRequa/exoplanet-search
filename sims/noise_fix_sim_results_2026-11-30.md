# Hot-Jupiter noise fix — validation, 2026-11-30

Rules: sims/noise_fix_sim.py header (committed before running).
Stars: 5000; errors 0.

## Test A (noise stars, no phase curve)
| α | n | median beta_fix/beta_old | moved to a less strict tier | moved stricter |
|---|---|---|---|---|
| 0.0 | 1000 | 0.9984 PASS | 0.8% PASS | 0.3% |
| 0.091 | 999 | 0.9991 PASS | 3.0% FAIL | 2.3% |
| 0.153 | 1000 | 0.9990 PASS | 3.1% FAIL | 3.3% |
| 0.402 | 1000 | 0.9987 PASS | 3.0% FAIL | 3.1% |

## Test B (phase curve added, α = 0.091)
B1. median beta_fix(with phase curve)/beta_fix(without) = 1.001 (≤ 1.05) → PASS
(reported) without the fix: median beta_old(with)/beta_old(without) = 1.005
(reported) tier with phase curve, old → fixed:
```
pc_tier_fix  normal  strict
pc_tier_old                
normal          679      33
strict           80     207
```

## Overall: FAIL (A1, A2, B1)
