# (a) Odd/even check v3 — validation simulation, 2026-11-28

Rules: sims/oddeven_v3_sim.py header (committed before running). Dev-only simulation.
Stars: 4000 (0 errors). v3 CANNOT_RUN: 428; v2 CANNOT_RUN: 1.

## Rule 1: planets falsely failed
| group | v3 | v2 |
|---|---|---|
| all | 30/2000 = 1.5% (95% 1.1%–2.1%) | 102/2000 = 5.1% (95% 4.2%–6.2%) |
| quiet | 9/667 = 1.3% (95% 0.7%–2.5%) | 12/667 = 1.8% (95% 1.0%–3.1%) |
| spotted | 8/667 = 1.2% (95% 0.6%–2.3%) | 47/667 = 7.0% (95% 5.3%–9.2%) |
| resonance | 13/666 = 2.0% (95% 1.1%–3.3%) | 43/666 = 6.5% (95% 4.8%–8.6%) |
| P_rot 0.5–2 d | 3/305 = 1.0% (95% 0.3%–2.9%) | 31/305 = 10.2% (95% 7.3%–14.1%) |
| P_rot 2–5 d | 8/265 = 3.0% (95% 1.5%–5.8%) | 22/265 = 8.3% (95% 5.5%–12.2%) |
| P_rot 5–10 d | 4/296 = 1.4% (95% 0.5%–3.4%) | 10/296 = 3.4% (95% 1.8%–6.1%) |
| P_rot 10–20 d | 6/458 = 1.3% (95% 0.6%–2.8%) | 26/458 = 5.7% (95% 3.9%–8.2%) |
Rule 1: FAIL

## Rule 2: quiet stars, EBs with Δ ≥ 10%
v3 381/518 = 73.6% (95% 69.6%–77.2%); v2 462/518 = 89.2% (95% 86.2%–91.6%) → FAIL (within 5 pp of v2 or higher)

## Rule 3: spotted stars, EBs with Δ ≥ 20%
v3 364/538 = 67.7% (95% 63.6%–71.5%); v2 432/538 = 80.3% (95% 76.7%–83.4%) → PASS (≥ 50%)

## EB catch rate by group (reported)
| group | v3 | v2 |
|---|---|---|
| quiet | 464/667 = 69.6% (95% 66.0%–72.9%) | 570/667 = 85.5% (95% 82.6%–87.9%) |
| spotted | 334/667 = 50.1% (95% 46.3%–53.9%) | 415/667 = 62.2% (95% 58.5%–65.8%) |
| resonance | 439/666 = 65.9% (95% 62.2%–69.4%) | 521/666 = 78.2% (95% 74.9%–81.2%) |

Variability flag on planets: 2/2000 = 0.1% (95% 0.0%–0.4%); on EBs: 3/2000 = 0.1% (95% 0.1%–0.4%).
Runtime per star (after cleaning): median 0.8 s.

## Simulation rules 1–3: FAIL (rule 4 = dev check, separate file)
