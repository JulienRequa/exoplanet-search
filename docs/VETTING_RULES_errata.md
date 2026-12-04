# VETTING_RULES.md v2 — errata (written 2026-12-03)

VETTING_RULES.md is frozen and is **not** edited. This note lists the six places where the frozen code does something
that the rules file doesn't say, or says differently. **The code is what ran**, in the blind test and in the hunt, so
the paper follows the code.

Line numbers refer to the files at tag `v2-freeze` (commit 46b253d). The current `pipeline.py` and `VETTING_RULES.md`
are identical to the tagged versions (checked with `git diff v2-freeze` on 2026-12-03), so the lines are the same in
the working copy. "VR" means VETTING_RULES.md.

These were first listed in the Methods report of 2026-12-02. No result changes: this note only describes what ran.

| # | Topic | VETTING_RULES.md says | Code does | Code |
|---|---|---|---|---|
| E1 | Neighbour search radius | Neighbours within **2.5 px** (VR line 37). | Queries the TIC within **(2.5 + 0.5) px = 3.0 px (63″)** of the target. It then applies no distance cut, only the ≤ 7.5 mag-fainter cut, so neighbours out to ~3 px are tested. `ND_RADIUS_PX = 2.5` is the constant. | `pipeline.py:815` (`ND_RADIUS_PX = 2.5`), `:867-868` (`radius=(ND_RADIUS_PX + 0.5) * 21 / 3600`), `:880` (magnitude cut, no distance cut) |
| E2 | Density: WEAK vs FAIL | FAIL if the ratio is < 0.5 or > 2 at > 3σ; WEAK if the transit density error is > 50% (VR line 33). It doesn't say which wins. | **WEAK is checked first.** A star whose transit-density error is over 50% is WEAK even when its ratio is far outside 0.5–2. | `pipeline.py:956-961` (`if weak: … elif (ratio < 0.5 or ratio > 2) and dsig > 3: FAIL`) |
| E3 | Grazing can be N/A | Grazing: never FAIL; WARN if grazing is preferred at > 3σ (VR line 35). Only WARN or PASS are listed. | **N/A** when the forced non-grazing fit fails. | `pipeline.py:972-973` (`("Grazing", "N/A", "… (forced fit failed)")`) |
| E4 | Odd/even and centroid N/A cases | Odd/even: "N/A if too few transits" (VR line 31). Centroid and neighbour depth list no N/A case (VR lines 36-37). | Odd/even is also N/A when **no single sector has both odd and even fully covered transits** (each sector needs both parities; differences are combined within sectors). Centroid is N/A with no usable centroid data. Neighbour depth is N/A with no centroids, catalogue or WCS. | `pipeline.py:570-573` (`needs both parities`), `:948` (odd/even N/A), `:978-979` (centroid N/A), `:992-993` (neighbour depth N/A) |
| E5 | When the b profile scan runs | "Profile scan when b is at a bound" (VR line 25). | Runs only when b is flagged at a bound **and** b < 0.5, i.e. the lower bound only. No check uses its result; it only goes in the report. | `pipeline.py:1085-1088` (`if "b" in flags and popt[4] < 0.5:` → `profile_b`) |
| E6 | "Wrong period" cutoff | BLS searches **±2%** around the catalogue period (VR line 15). VR doesn't state the cutoff for excluding a star as "wrong period". | A star is excluded as "wrong period" when the fitted period differs from the catalogue period (or its 2× or ½×) by **1% or more**. So a star can be found inside the ±2% search window and still be excluded (e.g. TOI 643.01, 1.0% off). | `pipeline.py:1130-1135` (`period_match(P, P_pub, tol=0.01)`), `pipeline.py:186` (`search_near(…, tol=0.02, …)`), `dev_set.py:84` (exclusion when `P match` is not yes / 2× / ½×) |

## Effect on reported numbers
None. Every reported v2 number (dev, blind, hunt) came from this code. The errata only change how the method is
described.

## For the paper
- Methods text should give the code's behaviour: 3.0 px neighbour search, WEAK before FAIL for density, Grazing and
  centroid N/A cases, the b scan only at the lower bound, and the 1% period-match cutoff with the ±2% search window.
- Cite this file (and the tag) as the record that VETTING_RULES.md was not changed after the freeze.
