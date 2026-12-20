# Sibling search, phase 1b: rule B3 (period guard, then density profile) and re-test rules — LOCKED 2026-12-19

Date 2026-12-19. **Status: LOCKED 2026-12-19, before any code or run** (docs/sibling_injection_test_1b.lock). Julien
2026-12-19: "If it's a search setting that existed before phase 1 ran, go ahead: lock B3 and its re-test rules as
written (commit the lock before any run), code and test it, then start the re-test and the eclipsing-binary checks,
24/7." The 12-minute term is the search grid step (0.05 d / (3 · span)), in the design since 2026-11-24 (46c1448),
in code since 067dd52 and locked in phase 1 (7b68249), all before phase 1 ran; nothing in it comes from phase-1
results. Julien chose B3 (B2 first, then B1). This doc replaces the rule section of docs/design_sibling_density_profile_2026-12-19.md. Background is in that
doc, in docs/period_drift_and_B_options_2026-12-19.md and in results/sibling_injtest/S3_DIAGNOSTIC.md.

Unchanged by this doc: frozen v2, frozen v3 (results/v3_freeze/MANIFEST.md5), pipeline.py's physics and math, the
locked search (scripts/sibling_search.py, md5 at the phase-1 lock), and the phase-1 results. B3 applies only to
the sibling search's classification, after frozen v3 has given its class.

## 1. The rule

### Stage 1 — B2, period guard (every vetting fit that a verdict can rest on)
**Reference ephemeris:** the sibling search's own detection, which uses all sectors: period P_s, mid-transit t_s and
box duration D_s.

