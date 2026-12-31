# Stage B against batch 2: new, unmatched binary signals (2026-12-27, counts only)
Batch 2 = stars finished by 07:15 Dec 27 (14,647 ok) against stage B (10,000). Both are cuts of one shuffled list. No rule changed.

| after the cross-check | stage B | batch 2 | p (Fisher) |
|---|---|---|---|
| new binary candidate | 9 (9.0 per 10,000) | 28 (19.1) | 0.045 |
| new, source not checked | 33 (33.0) | 82 (56.0) | 0.010 |
| both | 42 (42.0) | 110 (75.1) | 0.001 |
| stars with at least one | 37 | 94 | 0.004 (20,000 shuffles) |
| all binary-class signals, known or not | 209 (209.0) | 306 (208.9) | – |

Ruled out or not supported:
- Outages and incomplete look-ups: all 152 unmatched signals looked up again, mixed and in a new order: 152 of 152 same entries, none matched.
  (A first repeat of all 247 "new" signals failed on ATLAS, HTTP 404, so it could not give outcomes; ATLAS answered in the second.)
- Data: all listed files used (at most 6 sectors) for every star; same sector counts (mean 2.87 / 2.81), brightness, temperature, radius.
- Search: catalogued periods recovered 67 of 73 and 99 of 103 (TESS EB stars).
- Catalogued binaries among the stars: 92 and 85 per 10,000.
- Code changes: batch 2 was 73 per 10,000 before the look-up fix, 55 between the fixes, 78 after the download fix.
- Pixel check: 9 of 42 and 28 of 110 unmatched signals became "candidate" (p 0.68).
Where the excess is: stars of Tmag 8-12 (23 → 59 per 10,000), under 5 solar radii (18 → 45). Seen after the fact, so not evidence of a cause.
Caveats: 126 batch 2 stars waiting for their re-run are left out; each has a signal, so batch 2's rates are slightly low. Many tests were run.
Stars finished since 07:15 (4,008), first labels only: 79.8 "new" per 10,000 against 103.8 before 07:15.

**Reading:** no processing cause found. The candidate gap alone (9 against 28) is borderline for chance; the gap for both labels together is
larger than chance usually gives and stays unexplained. Fixed now, before seeing them: when batch 2 ends, repeat the "both" comparison
once, using only batch 2 stars finished after 11:15 Dec 27 (the first labels of 4,008 stars finished 07:15-11:10 were already seen), against stage B, with the same cross-check and Fisher test (p < 0.05).

## Added diagnostic: observing sectors (asked for by Julien, written 2026-12-27, before the repeat test runs)
Not part of the test fixed above, which stays exactly as written. No pass/fail and no p-value; it can only suggest a reason. No sector split of
stars or candidates had been looked at when this was written. Run once, right after the repeat test: `sector_check.py` (counts only).

**Question:** what share of each sample's stars, and of its new candidates, has 2-minute TESS data only from after a catalogue's last sector?

| TESS catalogue | sectors covered | data |
|---|---|---|
| TESS EB catalogue (Prša+ 2022) | 1-26 | 2-minute |
| OBA binaries (IJspeert+ 2021) | 1-26 | full-frame images |
| EA-type binaries (Shi+ 2022) | 1-45 | 2-minute |
| TESS Ten Thousand (Kostov+ 2025) | 1-82 | full-frame images |

- "Recent only" = the star's first 2-minute sector is after 26 (main line), after 45, or after 82 (past all four).
- Samples: stage B; batch 2 to 07:15 Dec 27; batch 2 after 11:15 Dec 27 (the repeat-test stars).
- For each: share of all stars; share of new binary candidates, of "new, source not checked", and of both, after the cross-check; and
  both labels per 10,000 stars among recent-only stars and among the others.
- Reading: sectors could help explain the gap only if batch 2 has clearly more recent-only stars than stage B, or if the gap sits in them.
  If recent-only stars have a higher rate in both samples alike, that explains why candidates are new, not why the batches differ.
- Limits: the other catalogues (Gaia, VSX, ASAS-SN, ZTF, ATLAS, Kepler) have no TESS sector limit, so they are outside this split. A star with
  recent 2-minute data only may still have been in earlier full-frame images, so for IJspeert+ and Kostov+ "past coverage" is an upper limit.

