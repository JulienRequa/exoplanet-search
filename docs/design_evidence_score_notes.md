# Evidence score: design notes (not built; the baseline (e) version 3 verdict is unchanged)

Context: DEVLOG 2026-11-30. After the hot-Jupiter noise fix, a combined evidence score is planned. It will be
adopted only if it beats the baseline on both simulated and dev stars.

## Note 1: "2+ flags" double-counts correlated flags (Julien 2026-12-01)
- **What happens now.** In `scripts/v3_verdict.followup_v3`, a star with `N_FLAGS_FOLLOW` (2) or more soft flags
  goes to "needs follow-up". Each flag counts once, and the rule treats the flags as independent.
- **The evidence.** This is analysis only; no rule was changed (`results/followup_reasons_2026-12-01.md`).
  - 650 of the 762 simulated planets in follow-up have "2+ flags" as a reason, and 482 have it as their only
    reason.
  - Almost all of them have the same pair:
    - "transit density too uncertain" + "pixel check could not run": 493 planets;
    - "transit density too uncertain" + "pixel check WEAK": 149 planets.
  - Dev planets in follow-up show the same two pairs most often (8 and 7 of the 26 with "2+ flags").
- **Why the flags are correlated.** Both flags mostly mean one thing: the signal is faint.
  - A shallow or low-SNR transit gives a poorly constrained a/Rs, so the density is too uncertain.
  - The same transit also gives a low difference-image S/N, so the pixel check is WEAK or cannot run.
  - So one underlying fact counts as two flags.
- **For the evidence score design.**
  - Treat correlated flags as one piece of evidence, not several. For example:
    - group flags by their cause (signal strength, crowding, stellar catalogue) and count each group once; or
    - weight each flag by its likelihood ratio measured *given the SNR*, so faintness is not counted twice.
  - Measure the flag correlations on simulated stars (planets and false positives separately) before choosing
    weights.
  - Score the result against the baseline on simulation and dev stars, with the rules committed first.
- **The baseline is not changed by this note.**
