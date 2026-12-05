# Density check v3b: better stellar values and eccentric orbits (DESIGN; written 2026-12-03, before any run)

**Rules FINAL — approved by Julien 2026-12-04, committed before any calibration or simulation run.**

Julien 2026-12-03: "Add to v3, time-boxed to one week (or v3 freezes without them): (1) replace TIC stellar
radius/density with Gaia DR3 (FLAME) or published values where available, with honest errors; (2) let the density
check allow for eccentric orbits. Design first, rules committed before any run, re-validate the density and size
checks on simulations, then re-run the dev scorecard. Stop rule: adopted only if planets wrongly failed don't rise
and the scorecard improves."

**Deadline: 2026-12-10.** If v3b is not adopted by then, v3 freezes with the current density and size checks.

## 1. Why
The dev scorecard with 16 density sectors (results/allsectors_dev_rerun_2026-12-02/) wrongly fails 2 more planets on
density: TOI-2416 b and TOI-4329 b (results/density_lookups_2026-12-03/NOTE.md).
- **Catalogue values.** Both use TIC (light-curve header) log g and R. Their TIC densities are 1.6× and 2.7× below the
  published ones. The rule's fixed ±30% catalogue error is too small for TIC log g on evolved or hot stars.
- **Eccentric orbits.** A circular fit of an eccentric orbit gives ρ_circ = ρ★ · ((1 + e sin ω)/√(1 − e²))³
  (TOI-2416 b: e = 0.32, ω = 30° → 1.84×). The current rule allows no room for this.
- **Why the simulations missed it.** The density re-validation (allsectors_lc_revalidation_sim.py) uses an exact
  catalogue (log g 4.438, R 1.0) and circular orbits. So it measured only the fit's own noise, which shrinks with more
  sectors, and never these two effects.

