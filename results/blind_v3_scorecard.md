# blind_v3 scorecard — frozen v2 vs frozen v3 (run once each; recorded as it came out)

v2: 200 stars run, 177 scored, 23 with an error (23 no 2-minute data). v3: 200 stars run, 177 scored, 23 not testable, 0 errors/timeouts. Scored by both: 177.

Dev numbers are the final dev baseline (results/allsectors_dev_rerun_2026-12-06), for comparison only; the rules were developed on those stars.

## blind_v3: v2 (tag v2-freeze)

| measure | value |
|---|---|
| stars scored (planets / FPs) | 177 (98 / 79) |
| planets called fake (likely FP) | 14/98 = 14.3% (95% 8.7%–22.6%) |
| fakes caught (likely FP) | 39/79 = 49.4% (95% 38.6%–60.2%) |
| fakes passed as candidate | 40/79 = 50.6% (95% 39.8%–61.4%) |
| planets as candidate | 84/98 = 85.7% (95% 77.4%–91.3%) |
| reliability (candidates that are planets) | 84/124 = 67.7% (95% 59.1%–75.3%) |
| needs follow-up rate | — (v2 has no follow-up class) |

## blind_v3: v3 (tag v3-freeze)

| measure | value |
|---|---|
| stars scored (planets / FPs) | 177 (98 / 79) |
| planets called fake (likely FP) | 9/98 = 9.2% (95% 4.9%–16.5%) |
| fakes caught (likely FP) | 43/79 = 54.4% (95% 43.5%–65.0%) |
| fakes passed as candidate | 12/79 = 15.2% (95% 8.9%–24.7%) |
| planets as candidate | 72/98 = 73.5% (95% 64.0%–81.2%) |
| reliability (candidates that are planets) | 72/84 = 85.7% (95% 76.7%–91.6%) |
| needs follow-up rate | 41/177 = 23.2% (95% 17.6%–29.9%) |

## blind_v3, both scored: v2

| measure | value |
|---|---|
| stars scored (planets / FPs) | 177 (98 / 79) |
| planets called fake (likely FP) | 14/98 = 14.3% (95% 8.7%–22.6%) |
| fakes caught (likely FP) | 39/79 = 49.4% (95% 38.6%–60.2%) |
| fakes passed as candidate | 40/79 = 50.6% (95% 39.8%–61.4%) |
| planets as candidate | 84/98 = 85.7% (95% 77.4%–91.3%) |
| reliability (candidates that are planets) | 84/124 = 67.7% (95% 59.1%–75.3%) |
| needs follow-up rate | — (v2 has no follow-up class) |

## blind_v3, both scored: v3

| measure | value |
|---|---|
| stars scored (planets / FPs) | 177 (98 / 79) |
| planets called fake (likely FP) | 9/98 = 9.2% (95% 4.9%–16.5%) |
| fakes caught (likely FP) | 43/79 = 54.4% (95% 43.5%–65.0%) |
| fakes passed as candidate | 12/79 = 15.2% (95% 8.9%–24.7%) |
| planets as candidate | 72/98 = 73.5% (95% 64.0%–81.2%) |
| reliability (candidates that are planets) | 72/84 = 85.7% (95% 76.7%–91.6%) |
| needs follow-up rate | 41/177 = 23.2% (95% 17.6%–29.9%) |

## dev (final, 2026-12-06): v2

| measure | value |
|---|---|
| stars scored (planets / FPs) | 448 (230 / 218) |
| planets called fake (likely FP) | 18/230 = 7.8% (95% 5.0%–12.0%) |
| fakes caught (likely FP) | 115/218 = 52.8% (95% 46.1%–59.3%) |
| fakes passed as candidate | 103/218 = 47.2% (95% 40.7%–53.9%) |
| planets as candidate | 212/230 = 92.2% (95% 88.0%–95.0%) |
| reliability (candidates that are planets) | 212/315 = 67.3% (95% 61.9%–72.2%) |
| needs follow-up rate | — (v2 has no follow-up class) |

## dev (final, 2026-12-06): v3

| measure | value |
|---|---|
| stars scored (planets / FPs) | 448 (230 / 218) |
| planets called fake (likely FP) | 8/230 = 3.5% (95% 1.8%–6.7%) |
| fakes caught (likely FP) | 125/218 = 57.3% (95% 50.7%–63.7%) |
| fakes passed as candidate | 31/218 = 14.2% (95% 10.2%–19.5%) |
| planets as candidate | 191/230 = 83.0% (95% 77.7%–87.3%) |
| reliability (candidates that are planets) | 191/222 = 86.0% (95% 80.9%–90.0%) |
| needs follow-up rate | 93/448 = 20.8% (95% 17.3%–24.8%) |
