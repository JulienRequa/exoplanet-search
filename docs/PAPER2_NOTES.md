# Paper 2 notes (sibling search with v3) — living document

Results and decisions that belong to paper 2 (v3, multi-sector / sibling search). Paper 1 (frozen
v2) notes are in docs/PAPER_NOTES.md; nothing here changes paper 1's numbers.

## R1. A red-noise-aware detection SNR (time-averaging beta) failed its pre-registered validation (2026-11-27)

**What was tried.** v3 candidate scripts/rednoise_snr.py: the time-averaging method (Pont, Zucker &
Queloz 2006; as implemented by Winn et al. 2008). Out-of-transit residuals (> 1 × T14 from
mid-transit) are binned at 0.75, 1.0 and 1.25 × T14; beta = measured bin scatter ÷ white-noise
expectation, median over the three bin lengths, never below 1. SNR_red = SNR_white / beta.

**Rules (committed before the run; sims/rednoise_snr_sim.py header).** On the 5,000 stars of the
multi-sector threshold simulation (2 and 4 sectors, white vs white + red noise, AR(1) τ 1 h,
amplitude 50% of white):
- V1, no penalty on white noise: median beta ≤ 1.10 and faint-planet recovery at the FAR-1%
  threshold within 3 percentage points of the white-noise SNR's.
- V2, threshold no longer depends on the noise colour: FAR-1% threshold with red noise within 25%
  of the white-noise one.
- V3, transfer: the white-noise FAR-1% threshold gives ≤ 3% false alarms on red-noise stars.
- PASS = all three; if FAIL, not adopted, and any change is a new committed version on new seeds.

**Verdict: FAIL** (sims/rednoise_snr_validation_results_2026-11-27.md). The white-noise SNR in this
run reproduced the earlier simulation exactly (5,000 stars, max difference 0).

| | 2 sectors | 4 sectors |
|---|---|---|
| V1: median beta on white noise; recovery change | 1.00; +0 pp → pass | 1.00; +0 pp → pass |
| V2: FAR-1% threshold white vs red (white-noise SNR was 8.4 vs 28.6, +240%) | 8.38 vs 15.30 (+83%) → FAIL | 8.15 vs 14.58 (+79%) → FAIL |
| V3: false alarms on red stars at the white threshold | 30.4% → FAIL | 36.9% → FAIL |

**What it fixed.** It removed about two-thirds of the red/white threshold gap (+240% → about +80%)
at no cost on white noise. At the measured pessimistic level (alpha 0.292) the FAR-1% threshold
fell from 16.3 / 17.2 to 11.6 / 11.3, but faint-planet recovery was not better (51% / 70% vs
60% / 74%), because beta also deflates the planets' SNR.

**Likely causes (not tested).**
1. The search keeps the deepest dip over many trial phases and periods (look-elsewhere effect).
   Red noise fattens the tail of that maximum more than it raises the typical bin scatter that
   beta measures, so a correction from average bins under-corrects the tail that sets a
   false-alarm threshold.
2. The estimator reads low on white noise: before the floor at 1, simulated white noise gives
   beta ≈ 0.90 at 2 h bins (sim calibration, results/rednoise_dev_2026-11-27/), so weak red
   noise is partly hidden under the floor. At the measured typical level (alpha 0.091) beta is
   1.00 on noise stars, yet the FAR-1% threshold still rises from 8.4 to 9.2.

**Consequence.** Not adopted. v3 keeps the white-noise-style SNR with a threshold calibrated on
simulated noise at the measured red-noise level (Julien's decision 2026-11-27: provisional FAR
1%, target 0.25%, pending a 10,000-star-per-setup run, sims/large_noise_threshold_sim.py). The
noisiest stars are to be handled by a two-tier threshold (docs/design_two_tier_threshold.md).

**For the paper.** Report as a negative methods result: a standard red-noise correction from the
transit-fitting literature is not sufficient to calibrate a search threshold, because a search
statistic is a maximum over many trials. Evidence: scripts/rednoise_snr.py,
sims/rednoise_snr_sim.py, results/rednoise_snr_validation_2026-11-27.csv.

