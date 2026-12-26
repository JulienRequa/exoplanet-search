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

## 10. Approved additions (Julien 2026-12-23) — LOCKED with §1–9
Julien approved §1–9 with these additions. Where this section and §1–9 disagree, this section wins. Nothing here
changes the frozen v2/v3 code or pipeline.py.

1. **Stage A** = data/eb_stageA_targets_2026-12-23.csv exactly as built (3,347 stars, light curves already on the SSD).
   §8's "3,796" is replaced by 3,347.
2. **Stage B sample (10,000 new stars).**
   - Pool: every TIC in the TESS GI 2-minute target lists (tess.mit.edu, all sectors published on 2026-12-23; snapshot
     saved in data/ with its md5).
   - Removed from the pool: every star in any data/, results/ or private/ table (as sampling.used_tics, the 13 known
     hosts included; data/blind_v3* is never opened); the blind_v3 stars, through the blind run's own result table
     (star column only); and the stage A list.
   - Draw: sort the pool by TIC, then numpy default_rng(20261223).permutation. The first 10,000 are stage B, and
     **their order in the file is the processing order**. Stars 10,001–10,030 of the same permutation are the speedup
     test batch (rule 6); they are never stage B stars. The list and its md5 go into the lock before any run.
   - A star with no SPOC 2-min light curve at MAST is counted "no data". It is not replaced, and there is no redraw.
3. **Data per star.** Light curves: every SPOC 2-min sector, at most 6, earliest first (MAST order). Pixel files:
   only for a star with a binary-class detection (EB-2, EB-T or EB-1), using frozen v3's own target-pixel fetch (the
   first 2 distinct sectors, MAST order). The pixel check is v3_pixel_check.pixel_v3, version F.PIX_VERSION, with
   neighbours from v3_pixel_dev.neighbours, inputs t0, P, D1 and δ1. "FAIL" = off target.
4. **Schedule.**
   - Stage A first, then stage B in list order, 24/7, while on power with the SSD connected. Idle alarm and pause
     watcher on; phone notification on any pause.
   - No new stage-B star is started after **2027-01-02 18:00 Pacific**. Stars already started and all pixel checks
     finish. The report is due by 2027-01-03 07:00.
   - After that, the same list continues in the same order on **school nights only**: evenings Sunday–Thursday,
     18:00–07:00, on power with the SSD. No new star starts after 06:45. A star still running at 07:00 is stopped and
     redone from scratch the next night.
   - Partial results are never kept: a star is "done" only when its whole search, classification and cross-match
     are saved. Each check-in reports the exact number of done stars.
5. **Storage.**
   - Stage-B light curves are kept on the SSD (ExoData/eb_search_B/) while free space is above 100 GB.
   - When free space goes below 115 GB, light curves switch to process-and-delete (the results are kept, the files
     deleted) and Julien is told.
   - Pixel files go to ExoData/eb_search_tp/.
   - The Mac stays above 9 GB free. Nothing outside ExoData is touched on the drive.
6. **Speedups (downloads and scheduling only; the search, classes and cross-match never change).**
   - Tried on the 30-star test batch:
     - (a) 2 and 3 parallel download streams;
     - (b) direct file downloads (MAST file URLs from one product query per star, instead of lightkurve's per-star
       archive search plus download);
     - (c) MAST's AWS open-data copies (s3://stpubdata/tess/public/, anonymous access);
     - (d) downloading the next star while the current one is searched.
   - A speedup is kept only if all of these hold: stars per hour are higher than the baseline (one stream,
     lightkurve, serial); the batch has 0 download errors; there is no HTTP 429/503 or other sign of throttling; and
     the files are byte-identical (md5) to the baseline's for all 30 stars. Byte-identical files make the search
     results identical, because the search is deterministic.
   - Any speedup that fails a condition is dropped. The kept set is then run together once on the same batch, under
     the same conditions.
   - Stars per hour before and after, and the 10,000-star estimate, are reported. The kept set is written into the
     lock before stage B.
7. **Network failures.** A download or catalogue query that times out, fails to connect or returns HTTP 5xx is
   marked "not searched (network)", and the run keeps going. Those stars are retried once at the end of each stage,
   with the same frozen code. The report gives the number that failed, the number retried and the number still
   failing. Throttling (HTTP 429) pauses downloads for 10 min before continuing; it never stops the run.
8. **EW-like** detections have their own separate count, as in §3; they never count as new binaries.
9. **Tests.**
   - T1 reuses the B3b test binaries' light curves on the SSD where they are among the 200 drawn. The draw is from
     the TESS EB catalogue with seed 20261223, and the files are only a cache.
   - T1/T2 stars are drawn after stage B, from stars in neither stage A nor stage B.
   - T2's pool: VSX entries of type ROT, BY, DSCT, GDOR, RRAB, RRC, ACV or SPB (no "E" anywhere in the type) that
     match a 2-min target within 2″ and have no VSX eclipsing type within 2′.
   - Pass bars are as in §6. If all three pass, stage A starts on its own, then stage B. Any fail, or anything off
     (an edge pile-up, errors above 2% in a test), → nothing starts, Julien is told, and the run waits.
