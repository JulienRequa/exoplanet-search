# Density → follow-up — test result (run once, 2026-12-06)

Rules: docs/design_density_followup.md (FINAL, committed before any run). Nothing changed after seeing results.

Dev baseline: results/allsectors_dev_rerun_2026-12-06/verdicts.csv — 448 scored (230 planets, 218 false positives); 16 stars move likely FP → needs follow-up.
Simulation: results/verdict_v3_sim_evtest_2026-12-03.csv — 6984 stars; 415 move.

| rule | baseline / current | density → follow-up | limit | result |
|---|---|---|---|---|
| D1 dev planets → likely FP | 8/230 | 4/230 | strictly fewer | PASS |
| D2 dev FPs passed as candidate | 31/218 | 31/218 | no more | PASS |
| D3 dev fakes caught (likely FP) | 125/218 = 57.3% | 113/218 = 51.8% | drop ≤ 3.0 points (drop 5.5) | FAIL |
| S1 sim planets → likely FP | 26/2000 | 26/2000 | no more | PASS |
| S2 sim obvious EBs → likely FP | 973/985 = 98.8% | 973/985 = 98.8% | ≥ 85% | PASS |

**Decision: NOT adopted — v3 keeps version 3**
