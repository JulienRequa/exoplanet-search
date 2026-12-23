"""EB search stage B: draw the 10,000 new stars (+ the 30-star speedup batch). docs/design_eb_search_2026-12-23.md
§10.2 (LOCKED 2026-12-23), pool source per amendment §10.12.

    python scripts/eb_stageB_draw.py LIST_DIR     LIST_DIR = MAST's per-sector tesscurl_sector_N_lc.sh files

Pool: every TIC with a SPOC 2-min light-curve file in MAST's per-sector lists (sectors 1–109 on 2026-12-23), minus
every star in any data/, results/ or private/ table (scripts/b3b_fresh_set.tics_of, the same rule as B-E2; the 13
known hosts), minus the blind_v3 stars via the blind run's result table (star column only), minus stage A.
data/blind_v3* is never opened (audit hook). Sort by TIC, numpy default_rng(20261223).permutation; the first
10,000 are stage B in processing order, 10,001–10,030 the speedup batch.
Writes data/eb_stageB_sample_2026-12-23.csv (order, tic, role, n_sectors_mast, first ≤ 6 light-curve file names)
and the full pool index (gzipped) to ExoData/eb_search_meta/. Prints counts only.
"""
import os, sys, re, glob, gzip, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]
os.chdir(ROOT)
import b3b_fresh_set as BF          # installs the blind_v3 audit hook
import numpy as np
import pandas as pd
import exodata as X
from sampling import KNOWN_TICS, BLIND3_SNAPSHOT

SEED, N_B, N_SPEED, MAX_SEC = 20261223, 10000, 30, 6
OUT = "data/eb_stageB_sample_2026-12-23.csv"
STAGE_A = "data/eb_stageA_targets_2026-12-23.csv"
PAT = re.compile(r"-o (tess\d{13}-s(\d{4})-(\d{16})-\d{4}-s_lc\.fits) ")


def main(list_dir):
    assert not os.path.exists(OUT), f"{OUT} already written; never redraw"
    X.require()
    files = {}
    shs = sorted(glob.glob(os.path.join(list_dir, "s*.sh")), key=lambda p: int(re.findall(r"\d+", os.path.basename(p))[0]))
    for p in shs:
        for line in open(p):
            m = PAT.search(line)
            if m:
                files.setdefault(int(m.group(3)), []).append((int(m.group(2)), m.group(1)))
    toi = pd.concat([pd.read_csv("data/toi_2026-11-24.csv"), pd.read_csv(BLIND3_SNAPSHOT),
                     pd.read_csv("data/toi_2026-12-08.csv", comment="#")])
    toi2tic = dict(zip(toi["TOI"].round(2), toi["TIC ID"]))
    tabs = [f for f in glob.glob("data/*.csv") if "toi_" not in f and "claret" not in f]
    tabs += glob.glob("results/**/*.csv", recursive=True) + glob.glob("private/**/*.csv", recursive=True)
    tabs = [f for f in tabs if not any(s in f for s in BF.SKIP)]
    used = set(KNOWN_TICS.values())
    for f in tabs:
        used |= BF.tics_of(f, toi2tic)
    blind = pd.read_csv(BF.BLIND_RUN, usecols=["star"])["star"].astype(str).str.extract(r"TIC\s*(\d+)")[0]
    blind = set(blind.dropna().astype(int))
    assert len(blind) == 200
    stage_a = set(pd.read_csv(STAGE_A)["tic"].astype(int))
    allt = set(files)
    pool = np.array(sorted(allt - used - blind - stage_a), dtype=np.int64)
    perm = np.random.default_rng(SEED).permutation(pool.size)
    pick = pool[perm[:N_B + N_SPEED]]
    rows = []
    for k, t in enumerate(pick):
        fl = sorted(files[int(t)])                       # MAST order = sector order
        rows.append(dict(order=k + 1, tic=int(t), role="stageB" if k < N_B else "speedup_batch",
                         n_sectors_mast=len({s for s, _ in fl}),
                         lc_files=" ".join(f for _, f in fl[:MAX_SEC])))
    pd.DataFrame(rows).to_csv(OUT, index=False)
    meta = X.subdir(os.path.join(X.EXODATA, "eb_search_meta"))
    idx = os.path.join(meta, "tess_2min_lc_index_2026-12-23.tsv.gz")
    with gzip.open(idx, "wt") as g:
        for t in sorted(files):
            for s, f in sorted(files[t]):
                g.write(f"{t}\t{s}\t{f}\n")
    print(f"sector lists {len(shs)}; light-curve files {sum(len(v) for v in files.values())}; stars {len(allt)}")
    print(f"removed: used in our tables {len(allt & used)}, blind_v3 run table {len(allt & blind)}, "
          f"stage A {len(allt & stage_a)}; pool {pool.size}")
    nsec = np.array([r["n_sectors_mast"] for r in rows[:N_B]])
    print(f"stage B {N_B}: sectors at MAST median {np.median(nsec):.0f}, files to fetch (≤ 6) "
          f"{sum(min(n, MAX_SEC) for n in nsec)}; speedup batch {N_SPEED}")
    print("pool index", idx, hashlib.md5(open(idx, "rb").read()).hexdigest())


if __name__ == "__main__":
    main(sys.argv[1])
