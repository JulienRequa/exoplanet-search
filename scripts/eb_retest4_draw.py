"""EB search round 4 (docs/design_eb_search_2026-12-23.md §15, Julien 2026-12-25): draw T1‴/T2‴/T3‴ AFTER the lock.
Copy of scripts/eb_retest3_draw.py with: seed 20261226; outputs data/eb_retest_T{1,2,3}ppp_r4.csv; T1″/T2″/T3″ also
excluded; T3‴ continues the fixed order after T3″'s last position and refuses unless T3′ and T3″ are rebuilt exactly.

Round-3 description: draw T1″/T2″/T3″ AFTER the lock.
Copy of scripts/eb_retest_draw.py (round 2) with: seed 20261225; outputs data/eb_retest_T{1,2,3}pp_r3.csv; every
earlier test set excluded (T1, T2, T1′, T2′, T3′); T3″ continues the fixed order after T3′'s last position and
refuses unless T3′ is rebuilt exactly. Batch 3 drops T1″/T2″/T3″ stars at run time (scripts/eb_run.py rows).

Round-2 description, unchanged otherwise:

    python scripts/eb_retest_draw.py T1p            → data/eb_retest_T1p_2026-12-24.csv   (T1′, 200 binaries)
    python scripts/eb_retest_draw.py T2p            → data/eb_retest_T2p_2026-12-24.csv   (T2′, 200 variables)
    python scripts/eb_retest_draw.py T3p LIST_DIR   → data/eb_retest_T3p_2026-12-24.csv   (T3′, 1,200 flipped)

Draw order: T1p, then T2p, then T3p (each later set excludes the earlier ones). Counts only are printed; no light
curve is opened.
T1′: as eb_test_draw.t1 (TESS EB catalogue snapshot, 0.2 ≤ P ≤ 27 d, morph known, SPOC 2-min data), seed 20261224;
     excludes the 200 T1 stars and everything eb_test_draw.excluded() excludes (stage A, stage B, every table in
     data/ results/ private/ — which includes the batch-2 order —, the blind sets).
T2′: as eb_test_draw.t2 (VSX types ROT, BY, DSCT, GDOR, RRAB, RRC, ACV, SPB; TIC within 2″; no eclipsing type within
     2′), seed 20261224; excludes the 200 T2 stars and T1′ as well. (The other 364 VSX stars tried for T2 were
     rejected for reasons that reject them again here: no TIC, no 2-min data, excluded, eclipsing neighbour.)
T3′: the stage-B pool rebuilt exactly as eb_batch2_draw.py does; refuses unless positions 1–10,030 equal the locked
     stage-B sample and the batch-2 file equals positions 10,031–50,030 (test stars skipped). Then positions
     50,031 onward in order, skipping any T1/T2/T1′/T2′ star, until 1,200 stars. Light curves: ≤ 6, earliest first.
"""
import os, sys, re, glob
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]
os.chdir(ROOT)
import numpy as np
import pandas as pd
import eb_test_draw as TD
import eb_stageB_draw as D

SEED = 20261226
OUT = {"T1p": "data/eb_retest_T1ppp_r4.csv", "T2p": "data/eb_retest_T2ppp_r4.csv", "T3p": "data/eb_retest_T3ppp_r4.csv"}
OLD = ("data/eb_test_T1_2026-12-23.csv", "data/eb_test_T2_2026-12-23.csv", "data/eb_retest_T1p_2026-12-24.csv",
       "data/eb_retest_T2p_2026-12-24.csv", "data/eb_retest_T3p_2026-12-24.csv",
       "data/eb_retest_T1pp_r3.csv", "data/eb_retest_T2pp_r3.csv", "data/eb_retest_T3pp_r3.csv")
T3P_R2 = "data/eb_retest_T3p_2026-12-24.csv"
N_T3P = 1200
LATER = ("eb_stageB_sample", "eb_test_", "eb_batch2_", "eb_batch3_", "eb_retest_")


def tics(paths):
    out = set()
    for p in paths:
        if os.path.exists(p):
            out |= set(pd.read_csv(p)["tic"].astype(int))
    return out


def t1p():
    """eb_test_draw.t1 with seed 20261224, this output, and the T1 stars excluded (same code otherwise)."""
    out = OUT["T1p"]
    assert not os.path.exists(out), "never redraw"
    XM = TD.XM
    files, ex = TD.pool_files(), TD.excluded() | tics(OLD)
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
                             ra=float(r["RAJ2000"]), dec=float(r["DEJ2000"]), lc_files=TD.lc_list(files, int(r["TIC"]))))
    pd.DataFrame(rows).to_csv(out, index=False)
    print(f"T1p: eligible detached {int((eb['Morph'] < 0.5).sum())}, other {int((eb['Morph'] >= 0.5).sum())}; "
          f"drawn {len(rows)}")


def t2p():
    """eb_test_draw.t2 with seed 20261224, this output, and the T2 and T1′ stars excluded (same code otherwise)."""
    import urllib.parse
    out = OUT["T2p"]
    assert not os.path.exists(out), "never redraw"
    assert os.path.exists(OUT["T1p"]), "draw T1p first"
    XM = TD.XM
    files, ex = TD.pool_files(), TD.excluded() | tics(OLD) | tics([OUT["T1p"]])
    os.makedirs(TD.CACHE, exist_ok=True)
    vs = []
    for ty in TD.T2_TYPES:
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
        tic = XM.cone("IV/39/tic82", r["ra"], r["dec"], "TIC", TD.CACHE)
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
        v = XM.cone("B/vsx/vsx", r["ra"], r["dec"], "Name,Type,Period", TD.CACHE)
        if any("E" in str(x).upper() for x in v.get("Type", [])):
            why["eclipsing type within 2'"] = why.get("eclipsing type within 2'", 0) + 1; continue
        rows.append(dict(tic=t, vsx_type=r["Type"], P_vsx=r["Period"], ra=float(r["ra"]), dec=float(r["dec"]),
                         lc_files=TD.lc_list(files, t)))
    pd.DataFrame(rows).to_csv(out, index=False)
    print(f"T2p: VSX candidates {len(vs)}, tried {tried}, kept {len(rows)}; skipped {why}")
    print("types", pd.Series([x["vsx_type"] for x in rows]).value_counts().to_dict())


