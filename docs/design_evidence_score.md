# Evidence score: design (written 2026-12-02, before any fit)

Julien 2026-12-02: "start writing the evidence-score design and code (no heavy simulations yet), so it's ready to run
once odd/even finishes." Background: docs/design_evidence_score_notes.md (Note 1: "2+ flags" double-counts
correlated flags). DEVLOG 2026-11-30: adopted only if it beats the baseline on simulation and dev stars.

**Baseline** = (e) version 3 (`scripts/v3_verdict.verdict`, DEFAULT_VERSION 3), unchanged.

## 1. What changes and what doesn't
- **Unchanged:** "likely false positive" (any v3 check FAIL), and these follow-up reasons: tier/SNR below the
  candidate level, secondary or odd/even could not run, Gaia brown-dwarf orbit.
- **Replaced:** only the rule "≥ 2 flags → needs follow-up". 85% of simulated planets in follow-up have it as a
  reason, 63% as their only reason (results/followup_reasons_2026-12-01.md).
- So the score can only move stars between "needs follow-up" and "planet candidate". It can never create or
  remove a "likely false positive".

## 2. Look-only fact from the training simulation that shaped the design
Training data: results/verdict_v3_sim_2026-11-30.csv (seeds 180M+; already looked at on 2026-12-01). Within SNR
bins, among stars that are not "likely FP":

| group | SNR | P(pixel flag) | P(density flag) | P(both) | P(pixel)·P(density) |
|---|---|---|---|---|---|
| planets | 25–75 | 0.95 | 0.74 | 0.72 | 0.71 |
| planets | 75–250 | 0.78 | 0.06 | 0.05 | 0.05 |
| false positives | < 25 | 0.86 | 0.93 | 0.82 | 0.80 |
| false positives | 25–75 | 0.90 | 0.74 | 0.68 | 0.66 |
| false positives | 75–250 | 0.91 | 0.20 | 0.16 | 0.18 |

Within an SNR bin, P(both) ≈ P(pixel) · P(density). **So the two flags are correlated through SNR, and nearly
independent once SNR is fixed.** That is what Note 1 suspected. A second point: at low SNR, planets carry these
flags as often as false positives, or more often. A flag there is weak evidence of anything.

## 2b. Design principle: correlated flags must not double-count (Julien 2026-12-01; Note 1)
"Transit density too uncertain" and "pixel check could not run / WEAK" mostly report one fact: the signal is faint.
The baseline counts them as two flags, so one fact sends a planet to follow-up. The score avoids this in two ways.
- **Each flag's weight is measured within an SNR bin.** A flag only counts as far as it separates planets from false
  positives *at the same signal strength*. Faintness itself is counted once, by the baseline's tier/SNR rules, never
  by the flags.
- **Items are summed only where they are independent given SNR.** §2 shows this holds for pixel × density on training
  stars. `python scripts/evidence_score.py correlations` reprints that table. If a future check is correlated with
  another even at fixed SNR, the pair must be modelled jointly (one item with combined states), not summed.
A test (tests/test_evidence_score.py) checks the case behind the lesson: if both flags are equally common among
planets and false positives at that SNR, having both gives S = 0, and the star is not sent to follow-up by them.

## 3. The score
For a star that has no strong failure:

  S = Σ over simulated evidence items  ln [ P(state | planet, SNR bin) / P(state | false positive, SNR bin) ]

- **Evidence items and states** (all read from the existing check results; no new check):
  - pixel check: PASS / WEAK / CANNOT_RUN;
  - density: PASS / WEAK (FAIL is strong; any other state carries no evidence);
  - odd/even band: |z| < 3 / 3 ≤ |z| < 4.47 (only when odd/even PASSes).
- **SNR bins (fixed now):** < 25, 25–75, 75–250, ≥ 250 (v2-style detection SNR, the `snr` column).
- **Items are treated as independent given the SNR bin.** This is justified by the table above. The joint pixel ×
  density state is also computed on training stars and reported, as a check.
- **Probabilities** are counted on training stars that are not likely FP:
  - planets = class "planet";
  - false positives = every other class, as simulated (1,000 drawn per class).
  - Add 0.5 to every state count (smoothing).
  - A bin with fewer than 30 stars in either group gives 0 for every item (no evidence).
  - A state never seen in training (e.g. density CANNOT_RUN) gives 0.
- **Signal strength itself is not in S.** The SNR/tier follow-up rules already handle it, and the simulated SNR mix of
  false positives is set by the simulation's draws, not by the sky.

## 4. Flags the simulation can't measure
RUWE, Gaia orbit (non-brown-dwarf), TIC/Gaia radius, size uncertain, v2 grazing/neighbour WEAK and v2 centroid are
not simulated (verdict_v3_sim header), so they get no likelihood ratio. Let n_u = the number of these flags. They
keep a baseline-like count rule.

