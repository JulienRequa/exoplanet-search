# Why planets went to 'needs follow-up' (analysis only, no rule changed) — 2026-12-01

Sources: results/verdict_v3_sim_2026-11-30.csv (simulation), results/v3_dev_verdict_2026-11-30_e3/verdicts.csv (dev).

## Simulated planets: 762 planets in needs follow-up

A. Every reason each planet has (a planet can count in several rows)
```
                              planets  share
2+ flags                          650  85.3%
noisy tier (tier 3)               172  22.6%
strict tier SNR < 25.5             43   5.6%
SNR below 11.6 (normal tier)       60   7.9%
a check could not run               7   0.9%
other                               0   0.0%
```
B. Only reason
```
                       planets  share
followup                             
2+ flags                   482  63.3%
several reasons            168  22.0%
noisy tier (tier 3)        109  14.3%
a check could not run        3   0.4%
```
C. Flags behind '2+ flags' (650 planets)
```
                               planets with this flag
transit density too uncertain                     645
pixel check could not run                         497
pixel check WEAK                                  153
odd/even #                                          8
```
Most common flag combinations
```
                                                                        planets
flags                                                                          
pixel check could not run + transit density too uncertain                   493
pixel check WEAK + transit density too uncertain                            149
odd/even # + pixel check WEAK                                                 3
odd/even # + pixel check could not run + transit density too uncertain        2
odd/even # + pixel check could not run                                        2
odd/even # + pixel check WEAK + transit density too uncertain                 1
```

## Dev planets: 40 planets in needs follow-up

A. Every reason each planet has (a planet can count in several rows)
```
                              planets  share
2+ flags                           26  65.0%
noisy tier (tier 3)                16  40.0%
strict tier SNR < 25.5              2   5.0%
SNR below 11.6 (normal tier)        5  12.5%
a check could not run               9  22.5%
other                               0   0.0%
```
B. Only reason
```
                        planets  share
followup                              
2+ flags                     15  37.5%
several reasons              12  30.0%
noisy tier (tier 3)          10  25.0%
a check could not run         2   5.0%
strict tier SNR < 25.5        1   2.5%
```
C. Flags behind '2+ flags' (26 planets)
```
                               planets with this flag
transit density too uncertain                      18
pixel check could not run                          12
pixel check WEAK                                   11
RUWE > #                                            7
neighbour depth WEAK                                6
v# centroid WEAK                                    1
v# centroid FAIL                                    1
Gaia orbit                                          1
```
Most common flag combinations
```
                                                                                                     planets
flags                                                                                                       
pixel check WEAK + transit density too uncertain                                                           8
pixel check could not run + transit density too uncertain                                                  7
RUWE > # + pixel check could not run + transit density too uncertain                                       2
RUWE > # + neighbour depth WEAK                                                                            2
pixel check could not run + v# centroid WEAK                                                               1
neighbour depth WEAK + pixel check WEAK                                                                    1
neighbour depth WEAK + pixel check could not run + transit density too uncertain + v# centroid FAIL        1
RUWE > # + neighbour depth WEAK + pixel check WEAK                                                         1
```