## Q1. OPEN QUESTION: why do the planets wrongly failed by pixel check version 3 show a steady ~0.5 px offset? (2026-12-02)
**Status.** Open. Look-only; no code, rule or result is changed by this note. Pixel version 3 failed and is not used
(DEVLOG 2026-12-02; the pixel check stays at version 2 with 2 sectors).

**What was seen.** In the version 3 simulation (sims/pixel_v3c_sim.py, rules 48c236f;
results/pixel_v3c_sim_2026-12-01.csv; sims/pixel_v3c_sim_results_2026-12-01.md), simulated planets *on the target*
were wrongly failed 1.7 / 3.2 / 4.0 / 5.3% of the time at 2 / 4 / 8 / 16 sectors (limit 1%). The failed planets have:
- a median combined offset of 0.44–0.55 px, well beyond the 0.19 px floor rather than just over it;
- a median combined offset error of about 0.09–0.10 px;
- only 2–3 sectors combined (median), even at 16 sectors;
- offsets consistent across sectors (the consistency test passed, p ≥ 0.001).

So the error is a large shift that repeats from sector to sector, not random per-sector scatter. Version 3 was built
to average out random scatter, and it can't remove a shift that repeats in every sector.

**Questions to answer (not yet looked at).**
1. Is the shift part of the simulated star (for example a bright neighbour or a PSF-model error that is the same in
   every sector), or does the measurement create it?
2. Why are only 2–3 sectors combined when 16 are available? Are the other sectors "not usable", and does that pick
   out the sectors where the shift is largest?
3. Does the same shift appear in version 2 (per-sector) results for the same kind of star? Version 2 at 2 sectors
   passed P1, while version 3 at 2 sectors failed (1.7%).
4. Does it show up in real dev stars (M9, results/diffimage_2026-11-26/)?

**For the paper.** Report as a negative methods result plus this open question: combining sectors does not help
when the dominant error repeats in every sector. Diagnosing it would be new work and needs Julien's approval.

## EB search: exact-period vs "P or 2P" matches in the catalogue-binary test (2026-12-25)
Report only; no rule changed. Same match rule as the scoring (within 0.5 % at the catalogue period, or at ½ / 2× only
when the search itself flagged "P or 2P").

| test | group | matched | exact period | "P or 2P" | of which from the period clean-up's Rule B |
|---|---|---|---|---|---|
| T1′ (round 2) | detached | 75/100 | 64 | 11 | – |
| T1′ (round 2) | all | 137/200 | 121 | 16 | – |
| T1″ (round 3) | detached | 77/100 | 71 | 6 | 0 |
| T1″ (round 3) | all | 132/200 | 125 | 7 | 0 |
| T1‴ (round 4) | detached | 81/100 | 76 | 5 | – |
| T1‴ (round 4) | all | 160/200 | 152 | 8 | – |

Called a binary at any period in T1″: detached 87/100, all 151/200. Round 3's period clean-up changed 19 correct
periods to ½× on real near-twin, circular, deep EB-2 pairs (depth ratio 0.60–0.85), though the simulation changed
0 of 519; it fixed 27. For the paper: a Δχ² harmonic test calibrated on simulated trapezoid eclipses is
over-confident on real high-signal eclipses, where the shape model's misfit dominates χ².

**Completeness to report (round 4, the configuration the search uses).** The test failed its pre-set bar: detached 81/100
against ≥ 90 %. All binaries, 160/200, met ≥ 80 %. Called a binary at any period: detached 89/100, all 179/200; the pre-set
fallback needed 90 detached and was missed by one star. 95 % Wilson intervals: detached 72–88 % at the right period and
81–94 % at any period; all 74–85 % and 84–93 %. The search was run anyway under a rule fixed before the results (design
§15.4). False calls: 2/200 known non-eclipsing variables, 8/1,200 flipped light curves. The most common period error is
2× the catalogue period (11 of 200), so listed periods may be a harmonic. Each round used new stars, so differences
between rounds are partly chance.

## EB search limitation: some planets are called binaries (2026-12-25)
The search looks for eclipses and does not try to separate planets from stars, so a planet can get a binary class.

| planets | called a binary (EB-2, EB-T or EB-1) before round 4 | after round 4 |
|---|---|---|
| simulated | 14/80 (17.5 %) | 14/80 (17.5 %) |
| dev confirmed/known planets (data/dev_v3.csv, the 97 of 100 with files) | 4/97 (4.1 %) | 4/97 (4.1 %) |

