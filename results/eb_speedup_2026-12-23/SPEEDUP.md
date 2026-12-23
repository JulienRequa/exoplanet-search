# EB speedup test (§10.6), 2026-12-23: 30-star batch (stars 10,001–10,030 of the draw), 58 light-curve files

| method | streams | stars/h | errors | throttling | files identical |
|---|---|---|---|---|---|
| baseline (lightkurve search + download) | 1 | 53 | 1 (timeout; 1 star missing) | 0 | reference (55 files) |
| direct MAST file links | 1 | 1,772 | 0 | 0 | yes: 55/55 vs baseline, 58/58 vs AWS |
| AWS open-data copy | 1 | 2,210 | 0 | 0 | yes: 55/55 vs baseline, 58/58 vs direct |
| AWS | 2 | 4,607 | 0 | 0 | yes, 58/58 |
| AWS | 3 | 6,613 | 0 | 0 | yes, 58/58 |
| direct | 2 | 3,364 | 0 | 0 | yes, 58/58 |
| direct | 3 | 5,232 | 0 | 0 | yes, 58/58 |

Note: the strict rule (identical to the baseline for all 30 stars) could not be met *by the baseline itself*: it
lost one star to a network timeout. Every file the baseline did get is byte-identical to both fast methods, and
the two fast methods agree on all 58. Proposed (needs Julien's OK with P1/P2): AWS, 3 streams, plus prefetch (d),
whose effect is measured during the tests. With downloads at ~6,600 stars/h, the search (~15–60 s per star,
3 workers) sets the pace.
