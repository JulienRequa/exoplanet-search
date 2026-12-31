"""python mirror_test.py cross|own   (rule: RULE.md). Per-star differences go to private/, counts to stdout."""
import os, re, sys, json, time, glob, shutil, tempfile, collections, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import eb_crosscheck as C, eb_xmatch as XM
ZA = "https://vizier.idia.ac.za/viz-bin/asu-tsv"
PRIV = os.path.join(C.PRIV, "mirror_test_2026-12-30"); os.makedirs(PRIV, exist_ok=True)
rng = np.random.default_rng(20261230)


def close(a, b, rel=0.0, tol=0.0):
    a, b = (np.nan if x is None else float(x) for x in (a, b))
    return (np.isnan(a) and np.isnan(b)) or abs(a - b) <= max(tol, rel * abs(b))


def key(x):
    n = lambda v: -1.0 if v is None or v != v else float(v)
    return (x["cat"], str(x["kind"]), str(x["type"]), x.get("by", ""), round(n(x["sep"]), 1), round(n(x["P"]), 4), n(x["sep"]))


def same(a, b):
    a, b = sorted(a, key=key), sorted(b, key=key)
    return len(a) == len(b) and all(all(str(x.get(k, "")) == str(y.get(k, "")) for k in ("cat", "kind", "type", "by", "pmatch"))
                                    and close(x["P"], y["P"], rel=1e-6) and close(x["sep"], y["sep"], tol=0.01) for x, y in zip(a, b))


def cross():
    O = pd.read_csv(os.path.join(C.OUT, "outcomes.csv")); O = O[O["outcome"] != C.OUTCOMES[1]].reset_index(drop=True)
    O["m"] = [json.loads(m) for m in O["matches"]]
    pick = set()
    for cat in list(C.TABLES) + list(C.CONES):
        t = np.unique([r.tic for r in O.itertuples() if any(x["cat"] == cat for x in r.m)])
        pick |= set(rng.permutation(t)[:25].tolist())
    none = np.unique([r.tic for r in O.itertuples() if not r.m]); pick |= set(rng.permutation(none)[:40].tolist())
    rest = [t for t in rng.permutation(np.unique(O["tic"])).tolist() if t not in pick]
    pick |= set(rest[:max(0, 240 - len(pick))])
    S = O[O["tic"].isin(pick)].reset_index(drop=True)
    print("stars", S["tic"].nunique(), "signals", len(S), flush=True)
    C.HOSTS = (ZA,)
    # the six tables from the copy
    old = sorted(glob.glob(os.path.join(C.OUT, "tables_*")))[-1]
    tmp = tempfile.mkdtemp(prefix="eb_mirror_"); d = os.path.join(tmp, "tables_za"); os.makedirs(d); bad = []
    for name, (src, per, tic, least) in C.TABLES.items():
        f = name.replace(" ", "_") + ".csv"
        try:
            x = C.ask(f"-source={src}\n-out={per}\n" + (f"-out={tic}\n" if tic else "") + f"-out.add=_RAJ2000\n-out.add=_DEJ2000\n-out.max={C.LIMIT}\n")
        except C.Incomplete as e:
            print("TABLE", name, "FAILED:", e, flush=True); bad.append(name); continue
        x.to_csv(os.path.join(d, f), index=False)
        a, b = (pd.read_csv(os.path.join(q, f), dtype=str).fillna("") for q in (old, d))
        eq = list(a.columns) == list(b.columns) and sorted(map(tuple, a.values)) == sorted(map(tuple, b.values))
        print("TABLE", name, len(a), "rows saved,", len(b), "from the copy:", "same" if eq else "DIFFERENT", flush=True)
        if not eq:
            bad.append(name)
    if len(os.listdir(d)) < len(C.TABLES):
        print("FAIL cross-check: a table did not answer"); sys.exit(1)
    for k in ("toi", "ctoi"):
        shutil.copy(os.path.join(old, k + ".csv"), d)
    C.OUT = tmp; T = C.load_tables(); shutil.rmtree(tmp)
    Q = S[["stage", "tic", "k", "ra", "dec", "P"]].copy()
    M, failed = C.lookup(Q, T, C.controls())
    lab = [C.OUTCOMES[C.outcome(m, t in T["toi"] or t in T["ctoi"], failed)] for m, t in zip(M, Q["tic"])]
    M = [json.loads(json.dumps(m, default=float)) for m in M]
    print("catalogues that failed:", failed or "none")
    dm = [i for i in range(len(S)) if not same(M[i], S["m"][i])]; dl = [i for i in range(len(S)) if lab[i] != S["outcome"][i]]
    seen, diff = collections.Counter(), collections.Counter()
    for i in range(len(S)):
        for cat in list(C.TABLES) + list(C.CONES):
            a, b = [x for x in M[i] if x["cat"] == cat], [x for x in S["m"][i] if x["cat"] == cat]
            seen[cat] += bool(b); diff[cat] += not same(a, b)
    for cat in list(C.TABLES) + list(C.CONES):
        print(f"  {cat}: signals with a saved match {seen[cat]}, different {diff[cat]}")
    print("exactly equal, every digit:", sum(sorted(map(lambda x: json.dumps(x, sort_keys=True), M[i])) == sorted(map(lambda x: json.dumps(x, sort_keys=True), S["m"][i])) for i in range(len(S))), "of", len(S))
    print("signals with different matches:", len(dm), "| with a different label:", len(dl))
    json.dump([dict(tic=int(S["tic"][i]), round=S["round"][i], old=S["m"][i], new=M[i], old_label=S["outcome"][i], new_label=lab[i]) for i in sorted(set(dm + dl))],
              open(os.path.join(PRIV, "cross_differences.json"), "w"), indent=1)
    ok = not (failed or bad or dm or dl)
    print("PASS cross-check" if ok else "FAIL cross-check"); sys.exit(not ok)