"Before" is round 3 with the period clean-up off. Round 4's fixes neither caused nor cured this. The simulated planets
are not a fair sample of real ones (0.6–2.1 R_Jup, 1–12 d orbits, many with a faint second eclipse), so 17.5 % is not an
expected rate for the real search. Source: results/eb_r4_build_2026-12-25/ (r4_sim.out, r4_dev.out).

**Rule for the paper and the lists (Julien 2026-12-25):** any binary call on a TOI or planet-candidate host goes to
manual review before it is called a false positive. The binary class alone is not evidence against a planet.

## EB search: catalogue labels corrected (2026-12-26)
Two faults in the first catalogue look-up. (1) VizieR outages returned error pages as normal replies, read as "no match". (2) Any VSX type
containing "E" counted as eclipsing, including pulsating and Be stars and EP (planet host). A separate step with rules fixed beforehand
(12 star catalogues, 21″ on target, 2′ nearby, periods within 0.5 % of P, ½, 2, ⅓ or 3×) rechecked every affected and every "new" signal.

| | stage A before → after | stage B before → after | batch 2 before → after (final, 39,978 stars) |
|---|---|---|---|
| new binary candidate | 3 → 0 | 24 → 9 | 107 → 74 |
| new, source not checked | 20 → 0 | 70 → 33 | 334 → 207 |
| known binary | 79 → 50 | 229 → 215 | 1,058 → 868 |
| known variable, not listed as eclipsing | 0 → 0 | 0 → 128 | 0 → 339 |
| TOI/CTOI or planet host, manual review | 288 → 341 | 0 → 3 | 0 → 4 |

**For the paper.** Use the "after" numbers. All 23 "new" signals of stage A are at TOI or CTOI hosts, so none is called a new binary before
manual review. "No match" means in these catalogues only; candidates are not confirmed. Chance rate of a binary match, measured by moving 200 known
binaries 10′: 1/200. Known binaries found again: 200/200 (120/200 without the TESS EB catalogue they were drawn from).
Batch 2 ended 2026-12-28 (all stars ok; 307 network failures all recovered on the re-run).

**Stage B and batch 2 differ, unexplained.** Unmatched signals (both "new" labels) per 10,000 stars: 42 in stage B, 70 in all of batch 2. A test fixed
beforehand on fresh batch 2 stars gave the gap again (p 0.0012 as written, 0.0056 with re-run stars placed by first try), but against the same stage B
stars, so a chance low in stage B is not ruled out. Quote both rates. Observing sectors do not explain it (results/eb_b_vs_b2_2026-12-27/COUNTS.md).

**Batch 3 decides how to read the gap (rule fixed 2026-12-28, before any batch 3 label was looked at).** Unmatched signals per 10,000 in batch 3,
against stage B (42) and batch 2 (70), Fisher p < 0.05 each. Possible outcomes:
- 63 or more, different from stage B and not from batch 2: stage B was probably a low draw.
- 49 or less, different from batch 2 and not from stage B: batch 2 is the odd one, and its extra signals need a reason before they are used.
- Anything else: unresolved; quote all three rates.
Full rule: results/eb_b_vs_b2_2026-12-27/COUNTS.md.

**Result (run once, 2026-12-31): unresolved.** Batch 3 has 268 of 44,394 = 60.4 per 10,000: different from stage B (p 0.027), not from batch 2 (p 0.079), but below the 63
fixed for "stage B was probably a low draw". Never recovered in batch 3: 0 of 909. The gap stays unexplained; report the three rates side by side, with no cause claimed.

**Failed stars in batch 3: retry rule (Julien, 2026-12-30, before the first pass ended and before the comparison test).** VizieR failed on 2026-12-30 from about 06:00.
Stars that failed only through network or catalogue look-up errors may be retried up to 5 times (before: once), only while the services answer. No detection rule or
threshold changed. Reason: only stars with a detection are looked up, so the unrecovered stars are mostly ones with detections and would bias the batch 3 test. The test
runs only after every recoverable star is done. Report the number never recovered next to the batch 3 rate. When this was decided, batch 3's daily class counts and one
provisional cross-check round had been seen; the comparison test had not been run.
