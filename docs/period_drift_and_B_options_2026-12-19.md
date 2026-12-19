# Period drift in real results, and B1 / B2 / B3 for the sibling search (2026-12-19)

Diagnostic only. Nothing was re-run, locked or changed; data/blind_v3* was not opened. Counts come from
results/period_drift_diagnostic_2026-12-19.md (scripts/period_drift_diagnostic.py); per-target tables are in
private/period_drift/.

**How it's measured.** For each fit and each sector that fit used, I compare where the real transit is (catalogue
epoch and period) with where the fit's period puts it. **Smear** is how far apart, in transit durations, the real
transits land in the fit's fold. Above 1, they no longer line up: the fold is smeared. A period off by a whole cycle
across a data gap lines up again and is not counted. Fits at 2×, 3× or ½ of the catalogue period are counted
separately, and so are cases where the catalogue's own epoch error is too large to judge. Sector times are
approximate (a few days of error changes almost nothing).

## 1. Did v3's refit smear the fold on real stars?
**Dev stars (448), v3's 16-sector fit** (used for detection SNR, noise tier and density):
- Fine 377, partly smeared 4, **smeared 16 (3.6%)**, catalogue too uncertain 48, no fit 3.
- **Total loss of the transit (SNR exactly 0): 2.** In the injections it was 488 of 5,545 (8.8%), because they
  were much shallower (median 463 ppm for those cases).
- Smeared, by truth and v3 class: **planets 7** (needs follow-up 5, likely false positive 1, candidate 1);
  **false positives 9** (likely false positive 5, follow-up 4).

**v3 hunt (lists A, B, C; 3,202 targets).** The 16-sector fit's period wasn't saved for the hunt, so partial smear
can't be measured there. What was saved:
- **Total loss (SNR 0): 2** of 2,679 16-sector fits. One is likely false positive (density was its only strong
  failure, and it was also sent to follow-up for "SNR 0.0"); the other is needs follow-up.
- **Rough estimate only:** at the dev rate of 3.6%, about 95 hunt verdicts could sit on a smeared 16-sector fit.
  On dev, those split mostly between needs follow-up and likely false positive.
- **Pixel check:** v3 finds the transits for the pixel check with the *2-sector* fit's ephemeris. That ephemeris is
  smeared over the pixel sectors for **83 hunt targets**: pixel PASS 30, WEAK 12, CANNOT_RUN 38, **FAIL 3**. All 3
  are likely false positive with the pixel FAIL as a strong failure: alone in 2 (those verdicts **could** be wrong),
  with size and neighbour depth in 1.
- **NOT_TESTABLE (523):** the 2-sector fit failed outright, so drift can't be measured. Drift doesn't create this
  class.
- So, verdicts drift **could** have affected in the v3 hunt: about 2 measured (total loss), 2 via the pixel
  check, and roughly 95 estimated (partial smear). None are confirmed without a re-run.

## 2. Does frozen v2's refit drift too?
**Yes, the same mechanism.** v2 finds the period by searching ±2% around the catalogue period in **one** sector,
then times the transits sector by sector. For shallow or noisy transits that timing fails, and the period stays
off. Over its own 2 sectors (which can be years apart):
- **Dev stars:** smeared 16 of 448 (3.6%). **blind_v2** (paper 1's blind test): 7 of 187 (planets 2, false
  positives 5).
- **Frozen v2 hunt (paper 1):** **smeared 66 of 2,892 (2.3%;** about 3% of the 2,397 fits that ran). Their v2
  verdicts: 31 likely false positive, 35 planet candidate. *(Corrected 2026-12-19 from 75 / 38 / 37: the first count
  assumed v2 always fitted 2 sectors; some v2 fits used 1.)*
- **blind_v2 planet losses (paper 1, L7):** of the 9 planets v2 called likely false positive, 2 sit on smeared
  fits. One is the period-mismatch case already excluded from the blind rates (SNR 1.8). The other is borderline
  (smear 1.06) and failed odd/even. **The 2 density-only losses that L7 counts are on well-aligned fits** (smear
  0.3 and 0.0), so L7's density statement stands.

