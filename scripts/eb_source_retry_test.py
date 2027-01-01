"""Self-test of the sector choice on made-up timings."""
import eb_source_retry as A
n = ["tess2021118034608-s0038-x", "tess2021146024351-s0039-x", "tess2023096110322-s0064-x"]
a = [A.start(x) for x in n]; assert abs(a[0] - 2332.66) < .01, a[0]
assert A.expected(n[0], a[0] + 1, 10) == 3 and A.expected(n[0], a[0] + 1, 12.8) == 2 and A.expected(n[0], a[0] + 27, 100) == 0
S = [(38, n[0]), (39, n[1]), (64, n[2])]
assert [x[0] for x in A.choose(S, a[0] + 1, 5)] == [38, 39]                       # never more than two, in time order
P = 11.0; got = [x[0] for x in A.choose(S, a[2] + 1, P)]; assert 64 in got and all(A.expected(dict(S)[s], a[2] + 1, P) >= 3 for s in got)
assert A.choose(S, a[0] + 1, 14) == []
print("ALL OK")
