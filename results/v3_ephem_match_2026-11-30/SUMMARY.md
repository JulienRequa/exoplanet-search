# Ephemeris matching on dev stars (extra check on top of the baseline), 2026-11-30

Rules: scripts/v3_ephem_match.py header (committed before running). Baseline verdict unchanged.

Stars: 448; status: {'PASS': 371, 'FAIL': 51, 'WEAK': 26}

```
status        FAIL  PASS  WEAK
kind                          
blind FP        12    62    13
blind planet    12    86     2
dev FP           3    28     0
dev planet       0    20     0
dev3 FP          7    68     8
dev3 planet      9    86     2
known planet     7     6     0
v1 FP            1    15     1
```

EM1 chance FAIL rate (mean of 20): epoch shift 0.08%, period scale 0.12% (≤ 1%) → PASS
EM2 named known planets newly FAILed: 7; dev planets newly FAILed: 26/230 (≤ 1%) → FAIL
Overall: FAIL

(reported) dev FPs newly caught (baseline not likely FP → FAIL): 11/218; FAILs among FPs already likely FP: 12
(reported) baseline class of newly caught FPs: {'planet candidate': 7, 'needs follow-up': 4}
(reported) WEAK: planets 4, FPs 22
(reported) FAIL reasons: {'target catalogued as an EB at this ephemeris': 40, 'neighbour at the same ephemeris, bright enough': 11}
