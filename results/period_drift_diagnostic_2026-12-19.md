# Period-drift diagnostic — stored records only (2026-12-19)

Diagnostic only: nothing re-run, no rule changed, data/blind_v3* not opened. Counts only; per-target table in private/period_drift/. Method and sources: scripts/period_drift_diagnostic.py header.

smear = how far apart (in transit durations) the real transits land in the fit's fold, across the sectors the fit used. > 1: the real transits no longer line up in the fold (smeared). A period off by a whole cycle across a data gap lines up again and is not counted.

## Dev stars (448)

### v3's 16-sector refit (the fit used for detection SNR, noise tier and density)

| fine (≤0.5) | partly (0.5–1) | smeared (>1) | other period (×k or ÷k) | catalogue too uncertain | no fit / no data | total |
|---|---|---|---|---|---|---|
| 377 | 4 | 16 | 0 | 48 | 3 | 448 |

16-sector fits with SNR exactly 0 (model has no transit): 2.

| cls | fine (≤0.5) | partly (0.5–1) | smeared (>1) | other period (×k or ÷k) | catalogue too uncertain | no fit / no data |
|---|---|---|---|---|---|---|
| likely false positive | 105 | 3 | 6 | 0 | 18 | 1 |
| needs follow-up | 61 | 1 | 9 | 0 | 21 | 1 |
| planet candidate | 211 | 0 | 1 | 0 | 9 | 1 |

By truth (is_planet):

| truth | fine (≤0.5) | partly (0.5–1) | smeared (>1) | other period (×k or ÷k) | catalogue too uncertain | no fit / no data |
|---|---|---|---|---|---|---|
| false positive | 168 | 4 | 9 | 0 | 34 | 3 |
| planet | 209 | 0 | 7 | 0 | 14 | 0 |

16-sector smeared fits by truth and v3 class:

| tc | fine (≤0.5) | partly (0.5–1) | smeared (>1) | other period (×k or ÷k) | catalogue too uncertain | no fit / no data |
|---|---|---|---|---|---|---|
| FP / likely false positive | 0 | 0 | 5 | 0 | 14 | 0 |
| FP / needs follow-up | 0 | 0 | 4 | 0 | 11 | 0 |
| planet / likely false positive | 0 | 0 | 1 | 0 | 0 | 0 |
| planet / needs follow-up | 0 | 0 | 5 | 0 | 6 | 0 |
| planet / planet candidate | 0 | 0 | 1 | 0 | 5 | 0 |

### v2's 2-sector refit, over its own 2 sectors (what frozen v2's checks see)

| fine (≤0.5) | partly (0.5–1) | smeared (>1) | other period (×k or ÷k) | catalogue too uncertain | no fit / no data | total |
|---|---|---|---|---|---|---|
| 392 | 5 | 16 | 0 | 32 | 3 | 448 |

By dev group (blind planet / blind FP = the blind_v2 sample used in paper 1):

| kind | fine (≤0.5) | partly (0.5–1) | smeared (>1) | other period (×k or ÷k) | catalogue too uncertain | no fit / no data |
|---|---|---|---|---|---|---|
| blind FP | 69 | 2 | 5 | 0 | 9 | 2 |
| blind planet | 96 | 0 | 2 | 0 | 2 | 0 |
| dev FP | 26 | 1 | 1 | 0 | 2 | 1 |
| dev planet | 18 | 0 | 1 | 0 | 1 | 0 |
| dev3 FP | 69 | 1 | 1 | 0 | 12 | 0 |
| dev3 planet | 87 | 1 | 4 | 0 | 5 | 0 |
| known planet | 13 | 0 | 0 | 0 | 0 | 0 |
| v1 FP | 14 | 0 | 2 | 0 | 1 | 0 |

blind_v2 only, by frozen v2 verdict:

