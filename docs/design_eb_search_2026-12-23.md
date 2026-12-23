# Eclipsing-binary search (paper 2) — DRAFT (2026-12-23)

Status: **draft only.** Not locked, not built, nothing run (Julien, 2026-12-23: "Don't run anything until I approve
the locked EB rules"). Frozen v2/v3 and every locked rule stay as they are. Each numbered rule below is a proposal
for Julien to approve, change or drop; the approved text is then locked and committed before any test result.

## 1. Targets
- **Stage A (no downloads).** Every star on the named, non-blind lists whose SPOC 2-min light curves are already on
  the SSD: hunt v2 targets, hunt v3B/v3C lists, sibling search set, sibling calibration set. Union of the lists:
  3,893 stars; 3,796 distinct stars have light-curve files on the SSD (some of those come from other caches and
  are not on the lists, so the run uses only listed stars that have files). No star from any blind list is
  searched or opened.
  **Built 2026-12-23 (setup, nothing searched):** scripts/eb_stageA_targets.py → data/eb_stageA_targets_2026-12-23.csv:
  3,347 listed stars with light curves on the SSD, 25,300 star-sectors (hunt A 2,381, B 3, C 272, sibling search
  727, sibling calibration 150). 0 of the 3,893 are in blind_v2 / the hunt dev-test list or the blind_v3 run table;
  15 are dev stars (not blind) and stay in. The SSD cleanup kept every light curve, so this list is unchanged by it.
- **Stage B (optional, after stage A and Julien's OK).** New 2-min stars in process-and-delete mode (§9).
- Known TOIs on the star are **not masked**: a TOI can itself be a binary. A detection at a TOI's period (or ½×, 2×)
  is reported as "at a known TOI" (§5), not as a new binary.

## 2. Detection
1. Same cleaning as the sibling search (SPOC 2-min, default quality mask, ~24 h flattening window), but the window
   is shortened only if needed by rule 2.4.
2. BLS (astropy) on 10-min bins, P = 0.2–27 d (27 d keeps ≥ 2 eclipses per typical 2-sector star; longer periods
   are single events and out of scope), durations 0.02–0.6 d scaled to P (q = D/P between 0.005 and 0.25), grid
   uniform in frequency with the sibling search's drift rule.
3. Significance: the sibling search's red-noise-aware S* with the tier thresholds already calibrated (normal 13.2,
   strict 30.1, tier 3 reported only as low confidence). Detections with depth ≥ 1% are kept regardless of tier
   (deep eclipses are not noise).
4. Long-duration eclipses: if the best duration is the longest in the grid, refit with a 3× flattening window; keep
   the result only if the depth agrees within 20% (otherwise the flattening ate the eclipse; flag "flattening-limited").
5. Iterate: mask the found eclipses (1.5 × D) and search again, up to 3 signals per star.
6. **Equal-depth binaries (twins).** BLS finds a twin at P/2. For every detection, also fold at 2P and measure the
   two eclipses separately (odd/even). Rule: the reported period is 2P if the odd/even depths differ at ≥ 3σ
   (red-noise errors as in M2) **or** the two eclipses differ in duration by ≥ 3σ **or** a secondary at phase ≠ 0.5
   appears at 2P. If none, the binary is reported as "twin or P/2 ambiguity: P or 2P" with both periods, and counted
   once.

## 3. What confirms a binary (classes)
For each detection at the adopted period P:
- primary depth δ1, duration D1, shape (trapezoid fit: total and flat-bottom duration; V-shape = flat part < 10% of D1);
- secondary search over all phases 0.05–0.95 (eccentric orbits allowed): depth δ2, phase φ2, duration D2, with the
  local-baseline + red-noise null already used for the v3 secondary (L5 caveat noted);
- depth ratio δ2/δ1; odd/even at P; eclipse duration vs the star.
Classes (checked in this order):
- **EB-2: two eclipses.** Secondary ≥ 3σ (red-noise null) and ≥ 2 primary + 2 secondary events with data.
- **EB-T: twin.** Rule 2.6's "twin or P/2" case with ≥ 4 events.
- **EB-1: one eclipse, binary by shape or size.** No secondary, but at least one of: depth ≥ 5% (too deep for a
  planet around a dwarf), V-shape with δ1 ≥ 1%, or odd/even ≥ 3σ.
- **EW-like: continuously varying (contact binary or pulsator/rotator).** Duty cycle ≥ 0.4 (no flat out-of-eclipse
  part). Reported separately, never counted as a new binary in the headline (§4).
- Everything else: "eclipse-like, not confirmed" (reported, not counted).

## 4. Not flagging stellar variability as binaries (the sibling search lesson)
The sibling search's signals piled up at the short-period floor and at the longest box: smooth variability fools
BLS. Rules:
1. **Shape test.** At the adopted P, fit (a) a trapezoid eclipse model and (b) a sinusoid + 2 harmonics. A binary
   class needs ΔBIC(trapezoid − sinusoid) ≤ −10 (eclipse clearly better), except EW-like, which by definition is
   sinusoid-like and is reported only in its own class.
2. **EW-like needs one of:** unequal minima at ≥ 3σ at 2P, or minima clearly narrower than maxima (the light curve's
   second harmonic in phase with the minima, measured, ≥ 3σ). Otherwise "variable, not a binary".
3. **Edge pile-up stop.** If more than 25% of detections in the test (§6) or in the first 500 stars of the run sit at
   the shortest period bin or the longest duration bin, the run pauses and reports (no automatic change).
4. **Duration bound.** For EB-1 only (the class most like a planet), the eclipse must not be longer than a central
   eclipse of two stars of the TIC mass around each other allows (M_total = M* + 1 M_sun cap) by more than 30%;
   longer → "variable, not a binary".

## 5. Known binaries and what counts as "new"
Cross-match every EB-2/EB-T/EB-1/EW-like detection against, all snapshots dated and saved:
- TESS EB catalogue (Prša et al. 2022, VizieR J/ApJS/258/16): TIC match;
- Gaia DR3 eclipsing binaries (vari_eclipsing_binary, I/358/veb): Gaia source within 21″ (1 TESS pixel);
- VSX: any eclipsing type (E, EA, EB, EW, ELL and sub-types) within 21″;
- ExoFOP TOIs and CTOIs on the same TIC (any disposition);
- for all four, a **period match** means within 0.5% of P, P/2, 2P, P/3 or 3P (harmonics: the sibling search's
  binary was found at P_EB/3).
Categories:
- **Known binary, recovered**: catalogue entry on the target with a period match.
- **Known binary, new period info**: catalogue entry on the target, no period (VSX) or a different period.
- **Neighbour's binary**: catalogue binary within 2′ (not on the target) with a period match → contamination, not new.
- **At a known TOI**: period match to a TOI/CTOI on the target.
- **New binary candidate**: none of the above **and** class EB-2, EB-T or EB-1 **and** the pixel check (frozen v3
  difference image, 2 sectors) does not put the dimming off target ("off target" → "neighbour, new"; "cannot run"
  → "new, source not checked").

## 6. Test before the run (rules locked first)
Stars for the test are **not** in the run's target list.
- **T1, recovery of catalogue binaries.** 200 TESS-EB-catalogue binaries with SPOC 2-min data, chosen at random with
  a fixed seed, stratified by morphology (100 detached, morph < 0.5; 100 others), P 0.2–27 d. Run blind (the
  catalogue period is used only for scoring). Recovered = adopted P within 0.5% of P_cat (or ½×/2× when the twin
  rule says "P or 2P"). **Pass bar:** detached ≥ 90% recovered and classed EB-2/EB-T/EB-1; all 200 ≥ 80% (EW-like
  counts as recovered for morph ≥ 0.7).
- **T2, false alarms on variable stars.** 200 VSX/Gaia non-eclipsing variables (rotators, δ Sct/γ Dor, RR Lyrae),
  random with a fixed seed, no eclipsing type within 2′. **Pass bar:** ≤ 2% classed EB-2/EB-T/EB-1 (EW-like
  reported separately, ≤ 10%).
- **T3, false alarms on noise.** Every stage-A star's light curve flipped (flux → 2 − flux): any binary class
  found in a flipped light curve is a false alarm. **Pass bar:** ≤ 1% of stars. (No downloads; run after T1/T2.)
- Fail → the run does not start; diagnostics and a new proposal, as for the sibling rules.

## 7. What is reported per binary (private/ until checked; counts only in commits)
TIC; class; P, t0 and errors; δ1, δ2, φ2 (and e·cosω estimate), D1, D2, shape; δ2/δ1; odd/even z; ΔBIC shape test;
catalogue matches with periods and separations; pixel check result; tier and S*; number of eclipses with data;
plots (folded at P and 2P, phase curve). Public: counts by class and category only, and the completeness of T1.
New binary candidates go to the expert check first; nothing to ExoFOP or VSX before that and Julien's OK.

## 8. Time estimates
| step | time |
|---|---|
| Julien reviews and approves the rules; lock | his call |
| Build (detection, twin rule, classes, shape test, cross-match, report) + dev test on dev stars | ~1 day |
| T1 + T2 downloads (400 stars × ~65 s, one stream) | ~7–8 h |
| T1 + T2 + T3 runs | ~4–6 h |
| Stage A run (3,796 stars, no downloads, 3 workers) | ~6–10 h |
| Catalogue snapshots + cross-match + pixel checks for new candidates | ~2–4 h |
| Stage B (new stars, §9) | whatever time is left before Jan 3 |

## 9. Stage B capacity (measured 2026-12-23)
- SSD free: 579 GB of 1,000 GB after the 2026-12-23 cleanup (was 339 GB; earlier "317" was GiB). Mac: ~32 GB free (floor 9 GB). Process-and-delete keeps only the current stars'
  files, so space does not limit stage B.
- SSD lines (Julien 2026-12-23): copying stops below 100 GB free; pixel files are not kept below 115 GB free.
  The 2026-12-23 cleanup deleted the finished hunt pixel files (light curves all kept; re-download manifest in
  results/ssd_cleanup_2026-12-23/). Stage A reads light curves only. The pixel check (§6) for a new-binary
  candidate whose pixel file was deleted re-downloads that one file (~25 s each) and checks its md5 against
  the manifest; a mismatch (MAST reprocessed it) is recorded, not hidden.
- Download speed, measured from the 2026-11-30 download log (463 stars): ~8 s per light-curve file plus ~33 s per
  star → about 55 stars/h for a typical 3–4-sector star, one download stream. Searching is faster than downloading
  (the sibling search did 731 stars in about 3 h on 3 workers, vetting included), so stage B is download-bound.
  More streams were not measured; MAST may throttle.
- MAST holds about 1.86 million SPOC 2-min star-sectors; at 3–4 sectors per star that is roughly 450,000–600,000
  distinct stars (estimate), of which ~3,800 are on the SSD.
- Before Jan 3 (if the rules are approved by Dec 24–25): build ~1 day, tests ~1 day, stage A ~half a day → stage B
  from about Dec 27 to Jan 3, ~150 h. At 55 stars/h minus ~15% pauses: **about 6,000–8,000 new stars** (one
  stream). Two or three streams could reach ~12,000–20,000 if MAST allows; that would need a short measured test.