**Fits checked:** every fit whose result can be a strong failure or set the class:
- the 16-sector fit (detection SNR, noise tier, density);
- the odd/even fit (up to 8 sectors);
- the secondary-eclipse fit (up to 4 sectors);
- the 2-sector fit (its ephemeris places the pixel check's in-transit windows; planet size).

**Test, for each fit, over the sectors that fit used** (the same measurement as the 2026-12-19 diagnostic):
1. For the start and end of each sector, take the search's transit nearest that time (t_s + n·P_s) and the fit's
   predicted transit nearest it. Their offset δ is wrapped to ±P_fit/2. A period off by a whole cycle across a data
   gap gives δ ≈ 0, so it isn't penalised.
2. **Smear** = the spread of δ over the fit's sectors (circular range). **Offset** = the mean δ (circular mean).
3. **Tolerance** τ = D_s + 0.0083 d: one transit duration, plus the search's own timing precision. The search's
   grid is uniform in log frequency with step 0.05 d / (3 · span), so half a step moves the transits by at most
   0.05 / 6 ≈ 0.0083 d (12 minutes) over the whole span, whatever the period. That is "within the search period's
   uncertainty".
4. **The fit passes B2** if smear ≤ τ **and** offset ≤ τ **and** its model has a transit (depth > 0).

**If a fit fails B2:** that fit has lost the signal. Every strong failure that comes from it is set aside, and the
signal is noted "vetting fit lost the signal (<fit>)". If no strong failure is left, the class becomes **needs
follow-up**. If others remain, the class stays likely false positive on those.

**Physics reason.** The search's period rests on every sector (years of data), so its transit times are precise to
a small fraction of a transit duration. v3's refits start from a one-sector search (±2% window) and then time each
sector; for shallow or noisy transits that timing can fail, and the period ends up wrong. A fold whose transits are
more than one duration out of line no longer contains the transit, so a shape check on it (density, odd/even,
secondary) or a pixel window placed with it measures something else. The tolerance is the transit's own duration
plus the search's stated precision. **Nothing is taken from the phase-1 results.**

### Stage 2 — B1, density profile (only what's left after stage 1)
Applies to signals that, after stage 1, are still **likely false positive with density as the only strong failure**,
and whose 16-sector fit **passed** B2.
- On that fit's light curve and sectors, with the same stellar values, transit model and limb-darkening prior: a grid
  of ρ★ from ln ρ_cat − 1.5 to ln ρ_cat + 1.5 in steps of 0.05 (61 values). At each value, a/R★ comes from Kepler's
  law, a/R★ = (G ρ P² / 3π)^(1/3), and t0, P, Rp/R★, b, u1 and u2 are refit.
- Δχ²(ρ) = χ²(ρ) − χ²(best free fit), with per-point σ = the out-of-transit scatter of the free fit's residuals,
  divided by β² (v3's beta_2h from the same stage; 1 if missing).
- T = min over the grid of [Δχ²(ρ)/β² + ((ln ρ − ln ρ_cat)/0.30)²]. The 0.30 is the frozen 30% catalogue error.
  At the grid edges the catalogue term alone is 25 > 9.
- **√T < 3** (one parameter, 3σ; the same level v3 uses to call density a blended EB): density is consistent →
  **needs follow-up**, noted "density mismatch by the linear error, consistent by the profile (√T σ)".
  **√T ≥ 3:** stays likely false positive.

**Physics reason.** For shallow transits a/R★, b and Rp/R★ trade off against each other (Seager & Mallén-Ornelas
2003; Carter et al. 2008), so the covariance error bar on density is too small. The profile likelihood measures the
real allowed range (Wilks' theorem), as the pipeline's grazing check already does. Red noise is handled by β (Pont
et al. 2006).

### What B3 never does
- It never makes a signal a **planet candidate**: the most it does is move it to needs follow-up.
- It never changes density PASS, WEAK or CANNOT_RUN, or any other check's own PASS or FAIL decision.
- It never changes frozen v3's own class: both classes are recorded side by side.

### Code (written only after approval; smoke-tested on dev data and scratch folders, never on the fresh stars)
- **scripts/sibling_vet_1b.py:** a new dated version of sibling_vet.py. Same frozen v3 calls; it also saves, for each
  fit, t0, P, depth, T14 and the sectors used, plus the 16-sector fit's light-curve path (needed for stage 2).
- **scripts/sibling_class_b3.py:** stages 1 and 2. It reads the saved fits and edits no frozen file.
- **scripts/sibling_injtest_1b.py:** the phase-1 driver trimmed to what the re-test needs (section 3), with the same
  power/SSD pauses, idle alarm, atomic writes and time caps.
- All frozen files are md5-checked before every unit, as in phase 1. The md5s of the new files go into
  docs/sibling_injection_test_1b.lock at the lock.

## 2. Locked re-test rules (proposed)
**Carried over from phase 1, not re-run.** B3 acts only after a detection, so it can't change these:
- **T:** thresholds normal 13.2, strict 30.1.
- **S1:** 0 of 2,600 normal and 0 of 2,512 strict false alarms.
- **M:** 95.5%. **L:** 0%.

**New rules.** All must pass. The result is recorded as is, and a fail stops the run:

| rule | test | pass bar | source of the bar |
|---|---|---|---|
| **B-S2** | strong injections recovered (expected SNR ≥ 1.5 × threshold, ≥ 3 transits), fresh stars | ≥ 90% | locked S2 |
| **B-S3** | "likely false positive" among found injections under B3; vetting errors left out and reported | ≤ 10% overall and ≤ 15% in every depth bin below 2,000 ppm | locked S3 |
| **B-E1** simulated EBs | sims/density_v3b_sim.py's EB model, new seeds 280,000,000 + N·1,000,000 + i; 1,000 EBs at each of N = 2, 4, 8, 16 sectors (4,000). Reference ephemeris for stage 1 = the true ephemeris. Share called likely false positive, B3 vs frozen v3 | B3 ≥ frozen v3 − 5 percentage points at every N | R4 (Julien 2026-12-04) |
| **B-E2** real fakes | the 218 dev fakes (final dev baseline, 2026-12-06; frozen v3 catches 125). Reference ephemeris for stage 1 = the catalogue's, with τ widened by its propagated epoch error | B3 drop ≤ 3 percentage points (≤ 6 of 218) | D3 (Julien 2026-12-06) |
| **B-H** honesty | frozen v3's S3 on the same fresh injections, side by side | if frozen v3 **also** passes B-S3, B3 is not adopted (no case for it) | as R3 (2026-12-04) |

**Reported, not gated:**
- stage-1 and stage-2 counts (how many signals each stage moved, by depth bin);
- B-E1's simulated planets (how many moved from likely false positive to follow-up);
- vetting errors (like phase 1's 15 catalogue timeouts).

**Adoption:** B-S2, B-S3, B-E1 and B-E2 all pass and B-H doesn't block → the sibling search uses B3. Otherwise B3 is
not adopted, and option A applies (report phase 1 and stop).

## 3. The re-test
**Stars (Julien 2026-12-19: they stay in the search set):**
- 100 of the 731 search stars, random with seed 20261219, stratified like the calibration set (sectors 6–9 / 10–19
  / ≥ 20 × CP/KP vs PC-only, in proportion).
- Tier-3 stars are replaced by the next star drawn from the same stratum, as in phase 1.
- Never calibration, dev, blind_v2 or blind_v3 stars. The list and its md5 are locked before any run.

**Blinding:** each run keeps only detections that match its injection (recovery definition unchanged). Any other
detection is dropped without being written, logged or shown. Nothing about these stars' real signals is stored,
so their later search stays blind.

**Injections:** 60 per star (6,000 in all), the same distributions as phase 1 (P log-uniform 0.5–10 d, depth
log-uniform 150–3,000 ppm, b uniform 0–0.9, circular). Seeds: 1,000,000 + search-set row × 100 + n.

**Stages run:** injection, search, recovery, frozen v3 vetting, B3. **Skipped:** threshold runs, validation runs,
test M and test L. B3 acts after detection and doesn't touch the search, so it can't change any of them.

**Alongside (Julien 2026-12-19):** B-E1 and B-E2 run in parallel on 1 core. If either fails, the re-test stops,
because B3 can't be adopted anyway.

**Time, running 24/7 on power with the SSD:**
- about 1 day to write and smoke-test the code before the lock;
- the re-test: about 175 CPU hours ≈ **2.5 days** with 3 workers;
- B-E1 and B-E2: a few hours.
- After that, if everything passes and you approve, the sibling search on 731 stars takes about 1–1.5 days plus
  pixel-file downloads.

## 4. Order of work (each step needs Julien's go)
1. Julien approves this rule text and these rules (edits welcome).
2. I write the code and smoke-test it on dev data and scratch folders. Results come back as counts only; nothing
   from the fresh stars is touched.
3. I lock: the star list, seeds, script md5s and this doc's final version are committed before any run.
4. The run, with B-E1 and B-E2 alongside. The report is pass/fail for every rule, then I wait for you.

## 5. Implementation details fixed at the lock (2026-12-19, before any code or run; no rule or bar changed)
These say how the rules above are measured where the text left a choice. None was taken from any result.
1. **Which fit each strong failure comes from:** secondary eclipse → the secondary fit; odd/even → the odd/even fit;
   density → the density fit (the up-to-16-sector fit; the 2-sector fit when v3 fell back to it); size, grazing,
   pixel check, neighbour depth → the 2-sector fit; Gaia orbit → no fit (never set aside).
2. **A fit whose period guard can't be measured** (its record is missing) keeps its strong failures (the cautious
   choice: B3 then can't move the signal).
3. **Fit depth > 0:** 1 − the minimum of the fit's transit model > 0.
4. **Stage 2 data and noise:** the density fit's own cleaned light curve, points with |phase| < max(2·T14, 0.1 d)
   (as fit_transit); σ = scatter of the free fit's residuals outside transit; the same limb-darkening prior; bounds
   as pipeline.profile_b (t0 ± 0.01 d, P ± 0.0001 d, Rp/R★ 0.01–1, b 0–1.2). Each grid point is fitted from two
   starts (the free fit, and the neighbouring grid point's solution) and the lower χ² kept; χ²(best free) = the
   lowest of the free refit and the grid. Stage 2 runs only when it can change the class.
5. **B-E1 measures density catches.** The EB simulation (sims/density_v3b_sim.py) has no other strong check, so
   "called likely false positive" there is: frozen v3 = density FAIL (gaia_v3.density_status); B3 = density FAIL
   that is not set aside by stage 1 (reference = the true ephemeris and duration) and not moved by stage 2. Same
   EBs for both. B3's planets in the same simulation (how many density FAILs it moves) are reported, not gated.
6. **B-E2 re-uses the frozen dev re-run.** Only the 125 fakes frozen v3 calls likely false positive can drop, so only
   their fits are redone, with the frozen functions on the same files and inputs (allsectors_dev_rerun lc_one and
   oe_one; the 16-sector detection fit from its 2026-12-01 results; the 2-sector ephemeris from pixel_inputs.csv).
   Each redone check's status is compared with the stored one and the agreement is reported. Reference ephemeris =
   the TOI catalogue (data/toi_2026-12-08.csv; duration = its duration), τ widened by the catalogue's propagated
   timing error at the latest sector the fit used. Drop = (125 − fakes B3 still calls likely false positive) / 218.
7. **Stopping:** if B-E1 or B-E2 fails, the re-test stops (STOPPED file), as §3 says. B-S2/B-S3/B-H are judged when
   all 6,000 injections are done. Vetting errors are left out of B-S3 and reported (as phase 1).
8. **Workers:** the re-test runs 3 workers (as phase 1); B-E1 then B-E2 run in one more process. Same power / SSD
   pauses, idle alarm and atomic writes as phase 1.
