# Two dev planets newly failed by density at 16 sectors — look-only (2026-12-03)
Nothing changed. Published values: NASA Exoplanet Archive (pscomppars/ps, queried 2026-12-03 by TIC ID).
The density rule (gaia_v3.density_status) compares the transit density with the catalogue density
3g/(4πGR) from the light-curve header (TIC) logg and radius, and FAILs if the ratio is outside 0.5–2 at > 3σ.

| planet | TIC catalogue ρ* | published ρ* | transit fit (8–11 sectors) | fit/TIC | fit/published |
|---|---|---|---|---|---|
| TOI-2416 b (TIC 237922465) | 0.53 g/cm³ (logg 4.15, R 1.39) | 0.84 (logg 4.30, R 1.24) | 1.46 ± 0.05 | 2.78 | 1.75 |
| TOI-4329 b (TIC 256722647) | 0.066 (logg 3.55, R 2.74) | 0.177 (logg 3.90, R 2.31) | 0.161 ± 0.022 | 2.44 | 0.91 |

- **TOI-4329 b: catalogue error alone.** The TIC density is 2.7× lower than the published one; the transit fit agrees
  with the published value (0.91). Published e = 0.07 ± 0.08 (Grunblatt et al. 2022): no eccentricity effect.
- **TOI-2416 b: catalogue error and eccentricity together.** TIC density is 1.6× lower than published. Published
  e = 0.32 ± 0.02, ω = 30° ± 5° (Eberhardt et al. 2023). A circular fit of an eccentric orbit over-estimates the
  density by ((1 + e sin ω)/√(1 − e²))³ = 1.84 → expected circular-fit density 0.84 × 1.84 = 1.53, observed 1.46.
  The two together (1.59 × 1.84 = 2.9) explain the 2.8×. DEVLOG (Claret-prior entry) also found a b–a/R★
  degeneracy for this planet; the stored output has no b, so its part this time is not known.
- Against the published densities both would PASS (1.75 and 0.91 are inside 0.5–2).
- Why now: with 2 sectors the fit's uncertainty hid the mismatch; with 8–11 it is small (3–4%), so the fixed 30%
  catalogue uncertainty in the rule becomes the only cushion, and TIC logg errors larger than that show.
