"""EB search tests T1 and T2: draw the stars (docs/design_eb_search_2026-12-23.md §6 and §10.9, LOCKED).

    python scripts/eb_test_draw.py T1     → data/eb_test_T1_2026-12-23.csv
    python scripts/eb_test_draw.py T2     → data/eb_test_T2_2026-12-23.csv

Both exclude stage A, the stage-B sample (all 10,030 rows) and every star in our data/results/private tables (as
the stage-B draw), and need a SPOC 2-min light curve in the pool index (ExoData/eb_search_meta). Light curves:
≤ 6 sectors, earliest first.
T1: TESS EB catalogue snapshot (data/eb_catalogs_2026-12-23), 0.2 ≤ P ≤ 27 d, morph known; 100 with morph < 0.5
    and 100 with morph ≥ 0.5, each the first of numpy default_rng(20261223).permutation of its group (TIC-sorted).
T2: VSX (VizieR B/vsx/vsx) types ROT, BY, DSCT, GDOR, RRAB, RRC, ACV, SPB exactly, max mag < 12, sorted by name,
    numpy default_rng(20261223).permutation; in that order: the TIC within 2″ (VizieR IV/39/tic82; the nearest if
    several), kept if it is in the pool, not excluded, and has no VSX type containing "E" within 2′; first 200 kept.
Prints counts only.
"""
import os, sys, gzip, json, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]
os.chdir(ROOT)
import b3b_fresh_set as BF          # blind_v3 audit hook
import numpy as np
import pandas as pd
import exodata as X
import eb_xmatch as XM
from sampling import KNOWN_TICS, BLIND3_SNAPSHOT

SEED, MAX_SEC = 20261223, 6
IDX = os.path.join(X.EXODATA, "eb_search_meta", "tess_2min_lc_index_2026-12-23.tsv.gz")
T2_TYPES = ("ROT", "BY", "DSCT", "GDOR", "RRAB", "RRC", "ACV", "SPB")
CACHE = os.path.join(X.EXODATA, "eb_search_meta", "t2_cone_cache")


def pool_files():
    files = {}
    with gzip.open(IDX, "rt") as g:
        for line in g:
            t, s, f = line.rstrip("\n").split("\t")
            files.setdefault(int(t), []).append((int(s), f))
    return files


def excluded():
    toi = pd.concat([pd.read_csv("data/toi_2026-11-24.csv"), pd.read_csv(BLIND3_SNAPSHOT),
                     pd.read_csv("data/toi_2026-12-08.csv", comment="#")])
    toi2tic = dict(zip(toi["TOI"].round(2), toi["TIC ID"]))
    tabs = [f for f in __import__("glob").glob("data/*.csv") if "toi_" not in f and "claret" not in f
            and "eb_test_" not in f]
    tabs += __import__("glob").glob("results/**/*.csv", recursive=True)
    tabs += __import__("glob").glob("private/**/*.csv", recursive=True)
    tabs = [f for f in tabs if not any(s in f for s in BF.SKIP)]
    used = set(KNOWN_TICS.values())
    for f in tabs:
        used |= BF.tics_of(f, toi2tic)
    blind = pd.read_csv(BF.BLIND_RUN, usecols=["star"])["star"].astype(str).str.extract(r"TIC\s*(\d+)")[0]
    used |= set(blind.dropna().astype(int))
    used |= set(pd.read_csv("data/eb_stageA_targets_2026-12-23.csv")["tic"].astype(int))
    used |= set(pd.read_csv("data/eb_stageB_sample_2026-12-23.csv")["tic"].astype(int))
    return used


def lc_list(files, t):
    return " ".join(f for _, f in sorted(files[t])[:MAX_SEC])


