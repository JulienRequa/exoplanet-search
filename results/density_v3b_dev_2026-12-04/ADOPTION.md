# Density v3b — adoption decision (2026-12-06 01:31)

Rules: docs/design_density_v3b.md §5 (FINAL, bdbe7a1). Run once; nothing changed after seeing results.

Dev stars scored: 448 (230 planets, 218 false positives); errors 0.

| rule | measured | limit | result |
|---|---|---|---|
| A1 simulation R1, R2, R4, S1 at the N used | sim N_max = None, S1 pass; dev density fits use up to 16 sectors | N_max ≥ 16 and all pass | FAIL |
| R3 simulation gives v3b a case | current rule fails R1 somewhere | must fail somewhere | PASS |
| A2 planets → likely FP | 4/230 | ≤ 8 | PASS |
| A3 planets as candidate | 192/230 | ≥ 190 | |
| A3 fakes caught (likely FP) | 89/218 | ≥ 123 | |
| A3 both, one strictly better | | | FAIL |

**Decision: NOT adopted — v3 keeps the current density and size checks**

Full scorecard (v2, baseline, 2026-12-01, this run) in SUMMARY.md next to this file. The 2026-12-02 scorecard (the comparison for A2/A3) is results/allsectors_dev_rerun_2026-12-02/SUMMARY.md.
