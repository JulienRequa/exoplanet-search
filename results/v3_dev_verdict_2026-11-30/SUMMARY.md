# v3 dev rerun: three-way verdict (e) and labels (f)

Rules: sims/verdict_v3_rules.md (committed before this run). Dev data only; blind_v3 untouched.

Stars: 493; scored 448; not testable 45; errors 0.

## Classes by kind
```
v3_class      likely false positive  needs follow-up  planet candidate
kind                                                                  
blind FP                         27               20                40
blind planet                      1               10                89
dev FP                           16               10                 5
dev planet                        0                1                19
dev3 FP                          30               22                31
dev3 planet                       1               10                86
known planet                      0                4                 9
v1 FP                             3                5                 9
```

## (e) dev rules

4. Known planets → likely FP ≤ 3%: 2/230 = 0.9% (95% 0.2%–3.1%) → PASS
5. Dev FPs → likely FP ≥ v2 catch rate − 5 pp (v2 87.2% → bar 82.2%): 76/218 = 34.9% (95% 28.8%–41.4%) → FAIL
6. Needs follow-up ≤ 35% of all dev stars: 82/448 = 18.3% (95% 15.0%–22.1%) → PASS
(reported) planets → planet candidate: 203/230 = 88.3% (95% 83.5%–91.8%)

Planets v2 passed but v3 calls likely FP: 1

## (f) labels
```
label         EB on target  blended EB  neighbour EB  systematic  unclassified  variability
kind                                                                                       
blind FP                 9           5            15           1             9            8
blind planet             0           0             1           0             7            3
dev FP                   9           3             6           1             6            1
dev planet               0           0             0           0             0            1
dev3 FP                 11          10            15           0             9            7
dev3 planet              0           0             1           0             5            5
known planet             0           2             1           0             1            0
v1 FP                    1           0             2           0             1            4
```

(f) dev rule 5: label matches the ExoFOP comment type ≥ 60% (labelled dev FPs with a typed comment): 34/64 = 53.1% (95% 41.1%–64.8%) → FAIL; typed-comment FPs left unlabelled (planet candidate): 33
```
label          EB on target  blended EB  neighbour EB  systematic  unclassified  variability
comment_label                                                                               
EB on target             16          10             1           0             5            4
blended EB                0           0             1           0             0            0
neighbour EB              2           2            18           1             2            2
```

New-EB list (labels 1–3): known EB 26, possibly new EB 65 (eb_list.csv).

