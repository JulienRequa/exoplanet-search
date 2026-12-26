"""Labels before and after the cross-check, for signals finished when the round's list was made. Counts only."""
import os, sys, json, glob, collections
os.chdir(os.path.expanduser("~/code/exoplanet-search")); import pandas as pd
S = pd.read_csv("private/eb_search/crosscheck/outcomes.csv"); S = S[S["round"] == "2026-12-26_1533"]
O = {(r.stage, r.tic, r.k): r.outcome for r in S.itertuples()}
lim = os.path.getmtime("private/eb_search/crosscheck/list_2026-12-26_1533.csv")
G = {"known binary, recovered": "known binary", "known binary, new period info": "known binary", "neighbour's binary": "nearby binary",
     "known binary, same period": "known binary", "known binary, other period": "known binary",
     "at a known TOI": "TOI or planet host", "planet host or TOI/CTOI": "TOI or planet host"}
for s in ("A", "B", "B2"):
    b, a, mv = collections.Counter(), collections.Counter(), collections.Counter()
    for f in glob.glob(f"private/eb_search/{s}/stars/*.json"):
        if "first_network" in f or os.path.getmtime(f) > lim: continue
        j = json.load(open(f))
        for k, q in enumerate((j.get("search") or {}).get("detections", [])):
            c = q.get("category")
            if not c: continue
            o = O.get((s, int(j["tic"]), k)); n = c if o is None or o.startswith("no match") else o
            b[G.get(c, c)] += 1; a[G.get(n, n)] += 1; mv[(G.get(c, c), G.get(n, n))] += 1
    print(f"## {s}: {sum(b.values())} labelled signals"); [print(f"  {x}: {b[x]} → {a[x]}") for x in sorted(set(b) | set(a))]
    print("  known binaries kept / added:", mv[("known binary", "known binary")], a["known binary"] - mv[("known binary", "known binary")])
v = S[S["outcome"].str.startswith("known variable")]
print("known variable, period matches:", v.groupby(["stage", "group"]).period_match.agg(["sum", "count"]).to_dict("index"))