def own():
    ok, out, vers = True, [], collections.Counter()
    for src, cols in (("I/358/veb", "Source,Freq,RA_ICRS,DE_ICRS"), ("B/vsx/vsx", "Name,Type,Period")):
        pre = src.replace("/", "_") + "_"
        fs = sorted(f for s in ("A", "B", "B2", "B3") for f in glob.glob(os.path.join(C.PRIV, s, "xmatch_cache", pre + "*.tsv")))
        fs = rng.permutation(fs).tolist(); full, empty = [], []
        for f in fs:
            t = open(f).read()
            if XM.complete(t):
                (full if len(XM.read_tsv(t)) else empty).append(f)
            if len(full) >= 100 and len(empty) >= 200:
                break
        use = full[:100]; use += empty[:200 - len(use)]

        def one(f):
            q = re.search(r"request=https://[^?\s]+\?(\S+)", open(f).read()).group(1)      # the saved request, word for word
            assert q.startswith("-source=" + urllib.parse.quote(src, safe="")), q[:40]
            for k in range(3):
                try:
                    t = XM.fetch(f"{ZA}?{q}", 60)
                    if XM.complete(t):
                        break
                except Exception:
                    pass
                time.sleep(3)
            else:
                return f, None, None
            a, b = XM.read_tsv(open(f).read()), XM.read_tsv(t)
            for w, z in (("saved", open(f).read()), ("copy", t)):
                v = re.search(r"#Title: (Variable Star indeX, Version \S+)", z); vers[w, v.group(1) if v else "-"] += 1
            return f, list(a.columns) == list(b.columns) and sorted(map(tuple, a.values)) == sorted(map(tuple, b.values)), (a.to_dict("records"), b.to_dict("records"))
        with ThreadPoolExecutor(4) as ex:
            R = list(ex.map(one, use))
        no, dif = sum(r[1] is None for r in R), [r for r in R if r[1] is False]
        print(f"{src}: {len(R)} positions ({min(len(full), 100)} with entries): no answer {no}, different {len(dif)}", flush=True)
        out += [dict(src=src, file=os.path.basename(r[0]), old=r[2][0], new=r[2][1]) for r in dif]; ok &= not (no or dif) and len(R) == 200
    print("versions:", dict(vers))
    json.dump(out, open(os.path.join(PRIV, "own_differences.json"), "w"), indent=1)
    print("PASS own look-up" if ok else "FAIL own look-up"); sys.exit(not ok)


if __name__ == "__main__":
    {"cross": cross, "own": own}[sys.argv[1]]()
