# Why the EB tests failed (2026-12-24, counts only)

Nothing was changed. The locked rules stay as they are, and stages A, B and batch 2 were not started.
This note only explains the failures. Any fix needs Julien's OK, a physics reason, new locked rules
and a fresh test on new stars.

## Scores (from TESTS.md)

| Test | Result | Bar | Pass? |
|---|---|---|---|
| T1 detached binaries recovered (binary class, right period) | 62/100 | ≥ 90 % | no |
| T1 all binaries | 124/200 | ≥ 80 % | no |
| T2 variables called binary | 0/200 | ≤ 2 % | yes |
| T2 variables called EW-like | 11/200 | ≤ 10 % | yes |
| T3 flipped light curves called binary | 264/3347 (7.9 %) | ≤ 1 % | no |
| Errors | T1 1, T2 0, T3 0 | ≤ 2 % | yes |

"Edge pile-up" was also flagged in all three tests: 130/383, 26/38 and 358/816 detections. Most of
these come from the longest-box duration edge and very short periods. That is a separate warning to look at.

## T1: detached binaries missed (38 of 100)

- **15 had no detection at all.** The eclipses were found (SNR in the hundreds in a scratch re-run of 3 of them), but every one of the
  top 5 peaks failed the **halves test** inherited from the sibling planet search. In the re-runs, eclipse
  depth changed a lot from sector to sector at a fixed phase: about 7 % in two early sectors and about 1.5 % in two
  later ones, or present in one sector and almost absent in another. That is what happens when the share
  of light from the binary changes between sectors (a different aperture, or a binary that is really
  a nearby star). The halves test was built for planets, where the depth should not change. It rejects these.
- **17 got a binary class but at a period the scorer did not count** (not 1, ½, 2, ⅓ or 3 times the
  catalogue period within 0.5 %). Not yet examined.
- **6 got a non-binary class:** 4 "eclipse-like, not confirmed" and 2 EW-like.

## T3: false binaries on flipped light curves (264)

- All 264 are EB-2 via a found secondary. Periods are mostly 3–20 d (median 7.4 d), depths about 0.1–0.2 %,
  long boxes (median 0.2 d). Most are just above threshold (246 below 1.5 × the threshold).
- **122 of 264:** the twin rule doubled the period on noise, mostly from the duration-difference test
  (≥ 3σ) or the "secondary off phase 0.5" test. At 2P, the "secondary" is then the same noise dip seen
  at the other half of the orbit, so it is not independent evidence.
- **142 of 264:** the period was kept at P, and the secondary scan over phases 0.05–0.95 found a ≥ 3σ dip.
  The scan looks at many phases, so the empirical-MAD null is probably not strict enough for this
  many trials on red-noise data.
- A possible source of the dips is periodic spacecraft systematics, such as momentum-dump brightenings that become
  dips when flipped. This has not been checked.

## What a fix could look like (for Julien to decide; nothing done)

1. Halves test for binaries: test that an eclipse is present in each half, not that the depths agree.
   Physics reason: dilution changes between sectors.
2. Twin rule and secondary: count a secondary only if it is independent of the BLS events. Correct the
   secondary-scan threshold for the number of phases searched (look-elsewhere).
3. Look at the edge pile-up and the 17 wrong-period T1 binaries.

Any of these needs new locked rules and a fresh T1/T3 on stars not used here.