| gv | fine (≤0.5) | partly (0.5–1) | smeared (>1) | other period (×k or ÷k) | catalogue too uncertain | no fit / no data |
|---|---|---|---|---|---|---|
| blind FP / LIKELY FALSE POSITIVE | 34 | 1 | 4 | 0 | 5 | 0 |
| blind FP / PLANET CANDIDATE | 35 | 1 | 1 | 0 | 4 | 2 |
| blind planet / CANDIDATE WITH WARNINGS | 1 | 0 | 0 | 0 | 0 | 0 |
| blind planet / LIKELY FALSE POSITIVE | 7 | 0 | 2 | 0 | 0 | 0 |
| blind planet / PLANET CANDIDATE | 88 | 0 | 0 | 0 | 2 | 0 |

## v3 hunt list A (2892 targets with a catalogue duration)

The 16-sector fit's period is not stored for the hunt, so its smear cannot be measured; what is stored is its SNR. SNR exactly 0 means the 16-sector fit has no transit in its model (fully smeared or lost).

- 16-sector fits with SNR 0: **1** of 2403 with a 16-sector fit (489 fell back to the 2-sector fit).
- v3 class of those 1: likely false positive 1.
- of them, density FAIL: 1; likely false positive with density as the only strong failure: 1; needs follow-up because of 'SNR 0.0 <' threshold: 1.
- all hunt targets, v3 class: planet candidate 1512, needs follow-up 527, NOT_TESTABLE 489, likely false positive 364.

v2's 2-sector refit, over its own 2 sectors:

| fine (≤0.5) | partly (0.5–1) | smeared (>1) | other period (×k or ÷k) | catalogue too uncertain | no fit / no data | total |
|---|---|---|---|---|---|---|
| 2169 | 20 | 67 | 1 | 146 | 489 | 2892 |

v2's 2-sector refit period carried over the 16-sector span (v3 uses it to pick sectors):

| fine (≤0.5) | partly (0.5–1) | smeared (>1) | other period (×k or ÷k) | catalogue too uncertain | no fit / no data | total |
|---|---|---|---|---|---|---|
| 1938 | 121 | 154 | 1 | 189 | 489 | 2892 |

v2's 2-sector ephemeris over the pixel-check sectors (v3's pixel check uses it to find the transits), by pixel status:

| pix_status | fine (≤0.5) | partly (0.5–1) | smeared (>1) | other period (×k or ÷k) | catalogue too uncertain | no fit / no data |
|---|---|---|---|---|---|---|
| (none) | 0 | 0 | 0 | 0 | 0 | 489 |
| CANNOT_RUN | 270 | 7 | 35 | 1 | 22 | 0 |
| FAIL | 23 | 0 | 3 | 0 | 0 | 0 |
| PASS | 1522 | 11 | 21 | 0 | 97 | 0 |
| WEAK | 354 | 2 | 8 | 0 | 27 | 0 |

## v3 hunt list B (4 targets with a catalogue duration)

The 16-sector fit's period is not stored for the hunt, so its smear cannot be measured; what is stored is its SNR. SNR exactly 0 means the 16-sector fit has no transit in its model (fully smeared or lost).

- 16-sector fits with SNR 0: **0** of 3 with a 16-sector fit (1 fell back to the 2-sector fit).
- v3 class of those 0: .
- of them, density FAIL: 0; likely false positive with density as the only strong failure: 0; needs follow-up because of 'SNR 0.0 <' threshold: 0.
- all hunt targets, v3 class: needs follow-up 2, planet candidate 1, NOT_TESTABLE 1.

v2's 2-sector refit, over its own 2 sectors:

| fine (≤0.5) | partly (0.5–1) | smeared (>1) | other period (×k or ÷k) | catalogue too uncertain | no fit / no data | total |
|---|---|---|---|---|---|---|
| 3 | 0 | 0 | 0 | 0 | 1 | 4 |

v2's 2-sector refit period carried over the 16-sector span (v3 uses it to pick sectors):

