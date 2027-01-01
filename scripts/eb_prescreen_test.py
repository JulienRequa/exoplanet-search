"""Self-test of the pre-screen rules on made-up numbers."""
import eb_prescreen as P
import numpy as np
n = float("nan")
assert P.group(2.0, [2.001]) == P.GROUPS[0] and P.group(2.0, [4.0, 9]) == P.GROUPS[0] and P.group(2.0, [1.0]) == P.GROUPS[0]
assert P.group(2.0, [2.02]) == P.GROUPS[1] and P.group(2.0, [n, 7]) == P.GROUPS[1]
assert P.group(2.0, [n]) == P.GROUPS[2] and P.group(2.0, []) == P.GROUPS[2] and P.group(2.0, [0]) == P.GROUPS[2]
assert P.ratio(2, 4) == "ours = 1/2" and P.ratio(4, 2) == "ours = 2x" and P.ratio(3, 1) == "ours = 3x" and P.ratio(1, 1) == "same" and P.ratio(1, 1.3) == ""
assert P.capable(5.0, 0.01) and not P.capable(5.1, 0.01) and P.capable(-1, 1.0)
ph = np.linspace(-.5, .499, 5000); f = np.where(abs(ph) < .05, .9, 1.0)
b = P.binned(ph, f, 100); assert b[50] == .9 and b[10] == 1 and len(b) == 100
print("ALL OK")
