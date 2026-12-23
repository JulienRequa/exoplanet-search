# EB search: two rule proposals found in the dev test (2026-12-23) — waiting for Julien

Found while building, before any test (T1/T2/T3 not started). Dev stars only (24 from dev_v3: 12 TFOPWG FPs, 12
confirmed/known planets). Nothing here was tuned on test or run stars.

## P1. Single-sector stars can never be detected (halves test)
The locked detection rule reuses the sibling search's halves test, which splits the data **by sector** into two
halves. A star with one sector has no second half, so the test always fails, and the star can never have a
detection. This affects 4,951 of the 10,000 stage-B stars and 485 of the 3,347 stage-A stars.
**Proposal:** a one-sector star is split at its mid-sector data gap into its two TESS orbits (~13 d each; independent
data with the same purpose as two sectors). Same test, same thresholds. Stars with ≥ 2 sectors are unchanged.
Physics reason: the test asks "is the signal in two independent stretches of data?"; the two orbits are that.

## P2. Flattening makes fake secondary eclipses and halves the measured depth
The cleaning flattens each sector with a ~1-day window. The sibling search masked the known transits during
flattening; the EB search (which masks nothing, so that TOIs can be binaries) does not. Around a deep eclipse the
trend dips, and dividing by it (a) cuts the eclipse depth (a 1.46% eclipse measured 0.65%) and (b) leaves fake
dips about half a day before and after it, which the secondary scan finds as "secondary eclipses".
**Proposal:** after a detection, re-clean the light curve with that eclipse (and its secondary, once found) masked
**in the flattening only** (points kept), and do the twin rule, classes and shape test on that light curve. The
detection step itself is unchanged.
Physics reason: a trend fit must not see the signal it is meant to preserve (this is what pipeline.clean and the
sibling search already do for known planets).

## Dev result (24 dev stars, same code, both proposals off vs on)
| | off (as locked) | on (P1 + P2) |
|---|---|---|
| known planets classed EB-2/EB-T/EB-1/EW-like | 8 of 12 | 1 of 12 |
| dev false positives classed EB-2/EB-T/EB-1 | 3 of 12 | 6 of 12 |
| single-sector dev stars detected | 0 of 3 | 2 of 3 |
Time per star is unchanged (P2 adds one re-cleaning per detection, ~1–5 s).

## Options for Julien
1. Approve P1 and P2 (recommended): written into the lock before T1, then the tests run as planned.
2. Approve only one.
3. Keep the rules as locked: the tests run as is (T1 will likely fail on single-sector binaries; false
   secondaries make planets look like binaries).