10. **Code lock.** The EB search code is written and dev-tested on dev stars before T1, and its md5s go into
    docs/eb_search.lock before T1 starts. After that the code is never changed for this run. A bug fix would mean
    new locked rules and a fresh test, as for every earlier run.
11. **Reporting.** Once a day:
    - stars done in A and B;
    - detections by class and catalogue category;
    - errors and network counts;
    - SSD free space;
    - stars per hour;
    - the finish estimate.
    Per-star results stay in private/; commits hold counts only.
12. **Pool source (written before the draw, 2026-12-23).** The tess.mit.edu GI target lists named in rule 2 return
    404/403 now. The pool therefore uses MAST's per-sector lists of every SPOC 2-min light-curve file
    (archive.stsci.edu/missions/tess/download_scripts/sector/tesscurl_sector_N_lc.sh, sectors 1–109, all that exist
    on 2026-12-23). These are the same 2-min stars, restricted to those that really have a SPOC light curve, so "no
    data" should be ~0. Draw: scripts/eb_stageB_draw.py. The full index is gzipped in ExoData/eb_search_meta/, with
    its md5 in the lock. Julien can veto this before stage B starts; that would mean a redraw before any stage-B star
    is searched.

## 11. Approved changes before any test (Julien 2026-12-23, second message) — LOCKED
1. **P1 (docs/eb_proposals_2026-12-23.md).** A one-sector star's halves test uses its two TESS orbits: the data are
   split at the largest time gap (the mid-sector downlink), and the test, thresholds and ≥ 3 eclipses rule are
   unchanged. Stars with ≥ 2 sectors are unchanged.
   **Longest period a one-sector star can give:** ≥ 3 eclipses with data must fit in one sector (~27 d with a ~1 d
   gap), and each orbit (~13 d) must hold at least one of them, so P ≲ 13 d (P ≤ ~12–13 d in practice, depending on
   the gap and the eclipse phase). The twin rule can then report 2P (up to ~26 d). Longer periods need ≥ 2 sectors.
2. **P2.** After a detection, the light curve is re-cleaned with that eclipse (1.5 × D) hidden from the flattening
   trend only (points kept), and the twin rule, classes and shape test run on it. After a first classification
   finds a secondary or a 2P period, a second re-cleaning hides those too, and the classification is redone.
   The detection step is unchanged.
3. **Downloads:** MAST's AWS open-data copies, 3 parallel streams, plus prefetch (next stars downloaded while the
   current ones are searched). The speedup test is in results/eb_speedup_2026-12-23/.
4. **Pool source:** the MAST per-sector file lists (§10.12) are approved.
5. **Batch 2.** After all 10,000 stage-B stars are done, the run continues with the next stars of the same fixed
   order. Positions 10,031 onward of the same permutation of the same pool (the 30 speedup stars stay out) are in
   data/eb_batch2_order_2026-12-23.csv, drawn before any run by scripts/eb_batch2_draw.py, which checks that
   positions 1–10,030 equal the locked sample. T1/T2 stars are skipped. Batch 2 starts no new star after
   **2027-01-02 18:00 Pacific**; started stars finish. There are no school nights for batch 2: school nights
   continue only the 10,000. Batch 2 is reported separately. Storage: batch-2 light curves are kept on the SSD
   while free space is ≥ 150 GB (50 GB above the 100 GB floor); below that, process-and-delete. The pixel-file
   rule is as for stage B.

## 12. Round 2 after the failed tests (Julien 2026-12-24) — approved, with build fixes a and b (§12.9)
Round 1 (T1, T2, T3 on 2026-12-23/24) failed T1 and T3. The diagnosis is in
results/eb_search/round1_2026-12-23/TESTS_DIAGNOSIS_2026-12-24.md and the full proposal in docs/eb_fixes_2026-12-24.md.
Julien approved F-a…F-e and the fresh tests on 2026-12-24. The code is switched by `fixes_r2` in
docs/eb_search_config.json; round 1 stays reproducible with it off.

