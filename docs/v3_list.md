# v3 list (living document; v2 is frozen — see VETTING_RULES.md)

Each item needs a physics or simulation justification and is developed on dev data only
(blind_v2 is v3 dev data since 2026-11-28, Julien D1; the v3 blind test is blind_v3, locked 3fea7cb).
v3 never changes paper 1's numbers.

From VETTING_RULES.md v2 (frozen list):
- Difference-image centroid. Go/no-go done 2026-11-26 (dev data): PARTIAL GO, positions accurate
  (100% of 79 known planets within 0.5 px), formal errors too small → use the empirical floor
  0.19 px (≈ 4″). PAPER_NOTES M9.
- Detrending for spotted / fast-rotating stars.
- Multi-sector search (stricter threshold from the simulated noise false-alarm rate).
- Degeneracy-aware size check (b–Rp/Rs; Kepler-74 b, TOI-1408 b).
- Per-transit depth.

Added 2026-11-26 (Julien):
- Secondary-eclipse check robust to phase curves and stellar variability: local baseline +
  red-noise null (report cards: 9 of 13 v2 secondary flags not robust; PAPER_NOTES L5).
- Variability near the orbital period (P, P/2) flagged explicitly.
- Nearby eclipsing binaries: catalogue cross-match (VSX, Gaia DR3 EBs, TESS EB catalogue) plus
  the period/epoch timing test.
- Density check: (1) report explicitly when it can't run (missing catalogue values) with a status
  of its own (v2 leaves the status blank and writes "no catalog data" in the detail; 388 of 2,397
  tested hunt targets, 16%), and (2) fall back to Gaia DR3 (GSP-Phot / FLAME radius and mass) or
  TIC radius/mass where available. Also: use a b-profile rather than covariance errors when b is
  unconstrained (the 4 strong candidates had density errors of 100–1,000%).

Added 2026-11-27 (Julien):
- Detection SNR red-noise aware: Pont et al. (2006) time-averaging (noise measured in
  transit-length bins), validated on the threshold simulation; then measure the real red-noise
  level on dev-set light curves (never blind_v2) and rerun the threshold simulation at that level.
  Julien chooses the false-alarm rate from those results. (PAPER_NOTES L6.)
  Outcome 2026-11-27: the red-noise-aware SNR FAILED validation, not adopted (PAPER2_NOTES R1).
  Julien: provisional multi-sector threshold at FAR 1% (SNR ≈ 9.1–9.2, typical level); target
  0.25% after a 10,000-star-per-setup run (sims/large_noise_threshold_sim.py); noisiest stars by a
  two-tier threshold on each star's measured beta (docs/design_two_tier_threshold.md, design only).

Added 2026-11-30 (Julien), for a later version — NOT to be built now:
- Pulsation filter for WASP-33 and KELT-9: after removing the phase curve, their leftover noise is dominated by
  stellar pulsation/variability (WASP-33: cycles at 1.2 h and 2.4 h, ~600–800 ppm; KELT-9: 7.6 h, ~120 ppm;
  look-only analysis 2026-11-30). Subtracting the strongest periodic signals before measuring beta_2h might move
  them out of tier 3 (KELT-9 2.65 → 1.46 when 3 signals are removed). Would be a new check: needs its own
  simulation (must not hide real red noise or transit-like signals) with rules committed first.

Added 2026-12-03 (Julien) — IN v3, time-boxed to one week (by 2026-12-10, or v3 freezes without them):
- **Stellar density from Gaia / published values instead of TIC.** Replace the TIC (light-curve header) stellar
  radius/density with Gaia DR3 FLAME, or published values where available, with honest errors. Why: in the dev
  scorecard with 16 density sectors, TOI-4329 b's TIC density is 2.7× too low (published 0.177 vs TIC 0.066 g/cm³;
  transit fit 0.161), and TOI-2416 b's 1.6× too low. Both planets are wrongly failed
  (results/density_lookups_2026-12-03/NOTE.md).
- **Density check allows for eccentric orbits.** A circular fit of an eccentric orbit over-estimates the density by
  ((1 + e sin ω)/√(1 − e²))³ (TOI-2416 b: e = 0.32, ω = 30° → 1.84×).
- **Process:** design first; rules committed before any run; re-validate the density and size checks on simulations;
  then re-run the dev scorecard. **Stop rule:** adopted only if planets wrongly failed don't rise and the scorecard
  improves. Design: docs/design_density_v3b.md.
