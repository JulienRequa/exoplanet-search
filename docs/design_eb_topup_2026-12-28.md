# EB search top-up to 100,000 stars (Julien 2026-12-28)
Written and committed before any batch 3 or top-up result was looked at. The locked design (docs/design_eb_search_2026-12-23.md) is unchanged.

**Why:** batch 3 drops the test stars at run time, so stage A 3,347 + stage B 10,000 + batch 2 39,978 + batch 3 46,373 = 99,698. 302 more make 100,000.

1. **Stars:** the next 302 of the same fixed random order after batch 3's last position (100,030), in order, test stars skipped as in batch 3. None is
   picked by hand. Drawn once by scripts/eb_topup_draw.py into data/eb_topup_order_2026-12-28.csv (positions 100,031-100,334; 2 test stars skipped).
   The script refuses unless positions 1-100,030 rebuild the locked stage B, batch 2 and batch 3 files exactly; they did.
2. **Search:** exactly as batch 3: same code, settings, catalogue cross-check, network re-run, workers, pause and storage rules.
3. **When:** after batch 3 has ended, under the same time windows. The run needs its own stage name for these stars. That is added to eb_run.py only once
   batch 3 has ended (names and file paths only, no search rule), with the lock updated and logged, so the running search is not touched.
4. **Counting:** shown as its own line, "top-up", and included in the total of 100,000. Not part of the batch 3 comparison test.
5. If a star ends in an error or without data it is counted as such and not replaced. If the top-up does not run, 99,698 is reported.
