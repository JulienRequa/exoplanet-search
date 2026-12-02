# Light-curve checks, more-sector re-validation — 2026-12-01

Rules: sims/allsectors_lc_revalidation_sim.py header (committed before any run).

## secondary (b)

Stars: 21000; errors 0.

| N | rule | measured | result |
|---|---|---|---|
| 4 | S1 planets FAIL ≤ 0.2% (≤ 0.5% per subgroup) | 6/5000 = 0.12% | PASS |
| 4 | S2 quiet strong circular EBs caught ≥ 90% | 413/414 = 99.76% | PASS |
| 4 | S3 CANNOT_RUN ≤ 5% (all, short orbits) | 24/7000 = 0.34%; short 24/1188 = 2.02% | PASS |
| 8 | S1 planets FAIL ≤ 0.2% (≤ 0.5% per subgroup) | 8/5000 = 0.16% ✗ spotted P_rot 5–10 d 3/450 = 0.67% ✗ short orbit 4/771 = 0.52% | FAIL |
| 8 | S2 quiet strong circular EBs caught ≥ 90% | 452/456 = 99.12% | PASS |
| 8 | S3 CANNOT_RUN ≤ 5% (all, short orbits) | 28/7000 = 0.40%; short 28/1182 = 2.37% | PASS |
| 16 | S1 planets FAIL ≤ 0.2% (≤ 0.5% per subgroup) | 10/5000 = 0.20% ✗ short orbit 9/819 = 1.10% | FAIL |
| 16 | S2 quiet strong circular EBs caught ≥ 90% | 491/492 = 99.80% | PASS |
| 16 | S3 CANNOT_RUN ≤ 5% (all, short orbits) | 16/7000 = 0.23%; short 16/1226 = 1.31% | PASS |

**secondary (b): N_max = 4**

## density

Stars: 21000; errors 0.

| N | rule | measured | result |
|---|---|---|---|
| 4 | D1 planets density FAIL ≤ 0.2% (≤ 0.5% per subgroup) | 5/5000 = 0.10% | PASS |
| 4 | D2 density cannot be computed ≤ 5% | 0/7000 = 0.00% | PASS |
| 4 | (reported) planets density WEAK | 462/5000 = 9.24% |  |
| 4 | (reported) EBs density FAIL | 0/2000 = 0.00% |  |
| 8 | D1 planets density FAIL ≤ 0.2% (≤ 0.5% per subgroup) | 2/5000 = 0.04% | PASS |
| 8 | D2 density cannot be computed ≤ 5% | 0/7000 = 0.00% | PASS |
| 8 | (reported) planets density WEAK | 261/5000 = 5.22% |  |
| 8 | (reported) EBs density FAIL | 0/2000 = 0.00% |  |
| 16 | D1 planets density FAIL ≤ 0.2% (≤ 0.5% per subgroup) | 1/5000 = 0.02% | PASS |
| 16 | D2 density cannot be computed ≤ 5% | 0/7000 = 0.00% | PASS |
| 16 | (reported) planets density WEAK | 123/5000 = 2.46% |  |
| 16 | (reported) EBs density FAIL | 0/2000 = 0.00% |  |

**density: N_max = 16**

## odd/even (a)

Not run yet.

