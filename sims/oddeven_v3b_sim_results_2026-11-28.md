# (a) Odd/even check v3, VERSION 2 — validation simulation, 2026-11-28

Rules: sims/oddeven_v3b_sim.py header (committed before running). Dev-only simulation, new seeds.
Stars: 7000 (0 errors). Re-implemented cleaning identical to pipeline.clean_all on 7000/7000 stars.

## Rule 1: planets falsely failed (≤ 0.2% overall, ≤ 0.5% per subgroup)
| group | v3 v2-rules | v2 pipeline |
|---|---|---|
| all | 25/5000 = 0.5% (95% 0.3%–0.7%) | 215/5000 = 4.3% (95% 3.8%–4.9%) |
| quiet | 10/1667 = 0.6% (95% 0.3%–1.1%) ✗ | 32/1667 = 1.9% (95% 1.4%–2.7%) |
| spotted | 10/1667 = 0.6% (95% 0.3%–1.1%) ✗ | 107/1667 = 6.4% (95% 5.3%–7.7%) |
| resonance | 5/1666 = 0.3% (95% 0.1%–0.7%) | 76/1666 = 4.6% (95% 3.7%–5.7%) |
| P_rot 0.5–2 d | 1/676 = 0.1% (95% 0.0%–0.8%) | 59/676 = 8.7% (95% 6.8%–11.1%) |
| P_rot 2–5 d | 4/679 = 0.6% (95% 0.2%–1.5%) ✗ | 38/679 = 5.6% (95% 4.1%–7.6%) |
| P_rot 5–10 d | 4/743 = 0.5% (95% 0.2%–1.4%) ✗ | 29/743 = 3.9% (95% 2.7%–5.5%) |
| P_rot 10–20 d | 6/1217 = 0.5% (95% 0.2%–1.1%) | 56/1217 = 4.6% (95% 3.6%–5.9%) |
| short orbit (T14 > P/20) | 1/757 = 0.1% (95% 0.0%–0.7%) | 28/757 = 3.7% (95% 2.6%–5.3%) |
Rule 1: FAIL

## Rule 2: quiet stars, EBs with Δ ≥ 6 σ_true (gate ≥ 90%)
v3 436/437 = 99.8% (95% 98.7%–100.0%); v2 437/437 = 100.0% (95% 99.1%–100.0%) → PASS
(reported) quiet EBs with Δ ≥ 10%: v3 444/525 = 84.6% (95% 81.2%–87.4%); v2 479/525 = 91.2% (95% 88.5%–93.4%)

## Rule 3: spotted stars, EBs with Δ ≥ 20% (gate ≥ 50%)
v3 393/523 = 75.1% (95% 71.3%–78.7%); v2 423/523 = 80.9% (95% 77.3%–84.0%) → PASS

## Rule 4: CANNOT_RUN ≤ 5% (all) and ≤ 5% (short orbits)
all 5/7000 = 0.1% (95% 0.0%–0.2%); short orbits 0/1032 = 0.0% (95% 0.0%–0.4%) → PASS

## EB catch rate by group (reported)
| group | v3 v2-rules | v2 pipeline |
|---|---|---|
| quiet | 522/667 = 78.3% (95% 75.0%–81.2%) | 575/667 = 86.2% (95% 83.4%–88.6%) |
| spotted | 361/667 = 54.1% (95% 50.3%–57.9%) | 381/667 = 57.1% (95% 53.3%–60.8%) |
| resonance | 459/666 = 68.9% (95% 65.3%–72.3%) | 504/666 = 75.7% (95% 72.3%–78.8%) |

Quiet planets: z spread 1.4826·MAD = 0.98 (1 = calibrated); measured σ / σ_true median 1.11, 5–95% 0.80–1.51.
Variability flag on planets: 34/5000 = 0.7% (95% 0.5%–0.9%); on EBs: 17/2000 = 0.9% (95% 0.5%–1.4%).
Runtime per star: median 14.9 s.

## Simulation rules 1–4: FAIL (rule 5 = dev check, separate file)
