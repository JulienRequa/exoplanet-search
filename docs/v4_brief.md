# v4 brief — goals, problems and evidence (Julien, 2026-12-20)

Status: **brief only. No v4 work starts until the sibling search is done** (Julien, 2026-12-20). This lists the
problems, the evidence and the goals. Solutions come later in design docs, each with a physics or simulation reason,
locked before it is tested. Frozen v2 and frozen v3 stay frozen; v4 is a new, separately tested version.

## 1. Refit period fix
- **Problem.** The refit drifts from the search period (L8, docs/PAPER_NOTES.md). The pixel check uses the 2-sector
  fit's timing.
- **Evidence.** L8; phase-1b B3 stage-1 drops (the fits were offset from the catalogue by days); the phase-1c
  self-consistency guard (design_sibling_B3b_2026-12-20.md).
- **Goal.** Every check uses a fit that lines up with itself across its sectors, without letting binaries escape.
  Offset-but-consistent fits (e.g. a fit on the other eclipse) are evidence, not errors.

## 2. Density redesign
- **Problem.** The density check wrongly fails 7–9% of simulated planets (20–25% of eccentric ones). Its shortcut
  error bar is too small. 13 of 125 frozen density results did not reproduce when redone (phase 1b).
- **Evidence.** L7 (docs/PAPER_NOTES.md); sims/density_v3b_sim.py; design_sibling_density_profile_2026-12-19.md;
  the phase-1b B-E2 reproduction check (dens 112/125, DEVLOG 2026-12-20); the S3 diagnostic
  (results/sibling_injtest/S3_DIAGNOSTIC.md).
- **Goal.** A proper error bar, handling of eccentric orbits, and still catching binaries.

## 3. Gaia stellar data
- **Goal.** Use Gaia DR3 FLAME (mass, radius), RUWE and the non-single-star (NSS) solutions in the density and size
  checks.

## 4. Pixel check
- **Problem.** It is stuck at 2 sectors (F.N_PIX = 2).
- **Goal.** Fix its timing first (goal 1). Use more sectors only with a physics reason.

## 5. Realistic simulated stars
- **Goal.** Add starspots, flares and pulsations to the simulations used to test the checks.

## 6. Testing
- **Lock a new v4 blind sample before any v4 code.**
- **A new honest binary test set.** The fresh false-positive pool is used up by phase-1c B-E2. To propose: a
  published TESS eclipsing-binary catalogue, or false positives added to the TOI list after a fixed date.
- **Success bars.** Beat v3's blind numbers: fakes passed 15.2%, reliability 85.7%, planets called fake 9.2%. Pass
  S3 (the sibling-search vetting-loss rule).

## 7. After v4 passes its blind test
- Re-vet the sibling search's "density-only, re-vet with v4" list (private/; defined in DEVLOG 2026-12-20).
