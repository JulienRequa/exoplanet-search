# Option B, error-bar version: density "profile" rule for the sibling search — DRAFT for Julien (2026-12-19)

Status: **draft, not locked, nothing run.** Sibling search only; frozen v2 and v3 stay frozen; pipeline.py's physics
and math are not edited. Becomes a locked, dated version only after Julien approves it, and is committed before
any run. Builds on docs/sibling_s3_fail_options_2026-12-19.md (option B) and results/sibling_injtest/S3_DIAGNOSTIC.md.

## 0. Two facts that shape the design
1. **v3 already uses an error-bar rule.** pipeline.density_check computes
   σ = |ρ_fit − ρ_cat| / √(σ_fit² + σ_cat²), with σ_cat = 30% of ρ_cat, and vet_star calls density FAIL only if
   the ratio is outside 0.5–2 **and** σ > 3. So "fail only when the density is inconsistent within the fit
   uncertainty" is already the rule, and every phase-1 density FAIL was already > 3σ by that formula. Applying the
   rule as written would change nothing. What's wrong is **the fit uncertainty itself**: σ_fit = ρ · 3 σ_(a/R★) /
   (a/R★) comes from the fit's covariance matrix, a straight-line (parabola) approximation.
2. **Most density FAILs come from vetting fits that lost the transit** (found reading the stored phase-1 records
   for this design; numbers in S3_DIAGNOSTIC.md, correction section). In 488 of 5,545 found injections, v3's
   16-sector vetting fit has **depth 0** (the "SNR 0.0" records). They give 341 of the 442 density FAILs and 344
   of the 557 false-positive calls. In those cases the **search's** period is right (transits drift by a median
   0.01 transit durations across the data), but the **vetting refit** moves the period so far that the transits
   drift by a median **7.5 durations**: the fold smears the transit out. These signals are not faint (median
   expected SNR 31). The "density" from such a fit measures nothing, yet its linear error bar can be small. (This
   corrects the earlier summary "density fails at low SNR": the "vetting SNR < 15" group was mostly these SNR-0
   fits.)

## 1. The rule (sibling search only)
For each signal that frozen v3 calls **likely false positive** with **density as its only strong failure**:

**Profile-likelihood density test.** Same light curve, sectors and best fit that v3's density check used (the
16-sector fit), same stellar values, same transit model (pipeline.transit_model), same limb-darkening prior:
- Grid in ρ★: ln ρ from ln ρ_cat − 1.5 to ln ρ_cat + 1.5 in steps of 0.05 (61 values). At each value, a/R★ is set
  by Kepler's law, a/R★ = (G ρ P² / 3π)^(1/3), and all other parameters (t0, P, Rp/R★, b, u1, u2) are refit.
- Δχ²(ρ) = χ²(ρ) − χ²(best free fit), with per-point σ = the out-of-transit scatter of the free fit's residuals.
  It is divided by β², where β = v3's own red-noise factor beta_2h from the same 16-sector stage (1 if missing).
- Catalogue term: ((ln ρ − ln ρ_cat) / 0.30)², the frozen 30% catalogue error.
- **T = min over the grid of [Δχ²(ρ)/β² + catalogue term].**
- **Exact σ rule:** the transit density is *consistent with the star* if **√T < 3** (T < 9: one parameter, 3σ).
  That is the same 3σ level v3 already uses to call density a "blended EB" (V2_LEVEL = 3.0).
- At the grid edges the catalogue term alone is (1.5/0.3)² = 25 > 9, so the edges can never hide a minimum.

**Class change.** If √T < 3: the signal goes to **needs follow-up** (never to planet candidate), noted as "density
mismatch by the linear error, consistent by the profile (√T σ)". If √T ≥ 3, or there is any other strong failure
(secondary, odd/even, size): the class stays exactly as frozen v3 gives it. Density PASS, WEAK and CANNOT_RUN are not
touched. The profile is run only on these cases, since no other signal's class can change.

**Physics reasons.**
- For shallow transits, a/R★, b and Rp/R★ trade off against each other (Seager & Mallén-Ornelas 2003; Carter et al.
  2008, ingress precision). The χ² surface is a long, curved valley, not a parabola, so the covariance error
  understates the allowed range of density. The profile likelihood measures that range directly (Wilks' theorem:
  Δχ² is χ² with 1 degree of freedom). The pipeline already uses the same method for the grazing check
  (pipeline.grazing_check, profile_b).
- When the fit has lost the transit (section 0, point 2), forcing the catalogue density costs almost nothing in χ²,
  so T is small and density stops counting as evidence of an eclipsing binary, as it should.
