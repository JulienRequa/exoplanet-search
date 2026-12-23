# v3 hunt — plan, written before any run (2026-12-06)

Julien 2026-12-06: run frozen v3 (tag v3-freeze) once on each of three locked target lists, A → B → C, each reported
separately; the SSD holds the data; the comparison plan below is fixed before any run. Nothing here changes after
results are seen; anything added later is marked as added later.

## 1. Target lists (locked, data/hunt_v3_lists.lock, commit 92bef87)

Cuts for every list: period 0.5–10 d, depth > 2,000 ppm. Every list excludes every star (by TIC) of the v1 FP
sample, the 13 known-planet hosts, dev_v2, dev_v3, blind_v2 and blind_v3 (693 stars). Snapshot:
data/toi_2026-12-06.csv (ExoFOP, downloaded 2026-12-06, md5 9e4624db…).

| list | what | file | md5 | TOIs (stars) |
|---|---|---|---|---|
| A (main) | the v2 hunt list, unchanged | data/hunt_v2_targets_2026-11-25.csv | 684506ef… | 2,896 (2,891) |
| B (new) | TOIs added since the 2026-11-24 snapshot, TFOPWG PC or none yet (Julien 2026-12-06) | built after A finishes | locked then | — |
| C (ambiguous) | TFOPWG = APC, every TOI | data/hunt_v3C_apc_2026-12-06.csv | 4319bd2e… | 306 (306) |

- **List A disposition changes since 2026-11-24:** none. In the 2026-12-06 snapshot all 2,896 are still PC and every
  public comment is unchanged (ExoFOP's TFOPWG dispositions did not change for any TOI between the two snapshots).
  The list stays as is. The check is repeated with a fresh snapshot when A finishes (reported, list unchanged).
- **List B.** The first definition (TFOPWG = PC, added since 2026-11-24) gave 0 TOIs: the 8 TOIs added by 2026-12-06 have
  no TFOPWG disposition yet. Julien 2026-12-06: build B after List A finishes, from a fresh ExoFOP download — TOIs added
  since the 2026-11-24 snapshot, same cuts, TFOPWG PC or no disposition yet, every dev / blind_v2 / blind_v3 star
  excluded (scripts/hunt_v3_lists.py build_b). Locked with its md5 (a line in data/hunt_v3_lists.lock, which the runner
  reads) and committed before it runs. Order: A, C (started together), then B once locked.
- List C does not share any star with A, and no star of A or C is in a dev or blind sample.

## 2. Runner and guards

scripts/v3_hunt_run.py, with scripts/v3_hunt_mover.py (the one drive writer) and scripts/v3_hunt_driver.py (run
hours, restarts), plus the existing scripts/usb_reset_watch.py.
- **Refuses to start** unless every frozen .py file has its md5 in results/v3_freeze/MANIFEST.md5 (tested: a changed
  v3_verdict.py is refused), the list's md5 matches the lock (tested), and the list is not FINISHED. List B is
  refused until locked. The runner and mover md5s are written into RUN_STARTED at every start.
- **Analysis = the blind runner's star_one, unchanged** (same fetch, frozen v2 fit on 2 sectors, v3 checks at
  detection 16 / pixel 2 files / secondary 4 / density 16 / odd/even 8 sectors, verdict version 3, labels version 3).
  It reads only the Mac staging folder, never the drive.
- **Run once per list; resume = the same run.** A target with a saved "ok" result is never re-run or changed. Errors
  and timeouts are retried once at the end of the list. A target stopped at 07:00 had no result; it is redone from
  scratch at the next start.
- **Run hours:** weeknights 18:00–07:00, weekends any time. Driver started with `caffeinate -i`, detached.
- **Workers: 2** (the 8 GB Mac froze once today during a 1-process run; cause unknown; 2 instead of the blind run's 3).

## 3. Storage (ExoData on the SSD)

- Light curves and pixel files of every target go to ExoData/hunt_v3/<list>/ (mastDownload paths), written by one
  process in gentle mode: batches of 3 files, .part → fsync → rename, sync, 2 s rest; OUT/phase marks write /
  after_write for the USB reset watcher. Nothing outside ExoData is ever read or written.
- **Write-time USB reset** → DRIVE_STOPPED, the writer is killed at once and never writes again for that list; from
  then on files are deleted after each target (Mac process-and-delete). Tested with a simulated reset: writer killed
  mid-file, the waiting folders deleted, no more writes. A missing drive does the same.
- **Drive stop line 350 GB free:** below 365 GB free, pixel files are deleted after being measured (results kept),
  light curves still copied; below 351 GB nothing is copied. Tested.
  **Changed 2026-12-06 23:19 (Julien, storage only, during List A):** pixel files deleted below 315 GB free, copying
  stops below 300 GB free.
  **Changed 2026-12-23 (Julien, storage only, all lists finished):** pixel line 115 GB free, copy stop 100 GB free.
- **Mac above 9 GB free:** no new target starts below 10 GB; below 9 GB the run stops (progress kept).
- Per-target Gaia snapshots and EB cross-match files stay in results/v3_hunt_<list>/ on the Mac (not committed:
  ~220 MB for A); copied to ExoData at the end only with Julien's OK.

## 4. Comparison plan, List A vs the v2 hunt (fixed before the run)

Inputs: v2 = results/hunt_v2_2026-11-25.csv (frozen v2 hunt, 2026-11-25/26); v3 = results/v3_hunt_A/verdicts.csv.
- v2 classes: LIKELY FALSE POSITIVE → FP; PLANET CANDIDATE, PC (some checks weak or not run), CANDIDATE WITH WARNINGS
  → candidate; error (no 2-min data etc.) → not testable. v3 classes: planet candidate, needs follow-up, likely false
  positive, NOT_TESTABLE (or ERROR/TIMEOUT after the retry).
- **Table 1 — verdict changes:** v2 class × v3 class, counts for all 2,896 TOIs.
- **Table 2 — which checks cause them:**
  - v2 candidate → v3 likely FP: count per v3 strong FAIL (the `strong` field), and how many have only that one.
  - v2 FP → v3 planet candidate or needs follow-up: count per v2 FAIL check, with that check's v3 status (e.g. v2
    odd/even FAIL → v3 odd/even PASS at 8 sectors).
  - → needs follow-up (from either v2 class): count per follow-up reason (the `followup` field).
