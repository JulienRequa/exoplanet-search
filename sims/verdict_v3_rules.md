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

**(e) version 2 (Julien, 2026-11-29, before any verdict run; changed after seeing single-check WEAK rates on
dev stars, before any verdict results). Pass/fail rules and limits below are unchanged.**

**Needs follow-up** = no strong failure, and at least one of:
- (b) secondary or (a) odd/even CANNOT_RUN;
- an old v2 check FAILs: grazing, neighbour depth;
- a Gaia orbit at P, 2P or P/2 whose 3σ minimum companion mass is 13–80 M_Jup (brown dwarf; the minimum mass
  already rules out a planet; Julien, 2026-11-29, before the run). Stellar-mass orbits stay a strong failure;
- SNR / noise tier below the candidate level: normal tier with SNR < 11.6 (incl. R2's 10.0–11.6 band),
  strict tier with SNR < 25.5, tier 3 (never claimed), tier not measurable.

**Planet candidate** = no strong failure and no follow-up reason.

**Flags** (listed on the star's report; never block "planet candidate", never make "likely false positive"):
(c) pixel WEAK or CANNOT_RUN; density WEAK, or density FAIL below 3.29σ / with GSP-Phot values; RUWE > 1.4;
Gaia binary solution with an unrelated period; TIC/Gaia radius disagreement; size WEAK, or size FAIL with b poorly
measured; (a) PASS with 3.0 ≤ |z| < 4.47; v2 grazing / neighbour-depth WEAK; v2 centroid WEAK/FAIL
(replaced by (c)). A pixel WEAK never gives "likely false positive" (unit-tested exhaustively).

**(e) version 3 (Julien, 2026-11-30; DEFAULT from now). This design used the dev diagnostics of 2026-11-30
(fallback scoring, b = 0 sizes, flag counts on dev planets vs dev FPs) — the dev set is no longer an independent
check of it; the simulation and blind_v3 are.**
- **Likely false positive** = any v3 check FAILs, except detection SNR: (b) secondary, (a) odd/even, (c) pixel,
  (d) Gaia orbit, density, size (any FAIL), v2 grazing, v2 neighbour depth. (v2 centroid is replaced by (c).)
- **Needs follow-up** = normal tier with SNR < 11.6 (the follow-up band and below: not detected under R2),
  strict tier with SNR < 25.5, tier 3, tier not measurable; secondary or odd/even CANNOT_RUN; Gaia brown-dwarf
  orbit at the period; or ≥ 2 flags.
- **Flags** (version 3): pixel WEAK; pixel CANNOT_RUN; odd/even 3.0 ≤ |z| < 4.47; RUWE > 1.4; Gaia binary at an
  unrelated period; TIC/Gaia radius disagreement; density WEAK; size WEAK; v2 grazing / neighbour-depth WEAK;
  v2 centroid WEAK/FAIL. A pixel WEAK alone never gives "likely false positive" (unit-tested).
- **Planet candidate** = everything else (0 or 1 flag).
- **Dev rules for version 3:** 4. planets → likely FP ≤ 3%; 5. dev FPs → likely FP ≥ 47.8% (v2's corrected dev
  catch rate 52.8% − 5 pp); 6. needs follow-up ≤ 35%; **7. upgrade over v2 on the same dev stars: fewer planets
  called likely FP AND fewer FPs passed as planet candidate** (v2's candidates = every verdict except "LIKELY FALSE
  POSITIVE"). Simulation rules 1–3 unchanged.
- (f) labels do not affect the verdict; they are reported as "suggested type", not a validated claim ((f) dev
  rule 5 failed).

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
(Mamajek dwarf table, version 2022.04.16, data/mamajek_2026-11-29/; cite Pecaut & Mamajek 2013, ApJS 208, 9), and the transit-depth radius.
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
