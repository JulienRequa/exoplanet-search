# Paper 2 background steps on the finished 100,000-star search (rules locked 2026-12-31)

Julien approved these three steps and the rules below "exactly as written" on 2026-12-31. They were committed before any of
the steps ran. No detection rule, class rule or threshold changes. Order: (c), then (a), then (b); one report at the end.

## Locked rules (as approved)

**(a) Source check**
- Use the first two sectors, in time order, that should contain at least 3 eclipses. They are chosen from the timing alone,
  before looking at any pixels.
- The check, its limits and the two-sector maximum stay the same.
- Each signal gets one try, and only network failures are repeated.
- Original labels are kept, with new results in a separate column.
- The batch 3 test isn't rerun or changed.

**(b) Tables and figures**
- The list of tables and figures is fixed first, using the final cross-check labels.
- Rates are "signals found per 10,000 stars searched", not how common binaries really are.
- Periods are marked as possibly half or double the true one.
- Public files hold only counts and coarse sky maps. Anything showing single stars stays in `private/`.

**(c) Pre-screen**
- It sorts signals but never gives a verdict.
- The groups are fixed first: period agrees with the catalogue (including half or double), period disagrees, or the catalogue
  has no period.
- Planet hosts are sorted by whether our period matches the listed planet. None is called a false positive without Julien's
  review.
- The neighbour list only shows which stars are bright enough to cause the signal.

## How each rule is carried out (fixed before the run; no new rule)

**(a)** Signals: the 449 with final label "no match in any catalogue" and first label "new, source not checked".
- Sectors: every sector with a 2-minute file in the MAST list of 2026-12-23. Eclipses expected in a sector: whole numbers n
  with t0 + nP between 0.3 and 26.5 days after the start time in the file name.
- Check: frozen `pixel_v3`, version 2, with the recorded t0, period, duration and depth. Only the choice of sectors differs
  from the search.
- Counted before the run: the rule gives **17** signals at least one sector that was not checked before (26 pixel files).
  The plan said about 31; that estimate was wrong, because it also counted 16 signals for which the rule picks the same two
  sectors again. The same files in the same check give the same answer, so those 16 are not run and stay "source not
  checked". The rule is not changed to reach them. The other 416 have no unused
  sector that qualifies: 409, plus 7 whose star is too close to a bright one ("crowded").
- New column: PASS or WEAK → "new binary candidate"; FAIL → "neighbour, new"; CANNOT_RUN → "source not checked" (the same
  mapping as the search).

**(b)** Tables: T1 signals by class and stage; T2 first label by final label; T3 rates per 10,000 stars by stage (binary
classes, EW-like, unmatched new binary candidates, source not checked) with 68 % Poisson ranges; T4 source-check results before
and after (a); T5 pre-screen group counts. Figures: F1 period histograms by class; F2 rates by stage; F3 sky map of stars
searched and F4 sky map of signals, in coarse cells; F5 final labels by class.
- Stage A (known TOI hosts) is shown apart: it is not a random sample. No cause is claimed for differences between batches
  (the batch 3 test result was "unresolved").
- Sky cells with 1 to 4 signals are shown as "1–4", so no single star can be picked out.

**(c)** Signals: the 838 with final label "known variable, not listed as eclipsing" and the 69 "planet host or TOI/CTOI".
- Catalogue entries: those within 21″ already saved by the cross-check. Period agreement: the existing function (0.5 % of P, P/2,
  2P, P/3, 3P). Any agreeing entry → "agrees"; else any entry with a period → "disagrees"; else "no period".
- Planet hosts: the same three groups, using the listed TOI/CTOI periods.
- Within a group: signal-to-noise, highest first.
- Sheet: catalogue entries, and the light curve folded at P/2, P and 2P. Light curves come from the SSD only; a missing one is
  listed as missing, not downloaded.
- Neighbour list (the signals (a) cannot settle): TIC stars within 60″ whose light, if it vanished completely, could make the
  observed depth: 10^(−0.4 ΔTmag) ≥ depth. How much of that light falls in the aperture is not considered, so it is an upper
  limit. Being on the list is not evidence that the star is the source.
