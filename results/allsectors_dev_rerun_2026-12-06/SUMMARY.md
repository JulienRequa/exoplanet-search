# All-sectors dev re-run — scorecard (2026-12-06, third re-run)

Approved limits: detection/noise tier up to 16 sectors; pixel check up to 2 sectors (= its validated 2: baseline pixel results kept); secondary up to 4 sectors, density up to 16 sectors; odd/even up to 8 sectors (this run). Rules and thresholds unchanged (v3_verdict version 3).

Stars scored: 448 (v2 testable 448); not testable 0; errors 0.

```
                                                             v2 (frozen) v3 baseline (2 sectors) v3 2026-12-01 (detection 16) v3 2026-12-02 (sec 4, dens 16) v3 all sectors (this run)
planets called fake (likely FP)                            18/230 = 7.8%            6/230 = 2.6%                 6/230 = 2.6%                   8/230 = 3.5%              8/230 = 3.5%
fakes caught (likely FP)                                 115/218 = 52.8%         124/218 = 56.9%              124/218 = 56.9%                123/218 = 56.4%           125/218 = 57.3%
fakes passed as candidate                                103/218 = 47.2%          31/218 = 14.2%               31/218 = 14.2%                 31/218 = 14.2%            31/218 = 14.2%
planets as candidate                                     212/230 = 92.2%         184/230 = 80.0%              188/230 = 81.7%                190/230 = 82.6%           191/230 = 83.0%
reliability (candidates that are planets)                212/315 = 67.3%         184/215 = 85.6%              188/219 = 85.8%                190/221 = 86.0%           191/222 = 86.0%
needs follow-up rate                       — (v2 has no follow-up class)         103/448 = 23.0%               99/448 = 22.1%                 96/448 = 21.4%            93/448 = 20.8%
```

## Class changes, baseline → all sectors
```
all sectors            likely false positive  needs follow-up  planet candidate
baseline                                                                       
likely false positive                    129                1                 0
needs follow-up                            2               91                10
planet candidate                           2                1               212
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
likely false positive                    129                1                 0
needs follow-up                            2               91                 6
planet candidate                           2                1               216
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
FAIL                 0    17     1     1
PASS                 0     4   241     6
WEAK                 0     3    19   120
```

## Class changes, 2026-12-02 run → this run
```
this run               likely false positive  needs follow-up  planet candidate
2026-12-02                                                                     
likely false positive                    131                0                 0
needs follow-up                            2               93                 1
planet candidate                           0                0               221
```

## Odd/even changes, 2 sectors → this run
```
this run    CANNOT_RUN  FAIL  PASS
2 sectors                         
CANNOT_RUN           9     2    11
FAIL                 0    12     0
PASS                 1     2   411
```