1. **F-a (halves test for binaries).** A peak qualifies when, in each half (sector order; one sector = its two orbits,
   §11.1), the eclipse is **detected** (≥ 3σ at the global ephemeris, ≥ 2 eclipses with data) and **on time** (local
   centre, P fixed, within max(3σ_t, D/4) of the global ephemeris). There is no depth-equality condition, because
   dilution changes between sectors (aperture, CROWDSAP, a neighbour's binary). The two depths, their difference
   z and each sector's CROWDSAP are recorded. A difference > 3σ is flagged "depth changes between sectors": it sends
   no-catalogue binaries to the pixel check (as all are) and is never evidence that the source is the target.
   ≥ 3 eclipses in total is unchanged. The sibling search is unchanged.
2. **F-b (sub-multiple periods).** After a detection, fold at k·P (k = 2 … PMAX/P) and measure the depth in each of
   the k slots. A slot detected at ≥ 3σ together with an empty slot means P is a sub-multiple: adopt k·P (the
   deepest slot gives t0), then the twin rule runs at the new period. *(The exact "empty" test and the repeat are in
   §12.9.)*
3. **F-c (twin rule).** Double the period only if (i) the odd and the even eclipses at 2P are **each independently
   detected** (SNR ≥ the star's threshold T, or depth ≥ 1 % with SNR ≥ 13.2; ≥ 3 eclipses with data; F-a halves/timing
   test), **and** (ii) their depths differ by ≥ 3σ **within sectors** (odd − even in each sector with both, combined with
   inverse-variance weights; errors from each sector's event scatter, or photometric error if larger). The duration
   difference and "secondary off phase 0.5 at 2P" are recorded but no longer double the period. Otherwise the period
   is "P or 2P" (ambiguous; EB-T if deep or V-shaped). The same within-sector odd/even z is used wherever odd/even
   appears (EW-like "unequal minima", EB-1 "odd/even").
4. **F-d (secondary scan, look-elsewhere).** The scan's bar is z_crit = max(3, Φ⁻¹((1 − 0.00135)^(1/N_eff))) with
   N_eff = 0.9·P/D independent positions (Šidák correction; one-sided 3σ over the whole scan). The scatter estimate
   (MAD of the scan away from the peak) and the ≥ 2 secondary events are unchanged.
5. **F-e (edge pile-up) — a change made after seeing the round-1 test results.** In round 1 almost every edge
   detection was EW-like or "variable" (longest box), and binary-class edge detections were few: T1 12/147, T3 1/330.
   *Physics reason:* contact binaries and smooth variables have dips lasting a large part of the period, so the
   longest allowed box (q = 0.25) is their expected best fit, not a sign that the search is stuck at an edge. The
   pile-up check (stage A after 500 stars, and the "anything off" check of the tests) therefore counts **binary-class
   detections only** (EB-2/EB-T/EB-1). The 25 % bar is unchanged and the check stays on.
6. **Eccentric binaries under F-c (Julien's item 3, checked before locking).** F-c only decides whether to *double* the
   period. An eccentric binary has its two eclipses at different phases, so BLS folding at the true P stacks only the
   primary. The twin rule then has nothing to double, and the **secondary scan at P** (phases 0.05–0.95) looks for the
   secondary at any phase, with any duration (the scan box D is the primary's; a longer secondary is fully sampled, a
   shorter one partly). A secondary found there makes the star EB-2, as in round 1. F-c cannot remove an eccentric
   secondary: it never touches the scan at P. The one cost is F-d's higher bar (z_crit ≈ 3.6–4.5 instead of 3), which
   drops secondaries that were 3–4.5σ in round 1. *Check with synthetic binaries (white + red noise, 3 sectors, the new
   code end to end):* 2 % primary with a 0.8 % secondary at phase 0.35 that lasts 1.5× longer → EB-2, P and φ2 right;
   3 %/1.5 % at φ2 = 0.62, secondary 0.6× shorter → EB-2, right; 2.5 % with a 0.4 % secondary at φ2 = 0.71 → EB-2,
   right; circular 3 %/1.2 % at 0.5 → EB-2, right; equal 6 % twins → EB-T "P or 2P"; noise → no detection.
   Eccentric secondaries outside phases 0.05–0.95 (|e·cosω| ≳ 0.7) were never covered and still are not.
7. **Fresh tests (drawn after the lock, by scripts/eb_retest_draw.py; light curves unopened until the run).**
   - T1′ (stage `T1p`): 200 TESS-EB-catalogue binaries (100 detached morph < 0.5, 100 others), seed 20261224, none of
     the 200 T1 stars, none in stage A, B, batch 2 or the blind sets.
   - T2′ (`T2p`): 200 VSX variables by T2's method, seed 20261224, none of the T2 stars or T1′. Re-run because F-a and
     F-c change what variables are called.
   - T3′ (`T3p`): 1,200 flipped light curves of the next stars of the stage-B fixed order after batch 2 (positions
     50,031 onward; test stars skipped). They have never been searched and match the bulk of the run (~2.9 sectors each).
   - Pass bars unchanged: T1′ detached ≥ 90 % and all ≥ 80 %; T2′ binary ≤ 2 %, EW-like ≤ 10 %; T3′ binary ≤ 1 %
     (≤ 12 of 1,200; ±0.29 % at 1 %; a search with 2 % false alarms passes 0.5 % of the time, one with 1.5 % 9 %).
     Errors ≤ 2 % and edge pile-up (F-e) as "anything off".
   - All pass and nothing off → stage A, then stage B, then batch 2 as locked (§10, §11). Otherwise nothing starts.
8. **Scorer unchanged** (½× or 2× only when the twin rule says "P or 2P"; 0.5 % otherwise).
9. **Build findings (2026-12-24) — changes found during the build, before any fresh test star was drawn.** Found
   while building and checking with synthetic light curves and the 24 dev stars, not test or run stars. Each is
   behind a switch in the code (FB_LEE + FB_REPEAT, SCAN_CLEAR, TWIN_ONE). **Julien approved a and b for the lock
   (2026-12-24).** For c he fixed a decision rule before its simulation: include c only if it changes 0 correct
   periods and fixes most of the benefit cases that F-b misses; otherwise leave it off as a future fix.
   a. **F-b as drafted changes correct periods.** "Empty" = < 1σ and < ⅓ of the deepest slot, tried for every k up to
      PMAX/P. At large k each slot holds only a few eclipses, so by chance one slot is < 1σ and another ≥ 3σ. In a
      simulation (white noise, 3 sectors, true-period signals at SNR 13–40, P 0.3–8 d), the drafted rule wrongly
      multiplied **126 of 375** correct periods; at P = 0.5 d and SNR 15 it did so every time. It also stopped at
      P/4 for a P/8 alias (smallest k), and its < 1σ test missed real empty slots about 16 % of the time.
      **Corrected rule:** every slot needs ≥ 3 eclipses with data (the locked minimum for a detection). "Empty" =
      not detected (< 3σ, the detection bar) **and** shallower than the deepest slot at the look-elsewhere z (Šidák
      over every pair of slots tried, Σ k(k−1)/2, one-sided 3σ in all, the same method as F-d) **and** < ⅓ of the
      deepest slot. The check is repeated until no slot is empty (P/8 → P/4 → P/2 → P). Simulation: **0 of 375**
      correct periods changed; **175 of 180** sub-multiples (P/2, /3, /4, /5, /7, /8) brought to the true period.
   *Physics/statistics reason (a):* at the true period every slot holds an eclipse; a slot can be called empty only
      if it is both undetected and significantly shallower than the eclipse after counting every comparison made.
   b. **The secondary scan could measure the primary itself (in the locked round-1 code).** The scan starts at
      phase 0.05 whatever the eclipse width. When D/P > 0.05, the scan box at the first phases overlaps the primary's
      box, and the primary's edge is called a "secondary". Round-1 counts: 4 of 330 EB-2 calls in T3, 15 of 132 in T1.
      A synthetic equal-twin binary came out EB-2 at half the period with φ2 = 0.05. **Fix:** the scan skips phases
      whose box overlaps the primary's (min(φ, 1 − φ) < D/P). Synthetic twin → EB-T "P or 2P", as it should.
      *Physics reason (b):* a secondary eclipse is a separate event; a measuring box that contains points of the
      primary eclipse measures the primary, not a secondary.
   c. **F-c gap (optional).** If odd and even differ by ≥ 3σ and only one of them is detected on its own, the true
      period is 2P with one eclipse. F-c as approved does not double then, and leaves P/2. **Fix:** double also when
      exactly one parity is independently detected (full detection rule) and odd/even ≥ 3σ; t0 = the detected
      parity. On the dev stars this changed nothing (the one such star fails the ≥ 2-eclipses-per-half rule).
      **Decided by Julien's pre-set rule (2026-12-24): c is OFF and recorded as a future fix.** Simulation
      (results/eb_r2_build_2026-12-24/twin_one_simulation.*; real code path F-b → classify, c off vs on, white + red
      noise): safety 396 correct periods used (180 single-eclipse, 216 two unequal eclipses) → **0 changed by c**;
      benefit 144 one-eclipse-per-orbit stars handed P/2 → F-b and F-c fixed 119 without c, **c fixed 0 of the 25
      missed**. 24 of the 25 are one-sector stars at 9–12 d whose detected parity has one eclipse per orbit, so it
      fails the F-a halves test (≥ 2 eclipses per half) that c also requires. Rule "0 changed AND most missed fixed"
      → not met → off.
      *Seen in passing (no change made):* in 1 benefit case, F-b correctly brought P/2 to P, and F-c then doubled the
      true single-eclipse period because the within-sector odd/even z was 3.15 by chance (red noise, 4–6 eclipses per
      parity). The safety cases had none (0 of 396).

## 13. Scale-up (Julien 2026-12-24) — locked with §12
1. **Goal 50,000 stars searched, stretch 100,000.** Running total = stage A + stage B + batch 2 + batch 3 (stars done).
2. **Batch 3** = positions 50,031–100,030 of the same fixed random order (same pool, seed 20261223 method), drawn
   before the lock by scripts/eb_batch3_draw.py into data/eb_batch3_order_2026-12-24.csv. The script refuses unless
   positions 1–10,030 equal the stage-B sample and 10,031–50,030 equal the batch-2 file. 49,973 stars (27 T1/T2 stars
   skipped; 24,757 single-sector; 2.90 sectors on average). T1′/T2′/T3′ are drawn after the lock, so their stars are
   dropped from batch 3 at run time (locked rule in eb_run.rows). T3′ is the first 1,200 non-test stars after 50,030,
   so batch 3 runs from just after them.
3. **Order and stopping.** After the tests pass: stage A → stage B (10,000) → batch 2 → batch 3, one after another.
   No new star starts after **2027-01-02 18:00 Pacific**; started stars finish (no star is stopped then), and the
   report is sent (B_CUTOFF_REPORT, by Jan 3 07:00). Then the run resumes **only on school nights** (Sun–Thu 18:00 →
   07:00 next morning; no start after 06:45; a star still running at 07:00 is stopped and redone; on power with the
   SSD) in the same order — the rest of the 10,000, then batch 2, then batch 3 — until batch 3 is done or Julien says
   stop. This replaces §11.5's "batch 2 stops at the cutoff".
4. **Storage.** For stage B, batch 2 and batch 3, light curves are kept on the SSD (ExoData/eb_search_B, _B2, _B3)
   only while free space is ≥ 150 GB. Below that, new stars switch to process-and-delete (downloaded to
   ~/exoplanet-data/eb_stage, searched, deleted), and Julien is told (STORAGE_PROCESS_AND_DELETE). Pixel files are
   only fetched for binary-class detections with no catalogue match. They are kept in ExoData/eb_search_tp at
   ≥ 150 GB free, otherwise processed and deleted. The 100 GB SSD floor and the 9 GB Mac floor stay. Nothing outside ExoData
   is touched.
5. **Workers.** The Mac is an Apple M3: 8 cores (4 performance + 4 efficiency) and 8 GB memory. A 4th worker is used
   only while Julien is not using the Mac (no keyboard or mouse for 10 min) **and** ≥ 3 GB memory stays available.
   Otherwise 3 are used, leaving ≥ 4 cores free. The check runs once a minute, changes are logged, and running stars are
   never stopped by it. Kept only if the small-batch test is faster with identical results (§13.6).
6. **4th-worker test** (results/eb_r2_build_2026-12-24/worker4_test.*): see the result line there and in DEVLOG.
7. **Reports.** Daily: each stage and batch separately (A, B, batch 2, batch 3), the running total, detections by
   class and category, errors/network, SSD free, stars per hour, and finish estimates for 50,000 and 100,000.

## 14. Round 3 after the round-2 tests (Julien 2026-12-24) — LOCKED before T1″/T2″/T3″ are drawn
Round 2 (results/eb_search/round2_2026-12-24/TESTS.md): T1′ FAIL (detached 75/100 at the catalogue period, all
137/200), T2′ PASS, T3′ PASS (9/1,200), T3′ edge pile-up 4/10 flagged. Of the 25 detached misses (counts only),
15 were binary calls at a wrong period (7 at 2×, 6 at another harmonic or alias, 2 off by 0.8–1.9 %) and 10 were
not called binaries. Switch: `fixes_r3` in docs/eb_search_config.json (eb_search.FIX_R3). Everything in §1–13 stays.

1. **(a) Period clean-up (changes only the reported period, never the class).** For each binary-class detection
   (EB-2, EB-T, EB-1), after classification, on the same data the class was decided on:
   - *Model.* The two-eclipse trapezoid model of §4.1 (primary + one secondary at the secondary scan's best phase,
     same shape) is fitted at the adopted period P and at every harmonic m·P with m in ×2…×10 and ÷2…÷10 — the
     harmonic family the locked refine step (§2) already searches, so no new free choice. A harmonic needs
     0.2 d ≤ m·P ≤ 54 d, the box duration inside q ≤ 0.5, and ≥ 2 eclipses with data. For m ≥ 2 the epoch is the
     deepest of the m possible ones.
   - *Noise.* χ² uses the robust (MAD) residual variance at P times β(30 min)², the red-noise factor of §4.2.
   - *Rule A (a harmonic is significantly better).* Switch to the best harmonic if Δχ² ≥ z², z = Φ⁻¹(1 − 0.00135/N),
     N = harmonics tried + 1 (Šidák, one-sided 3σ as everywhere in this search). Physics: every harmonic has the
     same number of free parameters, so a better fit at m·P means the eclipses really repeat at m·P.
   - *Rule B (nested halving).* P/2 with one eclipse shape is a special case of P with a second eclipse fixed at
     phase 0.5. If P's extra depth freedom is not significant (Δχ² < z²), P/2 is kept and the detection is flagged
     "P or 2P" (twin_ambiguous, the §2.6 meaning). Physics: two eclipses that cannot be told apart at the
     many-tries bar do not prove the longer period; this is the case F-c's 3σ (single-test) doubling got wrong.
   - *Fine grid.* The period is then refined over ±3 resolution steps (step D/span) in 121 trials by box SNR.
   - *Simulation* (results/eb_r3_build_2026-12-24/period_cleanup_sim.*; 3 sectors, gaps, white + red noise):
     correct periods changed **0 of 519** (375 single-eclipse cases as in the F-b simulation, 144 two-eclipse
     binaries with depth ratio 0.5: circular and eccentric at phases 0.35 and 0.62). Wrong periods brought to the
     true period **304 of 320**: ×2 80/80, ×3 80/80, ×½ 68/80, ×⅓ 56/60, eccentric binary at ×2 20/20. Largest
     fine-grid shift 0.006 %.
2. **(b) Period-edge flag.** A binary-class detection whose BLS peak period (before F-b) lies in the edge bin of the
   period range — P < 1.1 × 0.2 d or P > 27 d / 1.1 (24.55 d) — becomes "edge, not confirmed" instead of a binary
   class. The bin width 1.1 is the locked §4.3 "shortest period bin", used at both ends; it was not chosen from T3′.
   Physics: a peak in the edge bin may have its true maximum outside the searched range, so its period and shape are
   not measured.
3. **Box-edge test — a change made after seeing the round-2 test results (Julien chose it 2026-12-24).** All edge
   flags in round 2 were at the longest box, not at the period edges: T3′ 4 of 10 binary-class, T1′ 15 of 15 (14 of
   them binaries under 5 d). Short-period binaries have eclipses lasting a large fraction of the period, so the
   longest box is often their best fit and does not mean the search is stuck. The pile-up check (tests and the stage-A
   check after 500 stars) now counts a binary-class detection at the longest box as an edge only if its eclipse is
   wider than the box allowed: equivalent width (T + T_flat)/2 of the fitted trapezoid > the box × one duration-grid
   step (the ratio between that box and the next shorter one). Physics: only then did the box limit the measurement;
   had the grid gone on, a longer box would have been chosen. The short-period edge (P < 0.22 d) still counts.
4. **(c) F-c defers to (a).** Yes, through Rule B: when the period clean-up finds the two eclipses at P are not
   significantly different, the doubling is undone and the period stated as "P or 2P". Simulation (same file):
   true systems with a second eclipse at phase 0.5 at depth ratio 0.6 kept 20/20, 0.8 kept 18/20, 0.9 kept 2/20 (the
   others become P/2 flagged "P or 2P", which still contains the true period); single-eclipse systems wrongly doubled
   are all fixed (80/80). Effect on scoring, stated plainly: the §6 T1 rule (unchanged) accepts ×½ or ×2 when a
   detection is flagged "P or 2P".
5. **Pass bars unchanged (§6, §12).** **Fallback, set by Julien before any round-3 result:** if T1″ fails only on
   period accuracy — at least 90 % of detached and 80 % of all catalogue binaries are called binaries at any period
   (the "all" count includes EW-like with morph ≥ 0.7, as in §6) — and T2″ and T3″ pass, errors are ≤ 2 % and the
   edge check passes, the chain starts anyway (TESTS_FALLBACK). Periods are then reported as "may be a harmonic",
   and the measured period accuracy (T1″ at the catalogue period) goes in this design and the paper notes. If
   anything else fails, nothing starts and Julien is told.
6. **Fresh tests, drawn after this lock** by scripts/eb_retest3_draw.py (copy of the round-2 draw, seed 20261225),
   none used before: T1″ 200 catalogue binaries (100 detached, 100 other; T1 and T1′ excluded), T2″ 200 VSX
   variables (T2, T2′, T1″ excluded), T3″ 1,200 flipped stars continuing the fixed order after T3′'s last position
   (refuses unless stage B, batch 2 and T3′ are rebuilt exactly). Batch 3 drops T1″/T2″/T3″ stars at run time.
   Order after a pass (or the fallback): stage A → B → batch 2 → batch 3 as locked in §13, with the speed-only change
   of 0024561 (one SSD folder search per stage).
7. **Build checks** (results/eb_r3_build_2026-12-24/): eccentric synthetic cases with every switch on — the three
   eccentric binaries EB-2 at the true period and phase, circular unequal EB-2, equal twin EB-T, noise nothing (same
   classes as round 2). 30 real stars in no list: 0 errors, detections identical to round 2, 19.8 s per star (round 2
   22.0 s). Dev stars (data/dev_v3.csv): planets called a binary class 0/12, false positives 3/9 (both as round 2); the only change is one false positive's period moved to its catalogue period (1.112 → 2.224 d). The simulation was run twice — on a scratch prototype and on the built code — with identical counts (period_cleanup_sim.out, period_cleanup_sim_built.out).

## 15. Round 4 after the round-3 tests (Julien 2026-12-25) — LOCKED before T1‴/T2‴/T3‴ are drawn. No round 5.
Round 3 (results/eb_search/round3_2026-12-25/TESTS.md): T1″ FAIL (detached 77/100, all 132/200), T2″ and T3″ PASS,
fallback not met. **Everything here is a change made after seeing T1″.** T1″ was used to find the causes, so T1″ is
not evidence that the fixes work; only the fresh T1‴/T2‴/T3‴ are. Switches in docs/eb_search_config.json:
`period_cleanup` false, `round4`, `fix_r4b` and `fix_r4c2` true, `fix_r4c1` false. Everything in §1–14 not named here stays.

**What rejected the 13 T1″ detached binaries never called a binary** (counts only):

| kind | n | what rejected it |
|---|---|---|
| "eclipse-like, not confirmed" | 6 | binary evidence: every one passed detection, the halves test and the variability guard, but is < 5 % deep, not V-shaped, and has no second eclipse above the scan's cut (2 of the 6 have a scan peak at phase 0.5 at 2.6 and 3.9σ against cuts of 3.8 and 3.9) |
| EW-like / variable | 2 | duty cycle ≥ 0.4: one has deep eclipses on a strong smooth wave; one was found only at wrong periods |
| edge, not confirmed | 1 | BLS peak in the 0.2 d edge bin (§14.2): kept, a real limit |
| no detection | 4 | nothing passed detection: recorded as a real limit, nothing changed |

1. **(a) Period clean-up off.** §14.1 as a whole (Rule A, Rule B, fine grid) is off: it changed 19 correct periods on
   real stars although its locked promise was none. F-c's deferral (§14.4) worked only through Rule B, so it is off
   too, and F-c is again as in §12. The period-edge flag (§14.2) and the box-edge test (§14.3) stay. The cause of the
   19 changes is not established (eclipse shapes unlike the model, or the fit itself).
2. **Detection fixes.**
   - **(b) Distinct eclipses on a smooth wave.** When the duty-cycle rule (≥ 0.4) would call a detection EW-like or
     variable, two models are compared: E = 3 harmonics + a primary trapezoid + a second one at phase 0.5 with the
     same duration (12 parameters), W = 6 harmonics only (13 parameters). Eclipses are "distinct" when
     BIC_E − BIC_W ≤ −10 (the locked cut; χ² with robust variance × β(30 min)²), the duration is ≤ 0.25 P (locked
     QMAX; two Roche-lobe-filling equal stars give 0.27) and the eclipse is deeper than the wave's full range. The
     wave is then subtracted, the duty cycle must fall below 0.4, and the locked class rules run on the result.
     Two physical limits, **added after the first build check showed 3 more flipped T3″ stars called binaries** (T3″
     is used up; T3‴ is the test): an eclipse cannot be deeper than 100 %, and once the wave is gone only the eclipses
     may be left, so the duty cycle must be ≤ 2T/P + 4 of the 50 phase bins (one partly covered bin per edge).
     *Physics:* tides stretch stars in close detached pairs, and reflection and spots add to it, so the light changes
     smoothly all orbit, but the eclipse itself has a fixed duration set by the stars' sizes. A rotating spotted star
     has only the smooth part.
   - **(c1) Second eclipse at phase 0.5 — tried, OFF.** It changed no star in the simulation or on used test stars, so
     it is not used. As tried: one extra test at exactly phase 0.5, cut 3.21σ (one-sided 3σ, Šidák for two
     tests), depth and noise as in the scan. The depth less 3σ must exceed the deepest second eclipse a planet can
     have (frozen v3 planet_limit and D3 margin). *Physics:* tides make close orbits circular, which puts the second
     eclipse at 0.5, so that place does not need the look-elsewhere price of the whole orbit; the planet limit is
     there because hot planets have a faint second eclipse too. No R or log g → not run.
   - **(c2) Too large for a planet.** Smallest radius of the eclipsing body R₂ = R*·√(depth/1.2) > 2.5 R_Jup counts as
     size evidence (EB-T with ≥ 4 eclipses, else EB-1), only for depth ≥ 1 % (locked V_DEPTH) and a duration within
     the locked §4.4 bound. *Physics:* the largest known transiting planets are about 2.1 R_Jup; 2.5 leaves ~20 % for
     the catalogue radius. Extra light in the aperture makes the true body larger, not smaller. The locked 5 % rule is
     this same argument for a Sun-size star; this uses the star's own size. No R → not run.
   - **(d) No detection:** left as a real limit.
   - **Safety** (results/eb_r4_build_2026-12-25/, before = round 3 with the clean-up off, after = + b, c1, c2):
     | stars | n | called binary before | after |
     |---|---|---|---|
     | sim: spotted rotators | 200 | 2 | 2 |
     | sim: pulsators, contact binaries, noise | 210 | 0 | 0 |
     | sim: planets | 80 | 14 | 14 |
     | sim: detached binaries on a smooth wave | 60 | 22 | 52 |
     | sim: 1–5 % eclipses by a 0.2–0.45 R☉ body on a larger star | 50 | 18 | 32 |
     | dev planets (data/dev_v3.csv, with files) | 97 | 4 | 4 |
     | dev false positives (same) | 83 | 24 | 23 |
     | used variable-star tests T2, T2′, T2″ (stars a fix could touch) | 54 | 3 | 3 |
     | used flipped tests T3′, T3″ (stars a fix could touch) | 260 | 13 | 13 |

     The simulation was run with (c1) on and before the two physical limits of (b); (c1) changed nothing in it and
     every wave-fix detection in it meets both limits. Without the limits T3″ rose from 6 to 9. On the nine T1″ misses
     with a detection (the stars the fixes were designed from) three are now called binaries: (b) 1, (c2) 2.
3. **Pass bars unchanged (§6, §12). Fallback unchanged (§14.5):** ≥ 90 % of detached and ≥ 80 % of all called binaries
   at any period, T2‴ and T3‴ pass, errors ≤ 2 %, edge check passes → the chain starts, periods "may be a harmonic".
4. **If T1‴ fails and the fallback does not apply (set by Julien before any round-4 result): no round 5.** The search
   runs with this round-4 configuration if T2‴ and T3‴ pass; otherwise with round 3, clean-up off. T1 is recorded as
   **failing the pre-set bar**, with the measured completeness (exact and "P or 2P") in the DEVLOG and paper notes. The
   choice is written once by the scoring to results/eb_search/RUN_CONFIG.json. Interpretations fixed now: a test with
   more than 2 % errors has not passed; the edge check is recorded, and the locked stage-A pile-up stop (§4.3) still
   applies; round 3 with the clean-up off has not itself been tested as a whole (T2″/T3″ passed with it on; the
   clean-up never changes a class directly), and its completeness is then T1″ rescored on pre-clean-up periods
   (detached 80/100, all 138/200).
   EW-like and "eclipse-like, not confirmed" detections go to a separate private lower-tier list for review
   (private/eb_search/list_lower_tier.csv); binary classes to list_binaries.csv. Neither is committed.
5. **Fresh tests, drawn after this lock** by scripts/eb_retest4_draw.py (copy of the round-3 draw, seed 20261226), none
   used before: T1‴ 200 catalogue binaries, T2‴ 200 VSX variables, T3‴ 1,200 flipped stars continuing the fixed order
   after T3″ (refuses unless T3′ and T3″ are rebuilt exactly). Batch 3 drops them at run time. Then stage A → B → batch
   2 → batch 3 as locked in §13.

## 16. Workers (Julien 2026-12-25) — replaces §13.5; speed only
4 workers at all times, also while the Mac is in use. 3 only while available memory (free + inactive + speculative) is
below 0.8 GB or the Mac swaps heavily, taken as ≥ 1 GB written to swap per minute (about 0.13 GB/min was measured with
3 workers in normal running); back to 4 after 3 clear one-minute checks in a row. A running star is never stopped for
this. Switches are logged in run.log and given in the daily report. Applied after the round-4 tests were scored, at the
start of stage A. No search rule, threshold, star order or storage floor changes; §13's test found 3 and 4 workers give
identical results.

## 17. More workers while the Mac is not in use (Julien 2026-12-25) — extends §16; speed only
In use: 4 workers, as §16. Away (no keyboard, mouse or trackpad input for 10 minutes): one more worker after every 3
clear one-minute checks in a row, up to 6, and only with ≥ 1.1 GB of memory available. Input again: back to 4 at the next
check. Guard at all times: straight to 3 below 0.8 GB available; one fewer per check, down to 3, while ≥ 1 GB/min is
written to swap. A running star is never stopped for this. The cap is 6 because the Mac (M3) has 4 fast and 4 slow cores
and 8 GB of memory; whether 5–6 are faster than 4 was not measured beforehand and is read from the run log. Switches are
logged and reported daily. No search rule, threshold, star order or storage floor changes; each star is a separate process.
