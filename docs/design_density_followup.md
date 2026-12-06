# Density → follow-up — one last density change before the v3 freeze

**Rules FINAL — Julien 2026-12-06. Committed before any run of this test and before the step-1 dev baseline
(results/allsectors_dev_rerun_2026-12-06/) was read.** Run once; nothing changes after seeing results; the result
is recorded as it is. v3 freezes by 2026-12-10 whatever the outcome.

## 1. The change

Julien: "A density FAIL sends a star to 'needs follow-up' instead of 'likely false positive.' Nothing else changes."

- In v3_verdict version 3, a density FAIL is a strong failure (likely false positive). Under this change it is a
  follow-up reason instead ("density FAIL").
- Every other strong failure, follow-up reason and flag is unchanged. A star with a density FAIL **and** any other
  strong failure is still a likely false positive.
- So a star changes class only if its **only** strong failure is "density FAIL": likely false positive → needs
  follow-up. No star can move to or from planet candidate.

Why (physics, from results/density_v3b_sim_results_2026-12-04.md R3): under realistic catalogue errors the current
density check wrongly fails 7–9% of simulated planets (20–25% of those on eccentric orbits), far above the 0.2%
limit the other light-curve checks meet. A density mismatch alone is therefore not strong evidence of a false
positive; it is a reason to look again.

## 2. Inputs (fixed now)

- **Dev:** the step-1 final baseline, results/allsectors_dev_rerun_2026-12-06/verdicts.csv (448 dev stars;
  detection 16, pixel 2, secondary 4, density 16, odd/even 8 sectors; v3_verdict version 3). Scored stars =
  v3_class in {planet candidate, needs follow-up, likely false positive}. "Planet" = is_planet.
- **Simulation:** the (e) verdict simulation on its newest seeds, results/verdict_v3_sim_evtest_2026-12-03.csv
  (seeds 250,000,000+; 2,000 planets, 1,000 each EB / BEB / NEB / variable / systematic). Already run once for the
  evidence-score test; this test uses its stored check results and the current class (v3_class) as is. No new
  simulation run.
- **New class, both inputs:** from the stored strong-failure list (column `strong`, "; "-separated): if the class
  is likely false positive and every strong failure is "density FAIL", the new class is needs follow-up; otherwise
  the class is unchanged. This is exactly v3_verdict.verdict with density moved from strong_v3 to followup_v3.

## 3. Rules (Julien's wording, then the measurement)

- **Dev D1.** "Planets called likely false positive strictly fewer than the step-1 baseline."
  New count < baseline count, among scored dev planets.
- **Dev D2.** "False positives passed as candidate no more than the baseline." New count ≤ baseline count, among
  scored dev false positives.
- **Dev D3.** "Fakes caught drops by no more than 3 percentage points vs the baseline." (baseline likely-FP share
  − new likely-FP share) of scored dev false positives ≤ 3.0 percentage points.
- **Sim S1.** "Planets wrongly called likely false positive no more than the current verdict on the same simulated
  stars." New count ≤ current count, among simulated planets with a class.
- **Sim S2.** "Obvious eclipsing binaries marked likely false positive still at least 85%." "Obvious" = the (e)
  simulation's fixed strong-signature EBs (sims/verdict_v3_sim.strong_signature, (e) rule 3): on-target EBs with a
  circular strong secondary, a quiet star with odd/even difference ≥ 6σ, or k ≥ 0.3 with b ≤ 0.5. New likely-FP
  share ≥ 85%.

**Adopt only if all five pass.**

Stated now, before any run (not a result): D2 and S1 cannot fail by construction (a star can only move from likely
FP to needs follow-up). They are kept as Julien wrote them; the informative rules are D1, D3 and S2. In the
simulation the catalogue values are exact and the planets circular, so S1 does not test the eccentricity problem
that motivates the change; the dev rules do.

## 4. If adopted

v3_verdict gets version 4 = version 3 with density moved from strong to follow-up (nothing else), and the freeze
uses version 4. If not adopted, v3 freezes with version 3. Either way the result goes in DEVLOG and the paper notes.

Script: scripts/density_followup_test.py (refuses to run twice; writes results/density_followup_test_2026-12-06.md
and .json).
