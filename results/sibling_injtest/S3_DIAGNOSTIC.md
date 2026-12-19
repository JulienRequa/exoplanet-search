# S3 diagnostic — sibling injection test phase 1 (diagnostic only; no rule changed, nothing re-run)

Found injections with a vetting verdict: 5545; called likely false positive: 557 (10.05%).

Pixel, centroid, neighbour-depth, RUWE and Gaia checks are held neutral in this test (sibling_vet.py), so they cannot cause a false-positive call here. All injections are circular orbits (design §, 'circular'), so an eccentric-vs-circular split is not possible from this test.

## Which check triggered it, by depth bin (counts of false-positive calls / found injections in bin)

| depth bin (ppm) | found | FP | FP rate | density only | density + other | secondary eclipse | odd/even | size | FP rate without density-only |
|---|---|---|---|---|---|---|---|---|---|
| 150-250 | 369 | 66 | 17.9% | 58 | 1 | 4 | 3 | 0 | 2.2% |
| 250-400 | 616 | 100 | 16.2% | 87 | 2 | 3 | 8 | 0 | 2.1% |
| 400-600 | 697 | 101 | 14.5% | 85 | 2 | 5 | 8 | 1 | 2.3% |
| 600-1000 | 1028 | 95 | 9.2% | 72 | 3 | 9 | 6 | 5 | 2.2% |
| 1000-1500 | 923 | 71 | 7.7% | 46 | 4 | 10 | 7 | 4 | 2.7% |
| 1500-2000 | 755 | 43 | 5.7% | 26 | 1 | 4 | 6 | 6 | 2.3% |
| 2000-3000 | 1157 | 81 | 7.0% | 51 | 4 | 10 | 5 | 11 | 2.6% |
| all | 5545 | 557 | 10.0% | 425 | 17 | 45 | 43 | 27 | 2.4% |

## Density check result by injected impact parameter b (all found injections)

| b range | found | density FAIL | rate | FP rate (any cause) |
|---|---|---|---|---|
| 0–0.3 | 1870 | 154 | 8.2% | 10.4% |
| 0.3–0.5 | 1221 | 84 | 6.9% | 8.8% |
| 0.5–0.7 | 1222 | 115 | 9.4% | 11.5% |
| 0.7–0.8 | 622 | 49 | 7.9% | 9.6% |
| 0.8–0.9 | 610 | 40 | 6.6% | 8.9% |

## Density FAIL by depth bin × b (rate, n)

| depth bin | b < 0.7 | b ≥ 0.7 |
|---|---|---|
| 150-250 | 16.3% (294) | 14.7% (75) |
| 250-400 | 14.4% (479) | 14.6% (137) |
| 400-600 | 12.1% (545) | 13.8% (152) |
| 600-1000 | 7.3% (793) | 7.2% (235) |
| 1000-1500 | 5.8% (709) | 4.2% (214) |
| 1500-2000 | 4.2% (595) | 1.2% (160) |
| 2000-3000 | 5.1% (898) | 3.5% (259) |

## By the vetting fit's SNR (v3 detection SNR on up to 16 sectors)

| vet SNR | found | density FAIL rate | FP rate (any cause) |
|---|---|---|---|
| 0–15 | 1464 | 23.3% | 25.4% |
| 15–20 | 125 | 5.6% | 12.0% |
| 20–30 | 348 | 2.9% | 5.7% |
| 30–50 | 726 | 3.6% | 5.1% |
| 50–100 | 1294 | 2.2% | 4.3% |
| 100– | 1588 | 1.9% | 3.7% |

## By noise tier

| tier | found | FP rate | density FAIL rate |
|---|---|---|---|
| normal | 3503 | 9.4% | 7.5% |
| strict | 1811 | 10.9% | 8.8% |
| tier3 | 231 | 12.1% | 8.2% |

## Is density FAIL concentrated on a few stars?

Stars with found injections: 143; stars with ≥ 1 density FAIL: 105.
Share of all 442 density FAILs from the worst 5 stars: 14%; worst 10: 26%; worst 20: 42%.
Stars where ≥ 50% of found injections fail density: 0.

## Correction (2026-12-19): vetting fits that lost the transit

The 'vet SNR 0–15' row above is dominated by fits with SNR exactly 0: v3's 16-sector vetting fit has depth 0 (no transit in the model). The density check uses that same fit.

| vetting fit | found | density FAIL | likely FP | median drift, vetting period (T14 units) | median drift, search period | median expected SNR |
|---|---|---|---|---|---|---|
| depth 0 (SNR 0.0) | 488 | 341 | 344 | 7.47 | 0.01 | 31.5 |
| transit present | 5057 | 101 | 213 | 0.21 | 0.01 | 66.8 |

Drift = |P − P_injected| × transits with data / T14 (a lower bound on how far the transits slide across the data). The search's period is right; the vetting refit's period is not, so its fold smears the transit.
