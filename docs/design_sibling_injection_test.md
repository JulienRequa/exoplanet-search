# Design: injection test for the sibling search (DRAFT for Julien's review, 2026-12-09 — nothing built or run)

Companion to docs/design_sibling_search.md (the search itself, 2026-11-24). That design says injection–recovery is
"required before trusting any detection". This document proposes exactly what the injection test does, which
stars it uses, and the pass/fail rules, so they can be committed **before** any sibling search runs. Everything
marked **[decide]** is a choice for Julien; the rest is a proposal he can change.

## 0. Julien's decisions (2026-12-09)

"150 calibration stars; false-alarm target 0.1%; pass-rule limits as proposed; search 0.5–10 days first, with
10–50 days as a separate later phase marked "vetting incomplete." Run a short timing pilot tonight (calibration stars
only), then lock the rules and show me the final version before any full run."

So: section 2 → 150 stars; section 3 → 0.1% per tier; section 5 → limits as in the table; section 6 → phase 1 is
0.5–10 d only (injections and the search), phase 2 (10–50 d) is a separate, later test whose signals are reported as
"new signal, vetting incomplete". The final, locked version of this document is written after the pilot.

## 1. Why the search needs its own test (it cannot reuse v3's numbers)

- **v3's detection thresholds don't transfer.** v3's SNR 11.6 / 25.5 (false-alarm rate 0.25%) were calibrated for a
  search *with a period hint*: BLS inside ±2% of the TOI's period. The sibling search has no hint: it scans
  0.5–50 d on all stitched sectors, so it tries far more periods and phases, and the largest noise peak gets larger
  (the look-elsewhere effect, the same reason the red-noise beta correction failed in PAPER2_NOTES R1). The
  threshold has to be measured again for this search.
- **v3's vetting was only blind-tested on deep signals.** The hunt cuts were depth > 2,000 ppm and period 0.5–10 d.
  Siblings are expected mostly at 200–2,000 ppm and some at 10–50 d. How often v3's checks wrongly reject a real
  shallow planet is unknown until it is measured.
- **Masking the known planet removes data.** Transits of a sibling that fall inside the known planet's masked
  windows are lost; near resonances this can lose most of them. The test has to measure this, not assume it.

What the test produces: (1) the detection threshold for the blind search, (2) a completeness map (fraction of real
planets found vs depth, period, number of sectors and noise tier), (3) the rate at which v3's vetting wrongly
rejects shallow injected planets, and (4) the paper's upper limits ("in these systems we exclude additional planets
deeper than X ppm with P < Y d at Z% completeness").

## 2. Stars: a calibration set and a search set, split before anything runs

Pool: the 881 stars of the sibling-pool download (docs/sibling_pool_definition.md) with ≥ 6 sectors of 2-min SPOC
light curves (light curves only, already downloaded). Blind_v2 and blind_v3 stars were already excluded.

- **Calibration set: 150 stars**, drawn at random from the 881 with a fixed seed, stratified by noise tier and by
  number of sectors (6–9, 10–19, ≥ 20) so every cell has stars. The list and its md5 are committed before any light
  curve is searched. Thresholds and every adjustable setting are tuned on these stars **only**.
- **Search set: the other ~730 stars.** No real search output from them is looked at until the rules (sections
  3–6) are frozen and committed. After the freeze, injections are also run on them, but only to *report*
  completeness, never to tune.
- **[decide]** 150 vs 200 calibration stars. More stars give a better threshold but fewer stars left to search.
- **[decide]** Whether multi-planet TOI hosts (2 or more TOIs on the star) go into the calibration set on purpose
  for test M (section 5). Proposal: yes, up to 30 of them, chosen by the same seeded draw.

## 3. Noise-only runs (false alarms → the threshold)

The question: how big an SNR does the search give on data with no planet in it? Real light curves can't be used
as they are, because they may contain a real sibling. The Kepler team's standard answer, used to measure the DR25
catalog's reliability (Thompson et al. 2018, ApJS 235, 38), is to search transformed copies of the real data that
keep the real noise but destroy any real periodic signal:

- **Inverted:** flux → 2 − flux (after the known planets are masked). Real dips become bumps, which the BLS dip
  search ignores. Red noise and systematics keep their character (flipped).
- **Sector-scrambled:** each sector keeps its own data, but its time stamps are shifted by a random whole number of
  days (seeded), so a real periodic signal no longer lines up from sector to sector. Single-sector junk survives,
  which is the point: it is the main source of false alarms.

Runs: each calibration star gives 1 inverted run + 20 scrambled runs (different seeds) = 21 noise-only runs,
**3,150 runs** in total. Each run goes through the identical search: cleaning, masking, stitching, BLS
0.5–50 d, the two-halves consistency test, and up to 3 iterations.

