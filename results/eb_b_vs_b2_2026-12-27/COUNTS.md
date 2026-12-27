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
