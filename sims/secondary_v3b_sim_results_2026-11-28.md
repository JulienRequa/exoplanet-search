# (b) Secondary-eclipse check v3, VERSION 2 — validation simulation, 2026-11-28

Rules: sims/secondary_v3b_sim.py header (committed before running). Dev-only simulation, new seeds.
Stars: 7000 (0 errors).

## Rule 1: planets falsely failed (≤ 0.2% overall, ≤ 0.5% per subgroup)
| group | v3 v2-rules | v2 pipeline |
|---|---|---|
| all planets | 3/5000 = 0.1% (95% 0.0%–0.2%) | 182/5000 = 3.6% (95% 3.2%–4.2%) |
| quiet | 2/2456 = 0.1% (95% 0.0%–0.3%) | 32/2456 = 1.3% (95% 0.9%–1.8%) |
| spotted | 1/2544 = 0.0% (95% 0.0%–0.2%) | 150/2544 = 5.9% (95% 5.0%–6.9%) |
| spotted, P_rot 0.5–2 d | 1/967 = 0.1% (95% 0.0%–0.6%) | 121/967 = 12.5% (95% 10.6%–14.7%) |
| spotted, P_rot 2–5 d | 0/634 = 0.0% (95% 0.0%–0.6%) | 15/634 = 2.4% (95% 1.4%–3.9%) |
| spotted, P_rot 5–10 d | 0/479 = 0.0% (95% 0.0%–0.8%) | 7/479 = 1.5% (95% 0.7%–3.0%) |
| spotted, P_rot 10–20 d | 0/464 = 0.0% (95% 0.0%–0.8%) | 7/464 = 1.5% (95% 0.7%–3.1%) |
| phase curve 200–500 ppm | 1/3470 = 0.0% (95% 0.0%–0.2%) | 128/3470 = 3.7% (95% 3.1%–4.4%) |
| short orbit (T14 > P/20) | 0/755 = 0.0% (95% 0.0%–0.5%) | 66/755 = 8.7% (95% 6.9%–11.0%) |
| (reported) 2σ-margin variant | 63/5000 = 1.3% (95% 1.0%–1.6%) | |
Rule 1: PASS

## Rule 2: circular EBs, secondary ≥ 2 × planet limit and ≥ 10 σ_true
| | v3 v2-rules | v2 pipeline |
|---|---|---|
| quiet (gate ≥ 90%) | 397/398 = 99.7% (95% 98.6%–100.0%) | 131/398 = 32.9% (95% 28.5%–37.7%) |
| spotted (reported) | 321/403 = 79.7% (95% 75.5%–83.3%) | 125/403 = 31.0% (95% 26.7%–35.7%) |
| spotted, P_rot 0.5–2 d | 99/158 = 62.7% (95% 54.9%–69.8%) | 48/158 = 30.4% (95% 23.7%–37.9%) |
| spotted, P_rot 2–5 d | 74/86 = 86.0% (95% 77.2%–91.8%) | 27/86 = 31.4% (95% 22.6%–41.8%) |
| spotted, P_rot 5–10 d | 60/66 = 90.9% (95% 81.6%–95.8%) | 22/66 = 33.3% (95% 23.2%–45.3%) |
| spotted, P_rot 10–20 d | 88/93 = 94.6% (95% 88.0%–97.7%) | 28/93 = 30.1% (95% 21.7%–40.1%) |
Rule 2: PASS

## Rule 3: CANNOT_RUN ≤ 5% (all) and ≤ 5% (short orbits)
all 32/7000 = 0.5% (95% 0.3%–0.6%); short orbits 32/1176 = 2.7% (95% 1.9%–3.8%) → PASS

## Rule 4 (reported): eccentric EBs, same strength cut
v3 66/371 = 17.8% (95% 14.2%–22.0%); v2 24/371 = 6.5% (95% 4.4%–9.4%). All EBs (any strength): v3 912/2000 = 45.6% (95% 43.4%–47.8%); v2 299/2000 = 14.9% (95% 13.5%–16.6%).

Quiet stars, measured σ / σ_true: median 0.99, 5–95% 0.72–1.90.
Runtime per star (v2 + v3, after cleaning): median 0.3 s.

## Simulation rules 1–3: PASS (rule 5 = dev check, separate file)
