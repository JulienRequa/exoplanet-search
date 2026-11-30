# v3 dev rerun: three-way verdict (e) version 3 and labels (f)

Rules: sims/verdict_v3_rules.md (committed before this run). Dev data only; blind_v3 untouched.

Stars: 493; scored 448; not testable 45; errors 0.

## Classes by kind
```
v3_class      likely false positive  needs follow-up  planet candidate
kind                                                                  
blind FP                         49               24                14
blind planet                      4               18                78
dev FP                           22                5                 4
dev planet                        0                2                18
dev3 FP                          48               25                10
dev3 planet                       2               15                80
known planet                      0                5                 8
v1 FP                             5                9                 3
```

## (e) dev rules

4. Known planets → likely FP ≤ 3%: 6/230 = 2.6% (95% 1.2%–5.6%) → PASS
5. Dev FPs → likely FP ≥ v2 catch rate − 5 pp (v2 52.8% → bar 47.8%): 124/218 = 56.9% (95% 50.2%–63.3%) → PASS
6. Needs follow-up ≤ 35% of all dev stars: 103/448 = 23.0% (95% 19.3%–27.1%) → PASS
(reported) planets → planet candidate: 184/230 = 80.0% (95% 74.4%–84.7%)
7. Upgrade over v2 (same stars): planets called likely FP 6 vs v2 18, AND FPs passed as planet candidate 31 vs v2 103 — both fewer → PASS
(e) version 3 dev rules 4–7: PASS

Planets v2 passed but v3 calls likely FP: 1

## (f) labels
```
label         EB on target  blended EB  neighbour EB  systematic  unclassified  variability
kind                                                                                       
blind FP                27           6            17           2            13            8
blind planet             1           3             1           0            13            4
dev FP                  13           1             6           1             6            0
dev planet               0           0             0           0             1            1
dev3 FP                 24           8            16           0            16            9
dev3 planet              1           0             1           0            10            5
known planet             0           2             1           0             2            0
v1 FP                    3           0             2           0             5            4
```

(f) dev rule 5: label matches the ExoFOP comment type ≥ 60% (labelled dev FPs with a typed comment): 53/88 = 60.2% (95% 49.8%–69.8%) → PASS; typed-comment FPs left unlabelled (planet candidate): 9
```
label          EB on target  blended EB  neighbour EB  systematic  unclassified  variability
comment_label                                                                               
EB on target             33           7             1           0             5            3
blended EB                0           0             1           0             0            0
neighbour EB              8           1            20           1             6            2
```

New-EB list (labels 1–3): known EB 39, possibly new EB 94 (eb_list.csv).

