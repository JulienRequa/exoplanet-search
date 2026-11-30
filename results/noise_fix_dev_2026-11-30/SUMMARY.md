# Dev stars: noise tiers with the hot-Jupiter noise fix (report only), 2026-11-30

Stars: 448. Tier changes: 14.

```
tier_fix  normal  strict  tier3
tier_old                       
normal       280       8      0
strict         4     108      1
tier3          0       1     46
```

Tier changes by kind:
```
col_0         normal → strict  strict → normal  strict → tier3  tier3 → strict
kind                                                                          
blind FP                    2                1               0               0
blind planet                2                1               0               0
dev FP                      0                0               1               0
dev planet                  1                0               0               0
dev3 planet                 2                1               0               0
known planet                1                0               0               1
v1 FP                       0                1               0               0
```

Known planets that change tier: WASP-18 (tier3 → strict), WASP-62 (normal → strict)

The 4 hot Jupiters in tier 3 under the baseline:
- WASP-18: beta 1.97 → 1.81, tier tier3 → strict; phase-curve amplitudes A1 159 ppm, A2 193 ppm
- WASP-19: beta 2.31 → 2.17, tier tier3 → tier3; phase-curve amplitudes A1 317 ppm, A2 82 ppm
- KELT-9: beta 2.63 → 2.65, tier tier3 → tier3; phase-curve amplitudes A1 165 ppm, A2 80 ppm
- WASP-33: beta 3.45 → 3.57, tier tier3 → tier3; phase-curve amplitudes A1 44 ppm, A2 71 ppm

Median beta_fix/beta_old: planets 1.001, FPs 1.000
