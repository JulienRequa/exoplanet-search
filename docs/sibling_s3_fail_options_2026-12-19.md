# Sibling injection test phase 1: S3 failed — what the locked rules say, and the options (2026-12-19)

Nothing here is decided or started. No rule, threshold or frozen check has changed. Numbers come from
results/sibling_injtest/rules_final.json and results/sibling_injtest/S3_DIAGNOSTIC.md
(scripts/sibling_s3_diagnostic.py, diagnostic only).

## What the locked rules say (docs/design_sibling_injection_test.md §5, locked before the run)
- "If any rule fails, the search set is not searched."
- "A change is a new, dated version committed before it is re-tested on new seeds."
- "S3 is never fixed by changing a frozen v3 check: a failure is reported and Julien decides whether that check is
  advisory for shallow signals."
Julien's added rule for any fix: a physics reason, new locked rules, and a fresh test on **new stars** (stricter than
"new seeds").

## What the diagnostic found
- **Density check causes 79% of the false-positive calls** (442 of 557; 425 by density alone). Secondary eclipse 45,
  odd/even 43, size 27. Pixel, centroid and Gaia checks are held neutral in this test, so they can't cause any.
- Without the density-only calls the false-positive rate is **about 2.3% in every depth bin**: flat with depth.
  Only density gets worse for shallow signals (16% in the shallowest bin vs 4–5% for deep ones).
- It follows **signal strength, not orbit geometry**: density FAIL is 23% when the vetting fit's SNR is below 15,
  and 2–4% above SNR 20. It barely changes with impact parameter b (7–9% in every b range).
- It is **spread over many stars** (105 of 143 stars have at least one; no star fails on half its injections), so it
  isn't a few stars with bad stellar values.
- **Eccentric vs circular cannot be split**: all phase-1 injections were circular (design §4). Real eccentric planets
  would make density fail *more* often, not less, so this test's 10% is a best case for the density check.
- Something to understand before any fix: vetting SNRs bunch below 15 (1,464 found injections) with few at 15–20
  (125). That may come from how the vetting fit measures SNR, so the right cut should come from physics, not
  this table.

**Correction (later 2026-12-19, docs/design_sibling_density_profile_2026-12-19.md):** most density FAILs (341 of 442) come from vetting fits that lost the transit (depth 0, period drift), not from ordinary low-SNR scatter; the SNR < 15 group above is mostly these.

**Physics reason (to check, not yet adopted):** the density test turns the transit's duration and ingress shape into
a stellar density. At low SNR the ingress is barely resolved, so the fitted a/R★ (and density) scatters widely and real
planets land outside the allowed window. The expected scatter grows roughly as 1/SNR (Seager & Mallén-Ornelas 2003;
Carter et al. 2008 ingress-time precision), so a check with a fixed window will reject more real shallow planets.

**Related history:** on 2026-12-06 "density → follow-up" for *all* signals was tested and NOT adopted (D3 failed: fakes
caught 125 → 113). Density catches real eclipsing binaries, so any change has to keep that.

## Honest options for the sibling search

| | Option | Pros | Cons |
|---|---|---|---|
| **A** | **Stop here.** Don't search the sibling set. Report phase 1 as a result in paper 2: search works (S1, S2, M, L pass) but the v3 density check costs about 1 in 6 shallow planets. | Cleanest. No new test. A real, useful finding about vetting limits. Paper 1 unaffected. | No sibling discoveries. |
| **B** | **The locked route: density becomes "advisory" for weak signals in the sibling search only.** Below a SNR cut set from the physics formula (and from dev stars or simulation, never these results), a density FAIL means "needs follow-up" instead of "likely false positive". v3 itself stays frozen. New dated rules, locked, then a fresh injection test on new stars, plus an eclipsing-binary check that density still catches fakes. | Fixes the cause the diagnostic found. Named in the locked rules as Julien's call. Keeps other checks (about 2.3% loss, well under 10%). | More fake signals reach "needs follow-up", so more checking work. Needs a new test: about a week of running. Must also re-show it still catches eclipsing binaries (the 12-06 test failed that). |
| **C** | **Search only deep signals** (e.g. ≥ 600 ppm, where bins pass), unchanged vetting. New rules, fresh test on new stars. | No vetting change. Simple. | Throws away the small planets that are the point of siblings. The cut is picked from these results, so the fresh test must confirm it, and overall S3 is near the limit there too (about 7–9%). |
| **D** | **Raise the search SNR threshold** so fewer weak signals reach vetting. New thresholds, full re-test (T, S1, S2, S3) on new stars. | No vetting change. Weak signals are where density fails. | Fewer detections. Repeats the whole test, the slowest option. Weak signals the search still finds may still fail density. |
| **E** | **Search anyway and report S3 as failed.** | Results sooner. | **Breaks the locked rule** ("the search set is not searched"). Not honest. Listed only to rule it out. |
| **F** | **Re-run the same test on new stars, unchanged, hoping it passes** (10.05% is just over 10%). | — | **Not honest**: re-testing until it passes. A pass would be luck; shallow bins fail by a clear margin (17.9%, 16.2%). Listed only to rule it out. |

Re-vetting the 15 VizieR-timeout errors can't change the result (even all clean gives 10.02% overall, and the bins
still fail).

Paper 1 (frozen v2, hunt, flagged FPs) does not depend on this test.
