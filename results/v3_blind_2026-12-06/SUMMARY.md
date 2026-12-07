# v3 blind_v3 run — 2026-12-06 17:51

Settings: scripts/v3_frozen.py (detection 16, pixel 2 v2, secondary 4, density 16, odd/even 8 sectors; v3_verdict version 3).

Stars 200: scored 177; not testable 23; errors/timeouts 0.

## Pre-registered metrics: share of planets and of FPs in each class (95% Wilson intervals)

| class | planets | false positives |
|---|---|---|
| planet candidate | 72/98 = 73.5% (95% 64.0%–81.2%) | 12/79 = 15.2% (95% 8.9%–24.7%) |
| needs follow-up | 17/98 = 17.3% (95% 11.1%–26.0%) | 24/79 = 30.4% (95% 21.3%–41.2%) |
| likely false positive | 9/98 = 9.2% (95% 4.9%–16.5%) | 43/79 = 54.4% (95% 43.5%–65.0%) |

## Scorecard next to v2 (same stars; for comparison only)
```
                                                 v2 (frozen), same stars              v3
planets called fake (likely FP)                            14/98 = 14.3%     9/98 = 9.2%
fakes caught (likely FP)                                   39/79 = 49.4%   43/79 = 54.4%
fakes passed as candidate                                  40/79 = 50.6%   12/79 = 15.2%
planets as candidate                                       84/98 = 85.7%   72/98 = 73.5%
reliability (candidates that are planets)                 84/124 = 67.7%   72/84 = 85.7%
needs follow-up rate                       — (v2 has no follow-up class)  41/177 = 23.2%
```

v2 period mismatches among scored stars: 4 (counted as run; listed for the reader).

