# Vetting sibling signals with the known planets' transits masked — DRAFT (2026-12-23)

Status: **draft only**. Not locked, not built, not run. Nothing here changes a locked rule, the frozen v3 code or the
sibling search results. Written at Julien's request (2026-12-23) after the sibling search diagnostics.

## 0. What the diagnostics say first (counts only; details in private/)
- 18 of 60 search signals were "not vetted: vetting fit locked onto another signal". **0 of 18** fits landed on the
  known planet's period (or ½×, 2×). 10 of 18 fits had the right period (within 1%) but a transit time more than
  half a duration away from the detection's; 8 of 18 had a period 1–3% off.
- Period agreement, same measure in both runs (vetting period within 1% of the detection's): injection re-test
  3,340 − 380 = 89% agree (detections under 1 d: 92%); sibling search 34 of 60 = 57% agree (under 1 d: 28 of 50 = 56%).
- Why the rates differ: the injected signals were real transit shapes with a well-defined dip. The search signals
  are not like that: 50 of 60 have P < 1 d, piled up just above the 0.5 d search floor, and 38 of 60 use the longest
  box in the grid (0.2 d = 4.8 h). On the short-period ones the box is longer than the longest transit the star
  allows, and in one case the orbit would be inside the star. That is what smooth stellar variability (pulsation,
  rotation, ellipsoidal light) looks like to BLS: it has no single dip for the vetting fit to lock onto, so the fit
  wanders in time and period.
- **So masking the known planets is unlikely to bring back most of the 18.** It is still the right thing to do for
  consistency (§1), but the main cause is the signals' nature, not the known planets.

## 1. Physics reason for masking
The search masks every known TOI's transits before it looks for a sibling; the vetting does not (known transits stay
in the light curve, as in the injection test). A known planet's transits in the vetting light curve can:
(a) pull the flattening baseline down around them and bias the sibling's depth and odd/even depths where the two
overlap in time; (b) land inside the sibling's secondary-eclipse window at some phases and fake or hide a secondary;
(c) give the fit a deeper dip to lock onto. Masking removes these by construction, for the same reason the search
masks them. It cannot remove any of the sibling's own transits except those that overlap a known transit, which are
lost either way.

## 2. How the masking would work
- Use the search's own mask (`sibling_search.transit_mask`): every known TOI on the star, a window of 1.5 × T14
  centred on each predicted transit, ephemerides from the frozen TOI snapshot used by the search.
- Apply it to the vetting light curves (all sectors) and to the 2-sector pixel-check data (the difference image skips
  masked cadences). Masked cadences are removed after flattening, exactly as in the search.
- If masking leaves fewer than 3 of the sibling's transits, the signal is "not vetted (masked)", reported in its own
  category.
- Everything else in frozen v3 and B3b is unchanged: same checks, thresholds, classes, match rule.
- This would be a new vetting mode ("v3 + known-masked"), its own md5, its own lock; frozen v3 stays frozen.

## 3. Quick injection test (before any use on real signals)
Two checks, on stars and injections never used for a decision before; dev stars only for building.
- **M1, planet recovery not hurt.** About 40 search-set-like stars that host a known TOI; 20 injected planets per star
  (800), depths 150–3,000 ppm, P 0.5–10 d, the same injection recipe as the 1c re-test. Vet each found injection both
  ways (known in / known masked). Pass: recovery (S2 measure) masked ≥ unmasked − 0.02, and B3b LFP on real planets
  (S3 measure) ≤ 10% with every depth bin ≤ 15%, as in the 1c rules.
- **M2, binaries not let through.** About 200 injected eclipsing binaries (the B-E1/B-E2 recipe: secondary eclipses,
  odd/even differences) on the same stars. Pass: the fraction called "planet candidate" or "needs follow-up" masked ≤
  unmasked + 0.02 (drop ≤ 8 of 200, as B-E2).
- Report also, diagnostic only: on M1, how often the vetting period agrees with the injected one, masked vs unmasked.
- Rules written and locked before the run, as always.

## 4. Separate idea, not part of this design
A transit cannot last longer than the star allows: T14 ≤ (P/π)·asin[(1 + k)/(a/R*)], with a/R* from P and the star's
mass and radius. A "duration too long for this star" check has a clear physics reason and using the search's box width, would have stopped 5
of the 6 sibling flags (the sixth is a known binary's harmonic; see DEVLOG 2026-12-23). It would be a new check and would need its own design, injection test and lock; it is only
noted here.

## 5. Time estimate
- Build and dev-test the masked mode: about 3 h.
- M1 + M2 (about 1,000 vettings, plus the 800 unmasked repeats): at the 1c re-test's speed (about 100–130 vettings an
  hour with 3 workers, slower on long light curves), **about 12–18 h**.
- Re-vetting the 18 + 42 search signals with the masked mode, if M1 and M2 pass: under 1 h.
- Total: about one day of computer time, plus Julien's approval of the rules before the run.
