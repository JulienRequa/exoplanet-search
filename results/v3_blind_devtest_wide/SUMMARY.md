# v3 runner dev test (dev stars only) — 2026-12-06 14:05

Settings: scripts/v3_frozen.py (detection 16, pixel 2 v2, secondary 4, density 16, odd/even 8 sectors; v3_verdict version 3).

Stars 24: scored 24; not testable 0; errors/timeouts 0.

## Pre-registered metrics: share of planets and of FPs in each class (95% Wilson intervals)

| class | planets | false positives |
|---|---|---|
| planet candidate | 6/9 = 66.7% (95% 35.4%–87.9%) | 0/15 = 0.0% (95% 0.0%–20.4%) |
| needs follow-up | 3/9 = 33.3% (95% 12.1%–64.6%) | 2/15 = 13.3% (95% 3.7%–37.9%) |
| likely false positive | 0/9 = 0.0% (95% 0.0%–29.9%) | 13/15 = 86.7% (95% 62.1%–96.3%) |

## Scorecard next to v2 (same stars; for comparison only)
```
                                                 v2 (frozen), same stars             v3
planets called fake (likely FP)                               0/9 = 0.0%     0/9 = 0.0%
fakes caught (likely FP)                                   11/15 = 73.3%  13/15 = 86.7%
fakes passed as candidate                                   4/15 = 26.7%    0/15 = 0.0%
planets as candidate                                        9/9 = 100.0%    6/9 = 66.7%
reliability (candidates that are planets)                   9/13 = 69.2%   6/6 = 100.0%
needs follow-up rate                       — (v2 has no follow-up class)   5/24 = 20.8%
```

v2 period mismatches among scored stars: 1 (counted as run; listed for the reader).

## Dev test: runner vs the final dev scorecard (results/allsectors_dev_rerun_2026-12-06)

| row | kind | class (runner) | class (dev) | same | checks that differ |
|---|---|---|---|---|---|
| 000 | v1 FP | likely false positive | likely false positive | yes |  |
| 001 | v1 FP | likely false positive | likely false positive | yes |  |
| 002 | dev FP | likely false positive | likely false positive | yes |  |
| 003 | dev FP | likely false positive | likely false positive | yes |  |
| 004 | v1 FP | likely false positive | likely false positive | yes |  |
| 005 | v1 FP | likely false positive | likely false positive | yes |  |
| 006 | dev FP | likely false positive | likely false positive | yes |  |
| 007 | dev FP | likely false positive | likely false positive | yes |  |
| 008 | v1 FP | likely false positive | likely false positive | yes |  |
| 009 | dev FP | likely false positive | likely false positive | yes |  |
| 010 | dev FP | likely false positive | likely false positive | yes |  |
| 011 | dev FP | likely false positive | likely false positive | yes |  |
| 012 | dev FP | likely false positive | likely false positive | yes |  |
| 013 | dev FP | needs follow-up | needs follow-up | yes |  |
| 014 | known planet | planet candidate | planet candidate | yes |  |
| 015 | known planet | planet candidate | planet candidate | yes |  |
| 016 | known planet | needs follow-up | needs follow-up | yes |  |
| 017 | known planet | needs follow-up | needs follow-up | yes |  |
| 018 | known planet | needs follow-up | needs follow-up | yes |  |
| 019 | v1 FP | needs follow-up | needs follow-up | yes |  |
| 020 | known planet | planet candidate | planet candidate | yes |  |
| 021 | known planet | planet candidate | planet candidate | yes |  |
| 022 | known planet | planet candidate | planet candidate | yes |  |
| 023 | known planet | planet candidate | planet candidate | yes |  |

Same class: 24/24.

