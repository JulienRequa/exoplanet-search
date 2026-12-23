# Sibling search on the 731 search-set stars — run rules: LOCKED 2026-12-21

Status: **LOCKED 2026-12-21 (morning), Julien: "I approve the search-run draft, sections 2, 4 and 5 as written. Lock it and commit before any re-test result is seen."** Locked while the phase-1c injection re-test was still running (progress counts only; no re-test rule result seen). Nothing here has run on the search set. md5 in docs/sibling_search_run.lock. Written as a draft on the
night of 2026-12-20 while the phase-1c eclipsing-binary checks (B-E1, B-E2) were still running, and committed
**before any of their results were seen** (progress counts only). Julien, 2026-12-20: "draft the sibling-search run
rules now (real-signal vetting with pixel, neighbour and Gaia checks on; noisiest-star handling; what's reported per
signal), written to work with either B3b or frozen v3."

What is already locked and is **not** changed here:
- The search itself: design_sibling_injection_test.md §3 (2026-12-09; scripts/sibling_search.py, md5 in
  docs/sibling_injection_test.lock), periods 0.5–10 d, two-halves test, up to 3 detections per star.
- The thresholds from rule T: normal 13.2, strict 30.1 (DEVLOG 2026-12-12; results/sibling_injtest/rules_final.json).
- The stars: data/sibling_search_set_2026-12-09.csv (731 stars, md5 a1d66c22…, data/sibling_split.lock).
- Frozen v3 (results/v3_freeze/MANIFEST.md5), frozen v2, pipeline.py's physics and math.
- Which classifier is used: the locked run order (design_sibling_B3b §5). B3b only if B-E1, B-E2 and the injection
  re-test all pass; otherwise frozen v3, with the S3 limitation as a dated deviation.
- Privacy (§8 of the injection-test design): per-star results in private/; new signals stay private, no ExoFOP,
  until the expert check and Julien's approval.

The choices below marked **[choose]** need Julien's answer. Every other item is my proposal; Julien may change any
of them before the lock.

---

## 1. The run
1. **Stars and order.** All 731 search-set stars, in search-set row order. Light curves: the SPOC 2-min files
   already on ExoData (read only), exactly as the search and the injection test used them.
