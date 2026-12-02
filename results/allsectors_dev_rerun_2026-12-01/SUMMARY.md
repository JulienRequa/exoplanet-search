# All-sectors dev re-run — scorecard (2026-12-01)

Approved limits: detection/noise tier up to 16 sectors; pixel check up to 2 sectors (= its validated 2: baseline pixel results kept); odd/even, secondary, density at 2 sectors (baseline results). Rules and thresholds unchanged (v3_verdict version 3).

Stars scored: 448 (v2 testable 448); not testable 0; errors 0.

```
                                                             v2 (frozen) v3 baseline (2 sectors) v3 all sectors (this run)
planets called fake (likely FP)                            18/230 = 7.8%            6/230 = 2.6%              6/230 = 2.6%
fakes caught (likely FP)                                 115/218 = 52.8%         124/218 = 56.9%           124/218 = 56.9%
fakes passed as candidate                                103/218 = 47.2%          31/218 = 14.2%            31/218 = 14.2%
planets as candidate                                     212/230 = 92.2%         184/230 = 80.0%           188/230 = 81.7%
reliability (candidates that are planets)                212/315 = 67.3%         184/215 = 85.6%           188/219 = 85.8%
needs follow-up rate                       — (v2 has no follow-up class)         103/448 = 23.0%            99/448 = 22.1%
```

## Class changes, baseline → all sectors
```
all sectors            likely false positive  needs follow-up  planet candidate
baseline                                                                       
likely false positive                    130                0                 0
needs follow-up                            0               99                 4
planet candidate                           0                0               215
```

## Tier changes, baseline → all sectors
```
all sectors  normal  strict  tier3
baseline                          
normal          282       6      0
strict           13     100      0
tier3             0       5     42
```
