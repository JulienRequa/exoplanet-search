# (a) Odd/even check v3, VERSION 3 (final) — validation simulation, 2026-11-29

Rules: sims/oddeven_v3c_sim.py header (same rules as version 2) (committed before running). Dev-only simulation, new seeds.
Stars: 7000 (0 errors). Re-implemented cleaning identical to pipeline.clean_all on 7000/7000 stars.

## Rule 1: planets falsely failed (≤ 0.2% overall, ≤ 0.5% per subgroup)
| group | v3 version 3 | v2 pipeline |
|---|---|---|
| all | 2/5000 = 0.0% (95% 0.0%–0.1%) | 227/5000 = 4.5% (95% 4.0%–5.2%) |
| quiet | 0/1667 = 0.0% (95% 0.0%–0.2%) | 30/1667 = 1.8% (95% 1.3%–2.6%) |
| spotted | 0/1667 = 0.0% (95% 0.0%–0.2%) | 89/1667 = 5.3% (95% 4.4%–6.5%) |
| resonance | 2/1666 = 0.1% (95% 0.0%–0.4%) | 108/1666 = 6.5% (95% 5.4%–7.8%) |
| P_rot 0.5–2 d | 0/718 = 0.0% (95% 0.0%–0.5%) | 76/718 = 10.6% (95% 8.5%–13.0%) |
| P_rot 2–5 d | 0/689 = 0.0% (95% 0.0%–0.6%) | 28/689 = 4.1% (95% 2.8%–5.8%) |
| P_rot 5–10 d | 1/757 = 0.1% (95% 0.0%–0.7%) | 34/757 = 4.5% (95% 3.2%–6.2%) |
| P_rot 10–20 d | 1/1149 = 0.1% (95% 0.0%–0.5%) | 59/1149 = 5.1% (95% 4.0%–6.6%) |
| short orbit (T14 > P/20) | 0/783 = 0.0% (95% 0.0%–0.5%) | 53/783 = 6.8% (95% 5.2%–8.7%) |
Rule 1: PASS

## Rule 2: quiet stars, EBs with Δ ≥ 6 σ_true (gate ≥ 90%)
v3 446/451 = 98.9% (95% 97.4%–99.5%); v2 451/451 = 100.0% (95% 99.2%–100.0%) → PASS
(reported) quiet EBs with Δ ≥ 10%: v3 421/516 = 81.6% (95% 78.0%–84.7%); v2 485/516 = 94.0% (95% 91.6%–95.7%)

## Rule 3: spotted stars, EBs with Δ ≥ 20% (gate ≥ 50%)
v3 352/533 = 66.0% (95% 61.9%–69.9%); v2 415/533 = 77.9% (95% 74.1%–81.2%) → PASS

## Rule 4: CANNOT_RUN ≤ 5% (all) and ≤ 5% (short orbits)
all 6/7000 = 0.1% (95% 0.0%–0.2%); short orbits 0/1100 = 0.0% (95% 0.0%–0.3%) → PASS

## EB catch rate by group (reported)
| group | v3 version 3 | v2 pipeline |
|---|---|---|
| quiet | 494/667 = 74.1% (95% 70.6%–77.2%) | 593/667 = 88.9% (95% 86.3%–91.1%) |
| spotted | 286/667 = 42.9% (95% 39.2%–46.7%) | 380/667 = 57.0% (95% 53.2%–60.7%) |
| resonance | 385/666 = 57.8% (95% 54.0%–61.5%) | 502/666 = 75.4% (95% 72.0%–78.5%) |

Quiet planets: z spread 1.4826·MAD = 0.98 (1 = calibrated); measured σ / σ_true median 1.12, 5–95% 0.81–1.52.
Variability flag on planets: 51/5000 = 1.0% (95% 0.8%–1.3%); on EBs: 12/2000 = 0.6% (95% 0.3%–1.0%).
Runtime per star: median 10.2 s.

## Simulation rules 1–4: PASS (rule 5 = dev check, separate file)

Cut |z| ≥ 4.47 (Z_A3). If any rule fails, v3 freezes with v2's odd/even check and there are no further attempts.