2. **Per star.** Noise tier (§3.7 of the injection-test design), then the locked search (`sibling_search.run` with
   the star's tier threshold; known TOIs masked; up to 3 detections). Every detection is vetted (§2).
3. **Driver.** As the injection-test drivers: one child process per star, 3 workers, time cap 6 h per star and
   30 min per vetting, one retry, resume where it stopped, pauses when power or the SSD is gone (phone
   notification at once and every hour while paused), idle alarm (1 h of allowed time with no new result), md5
   guards on the frozen and locked files, Mac floor 9 GB.
4. **New downloads.** Only the pixel check needs new files: the target-pixel files of the first 2 distinct SPOC
   sectors (frozen v3's `fetch`, F.N_PIX = 2), for stars with at least one detection. They go to
   /Volumes/Extreme SSD/ExoData/sibling_search_tp/ (estimate: a few hundred MB). Gaia and catalogue queries use the
   frozen v3 code and are saved per star in private/.
5. **Cost (estimate).** The search takes about one search pass per star plus one per detection (≈ 20 s median,
   71 s worst for the calibration stars), so ≈ 4–12 CPU hours for 731 stars. Vetting is ≈ 2–5 min per detection.
   Expected total ≈ 1–2 days with 3 workers, including pixel downloads.

## 2. Vetting a real detection (all frozen v3 checks on)
The injection test held the pixel, centroid, neighbour-depth, RUWE and Gaia checks neutral, because an injection
cannot test them. A real signal can, so **all of them run, unchanged**:
- **Chain.** Frozen v3's per-star chain (`v3_blind_run.star_one`) unchanged, on the star's SPOC files, with the
  detection's period as the period hint (as in the injection vetting): v2 fit on 2 sectors, centroid and neighbour
  depth (v2), detection SNR and noise tier on up to 16 sectors, secondary eclipse, density, odd/even, size,
  grazing, the **pixel check** (difference image on the first 2 sectors' target-pixel files), **Gaia RUWE (G1),
  Gaia orbit at the period (G2), Gaia vs TIC radius (G3)**, the catalogue EB cross-match, then `v3_verdict` (class,
  strong failures, follow-up reasons, flags) and `fp_label`.
- **The known planets stay in the light curve during vetting**, exactly as in the injection test (frozen v3 finds
  the signal near the period hint, ±2%), so S2/S3's measured losses apply to these signals. Proposed check on that:
  the vetting fit must match the detection (period within 1%, epoch within ½ duration; the injection test's
  "recovered" rule). If it does not, the signal is reported as **"not vetted: vetting fit locked onto another
  signal"**, never as a candidate.
- **Classifier on top** (from the locked run order):
  - frozen v3: the reported class is v3's.
  - B3b (only if the locked order allows it): the reported class is B3b's. B3b can only move a "likely false
    positive" whose density failure is set aside or not supported (stage 1 / stage 2); it never makes a
    planet candidate. Frozen v3's class is always recorded next to it.
- **Density-only tag** (DEVLOG 2026-12-20, decided before any result): every detection frozen v3 calls "likely
  false positive" whose strong-failure list is exactly ["density FAIL"] gets the tag "density-only, re-vet with v4".
  Verdicts don't change. The list stays in private/.
- **Known limitations, reported, not fixed here.** The pixel check uses the 2-sector fit's timing (L8,
  docs/PAPER_NOTES.md). The density check's known problems (L7). The vetting was blind-tested only for depths
  > 2,000 ppm. S3 failed under frozen v3 (10.05% vs 10%), so with frozen v3 about 1 in 10 real shallow planets would
  be called "likely false positive".

## 3. Noisiest stars (tier 3, beta_2h > 2.0)
The locked search (§3.7) searches them but sets no threshold. **Julien chose (a), 2026-12-20: "low confidence only,
never a candidate," at the strictest threshold.** The rest of this draft waits for his confirmation (morning of 12-21).
- **(a) Recommended: searched, reported only as "low confidence".** A detection needs S* ≥ the strict threshold
  (30.1), the highest measured, plus the usual two-halves and ≥ 3 transits. These signals are vetted the same way,
  but listed separately, never called a sibling candidate, and left out of the summary counts (no false-alarm rate
  was measured for tier 3). Reason: v3 does the same for its noisiest stars (low-confidence only).
- (b) Searched, S* recorded, but no detection is reported at all (most cautious; tier-3 stars add nothing).
- (c) Not searched (they are counted and listed as skipped).

## 4. What is a "sibling candidate"
A detection is a **sibling candidate** if all hold:
1. tier normal or strict, S* ≥ that tier's threshold, ≥ 3 transits with data, two-halves test passed (the locked
   search's own rules);
2. the vetting fit matches the detection (§2);
3. reported class "planet candidate" or "needs follow-up";
4. not an alias of a known planet on the star: period not within 1% of k/m × a known TOI's period for k, m ≤ 4
   (flagged as "alias of TOI x.01" and reported, not a candidate);
5. period not within 2% of a TESS orbit harmonic (6.85 d is the only one inside 0.5–10 d; v3's "systematic"
   label uses 6.85, 13.7 and 27.4 d), restated here.
Everything else is reported in its own category (§5) and never deleted.

## 5. What is reported per signal (private/, never committed)
private/sibling_search/<TIC>.json, one record per detection:
- search: TIC, iteration (1–3), P, t0, duration, depth, SNR (S*), transits with data, depths of the two halves and
  their errors, noise tier and beta_2h, threshold used;
- vetting: frozen v3 class, strong failures, follow-up reasons, flags, fp_label, every check's status and value
  (secondary, odd/even, density, size, grazing, centroid, neighbour depth, pixel, G1, G2, G3, catalogue EB match),
  whether the vetting fit matched the detection;
- classifier: B3b class and its stage-1 / stage-2 reasons, if B3b is in use; the density-only tag;
- context: the star's known TOIs (number, periods, dispositions), alias flag, other TOIs or catalogue entries at
  the period;
- category: sibling candidate / needs-follow-up-only / likely false positive / low confidence (tier 3) / not vetted.
Also per star (private/): tier, S*, number of detections, run time, any error.

**Public (committed): counts only.** Stars searched, by tier; detections by category; the expected number of false
alarms (0.1% per star per tier → about 0.7 over ~700 tier-1/2 stars) next to the number found; the injection test's
sensitivity map for completeness; the S3 limitation. No star, TOI or candidate is named in any committed file.

## 6. After the run
1. Report counts and wait for Julien.
2. Sibling candidates go to the expert check (as for the hunt flags). Nothing goes to ExoFOP before that and
   Julien's approval.
3. 10–50 d (phase 2) needs its own test and rules; nothing here covers it.

## 7. Lock record
- §3 answered (option a, 2026-12-20). §2, §4 and §5 approved as written (Julien, 2026-12-21). No other change.
- Then: build the driver, dev-test on dev stars and scratch folders only. Start: Julien, 2026-12-21: when the re-test
  finishes, follow the locked order without waiting: all of B-S2, B-S3, B-H pass → search with B3b; any fail →
  search with frozen v3, with the S3 deviation note and the density-only tag; anything off (errors, crash, mismatch
  with the lock) → start nothing and wait.
- Amendment 1 (Julien, 2026-12-22, before any search result). (a) The auto-start held on 1 vetting error in the
  re-test (a VizieR read timeout, 1 of 6,000); Julien overrode the hold and started the search with B3b.
  (b) During the search, a vetting that fails only because a server did not answer (timeout or connection error)
  is marked "not vetted (network)", the search keeps going, and those are re-run once at the end with the same
  frozen code; the count is reported. Our own time caps are not network failures. No rule, threshold or
  classifier changed.
