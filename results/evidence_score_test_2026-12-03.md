# Evidence score — TEST result (variant B; run once, 2026-12-06 00:04)

Rules: docs/design_evidence_score.md §6 (final, 40021e8). Fit results/evidence_score_fit_B_2026-12-02.json (md5 checked). Nothing is changed after this result; a failed rule is recorded as is.

Test simulation: results/verdict_v3_sim_evtest_2026-12-03.csv
Dev stars: results/allsectors_dev_rerun_2026-12-02/verdicts.csv

| | stars | baseline: planets as candidate | score | baseline: FPs as candidate | score | baseline: planets → likely FP | score |
|---|---|---|---|---|---|---|---|
| simulation (new seeds) | 2000 planets / 4984 FPs | 1253 | 1282 | 185 | 138 | 26 | 26 |
| dev stars | 230 planets / 218 FPs | 190 | 160 | 31 | 33 | 8 | 8 |

McNemar (simulation, planets as candidate): 105 gained vs 76 lost, one-sided p = 0.01856

- PASS — T1 planets as candidate: score > baseline, McNemar one-sided p < 0.05
- PASS — T2 FPs passed as candidate: score ≤ baseline
- PASS — T3 planets → likely FP identical
- FAIL — D1 planets as candidate: score > baseline
- FAIL — D2 FPs passed as candidate: score ≤ baseline

**Verdict: NOT ADOPTED (a rule failed)**