| fine (≤0.5) | partly (0.5–1) | smeared (>1) | other period (×k or ÷k) | catalogue too uncertain | no fit / no data | total |
|---|---|---|---|---|---|---|
| 3 | 0 | 0 | 0 | 0 | 1 | 4 |

v2's 2-sector ephemeris over the pixel-check sectors (v3's pixel check uses it to find the transits), by pixel status:

| pix_status | fine (≤0.5) | partly (0.5–1) | smeared (>1) | other period (×k or ÷k) | catalogue too uncertain | no fit / no data |
|---|---|---|---|---|---|---|
| (none) | 0 | 0 | 0 | 0 | 0 | 1 |
| PASS | 1 | 0 | 0 | 0 | 0 | 0 |
| WEAK | 2 | 0 | 0 | 0 | 0 | 0 |

## v3 hunt list C (306 targets with a catalogue duration)

The 16-sector fit's period is not stored for the hunt, so its smear cannot be measured; what is stored is its SNR. SNR exactly 0 means the 16-sector fit has no transit in its model (fully smeared or lost).

- 16-sector fits with SNR 0: **1** of 273 with a 16-sector fit (33 fell back to the 2-sector fit).
- v3 class of those 1: needs follow-up 1.
- of them, density FAIL: 0; likely false positive with density as the only strong failure: 0; needs follow-up because of 'SNR 0.0 <' threshold: 1.
- all hunt targets, v3 class: likely false positive 136, needs follow-up 79, planet candidate 58, NOT_TESTABLE 33.

v2's 2-sector refit, over its own 2 sectors:

| fine (≤0.5) | partly (0.5–1) | smeared (>1) | other period (×k or ÷k) | catalogue too uncertain | no fit / no data | total |
|---|---|---|---|---|---|---|
| 230 | 2 | 16 | 0 | 25 | 33 | 306 |

v2's 2-sector refit period carried over the 16-sector span (v3 uses it to pick sectors):

| fine (≤0.5) | partly (0.5–1) | smeared (>1) | other period (×k or ÷k) | catalogue too uncertain | no fit / no data | total |
|---|---|---|---|---|---|---|
| 195 | 11 | 35 | 0 | 32 | 33 | 306 |

v2's 2-sector ephemeris over the pixel-check sectors (v3's pixel check uses it to find the transits), by pixel status:

| pix_status | fine (≤0.5) | partly (0.5–1) | smeared (>1) | other period (×k or ÷k) | catalogue too uncertain | no fit / no data |
|---|---|---|---|---|---|---|
| (none) | 0 | 0 | 0 | 0 | 0 | 33 |
| CANNOT_RUN | 24 | 0 | 3 | 0 | 4 | 0 |
| FAIL | 5 | 0 | 0 | 0 | 0 | 0 |
| PASS | 157 | 2 | 9 | 0 | 17 | 0 |
| WEAK | 44 | 0 | 4 | 0 | 4 | 0 |

## Frozen v2 hunt — paper 1 (2892 targets with a catalogue duration)

v2's own fit over its own 2 sectors (sectors from the v3 hunt record of the same TOI):

| fine (≤0.5) | partly (0.5–1) | smeared (>1) | other period (×k or ÷k) | catalogue too uncertain | no fit / no data | total |
|---|---|---|---|---|---|---|
| 2150 | 25 | 75 | 1 | 146 | 495 | 2892 |

| v2v | fine (≤0.5) | partly (0.5–1) | smeared (>1) | other period (×k or ÷k) | catalogue too uncertain | no fit / no data |
|---|---|---|---|---|---|---|
| (none) | 0 | 0 | 0 | 0 | 0 | 495 |
| CANDIDATE WITH WARNINGS | 1 | 0 | 0 | 0 | 0 | 0 |
| LIKELY FALSE POSITIVE | 329 | 10 | 38 | 0 | 37 | 0 |
| PLANET CANDIDATE | 1820 | 15 | 37 | 1 | 109 | 0 |

v2 fits with SNR exactly 0: 0.

