# v3 (e) verdict and (f) labels — combined validation simulation, 2026-11-30

Rules: sims/verdict_v3_sim.py header (committed before running). Dev-only simulation, new seeds.

Stars: 7000; errors 16.

## Classes by simulated population
```
v3_class    likely false positive  needs follow-up  planet candidate
cls                                                                 
BEB                           915               69                16
EB                            986                5                 9
NEB                           866              130                 4
planet                         28              762              1210
systematic                     96              730               158
variable                      318              682                 0
```

## (e) rules
1. planets → likely FP ≤ 2%: 28/2000 = 1.4% (95% 1.0%–2.0%) → PASS
2. planets → planet candidate ≥ 80%: 1210/2000 = 60.5% (95% 58.3%–62.6%) → FAIL
3. EBs with strong signatures → likely FP ≥ 85%: 983/987 = 99.6% (95% 99.0%–99.8%) → PASS
(e) simulation rules 1–3: FAIL

(reported) NEBs ≥ 0.4 px → likely FP: 704/812 = 86.7% (95% 84.2%–88.9%)
(reported) flags on planet candidates (planets): pixel check WEAK 614, pixel check could not run 188, transit density too uncertain 12, odd/even -3.4σ: between v2's 3σ and the 0.1% level 1, odd/even -3.6σ: between v2's 3σ and the 0.1% level 1, odd/even +4.1σ: between v2's 3σ and the 0.1% level 1

## (f) labels
```
label       (candidate)  EB on target  blended EB  neighbour EB  systematic  unclassified  variability
cls                                                                                                   
BEB                  16           909          27             4           1            24           19
EB                    9           986           0             0           0             5            0
NEB                   4           447          44           418           5            56           26
planet             1210            16          63             1          17           611           82
systematic          158             4          93             0         648            26           55
variable              0            20         297             0           0            47          636
```

## (f) rules
- NEB: correct label 418/996 = 42.0% (95% 38.9%–45.1%)
- EB: correct label 986/991 = 99.5% (95% 98.8%–99.8%)
- BEB: correct label 27/984 = 2.7% (95% 1.9%–4.0%)
- variable: correct label 636/1000 = 63.6% (95% 60.6%–66.5%)
- systematic: correct label 648/826 = 78.5% (95% 75.5%–81.1%)
1. NEB and EB ≥ 80% → FAIL
2. BEB, variable, systematic ≥ 60% → FAIL
3. companion T within 20% (EBs, secondary ≥ 5σ white): 624/698 = 89.4% (95% 86.9%–91.5%) → PASS
(f) simulation rules 1–3: FAIL

(reported) share left as planet candidate: NEB 4/1000 = 0.4% (95% 0.2%–1.0%), EB 9/1000 = 0.9% (95% 0.5%–1.7%), BEB 16/1000 = 1.6% (95% 1.0%–2.6%), variable 0/1000 = 0.0% (95% 0.0%–0.4%), systematic 158/984 = 16.1% (95% 13.9%–18.5%)
