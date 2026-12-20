# Sibling search, phase 1c: rule B3b (self-consistency guard, then density profile), fresh EB check, run order

Date 2026-12-20. **Status: LOCKED 2026-12-20, before any code or run** (docs/sibling_injection_test_1c.lock). The run
order (§5) was locked first (2b9c1f1, Julien: "Lock this order now"). Julien approved the rest on 2026-12-20: "I approve
the B3b rule, the fresh false-positive set and reusing the 100 test stars", with three changes, all written in below:
blind exclusion by option 2 (§3), the exact B-E2 pass bar locked before running (§3), and the v3-hunt-list overlap
reported (§3).

Why: B3 (locked 600bc24) failed B-E2 on 2026-12-20 (11 of 218 dev fakes dropped, limit 6; fe801d7). In all 8
stage-1 drops, every fit disagreed with the catalogue timing, by days: the pipeline had fitted a different eclipse or
period than the catalogue lists, and B3 read that as "lost the signal" and set the star's failures aside. Julien's
fix (2026-12-20): a fit has lost the signal only if its own transits don't line up with each other across its own
sectors, not if it is offset from a reference.

Unchanged: frozen v2, frozen v3 (results/v3_freeze/MANIFEST.md5), pipeline.py's physics and math, the locked search
(scripts/sibling_search.py), the phase-1 thresholds (normal 13.2, strict 30.1), and the re-test rules B-S2, B-S3,
B-H as locked in 600bc24 (docs/design_sibling_B3_2026-12-19.md §2), with B3b in place of B3. B3's stage 2 (density
profile) is kept exactly. B3b applies only to the sibling search's classification, after frozen v3 has given its
class, and never upgrades anything to planet candidate.

## 1. The rule B3b

### Stage 1 — self-consistency guard (each vetting fit that a verdict can rest on)
**Fits checked** (as B3): the 16-sector fit (detection SNR, noise tier, density), the odd/even fit (up to 8
sectors), the secondary-eclipse fit (up to 4 sectors) and the 2-sector fit (pixel windows, planet size).

**Test, for each fit, on the light curve and sectors that fit used. No outside ephemeris is used.**
1. **Blocks.** Split the fit's data by TESS sector, in time order. A sector with no predicted transit of the fit at
   least half covered by data is left out.
2. **Per-block timing.** In each block, slide the fit's own model (every shape parameter and the depth fixed) by a
   time shift s over [−P_fit/2, +P_fit/2): a grid of step T14_fit/5, then refined to T14_fit/50 around the best
   point. Δχ²(s) = χ²(flat line) − χ²(model shifted by s), with per-point σ = the out-of-transit scatter of the
   fit's residuals, divided by β² (v3's beta_2h; 1 if missing).
3. **Measured blocks.** A block is measured if its best Δχ²/β² ≥ 9 (the transit is seen at 3σ in that block on its
   own). A block that isn't measured is joined to the next block in time and timed again as one block (period drift
   is slow, so neighbours share a shift). A leftover unmeasured block at the end is joined to the previous one.
