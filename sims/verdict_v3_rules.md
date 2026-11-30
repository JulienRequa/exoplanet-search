# v3 (e) three-way verdict and (f) false-positive labels — PRE-REGISTERED RULES (2026-11-29)

Written and committed before any (e)/(f) run on simulated or dev stars. Code: scripts/v3_verdict.py,
scripts/v3_eb_xmatch.py, scripts/v3_dev_rerun.py; unit tests: tests/test_v3_verdict.py. Design:
docs/design_v3_vetting.md (e), (f). Nothing here changes after results are seen.

## Inputs (frozen check versions)
(b) secondary version 2 (adopted), (a) odd/even version 3 (adopted, |z| ≥ 4.47), (c) pixel check version 2
(single-sector stars at most WEAK), (d) Gaia (G1 RUWE, G2 orbits version 2, G3 radius, density and size with
the Gaia fallback), v2 stored statuses for grazing, centroid and neighbour depth, noise tier from beta_2h
(docs/v3_rules.md R2), v2 detection SNR.

## (e) Classes
**Likely false positive** = at least one strong failure:
- (b) FAIL (depth − 3.09σ above the planet limit); (a) FAIL (|z| ≥ 4.47);
- (c) FAIL (off target in ≥ 2 usable sectors that agree);
- (d) G2 FAIL (Gaia EB or stellar-mass orbit at P, 2P or P/2);
- size FAIL with Rp > 2.5 R_Jup and 95% upper limit on b < 0.9;
- density FAIL at ≥ 3.29σ with stellar values from TIC or Gaia FLAME.

**Planet candidate** = no follow-up reason at all (list below), so: no FAIL, no WEAK; (a), (b), (c) all ran;
normal tier with SNR ≥ 11.6 or strict tier with SNR ≥ 25.5.

**Needs follow-up** = everything else. Follow-up reasons:
- (a), (b) or (c) CANNOT_RUN;
- (a) PASS but |z| ≥ 3.0 (between v2's level and the strong level);
- **(c) WEAK. A pixel WEAK always means "needs follow-up". It is never a strong failure and never by itself
  turns a PASS into a FAIL (Julien, 2026-11-29; unit-tested exhaustively).**
- RUWE > 1.4; Gaia orbit WEAK (likely brown dwarf); TIC/Gaia radius disagreement; density WEAK;
- density FAIL below 3.29σ or with stellar values from GSP-Phot; size FAIL with b poorly measured; size WEAK;
- v2 grazing, centroid or neighbour-depth WEAK/FAIL (not strong failures in v3);
- tier 3; strict tier with SNR < 25.5; normal tier with SNR < 11.6 (10.0–11.6 = R2's follow-up band);
  tier not measurable.

## (e) Pass rules (design, unchanged)
Simulation (combined population, new seeds; NOT YET BUILT, see below):
1. planets → likely FP ≤ 2%; 2. planets → planet candidate ≥ 80%; 3. EBs with strong signatures → likely FP ≥ 85%.
Dev (scripts/v3_dev_rerun.py):
4. dev known planets (known, dev, dev3, blind_v2 planets) → likely FP ≤ 3%;
5. dev FPs → likely FP at a rate ≥ v2's dev catch rate − 5 percentage points (same stars, v2-testable);
6. needs follow-up ≤ 35% of all scored dev stars.
PASS requires 1–6. Stars with no prepared light curve are "not testable" and are left out, as in v2.

## (f) Labels (needs-follow-up and likely-FP stars only; first match wins)
1. **Neighbour EB**: pixel FAIL with the source matched to another TIC star; or a catalogued EB/variable
   (VSX, Gaia DR3 EB, TESS EB catalogue) 10″–2′ away with period within 1% of P, 2P or P/2 and bright enough
   (needed depth ≤ 100%, its Tmag from the nearest TIC star within 5″). A pixel WEAK is never enough.
2. **EB on target**: (b) FAIL, (a) FAIL, G2 FAIL or strong size failure, pixel not FAIL. The detail says
   whether the pixel check confirmed the position.
3. **Blended EB**: density FAIL at ≥ 3σ; or secondary detected at ≥ 3σ and the companion's main-sequence
   radius (from its temperature) > 1.5 × the radius the transit allows; or RUWE > 1.4 together with a
   Gaia-orbit WEAK, grazing, or large-size flag.
4. **Variability**: Lomb–Scargle amplitude at P, 2P or P/2 ≥ the transit depth (raw flux, transits and
   phase 0.5 masked); or the (a) variability flag; or a v2 (wide-baseline) secondary/odd-even FAIL that
   PASSes the local-baseline v3 test.
5. **Systematic**: dip in a single sector (≥ 2 sectors with transits; one at ≥ 3σ, the others below a third
   of its depth and ≥ 3σ below it); or one orbit carries > 50% of the in-transit signal (≥ 3 transits); or
   P within 2% of 6.85, 13.7 or 27.4 d.
6. **Unclassified**.
Measured for every labelled star: period, secondary depth ± error (phase 0.5), odd − even ± error, companion
temperature (TESS-band Planck surface-brightness ratio, full occultation), its main-sequence radius
(abridged Pecaut & Mamajek dwarf table), and the transit-depth radius.
**New-EB list** (labels 1–3): any catalogue row within 2′ (target included) at P, 2P or P/2 → "known EB";
otherwise "possibly new EB". Catalogue queries saved as dated snapshots (data/v3_eb_xmatch_<date>/).

## (f) Pass rules (design, unchanged)
Simulation (NOT YET BUILT): 1. correct label ≥ 80% of NEBs and of on-target EBs; 2. ≥ 60% of blended EBs,
variables and systematics; 3. companion temperature within 20% for ≥ 70% of EBs with a ≥ 5σ secondary.
4. Unit test: a catalogued EB at the period is never "possibly new" (tests/test_v3_verdict.py, PASS).
5. Dev: label = ExoFOP comment type for ≥ 60% of labelled dev FPs with a typed comment. Comment words, in
   order: NEB / nearby EB → neighbour EB; BEB / blend → blended EB; SB1 / SB2 / EB / eclipsing binary → EB on
   target; systematic; variab… → variability. FPs with a typed comment but classed planet candidate are
   reported separately (not in the denominator).
PASS requires 1–5.

## Not yet built
The (e) combined-population simulation and the (f) labelled-population simulation (rules 1–3 of each).
They need the light-curve and pixel star models joined into one star, and are a separate build and CPU run.
