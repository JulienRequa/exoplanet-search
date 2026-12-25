"""Report-only (Julien 2026-12-25, no rule change): split the T1″ matches into exact-period matches and "P or 2P"
matches, for detached (binary class) and for all binaries (binary class, or EW-like with morph ≥ 0.7), with the same
match rule as eb_run.score(): |P_adopt / (m · P_cat) − 1| < 0.5 %, m = 1, or m = ½ / 2 only when flagged "P or 2P".
A star counts as exact if any detection matches at m = 1; otherwise "P or 2P" if one matches at ½ or 2.
Also: how many "P or 2P" matches got the flag from the period clean-up's Rule B. Counts only.

    python scripts/eb_t1_breakdown.py [stage]      (default T1ppp) → results/eb_search/T1_breakdown.md
"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import pandas as pd
import eb_run as R

st = sys.argv[1] if len(sys.argv) > 1 else "T1ppp"
t1 = pd.read_csv(os.path.join(R.ROOT, R.STAGES[st]))
cnt = {g: dict(n=0, exact=0, por2=0, por2_ruleB=0) for g in ("detached", "all")}
for _, s in t1.iterrows():
    r = R.record(st, s["tic"])
    res = {"detached": None, "all": None}
    for d in R.best_det(r):
        c = d["cls"]
        q = c["P_adopt"] / s["P_cat"]
        exact = abs(q - 1) < 0.005
        half = c["twin_ambiguous"] and any(abs(q / m - 1) < 0.005 for m in (0.5, 2.0))
        kind = "exact" if exact else ("por2_ruleB" if half and (c.get("r3") or {}).get("rule") == "B"
                                      else "por2" if half else None)
        if kind is None:
            continue
        for g, ok in (("detached", c["cls"] in R.BINARY),
                      ("all", c["cls"] in R.BINARY or (c["cls"] == "EW-like" and s["morph"] >= 0.7))):
            if ok and (res[g] is None or res[g] != "exact"):
                res[g] = kind
    for g in ("detached", "all"):
        if g == "detached" and s["group"] != "detached":
            continue
        cnt[g]["n"] += 1
        if res[g]:
            cnt[g][res[g]] += 1
lines = [f"# {st} match breakdown (report only, no rule change; counts only)\n"]
for g, c in cnt.items():
    p2 = c["por2"] + c["por2_ruleB"]
    lines.append(f"- {g}: matched {c['exact'] + p2}/{c['n']} = exact period {c['exact']} + \"P or 2P\" {p2} "
                 f"(of which flagged by the period clean-up's Rule B: {c['por2_ruleB']})")
open(os.path.join(R.PUB, "T1_breakdown.md"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
