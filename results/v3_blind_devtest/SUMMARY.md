# v3 runner dev test (dev stars only) — 2026-12-06 13:49

Settings: scripts/v3_frozen.py (detection 16, pixel 2 v2, secondary 4, density 16, odd/even 8 sectors; v3_verdict version 3).

Stars 8: scored 8; not testable 0; errors/timeouts 0.

## Pre-registered metrics: share of planets and of FPs in each class (95% Wilson intervals)

| class | planets | false positives |
|---|---|---|
| planet candidate | 4/4 = 100.0% (95% 51.0%–100.0%) | 2/4 = 50.0% (95% 15.0%–85.0%) |
| needs follow-up | 0/4 = 0.0% (95% 0.0%–49.0%) | 1/4 = 25.0% (95% 4.6%–69.9%) |
| likely false positive | 0/4 = 0.0% (95% 0.0%–49.0%) | 1/4 = 25.0% (95% 4.6%–69.9%) |

## Scorecard next to v2 (same stars; for comparison only)
```
                                                 v2 (frozen), same stars            v3
planets called fake (likely FP)                               0/4 = 0.0%    0/4 = 0.0%
fakes caught (likely FP)                                     1/4 = 25.0%   1/4 = 25.0%
fakes passed as candidate                                    3/4 = 75.0%   2/4 = 50.0%
planets as candidate                                        4/4 = 100.0%  4/4 = 100.0%
reliability (candidates that are planets)                    4/7 = 57.1%   4/6 = 66.7%
needs follow-up rate                       — (v2 has no follow-up class)   1/8 = 12.5%
```

v2 period mismatches among scored stars: 1 (counted as run; listed for the reader).

## Dev test: runner vs the final dev scorecard (results/allsectors_dev_rerun_2026-12-06)

| row | kind | class (runner) | class (dev) | same | checks that differ |
|---|---|---|---|---|---|
| 000 | blind FP | likely false positive | likely false positive | yes |  |
| 001 | blind FP | planet candidate | planet candidate | yes |  |
| 002 | blind FP | planet candidate | planet candidate | yes |  |
| 003 | blind FP | needs follow-up | needs follow-up | yes |  |
| 004 | blind planet | planet candidate | planet candidate | yes |  |
| 005 | blind planet | planet candidate | planet candidate | yes |  |
| 006 | blind planet | planet candidate | planet candidate | yes |  |
| 007 | blind planet | planet candidate | planet candidate | yes |  |

Same class: 8/8.