## Fixed before the repeat test ran (2026-12-28, batch 2 not yet ended, no result looked at)
The network re-run at the end of batch 2 gives 307 stars a new record time. 144 of them were first tried before 11:15 Dec 27, and stars only
get a re-run if they already have a signal, so counting them as "finished after 11:15" would raise batch 2's rate by itself. The test is
therefore reported twice (`repeat_test.py`): as written (record time) and with re-run stars placed by their first try. The gap counts as
repeated only if both give p < 0.05. The sector check places re-run stars by their first try.

## Results, run once 2026-12-28 12:11 (repeat_output.txt, sector_output.txt)
All 535 "new" signals had a cross-check outcome and every catalogue answered.

| both labels, after the cross-check | stage B | batch 2, fresh stars | p (Fisher) |
|---|---|---|---|
| as written (record time) | 42 of 10,000 (42.0 per 10,000) | 154 of 21,271 (72.4) | 0.0012 |
| re-run stars by first try | 42 of 10,000 (42.0) | 143 of 21,127 (67.7) | 0.0056 |

**The gap repeated: p < 0.05 both ways, so it counts as repeated under the fixed rule.** Limit: both tests use the same 10,000 stage B stars. If stage B
drew few such signals by chance, the repeat would show the gap again. It shows that batch 2's rate holds (75, then 68), not that the two
samples differ in kind. Only stars outside both can tell. No cause found.

Sector check (no pass/fail), first seen after sector 26: 61.0 % of stage B stars, 61.1 % of the fresh batch 2 stars (after 45: 36.3 and 36.0 %; after 82:
13.0 and 13.2 %).

| | stage B | batch 2 fresh |
|---|---|---|
| new binary candidates first seen after sector 26 | 8 of 9 | 32 of 36 |
| both labels per 10,000, stars first seen after sector 26 | 47.6 | 57.3 |
| both labels per 10,000, other stars | 33.3 | 84.0 |

Sectors do not explain the gap: the shares of recent stars are the same, and the gap is mostly in the older stars. They do suggest why the candidates
are new: about 9 in 10 were first seen after the TESS EB catalogue's last sector.

## Batch 3 comparison test (Julien asked; fixed 2026-12-28 13:30, before any batch 3 label was looked at)
Batch 3 shares no star with stage B or batch 2, so it can tell which of the two is unusual. Script: `batch3_test.py`, tested on made-up numbers only.
- **What counts:** "unmatched" = either "new" label with no match after the same catalogue cross-check, as in the repeat test.
- **Stars:** batch 3 stars whose first try ended after 14:00 Dec 28 (re-run stars placed by first try). Batch 3 already had 1,457 stars done when
  this was written, past the 1,000 aimed for; leaving out everything before the commit keeps the test clean. Seen so far: only that the first
  3 stars had no detections. The 302 top-up stars are not included.
- **Test:** two Fisher tests, two-sided, p < 0.05 each: against stage B (42 of 10,000) and against all of batch 2 (281 of 39,978 = 70.3).
- **When:** once, after batch 3 and its network re-run end and a cross-check round has run with every catalogue answering.

| batch 3 rate per 10,000 | and the tests | reading, fixed now |
|---|---|---|
| near 70: 63 or more | differs from stage B, not from batch 2 | stage B was probably a low draw |
| near 42: 49 or less | differs from batch 2, not from stage B | batch 2 is the odd one |
| anything else, such as 49-63, or different from both (above about 82, below about 30) | – | unresolved |

49 and 63 are the outer quarters of the range from 42 to 70. Daily reports may show batch 3's provisional counts; the rule does not change with them.
No reading explains a cause, and none changes a label or the search.

## Batch 3 comparison test: result, run once 2026-12-31 (batch3_output.txt)
All 909 network failures of batch 3 recovered, and in the last cross-check round (2026-12-31 00:20-00:54) every catalogue answered.

| | both labels, after the cross-check | per 10,000 | p against batch 3 (Fisher) |
|---|---|---|---|
| stage B | 42 of 10,000 | 42.0 | 0.027 |
| batch 2 | 281 of 39,978 | 70.3 | 0.079 |
| batch 3 (first try after 14:00 Dec 28) | 268 of 44,394 | 60.4 | – |

**Reading under the fixed rule: unresolved.** Batch 3 differs from stage B and not from batch 2, but its rate is between 49 and 63, so the "stage B was
probably a low draw" line (63 or more) is not met. New binary candidates alone: 9, 74 and 71 signals. No cause found; no label or search changes.
