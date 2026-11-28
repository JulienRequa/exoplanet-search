# (b) Secondary-eclipse check v3 — validation simulation, 2026-11-28

Rules: sims/secondary_v3_sim.py header (committed before running). Dev-only simulation.
Stars: 4000 (0 errors). v3 CANNOT_RUN: 461.

## Rule 1: planets falsely failed
| | v3 | v2 |
|---|---|---|
| all planets | 4/2000 = 0.2% (95% 0.1%–0.5%) | 81/2000 = 4.0% (95% 3.3%–5.0%) |
| phase curve 200–500 ppm | 4/1387 = 0.3% (95% 0.1%–0.7%) | 54/1387 = 3.9% (95% 3.0%–5.0%) |
| quiet | 2/994 = 0.2% (95% 0.1%–0.7%) | 14/994 = 1.4% (95% 0.8%–2.4%) |
| spotted | 2/1006 = 0.2% (95% 0.1%–0.7%) | 67/1006 = 6.7% (95% 5.3%–8.4%) |
| spotted, P_rot 0.5–2 d | 0/349 = 0.0% (95% 0.0%–1.1%) | 56/349 = 16.0% (95% 12.6%–20.3%) |
| spotted, P_rot 2–5 d | 1/259 = 0.4% (95% 0.1%–2.2%) | 4/259 = 1.5% (95% 0.6%–3.9%) |
| spotted, P_rot 5–10 d | 1/215 = 0.5% (95% 0.1%–2.6%) | 2/215 = 0.9% (95% 0.3%–3.3%) |
| spotted, P_rot 10–20 d | 0/183 = 0.0% (95% 0.0%–2.1%) | 5/183 = 2.7% (95% 1.2%–6.2%) |
| (reported) v3 with depth − 2σ | 33/2000 = 1.7% (95% 1.2%–2.3%) | |
Rule 1: PASS (overall ≤ 1%: yes; phase-curve ≤ 2%: yes)

## Rule 2: circular EBs, secondary ≥ 2 × planet limit and ≥ 5σ (white)
| | v3 | v2 |
|---|---|---|
| all | 709/949 = 74.7% (95% 71.8%–77.4%) | 237/949 = 25.0% (95% 22.3%–27.8%) |
| quiet | 391/471 = 83.0% (95% 79.4%–86.1%) | 110/471 = 23.4% (95% 19.8%–27.4%) |
| spotted | 318/478 = 66.5% (95% 62.2%–70.6%) | 127/478 = 26.6% (95% 22.8%–30.7%) |
Rule 2: FAIL (≥ 90%)

## Rule 3 (reported): eccentric EBs, same strength cut
v3 73/404 = 18.1% (95% 14.6%–22.1%); v2 24/404 = 5.9% (95% 4.0%–8.7%).
All EBs (any strength): v3 794/2000 = 39.7% (95% 37.6%–41.9%); v2 275/2000 = 13.8% (95% 12.3%–15.3%).

Runtime per star (v2 + v3, after cleaning): median 0.2 s.

## Simulation rules 1–2: FAIL (rule 4 = dev check, separate file)