- Red noise makes white-noise χ² too confident; β is the standard correction (Pont et al. 2006) and v3 already
  computes it.

**Nothing picked from the phase-1 results:** 3σ, 30% and β are frozen v3 values; the grid size follows from the
catalogue term; **there is no SNR cut-off**. What is known for sure is a bound: the rule can at most remove the
425 density-only calls, which in phase-1 terms would leave about 2.4%. The real effect is only known after the
fresh test.

## 2. Proposed locked rules for the re-test ("phase 1b")
**Carried over unchanged, not re-run** (the new rule acts only after a signal has been detected, so it cannot
change these):
- **T:** thresholds normal 13.2, strict 30.1 (noise-only runs, decided before any vetting).
- **S1:** 0 of 2,600 normal and 0 of 2,512 strict false alarms (counted at the search stage, before vetting).
- **M:** 95.5% and **L:** 0%. Both are search-stage tests on real data; vetting plays no part.

**New rules (all must pass; the result is recorded as is):**
| rule | test | pass bar | where the bar comes from |
|---|---|---|---|
| **B-S2** | recovery of strong injections on the fresh stars (computed anyway, so free) | ≥ 90% | locked S2 |
| **B-S3** | "likely false positive" among found injections, with the new class rule; vetting errors left out and reported | ≤ 10% overall and ≤ 15% in every depth bin below 2,000 ppm | locked S3, unchanged |
| **B-E1** simulated eclipsing binaries | sims/density_v3b_sim.py's EB model (eccentric and circular, catalogue errors from the dev calibration), **new seeds**, **1,000 EBs at each of N = 2, 4, 8, 16 sectors (4,000)**: share where density still counts as evidence (v3 FAIL and √T ≥ 3) vs the current rule (v3 FAIL) | new ≥ current − 5 percentage points at every N | R4, approved by Julien 2026-12-04 |
| **B-E2** real fakes | the 218 dev fakes (final dev baseline, 2026-12-06): fakes called likely false positive, new rule vs frozen v3 (125 of 218) | drop ≤ 3 percentage points (≤ 6 of 218) | D3, approved by Julien 2026-12-06 |
| **B-H** honesty check | frozen v3's S3 on the same fresh injections, side by side | if frozen v3 **also** passes B-S3, the change is not adopted (no case for it) | as R3 (2026-12-04) |

For B-E1 the same simulated planets (1,000 per N) are reported too, not as a gate: how many move from likely false
positive to needs follow-up. Context: on 12-06 the "density → follow-up" change for all signals failed exactly the
B-E2 bar (125 → 113). This rule changes only signals whose density is statistically consistent once the error bar
is measured properly, so it should keep far more of those catches, and B-E2 checks it on real data.

**Adoption:** B-S2, B-S3, B-E1 and B-E2 all pass, and B-H does not block → the sibling search uses the new class
rule. Otherwise the change is not adopted and option A applies (report and stop).

## 3. Which fresh stars
Never the 150 calibration stars. Never blind_v2 or blind_v3 stars. Not the dev stars: v3's density check was built
and judged on them, so they aren't fresh for this test (dev fakes are used only for B-E2, which compares two rules
rather than measuring S3).

| choice | pros | cons |
|---|---|---|
| **(a) 100 of the 731 search stars** (recommended) — random, seeded, stratified like the calibration set (sectors 6–9 / 10–19 / ≥ 20 × CP/KP vs PC-only), seed fixed at the lock; tier-3 stars replaced like phase 1 | Same kind of stars the search will actually run on, so the most honest measure of S3 for the search. Light curves already on ExoData: no downloads. | Their real data get searched (with injections in them). To keep them blind, the driver keeps only detections that match an injection; any other detection is dropped without being written or shown. They then stay in the search set. Their real search output is still never seen before the rules pass, as the locked search-set rule requires. Small leftover risk: an injection placed on top of a real planet could hide or shift it in that one run. That is a property of the test, not something seen. |
| (a′) same 100, then **removed** from the search set | No question at all about having touched them. | Search set 731 → 631 (about 14% fewer chances to find siblings). |
| (b) new stars from outside the 881-star pool | Fully separate. | Few exist: of the original 1,356, 270 have fewer than 6 sectors (a different population) and 205 had no 2-min data found (all PC-only; a retry might recover some). Needs downloads, and the population differs from the search set. |

**How many:** 100 stars × 60 injections = 6,000 (phase 1: 8,760 from 146). That gives about 3,800 found
injections, with about 250 in the shallowest bin, enough to tell a rate below 15% from one above it. 146 stars
would take about 45% longer.

