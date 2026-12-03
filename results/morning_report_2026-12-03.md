# Morning report — 2026-12-03 (written 06:10)

## Decisions for you
1. **Evidence score:** test variant B? (recommended; details in docs/design_evidence_score.md §8)
2. **Test rules:** approve the proposed T1–T3 / D1–D2 rules (design doc §6)? Nothing is tested until you say yes.
3. **Odd/even each night:** do you want to say "go" each evening, or should I resume it on my own when you're back?
4. **Push:** 5 local commits (list below). Push them?

## 1. Dev scorecard with the new limits (done last night, 20:27)
Limits: detection 16, pixel 2, secondary 4, density 16, odd/even 2. 445/445 stars re-ran ok, read-only from the drive.
No rules changed. Full table: results/allsectors_dev_rerun_2026-12-02/SUMMARY.md.

| | v2 | old baseline | last night | new |
|---|---|---|---|---|
| planets called fake | 7.8% | 2.6% | 2.6% | **3.5%** (8/230) |
| fakes caught | 52.8% | 56.9% | 56.9% | 56.4% |
| fakes passed as candidate | 47.2% | 14.2% | 14.2% | 14.2% |
| planets as candidate | 92.2% | 80.0% | 81.7% | **82.6%** |
| reliability | 67.3% | 85.6% | 85.8% | **86.0%** |
| needs follow-up | — | 23.0% | 22.1% | 21.4% |

**Look only (no change made):** the 2 extra "planets called fake" are both dev planets whose density check went
PASS → FAIL with 8–11 sectors. In both, the transit gives a star density about 2.5–3 times higher than the
catalogue (header logg/radius) says. With 2 sectors the uncertainty was big enough to hide that; with 8–11 sectors it
is small, so the mismatch shows. Possible causes: an eccentric orbit (transit near the closest point makes the transit
look shorter, which reads as a denser star), or a wrong catalogue logg. Worth an open-question line in the paper-2 notes
next to Q1, if you agree.

My miss: the light-curve run finished at 16:47, but I only built the scorecard and moved odd/even to 7 workers at
20:27. Recorded in DEVLOG.

## 2. Odd/even re-validation
- 7,924 / 21,000 done at 05:50 (38%). Will pause at 06:40 at a clean checkpoint (~8,300).
- Speed: ~510 stars/hour. 7 workers are no faster than 3: the Mac has 4 fast and 4 slow cores, so extra workers sit on
  slow cores. No effect on results.
- About **25 hours** left after this morning → likely done Saturday if it runs tonight, Friday night and the weekend.

## 3. Evidence score
Design, code and 8 tests done (all passing). Training fits: variant A (flags only) loses to the baseline even on its
own training data; variant B (flags + one SNR term) keeps 39 more planets and passes 27 fewer fakes, in-sample only.
No heavy simulation was run. The test sim (~6–7 h) waits for odd/even and your OK.

## 4. Housekeeping
- Drive: no USB events since 2026-12-01; read only, nothing written. Mac did not sleep. 44 GB disk free.
- data/blind_v3* not touched.
- Local commits (not pushed): 2652fc4, 5c2e2cc, a9a2732, 0cb53a4, 33b8029 (+ this report).
- 06:40: everything pauses; SAFE_TO_CLOSE.txt appears in the repo folder when it's safe to close the lid and unplug
  the drive.