**Threshold rule (proposed):** separately per noise tier (normal / strict, v3's beta cuts 1.15 and 2.0), the
detection threshold is the lowest SNR at which at most **0.1% of noise-only runs** give a signal that passes SNR
plus the two-halves test. **[decide]** 0.1% vs v3's 0.25%. With ~730 search stars, 0.1% means about 0.7 false
alarms expected over the whole search, and 0.25% about 1.8. Tier-3 stars are searched but reported only as
low-confidence, as in v3.

**Validation:** fresh noise-only runs with new seeds (another 20 scrambles per calibration star, never used to set
the threshold) must give a false-alarm rate whose 95% Wilson upper bound is ≤ 2 × the target. Same idea as v3's
threshold validation.

## 4. Injections (completeness and vetting loss)

**Where:** into the real SPOC PDCSAP flux of each sector, *before* cleaning, as a multiplicative transit model
(batman, quadratic limb darkening from the Claret 2017 TESS table at the star's TIC Teff/logg, as pipeline.py's fit prior does; circular orbit). So the
cleaning, masking and stitching see the signal exactly as they would see a real planet.

**What is injected (one planet per run, so injections never interfere with each other):**

| parameter | distribution | why |
|---|---|---|
| period | log-uniform 0.5–50 d | the search range |
| depth | log-uniform 150–3,000 ppm (converted to Rp/Rs with the chosen b and limb darkening) | covers below the expected threshold up to the hunt's deep regime |
| impact parameter b | uniform 0–0.9 | grazing transits (b > 0.9) are excluded, as v3's grazing check would flag them |
| epoch | uniform within one period | random phase, so some transits land in gaps and in the known planet's masked windows |
| duration | from P, b and the star's TIC density | physically consistent shape, so the density check is tested fairly |

**How many:** the map has 10 depth bins × 6 period bins = 60 cells. ≥ 150 recovered-or-not trials per cell keeps
each completeness value within about ±4 percentage points, so **~9,000 injections** on the calibration set
(≈ 60 per star). After the freeze, the same number again on search-set stars, for reporting only.

**Counted as recovered** if the search returns a signal that passes the threshold and the two-halves test, with:
- period within 1% of the injected one (or at 2×, ½× or 3×, counted separately as "alias");
- mid-transit time within ½ × T14 of the injected one, at the middle of the data.
Any other signal found in an injected run is logged separately and counts toward neither recovery nor false alarms
(it can be a real sibling).

**Then vetting:** every recovered injection goes through the frozen v3 checks (not re-tuned). Its v3 class (planet
candidate / needs follow-up / likely false positive) and the check that failed are recorded. A real planet that
v3 calls "likely false positive" is a **vetting loss**.

## 5. Proposed pass/fail rules (all must pass before the search runs on the search set)

| rule | test | proposed limit |
|---|---|---|
| **S1 false alarms** | validation noise-only runs (section 3) | 95% upper bound of the false-alarm rate ≤ 2 × target, per tier |
| **S2 strong signals found** | injections with expected SNR ≥ 1.5 × threshold, ≥ 3 transits outside masks, P ≤ 20 d | recovered ≥ 90% |
| **S3 vetting loss** | recovered injections, all depths | called "likely false positive" ≤ 10% overall (blind_v3 measured 9/98 planets) and ≤ 15% in every depth bin below 2,000 ppm |
| **M masking** | multi-planet hosts: mask only the strongest known planet, search | the other known planet is recovered in ≥ 80% of hosts where its expected SNR is ≥ 1.5 × threshold |
| **L leakage** | all calibration stars, known planets masked, real data | a masked known planet (or its 2×/½× alias) is re-detected in ≤ 1% of stars |

If any rule fails, the search does not run. Any change after a failure is a new version, committed before it is
re-tested on new seeds (and, for S3, never by changing v3's frozen checks — a failure there is reported, and the
affected check is listed as a limitation or treated as advisory for shallow signals, which is Julien's decision).

**[decide]** each limit in the table. The numbers above are starting proposals: S2's 90% and S3's 10% follow from
the v3 blind test; M's 80% and L's 1% have no earlier measurement behind them yet.

## 6. Periods 10–50 d

v3's vetting was validated at 0.5–10 d only, and long periods have few transits per sector (often 1), so the
odd/even, secondary and density checks will often be CANNOT_RUN. Options **[decide]**:
- (a) search 0.5–50 d, but report 10–50 d signals as "new signal, vetting incomplete" unless S3 also passes
  separately for the 10–50 d injections; or
- (b) start with 0.5–10 d only (the validated range) and add 10–50 d as a second, separately tested step.
Proposal: (a). The completeness map is worth having at long periods even if few candidates come from there.

## 7. Cost (to be measured by a pilot before the rules are committed)

Unknown today: how long one blind 0.5–50 d search takes on a 10–20 sector stitched light curve with the fine period
grid (design_sibling_search.md, Δf ≈ duration / (3 · baseline²)). Every noise-only run and every injection is one
full search, so the test is ~3,150 + 3,150 + 9,000 ≈ **15,000 searches** before the search set is touched.
At 30 s each with 2 workers that is ~60 h of run time (about 5 weeknights); at 2 min each it is ~250 h. The pilot
(5 calibration stars, a handful of runs, timing only, no results looked at) sets the real number. If it is too
slow, the options are a coarser grid for injections only (risky: it must equal the real search) or fewer
injections per cell. Storage: light curves are already downloaded; outputs are small tables.

## 8. Order of work (nothing starts without Julien's go)

1. Julien reviews this draft and decides the **[decide]** items.
2. Build the search code (design_sibling_search.md) and the injection/noise-only wrappers; test on 2–3 dev stars.
3. Timing pilot on 5 calibration stars.
4. Commit: calibration/search split (md5), final rules and limits, seeds.
5. Noise-only runs → threshold; validation runs → S1.
6. Injections → S2, S3, M, L.
7. If all pass: freeze, then search the search set, then the post-freeze injections for reporting.

## 9. Privacy

As with the hunt: per-star results stay in private/ (gitignored); summaries show counts only. Any new signal stays
private, and is not posted to ExoFOP, until the expert check and Julien's approval.