def t1():
    out = "data/eb_test_T1_2026-12-23.csv"
    assert not os.path.exists(out), "never redraw"
    files, ex = pool_files(), excluded()
    eb = XM.catalogs()["eb"].copy()
    eb = eb[(eb["Per"] >= 0.2) & (eb["Per"] <= 27) & eb["Morph"].notna()]
    eb["TIC"] = eb["TIC"].astype(int)
    eb = eb[eb["TIC"].isin(set(files)) & ~eb["TIC"].isin(ex)].drop_duplicates("TIC").sort_values("TIC")
    rows = []
    for name, grp in (("detached", eb[eb["Morph"] < 0.5]), ("other", eb[eb["Morph"] >= 0.5])):
        perm = np.random.default_rng(SEED).permutation(len(grp))
        for k in perm[:100]:
            r = grp.iloc[k]
            rows.append(dict(tic=int(r["TIC"]), group=name, P_cat=float(r["Per"]), morph=float(r["Morph"]),
                             ra=float(r["RAJ2000"]), dec=float(r["DEJ2000"]), lc_files=lc_list(files, int(r["TIC"]))))
    pd.DataFrame(rows).to_csv(out, index=False)
    print(f"T1: eligible detached {int((eb['Morph'] < 0.5).sum())}, other {int((eb['Morph'] >= 0.5).sum())}; "
          f"drawn {len(rows)}")


def t2():
    out = "data/eb_test_T2_2026-12-23.csv"
    assert not os.path.exists(out), "never redraw"
    files, ex = pool_files(), excluded()
    os.makedirs(CACHE, exist_ok=True)
    vs = []
    for ty in T2_TYPES:
        q = urllib.parse.urlencode({"-source": "B/vsx/vsx", "Type": ty, "max": "<12", "-out.max": "unlimited",
                                    "-out": "Name,Type,max,RAJ2000,DEJ2000,Period"})
        vs.append(XM.read_tsv(XM.fetch(f"{XM.VIZ}?{q}", 600)))
    vs = pd.concat(vs).drop_duplicates("Name").sort_values("Name").reset_index(drop=True)
    vs["ra"] = pd.to_numeric(vs["RAJ2000"], errors="coerce"); vs["dec"] = pd.to_numeric(vs["DEJ2000"], errors="coerce")
    vs = vs[vs["ra"].notna() & vs["dec"].notna()].reset_index(drop=True)
    perm = np.random.default_rng(SEED).permutation(len(vs))
    rows, tried, why = [], 0, {}
    for k in perm:
        if len(rows) == 200:
            break
        r = vs.iloc[k]; tried += 1
        tic = XM.cone("IV/39/tic82", r["ra"], r["dec"], "TIC", CACHE)
        if tic.empty:
            why["no TIC within 2\""] = why.get("no TIC within 2\"", 0) + 1; continue
        tic["_r"] = pd.to_numeric(tic["_r"], errors="coerce")
        tic = tic[tic["_r"] * 60 <= 2.0]
        if tic.empty:
            why["no TIC within 2\""] = why.get("no TIC within 2\"", 0) + 1; continue
        t = int(tic.sort_values("_r").iloc[0]["TIC"])
        if t not in files:
            why["no 2-min data"] = why.get("no 2-min data", 0) + 1; continue
        if t in ex or t in {x["tic"] for x in rows}:
            why["excluded"] = why.get("excluded", 0) + 1; continue
        v = XM.cone("B/vsx/vsx", r["ra"], r["dec"], "Name,Type,Period", CACHE)
        if any("E" in str(x).upper() for x in v.get("Type", [])):
            why["eclipsing type within 2'"] = why.get("eclipsing type within 2'", 0) + 1; continue
        rows.append(dict(tic=t, vsx_type=r["Type"], P_vsx=r["Period"], ra=float(r["ra"]), dec=float(r["dec"]),
                         lc_files=lc_list(files, t)))
    pd.DataFrame(rows).to_csv(out, index=False)
    print(f"T2: VSX candidates {len(vs)}, tried {tried}, kept {len(rows)}; skipped {why}")
    print("types", pd.Series([x["vsx_type"] for x in rows]).value_counts().to_dict())


if __name__ == "__main__":
    {"T1": t1, "T2": t2}[sys.argv[1]]()