## 2. What changes (v3b)
### 2a. Stellar values: one source for every star (planets and false positives alike)
Order: **Gaia DR3 FLAME** (R and M; flag A ≤ 1) → **TIC** (header log g, R; v2's values) → CANNOT_RUN.
- **Errors.** FLAME: half the 16–84% range for R and M, propagated to ρ★ = M/R³. Add a systematic floor in
  quadrature (§2c). TIC: an error measured, not assumed (§2c).
- **Published values are NOT used in the check.** They exist almost only for confirmed planets, rarely for false
  positives or new TOIs. Using them would give dev planets better catalogue values than dev false positives and the
  hunt's TOIs, so the scorecard would improve for the wrong reason. They are used only to measure catalogue errors
  (§2c). **Decision for Julien** (Q1 below): this departs from "or published values where available".
- **Size check:** same source order and errors for R (Rp = Rp/Rs · R). The rule is unchanged: Rp ≥ 2.5 R_Jup FAIL,
  now at 3σ on the propagated R error.

### 2b. Eccentricity: prior, not a fixed band
e and ω are unknown for TOIs. Published e are NOT used, for the reason in §2a.
- **Prior.** e from Beta(a = 0.867, b = 3.03) (Kipping 2013, RV planets); ω uniform. Orbits with P < 3 d use e = 0
  (tidal circularisation; the prior would otherwise make the check blind for hot Jupiters).
- **Predicted ratio distribution.** ln(ρ_fit/ρ_cat) = 3 ln((1 + e sin ω)/√(1 − e²)) + noise. The noise is Gaussian in
  ln with σ² = (σ_fit/ρ_fit)² + (σ_cat/ρ_cat)². It is evaluated by Monte Carlo (20,000 draws, fixed seed).
- **FAIL** if the observed ln ratio is outside the central 99.73% of that distribution (the same 3σ-equivalent level)
  **and** the ratio is outside 0.5–2 (the v2 band is kept as a second gate).
- **WEAK** as now: transit density error > 50% (checked first, as the v2 code does; errata E2).

### 2c. Catalogue error calibration (look-only on dev data; done before any simulation)
On dev planets that have a published host density (NASA Exoplanet Archive snapshot, dated), measure the scatter of
ln(ρ_cat/ρ_pub) for FLAME and for TIC separately. Use σ = 1.4826 · MAD (robust), with a floor of 0.10.
- This is an error-bar measurement, not a threshold. It uses no false positives and no verdicts.
- It is written to results/density_v3b_calib_<date>.json and committed before the simulation.

## 3. Re-validation on simulation (rules committed before the run)
`sims/density_v3b_sim.py` uses the star model of allsectors_lc_revalidation_sim.py (secondary/density part), at
N = 2, 4, 8, 16 sectors, on new seeds 260,000,000 + N·1,000,000 + i. Planets 1,000 and EBs 1,000 per N, plus:
- **True host density** from the simulated star. **Catalogue density** = true × exp(N(0, σ_cat)), with σ_cat drawn
  from the §2c calibration (FLAME share and TIC share as in the dev set).
- **Planets:** e from the same Beta prior (P ≥ 3 d), ω uniform. EBs: e from the same prior (P ≥ 3 d).
- The transit is simulated with the eccentric duration; the fit stays circular, as in the pipeline.

**Proposed rules (density):**
- **R1.** Planets with density FAIL ≤ 0.2% overall and ≤ 0.5% in each subgroup (quiet; spotted; short orbit;
  e > 0.2) at every N. This is the current D1 plus the eccentric subgroup.
- **R2.** Density cannot be computed ≤ 5%.
- **R3 (honesty check).** The same simulated stars scored with the **current** rule (±30%, no eccentricity) are
  reported. If the current rule also passes R1 here, v3b has no simulation case and is not adopted.
- **R4 (added by Julien 2026-12-04).** On simulated eclipsing binaries, v3b's density FAIL rate must be no more than
  5 percentage points below the current rule's (same stars), at every N up to N_max.

**Proposed rules (size):**
- **S1.** Planets with size FAIL ≤ 0.2% overall and ≤ 0.5% for hosts with R > 1.5 R_sun.
- (reported) EB size FAIL share.

N_max for density = the largest N with R1, R2 and R4 passing at it and every smaller N (the same convention as before).

## 4. Dev scorecard re-run (cheap: no drive read)
Re-score density and size on results/allsectors_dev_rerun_2026-12-02/ (lc.csv already has ρ_fit and its error; the
verdicts give Rp/Rs). Use v3b stellar values, all other limits unchanged. Gaia values come from the 2026-11-28 dev
snapshot. Stars without FLAME in it fall back to TIC; no new download unless the snapshot lacks FLAME columns.
- Reported next to v2, the old baseline and the 2026-12-02 scorecard.

## 5. Adoption (Julien's stop rule, made exact)
Adopt v3b only if **all** of these hold:
- **A1.** Simulation rules R1, R2, R4 and S1 pass (at the N_max used).
- **A2.** Dev planets wrongly failed (planets → likely false positive) do not rise: v3b ≤ 8/230.
- **A3.** The dev scorecard improves: planets as candidate v3b ≥ 190 **and** fakes caught v3b ≥ 123, with at least
  one strictly better.

Otherwise v3 keeps the current density and size checks. Nothing is changed after seeing results; a failed rule is
recorded as is.

## 6. Order and compute
1. §2c calibration (minutes; needs one archive snapshot).
2. Rules committed (this file, final).
3. Simulation: ~8,000 stars. Rough estimate 6–10 h on 7 workers. It runs after the evidence-score test, in the
   evening windows.
4. Dev re-score (minutes).

If odd/even's 8-sector stage or the evidence-score test runs late, the simulation may not finish by 2026-12-10. Then
v3 freezes without v3b (Julien's rule).

## 7. Questions for Julien before the rules are final
- **Q1.** Published values only for calibration (§2a), not inside the check? Recommended: yes (fair to false
  positives and to the hunt). **Agreed by Julien 2026-12-03.**
- **Q2.** Eccentricity prior: Kipping 2013 Beta(0.867, 3.03), with e = 0 below 3 days? (Alternative: Van Eylen et al.
  2019's transit-host distribution, which has lower e.) **Approved by Julien 2026-12-04: Kipping 2013, circular below
  3 days.**
- **Q3.** Approve rules R1–R3, S1, A1–A3 as written. **Approved by Julien 2026-12-04, plus R4** (§3): "on simulated
  eclipsing binaries, v3b's density FAIL rate must be no more than 5 percentage points below the current rule's.
  Commit all rules before any run."
