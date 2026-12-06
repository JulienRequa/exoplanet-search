# All-sectors dev re-run — scorecard (2026-12-02, second re-run)

Approved limits: detection/noise tier up to 16 sectors; pixel check up to 2 sectors (= its validated 2: baseline pixel results kept); secondary up to 4 sectors, density up to 16 sectors (this run); odd/even at 2 (baseline). Rules and thresholds unchanged (v3_verdict version 3).

Stars scored: 448 (v2 testable 448); not testable 0; errors 0.

```
                                                             v2 (frozen) v3 baseline (2 sectors) v3 2026-12-01 (detection 16) v3 all sectors (this run)
planets called fake (likely FP)                            18/230 = 7.8%            6/230 = 2.6%                 6/230 = 2.6%              4/230 = 1.7%
fakes caught (likely FP)                                 115/218 = 52.8%         124/218 = 56.9%              124/218 = 56.9%            89/218 = 40.8%
fakes passed as candidate                                103/218 = 47.2%          31/218 = 14.2%               31/218 = 14.2%            38/218 = 17.4%
planets as candidate                                     212/230 = 92.2%         184/230 = 80.0%              188/230 = 81.7%           192/230 = 83.5%
reliability (candidates that are planets)                212/315 = 67.3%         184/215 = 85.6%              188/219 = 85.8%           192/230 = 83.5%
needs follow-up rate                       — (v2 has no follow-up class)         103/448 = 23.0%               99/448 = 22.1%           125/448 = 27.9%
```

## Class changes, baseline → all sectors
```
all sectors            likely false positive  needs follow-up  planet candidate
baseline                                                                       
likely false positive                     89               31                10
needs follow-up                            0               93                10
planet candidate                           4                1               210
```

## Tier changes, baseline → all sectors
```
all sectors  normal  strict  tier3
baseline                          
normal          282       6      0
strict           13     100      0
tier3             0       5     42
```

## Class changes, 2026-12-01 run → this run
```
this run               likely false positive  needs follow-up  planet candidate
2026-12-01                                                                     
likely false positive                     89               31                10
needs follow-up                            0               93                 6
planet candidate                           4                1               214
```

## Secondary changes, 2 sectors → this run
```
this run    CANNOT_RUN  FAIL  PASS
2 sectors                         
CANNOT_RUN          11     0    10
FAIL                 0    12     1
PASS                 0     4   410
```

## Density changes, 2 sectors → this run
```
this run    CANNOT_RUN  FAIL  PASS  WEAK
2 sectors                               
CANNOT_RUN          36     0     0     0
FAIL                 0     7    11     1
PASS                 0     6   239     6
WEAK                 3     3    19   117
```
