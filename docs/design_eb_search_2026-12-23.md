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