**Effect on paper 1:** **Limitations only.** v2 is frozen and its numbers were recorded as is. The blind-test rates
don't move: at most 1 counted planet loss (the borderline odd/even case) is touched. Suggested new limitation,
**L8** (not yet edited into PAPER_NOTES; your call):
> *v2 refits the period from a one-sector search. For about 3% of hunt targets (66 of 2,892) the fitted period does
> not line up the catalogue transits across v2's two sectors, so the shape checks on those fits (odd/even,
> density, secondary) are less reliable. In the blind test this touches at most 1 of the 8 counted planet losses.*

## 3. Comparison for the sibling search
Phase-1 injection facts: likely false positive 557 = density-only on fits that lost the transit **333** + other
strong failures on those fits 11 + density-only on intact fits **92** + other strong failures on intact fits 121.

| | B1: density profile rule | B2: period guard | B3: both |
|---|---|---|---|
| **What it does** | For likely-FP signals whose only strong failure is density: measure density's real error bar by profile likelihood; consistent within 3σ → needs follow-up | Every vetting fit used for a verdict (16-sector: SNR, tier, density; 8-sector: odd/even; 4-sector: secondary; 2-sector: pixel ephemeris) must keep its period within the search period's tolerance: **\|P_fit − P_search\| ≤ T14 × P / span** (the change that slides the transits by one duration over that fit's data). A fit outside that has lost the signal: its shape checks can't count as strong → needs follow-up ("vetting fit lost the signal") | B2 first; B1 on any density FAIL left on fits that pass B2 |
| **Physics reason** | Shallow transits: a/R★, b and Rp/R★ trade off, so the covariance error bar is too small. Profile likelihood measures the real range (same method as the grazing check). Also covers lost fits indirectly. | The search period comes from all sectors (years of data), so it's precise to about T14 × P / span. v3's refit starts from one sector and can drift. A fold that doesn't line up the transits doesn't describe the signal, so no shape test on it means anything. No tunable number: the tolerance is one transit duration over the fit's own data. | Two separate flaws (lost fits; wrong error bar on intact fits), each fixed by its own physics. |
| **Covers** | Density only, on lost **and** intact fits | **All** shape checks and the pixel ephemeris, but **only lost fits** | Both |
| **Pros** | One check; fixes density's error bar wherever it's wrong | Targets the main cause directly; protects every check, not just density; cheap (no refits); also useful as a warning on real data (the same problem exists in v3 and v2) | Fixes both known causes; the strongest physics case |
| **Cons** | Leaves odd/even, secondary and pixel results from lost fits untouched; 61 refits per case; the red-noise factor makes it more lenient, so the EB catch needs checking | Leaves density's too-small error bar on intact fits (92 phase-1 density-only calls); sibling_vet must save every fit's period (a new dated version of a locked script); could let a drifting EB through (EBs are deep and rarely drift: 9 of 218 dev fakes smeared) | Two new things to justify, lock and test; most code; harder to explain; more paths for EBs to slip through (B-E1 and B-E2 test the combined rule) |

Phase-1 numbers above are only to show **what each option addresses**. Picking an option by how many phase-1 calls
it would remove would be tuning on test data, so neither option is scored on phase 1. The fresh-star re-test decides.

**Which I'd lock: B3.** Both flaws are real, each has its own physics reason, and neither depends on a number picked
from phase 1. B2 is the more important half: it addresses the cause behind most of the false calls, and it's the
same weakness found in the v3 hunt and in v2. B1 handles what's left on fits that kept the period. Running both
under one set of locked rules costs no extra test time, since B-E1 and B-E2 check the combined rule's eclipsing-binary
catch. If you'd rather keep it simpler, **B2 alone** is my second choice. B1 alone is last: it leaves the other
checks running on fits that lost the signal.

## 4. Your decisions so far (2026-12-19)
- The 100 test stars stay in the search set: recorded.
- The eclipsing-binary checks (B-E1, B-E2) run alongside the re-test: recorded.
- Waiting on: B1 / B2 / B3, the L7 sentence, and (new) the L8 sentence.