4. **Can't measure:** fewer than 2 measured blocks → the guard has no result for that fit and the fit **keeps** its
   failures (as B3's missing-fit rule).
5. **Self-smear** = the circular range of the block shifts s_b (wrapped to ±P_fit/2).
6. **One-period test:** Δχ²_1P = [χ²(all blocks at shift 0) − χ²(each block at its own best shift)] / β². The fit's
   own t0 and P are already fitted, so the free shifts add n_b − 2 parameters; we use n_b − 1 (at least 1), which
   asks for more evidence before calling a fit lost.
7. **Tolerance** τ = T14_fit (the fit's own full transit duration).
8. **The fit has lost the signal** if its model has no transit (depth ≤ 0), **or** if self-smear > τ **and**
   Δχ²_1P exceeds the 3σ point of χ² with n_b − 1 degrees of freedom (p = 0.00135). Otherwise it passes.

**If a fit has lost the signal:** as B3. Every strong failure that comes from that fit is set aside (fit map:
docs/design_sibling_B3_2026-12-19.md §5 item 1, unchanged) and the signal is noted "vetting fit lost the signal
(<fit>, self-smear X h)". If no strong failure is left, the class becomes needs follow-up; otherwise it stays likely
false positive on what remains.

**Physics reason.**
- Planets and eclipsing binaries are both strictly periodic: their eclipses repeat to within minutes (transit-timing
  variations above a transit duration are very rare). So a fit that really describes an eclipse in its own data
  lines up with itself in every sector, **whichever eclipse it picked**: the primary, the secondary, or a period half
  or twice the catalogue's.
- An offset from an outside reference only says the fit chose a different eclipse or period than the catalogue. For
  an eclipsing binary that is often the evidence itself (a secondary eclipse, unequal odd and even eclipses), so it
  must not erase the failures. This is what B3 got wrong on the dev fakes.
- A fit whose own transits drift out of line by more than one transit duration has a period that does not describe
  its data (the period drift over long spans found in the phase-1 S3 diagnostic, or a fit split between two
  signals). When two blocks differ by more than a duration, their transits don't overlap at all in the fold, so the
  folded shape, depth and density measure something else, and failures that rest on them can't be trusted.
- The 3σ one-period test keeps noise from calling a fit lost: shifts must be both large and significant.

**Known limit.** A fit that locked onto a different real periodic signal (for example the host's known planet
instead of an injected one, as one smoke test showed) is self-consistent, so B3b doesn't set its failures aside.
B-S3 on fresh injections measures whether this matters.

### Stage 2 — density profile (unchanged from B3)
As docs/design_sibling_B3_2026-12-19.md stage 2, word for word, with one change of wording: it applies only when the
16-sector fit **passed the stage-1 guard of B3b** (instead of B2). √T < 3 → needs follow-up.

## 2. Re-test rules (unchanged, with B3b)
B-S2, B-S3, B-H and B-E1 are as locked in 600bc24 (design_sibling_B3_2026-12-19.md §2), with these changes only:
- **B-E1:** new seeds 310,000,000 + N·1,000,000 + i for planets and **310,000,000 + N·1,000,000 + 1,000,000 + i
  for EBs** (the simulation's existing EB offset, written out this time; errata E1 of phase 1b). 1,000 EBs and 1,000
  planets at N = 2, 4, 8, 16. Pass: B3b's EB density-catch rate ≥ frozen v3's − 5 points at every N. "Called likely
  false positive" there = density FAIL not set aside by B3b's stage 1 and not moved by stage 2. B3b needs no
  reference, so there is no true-ephemeris input. Planets are reported, not gated.
- **B-E2:** the fresh set of §3 replaces the 218 dev fakes.

## 3. B-E2: a fresh set of real false positives (blind)
The 218 dev fakes can't be reused: we looked at them while designing B3b.

**Set.** Every TFOPWG FP TOI in data/toi_2026-12-08.csv inside the same frame as all the earlier samples (period
0.5–10 d, depth > 2000 ppm, one TOI per star, lowest TOI number kept; sampling.pool) whose star appears in **no**
earlier table:
- every star sampling.used_tics() excludes (v1, the 13 known hosts, blind_v2, dev_v2, dev_v3, the whole hunt list,
  and every star named in any results/ or private/ table), except that data/blind_v3* is **not** opened;
- **blind_v3 stars are excluded through the blind run's own result table** (results/v3_blind_2026-12-06/
  verdicts.csv): only its star-ID column is read (pandas usecols), in memory; the script checks it holds 200 unique
  stars and prints counts only. No class or verdict is read, and data/blind_v3* is never opened (an audit hook in
  the script refuses it). Julien 2026-12-20: option 2.
- the sibling search set, the re-test stars and the hunt lists (already in those tables).

**The set, as built** (scripts/b3b_fresh_set.py, run once 2026-12-20, counts only):
- FP stars in the frame (12-08 snapshot): 627; in no earlier non-blind table: 367; blind_v3 stars removed: 100
  (200 unique IDs read); also in the v3 hunt lists: **0**.
- **N = 267** (the same 267 left after the blind draw, DEVLOG 2026-11-28); 96 have an EB-type ExoFOP comment.
- data/b3b_fresh_fp_2026-12-20.csv, md5 93ff509205b64c261b9bf4afc6182c4f. All 267 are used, in TOI order.

**Kept blind.** Frozen v3 runs on every star (same chain as the dev re-run: 2-sector pixel step, 16-sector
detection, secondary, density, odd/even), then B3b is applied. Per-star results go to private/ and are **not
opened**. The scorer prints counts only: how many fakes, how many frozen v3 calls likely false positive, how many
B3b still calls that, and how many moved by each stage. Per-star results are opened only if you say so, after the
result is recorded.

**"Fakes"** (as dev): stars frozen v3 gives a class (planet candidate, needs follow-up or likely false positive).
Stars it can't classify (no detection, errors) are left out and counted.

**Pass bar — LOCKED (Julien 2026-12-20: "3% of the final fresh-set count, rounded down"):**
**K = floor(0.03 × 267) = 8.** Drop = the number of the 267 stars that frozen v3 calls likely false positive and B3b
does not. **B-E2 passes if drop ≤ 8.** A star B3b can't process keeps frozen v3's class (it can't drop). Stars
frozen v3 can't run are counted and reported; they can't drop either. Reported, not gated: the same counts for
the 96 stars with an EB-type comment, and for the fakes (stars frozen v3 gives a class).

**Disk.** blind_v3's 200 stars needed about 22 GB. About 30 GB for this set goes on the SSD in ExoData/b3b_eb/
(340 GB free), not on the Mac (44 GB free, 9 GB floor).

## 4. Re-test stars: reuse the 100 phase-1b stars, with fresh injections
- **Still fresh.** Only injections were run on them, and only detections matching an injection were kept, so none
  of their own signals were vetted. During phase 1b I saw only counts (stars and injections done), the field names
  of one record, and the injected parameters of one injection. No B3 class, no verdict and no per-star result was
  looked at. B3b was designed from the dev fakes, not from these stars.
- **Recommendation: reuse the same 100 stars** (data/sibling_retest_1b_order_2026-12-19.csv, same selection) and
  their noise-tier measurements (noise only, no verdicts), with **new injection seeds** 3,000,000 + search-set row ×
  100 + n. The 1,212 phase-1b injection records stay sealed in private/sibling_injtest_1b/inject/ and play no part
  in any phase-1c score.
- Drawing 100 new stars would also work, but it removes another 100 stars from the search's untouched pool, with no
  gain, since none of these stars' results were seen.

## 5. Run order — LOCKED 2026-12-20 (Julien)
1. **B-E1 and the fresh B-E2**, side by side, before any injection.
2. **If either fails:** stop. The sibling search runs with **frozen v3**, and the S3 limitation is reported as a
   dated deviation (phase-1 S3 failed 2026-12-19; B3 failed B-E2 2026-12-20; B3b failed B-E<n> on the date it fails).
3. **If both pass:** the injection re-test (B-S2, B-S3, B-H with B3b; 100 stars × 60).
4. **If the re-test passes** (B-S2 and B-S3 pass and B-H doesn't block): the sibling search runs with **B3b**.
   **Otherwise:** with **frozen v3**, the S3 limitation reported as a dated deviation.
5. Standing rules hold at every step: rules and code md5s are locked before each run, results are recorded as is,
   and after each step I report pass/fail for every rule and wait for your go before starting the next one.

## 6. Time estimates (if approved Monday 21 Dec)
| Step | Time | Done by about |
|---|---|---|
| Lock B3b, code it, smoke-test on dev and scratch only | ~1 day | Mon 21 / Tue 22 |
| B-E1 (8,000 sims, 1 core) and fresh B-E2 (~264 stars: downloads, frozen v3, B3b), side by side | ~8–10 h | Tue 22 |
| Injection re-test (6,000 injections, 3 workers; phase 1b ran ~185/h) | ~1.5–2.5 days | Thu 24 – Fri 25 |
| Sibling search (B3b or frozen v3) | ~2 days | Sat 26 – Sun 27 |
| If an EB check fails: sibling search with frozen v3 starts | — | ~Wed 23 |

All paths finish before 4 January, with about a week to spare. Time unplugged or with the SSD out adds to each step.

## 7. Implementation details fixed at the lock
1. **Guard data.** Each fit's own cleaned light curve (pipeline.analyze_star's `lc`) and its best fit; blocks are its
   sectors (the time ranges of its raw sector light curves); T14 = v3_lc_checks.t14_of(fit); depth = fit_depth.
2. **Half-covered transit.** A predicted transit t0 + nP is half covered if the block has at least half the points
   T14 / cadence would give inside [t − T14/2, t + T14/2] (cadence = the block's median time step).
3. **Shift scan.** Δχ²(s) is summed only over points within T14 of the shifted transit centre (elsewhere the model
   is flat). The coarse grid covers [−P/2, P/2) in steps of T14/5; the fine grid covers ±T14/5 around the best coarse
   point in steps of T14/50. Merged blocks are re-scanned as one.
4. **Fit map, stage 2, "never upgrades"**: as B3 (design_sibling_B3_2026-12-19.md §1 stage 2 and §5 items 1–4).
   A fit the guard can't measure keeps its failures.
5. **B-E1.** sims/density_v3b_sim.make_v3b with the §2 seeds; the frozen density fit on pipeline.clean_all of the
   simulated sectors; blocks = the simulated sectors; β = two_tier_threshold_sim.beta2h on that light curve (1 if
   it fails). Frozen = density FAIL; B3b = density FAIL not set aside and not moved by stage 2.
6. **B-E2 run.** Frozen v3 per-star chain unchanged (v3_blind_run.star_one: MAST fetch of 2-min SPOC light curves and
   the first 2 pixel files, Gaia, EB cross-match), with the TOI's catalogue period as the hint, the same way the
   blind run called it. The fits are recorded in-process (as phase 1b's spy); no frozen file is edited. Downloads
   go to /Volumes/Extreme SSD/ExoData/b3b_eb/. Each star runs in its own process, 3 at a time, with a 60-minute cap
   and one retry; a star still failing is counted as "frozen v3 can't run". Per-star records go to
   private/sibling_b3b_1c/ and are not opened; the scorer prints counts only.
7. **Order and stopping.** B-E1 (1 process) and B-E2 (3 star processes) run side by side, 24/7 on power; B-E2 also
   needs the SSD. When both finish, the rule results are written and everything stops: per §5 I report and wait.
   The idle alarm watches both.
