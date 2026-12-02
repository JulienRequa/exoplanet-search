# Morning report — 2026-12-02 (written 06:50)

## Decisions for Julien
1. **Odd/even re-validation is slow: about 2.5 days at full speed.** It takes about 31 s per star at 4 sectors and
   should take roughly 2× and 4× as long at 8 and 16. That makes about 60 h on 7 workers, so it would finish around Friday evening.
   Options: let it run (it is resumable, pauses with PAUSE_SIMS, and nothing else is queued), or stop it and keep
   odd/even at its validated 2 sectors. Rules and limits can't change either way.
2. **Should the dev scorecard use the new secondary (4 sectors) and density (16 sectors) limits?** Tonight's
   instructions covered only the pixel re-run, so I didn't do it. It would be a dev re-run of those two checks
   (read-only drive), then a new scorecard.

## 1. Pixel check version 3 (one attempt): FAILED → stays at version 2, 2 sectors
Rules: 48c236f, committed before any run. Results: `sims/pixel_v3c_sim_results_2026-12-01.md`. The simulation ran
23:47–06:23 on 7 workers. It took 6.5 h, not the 2–2.5 h I estimated, because 16-sector stars take about 9 s each.

| sectors | P1 planets wrongly FAIL (≤ 1%) | P2 NEBs caught (≥ 85%) | P3 right source (≥ 80%) |
|---|---|---|---|
| 2 | 1.70% **FAIL** | 99.5% PASS | 99.3% PASS |
| 4 | 3.20% **FAIL** | 99.2% PASS | 98.3% PASS |
| 8 | 4.00% **FAIL** | 97.2% PASS | 98.6% PASS |
| 16 | 5.30% **FAIL** | 90.9% PASS | 99.4% PASS |

- 1,000 planets + 1,000 NEBs per sector count. 8 of the 8,000 stars errored (the fit didn't converge); they are
  counted as not FAIL.
- Per your amendment, version 3 is not used and there is no further attempt. There was no dev pixel re-run, so the
  scorecard is unchanged (a763ba4).
- Look-only observation (no rule): the planets that fail show a large, steady offset (median about 0.5 px, from only
  2–3 sectors), not a small excess over the 0.19 px floor. I haven't diagnosed the cause.

## 2. Secondary / density re-validation: finished 23:47
Rules: 2ba68ed. Results: `sims/allsectors_lc_revalidation_results_2026-12-01.md`. 21,000 stars, 0 errors.

| check | 4 sectors | 8 sectors | 16 sectors | approved N_max |
|---|---|---|---|---|
| secondary | all PASS | S1 FAIL (spotted stars P_rot 5–10 d: 0.67%; short orbits: 0.52%; limit 0.5%) | S1 FAIL (short orbits 1.10%) | **4** |
| density | all PASS | all PASS | all PASS | **16** |

## 3. All approved sector limits now
| check | N_max | basis |
|---|---|---|
| detection / noise tier | 16 | Part T, passed at 6, 10, 16 |
| pixel | 2 | v2 failed P1 at 4+; v3 failed P1 at every N |
| secondary | 4 | S1 failed at 8 |
| density | 16 | passed at 4, 8, 16 |
| odd/even | 2 for now | re-validation running |

## 4. Odd/even: running
Started 06:23 with 7 workers. At 06:46 it had done 300 of 21,000 stars (about 31 s per star at 4 sectors).
Estimated finish: about Friday evening (see decision 1). When it ends, the chain writes the light-curve summary on its own.

## 5. Drive and Mac
- The drive is mounted (622 GB free). It saw one USB event at 21:53 while nothing was being read or written; it was
  logged only. The 16:51 reset from yesterday is in DEVLOG; that day's last star was handled with the Mac fallback.
- There were no drive reads tonight, because the pixel fix failed.
- The Mac has 47 GB free.

## 6. Commits
- **Pushed last night (8):** 73f930a, 2ba68ed, 4d6b564, b4e991e, fb5375b, da7bd82, a763ba4, f0e142a.
- **Local, not pushed (5):**
  - 6fe4868: DEVLOG amendment
  - 48c236f: pixel version 3 rules
  - 56c95a1: dev re-run option and chain
  - 1bcd375: DEVLOG overnight results and the pixel v3 summary
  - this report
