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

## 8. Lessons from the sibling search (added 2026-12-23)
Evidence for all four: DEVLOG 2026-12-23 (counts only; per-signal details in private/sibling_followup_2026-12-23/).

### 8a. "Transit too long for this star" duration check
- **Physics.** A planet's transit cannot last longer than a central transit across the star:
  T14 ≤ (P/π) · asin[(1 + k) / (a/R*)], with a/R* from Kepler's third law using the star's mass and radius
  (k = Rp/R*). If a/R* < 1 + k the orbit would be inside the star and no transit is possible. Errors on M* and R*
  must be carried (the bound scales as ρ*^(-1/3)), and eccentric orbits can lengthen a transit somewhat, so the
  check needs a tested margin, not a hard cut.
- **Evidence.** It would have caught 5 of the 6 sibling flags (search box 4.8 h vs a physical maximum of
  1.4–3.2 h; one orbit inside the star).
- **Goal.** A tested check with a margin that does not fail real (including eccentric) planets.

### 8b. Short-period stellar-variability filter
- **Evidence.** 50 of 60 sibling signals had P < 1 d, piled up just above the 0.5 d search floor; 38 of 60 used
  the longest box (0.2 d). For 3 of the 6 flags the vetting fit's SNR was 1.8–5.5 against 17–52 in the search.
  That is the signature of smooth variability (pulsation, rotation, ellipsoidal light), not a transit dip.
- **Goal.** A filter with a physics basis, e.g. compare a box/transit model with a sinusoid (plus harmonics) at
  the same period, and check the in-transit shape and the out-of-transit phase curve; tested on simulated
  pulsators/rotators (goal 5) and on injected planets so real short-period planets are not lost.

### 8c. B3b let a known eclipsing binary through on a real star
- One sibling flag is the host's own catalogued eclipsing binary, found at P_EB/3. Frozen v3 called it likely
  false positive on density alone; B3b set the density failure aside (its self-consistency guard failed) and
  moved it to needs follow-up. The 1c injection tests (B-E1, B-E2) did not catch this case: the period was a
  harmonic of the binary's, so odd/even and secondary checks at that period saw nothing.
- **Goal.** v4's density redesign must not let harmonics of a binary through; add catalogue EB cross-matching and
  harmonic checks (P × 2, × 3, × 1/2) to the test set.

### 8d. Scaling the planet search to new stars
- Search new stars for planets only after 8a and 8b are in place and tested.