## 4. What is skipped, and why it's still a fair test
- **Skipped:** threshold runs, validation runs (T, S1), test M and test L. Each happens before or without vetting,
  so the new rule cannot change them. Their locked results stand. This saves about 90 CPU hours.
- **Kept, unchanged:** injection into the raw flux, the locked search (sibling_search.py, same md5), the same
  recovery definition, the frozen v3 vetting chain (sibling_vet.py, same md5), the same S3 limits and depth bins.
  Only one step is added, after v3 gives its class.
- **Why it's fair:** fresh stars and new seeds; the rules are locked before the run; the frozen v3 class is reported
  next to the new one (B-H); and the change must also show it still catches eclipsing binaries on simulated and
  real fakes (B-E1, B-E2).
- **Not covered:** eccentric planets. Injections stay circular to match phase 1. L7's eccentricity loss is a
  separate effect; B-E1's simulation includes eccentric orbits for EBs and planets. Adding eccentric injections
  (reported only, not gated) is possible if you want it, at no extra run time if it replaces some circular ones.

## 5. Time estimates (running 24/7 with the Mac on power and the SSD in)
| part | basis | CPU hours | wall time |
|---|---|---|---|
| Write and smoke-test the code (scratch folder, dev data, never the fresh stars) | — | small | about 1 day of my work, before the lock |
| B-E1 simulation | v3b sim ≈ 0.3–0.9 s per star × 8,000, plus profile on its density FAILs | ≈ 3–6 | a few hours, 1 core |
| B-E2 dev fakes | refit only the dev fakes whose only strong failure is density | ≈ 2–3 | a few hours, 1 core |
| Re-test injections | phase 1: 144 s per found injection, 27 s per missed one, about 63% found → ≈ 100 s each × 6,000, plus profile ≈ +4% | ≈ 175 | **≈ 2.5 days** with 3 workers |
| **Sibling search, 731 stars** (only after everything passes and you approve) | real-data search ≈ 1–2 min per star, plus ≈ 2.5 min vetting per detection (1–3 per star), plus pixel-file downloads for the detections | ≈ 50–110 | **≈ 1–1.5 days**, plus download time (MAST speed; prefetched with time caps) |

Total, after approval: about 4–5 days of running.

**Parallel or faster, without changing any result:**
- **Run B-E1 and B-E2 alongside the re-test.** They are light (1 core next to the 3 workers) and finish within
  hours. If either fails, the re-test is stopped, since the change cannot be adopted anyway.
- **Skip the stages the rule can't affect** (section 4): saves about 1.3 days compared with re-running phase 1.
- **Profile only where it can matter** (likely false positive with density as the only strong failure).
- **4 workers instead of 3:** only if memory allows (8 GB RAM; peak use measured first). That is about 25% faster
  with identical results.
- **Not possible:** starting the sibling search during the re-test. The locked rule says the search set is not
  searched until every rule passes.

## 6. Does frozen v2 use the same density check? Can this go in paper 1's L7?
**Same check, yes; same inputs, no.** v2 and v3 both call pipeline.density_check and the same FAIL rule (ratio
outside 0.5–2 and > 3σ, 30% catalogue error). v3 feeds it a 16-sector fit and Gaia/TIC stellar values, and sets a
strong level of 3.29σ for "likely false positive". v2 uses its own frozen fit on fewer sectors.

**So the phase-1 numbers are v3-chain numbers, not v2 numbers.** They can go in L7 only as a clearly labelled
cross-reference, not as v2's loss rate. Whether v2 has the same fit-collapse problem is unknown without a v2
injection test; v2 fits fewer sectors, so long-baseline period drift should matter less there. Suggested L7
addition (not yet edited into docs/PAPER_NOTES.md; your call):

> *Related (v3 chain, not v2):* in the sibling injection test (phase 1, circular orbits, 150–3,000 ppm), the same
> density formula run inside v3's 16-sector vetting was the only strong failure for 425 of 5,545 recovered
> injections (7.7%), rising to about 16% below 400 ppm; 341 of the 442 density failures came from multi-sector fits
> that lost the transit (period drift), not from the check itself
> (results/sibling_injtest/S3_DIAGNOSTIC.md).

The fit-collapse finding is a limitation of the frozen v3 chain for shallow signals. That belongs in paper 2's
notes whatever is decided here.

## 7. Decisions for Julien
1. Approve the rule in section 1 as written (√T < 3; sibling search only)?
2. Approve rules B-S2, B-S3, B-E1, B-E2 and B-H with their bars?
3. Fresh stars: (a) 100 from the search set kept blind and staying in it, (a′) removed afterwards, or (b)?
4. Run B-E1 and B-E2 in parallel with the re-test, or first?
5. Add the L7 sentence?
