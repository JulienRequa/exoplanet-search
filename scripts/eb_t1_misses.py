"""Report-only (no rule change): sort the T1 detached misses into kinds, counts only, and check how the period
clean-up (round 3) acted on real catalogue binaries: matches it made, and matches it broke (period right before the
clean-up, wrong after). Same match rule as eb_run.score().

    python scripts/eb_t1_misses.py [stage]      (default T1ppp) → results/eb_search/T1_misses.md
"""
import os, sys
from collections import Counter
from fractions import Fraction
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import pandas as pd
import eb_run as R

st = sys.argv[1] if len(sys.argv) > 1 else "T1ppp"
t1 = pd.read_csv(os.path.join(R.ROOT, R.STAGES[st]))
ok = lambda q, m: abs(q / m - 1) < 0.005
def match(c, P):
    q = c["P_adopt"] / P
    return ok(q, 1) or (c["twin_ambiguous"] and (ok(q, .5) or ok(q, 2)))
kinds = {g: Counter() for g in ("detached", "all")}
r3 = Counter()
for _, s in t1.iterrows():
    r = R.record(st, s["tic"]); dets = R.best_det(r)
    for d in dets:
        c = d["cls"]; Pb = c.get("P_before_r3")
        if Pb is None or c["cls"] not in R.BINARY:
            continue
        before = abs(Pb / s["P_cat"] - 1) < 0.005; after = match(c, s["P_cat"])
        r3["binary-class detections looked at"] += 1
        if Pb != c["P_adopt"]:
            r3["period changed by clean-up"] += 1
        if before and not after: r3["right before, wrong after (broken)"] += 1
        if after and not before: r3["wrong before, right after (fixed)"] += 1
    for g in ("detached", "all"):
        if g == "detached" and s["group"] != "detached":
            continue
        isbin = lambda c: c["cls"] in R.BINARY or (g == "all" and c["cls"] == "EW-like" and s["morph"] >= 0.7)
        if any(isbin(d["cls"]) and match(d["cls"], s["P_cat"]) for d in dets):
            continue
        bins = [d["cls"] for d in dets if isbin(d["cls"])]
        if not dets:
            kinds[g]["no detection"] += 1
        elif not bins:
            kinds[g]["no binary call: best is " + dets[0]["cls"]["cls"]] += 1
        else:
            q = bins[0]["P_adopt"] / s["P_cat"]; f = Fraction(q).limit_denominator(10)
            if abs(q - 1) < 0.05:
                kinds[g]["binary, right period but off by 0.5-5%"] += 1
            elif abs(float(f) / q - 1) < 0.005:
                kinds[g][f"binary at {f}x catalogue period"] += 1
            else:
                kinds[g]["binary at an unrelated period"] += 1
L = [f"# {st} misses (report only, no rule change; counts only)\n"]
for g, k in kinds.items():
    L.append(f"## {g}: {sum(k.values())} misses")
    L += [f"- {n}: {v}" for n, v in sorted(k.items(), key=lambda x: -x[1])]
    L.append("")
L.append("## period clean-up on real catalogue binaries (binary-class detections)")
L += [f"- {n}: {v}" for n, v in r3.items()]
open(os.path.join(R.PUB, "T1_misses.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