## 5. Decision for a star with no strong failure and no other follow-up reason
"needs follow-up" if **S < S_cut**, or **n_u ≥ 2**, or **n_u ≥ 1 and S < 0**. Otherwise "planet candidate".
- S < 0 means the simulated flags favour a false positive. So "1 unmeasured flag + net-FP simulated evidence"
  plays the role of "2 flags".
- **S_cut** is chosen on the training stars. It is the value that gives the most planets as candidate, subject to
  false positives passed as candidate ≤ the baseline's count on the same training stars. Candidate cuts are the
  distinct S values. Ties go to the higher (stricter) cut.
- The fitted table and S_cut are saved to `results/evidence_score_fit_2026-12-02.json` and committed before any test.

## 6. Test: FINAL rules (approved by Julien 2026-12-03; committed before any test run)
Julien 2026-12-03: "Approved, with two additions ... Commit §6 as final before any test run. Run the test once, after
odd/even finishes. Nothing changes after seeing results."
- **Variant under test: B** (flags + one SNR term, §8). Fit file `results/evidence_score_fit_B_2026-12-02.json`,
  md5 `24f1a429e29ecc2369b413523d577279` (committed in 0cb53a4). Variant A is not tested.
- **Run once**, after the odd/even re-validation finishes.
- **Test simulation:** `sims/verdict_v3_sim.py`, same star model and counts (7,000 stars), with NEW seeds
  250,000,000+. Estimated about 6–7 h on 7 workers (training run: 45 CPU-hours). Run only after odd/even finishes.
  - **T1.** Planets as candidate: score > baseline on the same stars, McNemar exact one-sided p < 0.05.
  - **T2.** False positives passed as candidate: score count ≤ baseline count (same stars).
  - **T3.** Planets → likely FP: identical (true by construction; checked).
- **Dev stars:** `results/allsectors_dev_rerun_2026-12-02/verdicts.csv` (scorecard with the new limits; md5
  `6e3bb87da6e314478f1658bd3c46a373`, committed in 33b8029):
  - **D1.** Planets as candidate: score > baseline (strictly more).
  - **D2.** False positives passed as candidate: score ≤ baseline.
- **Adopt only if T1–T3 and D1–D2 all PASS.** Nothing is changed after seeing results; a failed rule is recorded as
  is.
- Caveat: the baseline's version 3 design used the dev diagnostics, so dev is not an independent test of either
  method. The score itself is fitted on simulation only.

## 7. Code
- `scripts/evidence_score.py`: records (built from the stored result strings, so the same code reads the simulation
  CSV and the dev verdicts.csv), fit, score, decision, cut choice, and the T/D comparisons. Check: rebuilding the
  baseline from records reproduces all 6,984 training-star classes (0 mismatches).
- `tests/test_evidence_score.py`: synthetic tests.
- The baseline code is not modified.

## 8. Training fit results (2026-12-02 evening; training stars only — NOT a test)
Fitted on results/verdict_v3_sim_2026-11-30.csv (6,984 stars without errors). These numbers are in-sample and
optimistic. The test simulation (new seeds) and dev stars decide adoption.

| | planets as candidate | FPs passed as candidate | planets → likely FP |
|---|---|---|---|
| baseline (version 3) | 1,210 / 2,000 | 187 / 4,984 | 28 |
| **A** flags only (§3 as written) | 825 | 47 | 28 |
| **B** flags + one SNR term | 1,249 | 160 | 28 |

- **A fails on its own training data.** Its best cut, under the "no more FPs as candidate" limit, keeps fewer planets
  than the baseline. The reason: at low SNR, false positives whose pixel check could not run and whose density is
  uncertain look just like planets. Once faintness is removed from the flags, nothing separates them, so the cut has
  to be strict for everyone. The baseline's "2 flags" rule was also acting as a faintness gate, and faintness is real
  evidence in this population.
- **B** adds ln P(SNR bin | planet) / P(SNR bin | FP) once (`fit_table(..., snr_term=True)`). This counts faintness
  exactly once, which is what the lesson asks for, instead of zero times (A) or once per flag (baseline). Training
  SNR terms: < 25: −1.49; 25–75: −0.02; 75–250: +1.19; ≥ 250: +2.76. Cut −0.018. On training: +39 planets as
  candidate (McNemar 104 vs 65 discordant), 27 fewer FPs as candidate.
- **Caveat for B:** the SNR term depends on the simulation's SNR mix of false positives, which is set by the
  simulation's draws, not by the sky. The dev check (D1, D2) is where that would show.
- Fits: results/evidence_score_fit_2026-12-02.json (A), results/evidence_score_fit_B_2026-12-02.json (B).
- **Decided 2026-12-03:** test B under the final §6 rules.