- **Pre-named subgroups**, v3 class counts for each: the 95 v2 odd/even-only FAILs (v3 recheck list); the 105 v2
  strong fakes and the 854 v2 clean candidates (results/hunt_v2_compare_2026-11-26/); the 499 v2 no-data TOIs.
- **Consistency check:** the runner also recomputes the frozen v2 verdict (2 sectors, MAST order as of the run date).
  Count how often it differs from the 2026-11-25 hunt verdict; differences are expected only where MAST's sector list
  changed (reported with the first-2-sector lists compared), never "fixed".
- Two counting versions, both reported: every target that ran; and the blind-test rule (v2 period mismatches left out).

## 5. False-positive fraction, every list (fixed before the run)

Same model as paper 1 (PAPER_NOTES R4, scripts/fp_fraction.py), with the blind_v3 rates of v3:
r = f·c + (1 − f)·(1 − k) → f = (r − (1 − k)) / (c − (1 − k)), where r = share of scored targets v3 calls likely
FP, c = blind_v3 fakes caught by v3 (43/79), 1 − k = blind_v3 planets called likely FP by v3 (9/98). Scored = v3
class in {planet candidate, needs follow-up, likely FP}, as the blind scorecard. Uncertainty: 200,000 draws, seed 0,
each rate from Beta(k + 1, n − k + 1), drawn in the order r, c, k; median and central 68% / 95% ranges.
Also reported (same draws): the expected false-positive share among v3's planet candidates,
f·q / (f·q + (1 − f)·p) with q = 12/79 (blind fakes passed as candidate) and p = 72/98 (blind planets as candidate),
and among needs follow-up (q = 24/79, p = 17/98).
- For List A, v2's own estimate (f = 0.207 with blind_v2 rates) is shown next to v3's for the same targets.
- Assumption stated with every number: blind_v3's planets and fakes are TOIs that TFOPWG already resolved; open
  candidates (A), and especially ambiguous ones (C), may be harder (fainter, fewer sectors), so the rates may not
  carry over. For C the estimate is reported but marked as the least certain.

## 6. Reporting and privacy

- Each list is reported on its own when it finishes: raw results committed first, then the comparison / FP-fraction
  numbers (scripts/v3_hunt_compare.py, written to sections 4–5 and committed before the hunt started; tested on list T).
- New flags (targets v3 calls likely FP, and new needs-follow-up targets) stay private: no ExoFOP posting until the
  expert check. Per-target lists go to private/ (gitignored); summaries show counts only. Pushing anything needs
  Julien's OK.

## 7. Estimates (from the blind run and today's dev test)

- **Time.** Dev test on the SSD setup: 8 targets in 6 min with 2 workers (≈45 s per target); blind run 200 targets in
  106 min with 3 workers. No-data targets (17% of A) are quick. A ≈ 30–40 h, C ≈ 3–4 h of run time. In run hours
  (Sunday night 11.5 h, weeknights 13 h each): A done about Wednesday morning, C Wednesday night, if MAST behaves.
- **Space.** ≈ 85–115 MB per target with data (pixel files ~90%). A ≈ 2,400 targets with data → 205–275 GB;
  C ≈ 270 → 23–31 GB; total ≈ 230–305 GB. The drive has 667 GB free → about 360–435 GB free at the end, so the
  365 GB pixel rule may switch on near the end in the worst case. The Mac holds only the staging folder (< 1 GB) and
  ~250 MB of snapshots.

## 8. Dev test (dev stars only, 2026-12-06)

List T = 8 blind_v2 stars (dev data since D1; data/hunt_v3_devtest.csv) through the driver, runner and writer with
real writes to ExoData/hunt_v3/T: 8/8 ok, same v3 class and same secondary, odd/even, pixel, density, size and tier
results as the final dev scorecard; 73 files (913 MB) on the drive, no partial files, staging emptied.