def t3p(list_dir):
    import b3b_fresh_set as BF
    from sampling import KNOWN_TICS, BLIND3_SNAPSHOT
    out = OUT["T3p"]
    assert not os.path.exists(out), "never redraw"
    assert os.path.exists(OUT["T1p"]) and os.path.exists(OUT["T2p"]), "draw T1p and T2p first"
    files = {}
    shs = sorted(glob.glob(os.path.join(list_dir, "s*.sh")), key=lambda p: int(re.findall(r"\d+", os.path.basename(p))[0]))
    for p in shs:
        for line in open(p):
            m = D.PAT.search(line)
            if m:
                files.setdefault(int(m.group(3)), []).append((int(m.group(2)), m.group(1)))
    toi = pd.concat([pd.read_csv("data/toi_2026-11-24.csv"), pd.read_csv(BLIND3_SNAPSHOT),
                     pd.read_csv("data/toi_2026-12-08.csv", comment="#")])
    toi2tic = dict(zip(toi["TOI"].round(2), toi["TIC ID"]))
    tabs = [f for f in glob.glob("data/*.csv") if "toi_" not in f and "claret" not in f and not any(x in f for x in LATER)]
    tabs += glob.glob("results/**/*.csv", recursive=True) + glob.glob("private/**/*.csv", recursive=True)
    tabs = [f for f in tabs if not any(s in f for s in BF.SKIP)]
    used = set(KNOWN_TICS.values())
    for f in tabs:
        used |= BF.tics_of(f, toi2tic)
    blind = pd.read_csv(BF.BLIND_RUN, usecols=["star"])["star"].astype(str).str.extract(r"TIC\s*(\d+)")[0]
    blind = set(blind.dropna().astype(int))
    stage_a = set(pd.read_csv(D.STAGE_A)["tic"].astype(int))
    pool = np.array(sorted(set(files) - used - blind - stage_a), dtype=np.int64)
    perm = np.random.default_rng(D.SEED).permutation(pool.size)
    locked = pd.read_csv(D.OUT)["tic"].astype(int).tolist()
    if pool[perm[:len(locked)]].tolist() != locked:
        sys.exit("Refusing: rebuilt order differs from the locked stage-B sample")
    b2 = pd.read_csv("data/eb_batch2_order_2026-12-23.csv")
    last = int(b2["order"].max())
    tests_old = tics(OLD[:5])                       # as when batch 2 and round 3 were checked
    want = [int(pool[perm[k]]) for k in range(len(locked), last) if int(pool[perm[k]]) not in tests_old]
    if want != b2["tic"].astype(int).tolist():
        sys.exit("Refusing: rebuilt order differs from the locked batch-2 order")
    skip = tics(OLD) | tics([OUT["T1p"], OUT["T2p"]])
    t3r2 = pd.read_csv(T3P_R2)                     # round 3: rebuild T3′ exactly, then continue after it
    skip2 = set(pd.read_csv(OLD[0])["tic"].astype(int)) | set(pd.read_csv(OLD[1])["tic"].astype(int)) \
        | tics([OLD[2], OLD[3]])
    re2, k2 = [], last
    while len(re2) < len(t3r2):
        t = int(pool[perm[k2]]); k2 += 1
        if t not in skip2:
            re2.append((k2, t))
    if [t for _, t in re2] != t3r2["tic"].astype(int).tolist() or [o for o, _ in re2] != t3r2["order"].tolist():
        sys.exit("Refusing: rebuilt order differs from the locked T3′ draw")
    t3r3 = pd.read_csv(OLD[7])                     # round 4: rebuild T3″ exactly, then continue after it
    skip3, re3 = tics(OLD[:7]), []
    while len(re3) < len(t3r3):
        t = int(pool[perm[k2]]); k2 += 1
        if t not in skip3:
            re3.append((k2, t))
    if [t for _, t in re3] != t3r3["tic"].astype(int).tolist() or [o for o, _ in re3] != t3r3["order"].tolist():
        sys.exit("Refusing: rebuilt order differs from the locked T3″ draw")
    last = k2
    rows, skipped, k = [], 0, last
    while len(rows) < N_T3P:
        t = int(pool[perm[k]])
        k += 1
        if t in skip:
            skipped += 1; continue
        fl = sorted(files[t])
        rows.append(dict(order=k, tic=t, role="T3ppp", n_sectors_mast=len({s for s, _ in fl}),
                         lc_files=" ".join(f for _, f in fl[:D.MAX_SEC])))
    pd.DataFrame(rows).to_csv(out, index=False)
    print(f"pool {pool.size}; checks passed (stage B, batch 2, T3′ and T3″ match); T3‴: positions {last + 1}–{k}, "
          f"{len(rows)} stars, {skipped} test stars skipped; single-sector {sum(r['n_sectors_mast'] == 1 for r in rows)}; "
          f"mean sectors {np.mean([r['n_sectors_mast'] for r in rows]):.2f}")


if __name__ == "__main__":
    w = sys.argv[1]
    if w == "T1p":
        t1p()
    elif w == "T2p":
        t2p()
    elif w == "T3p":
        t3p(sys.argv[2])
