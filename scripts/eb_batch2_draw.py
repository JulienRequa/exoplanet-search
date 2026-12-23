"""EB search batch 2 (Julien 2026-12-23): the next stars of the SAME fixed random order after the 10,000 stage-B
stars and the 30-star speedup batch.

    python scripts/eb_batch2_draw.py LIST_DIR     → data/eb_batch2_order_2026-12-23.csv

Rebuilds the stage-B pool exactly as scripts/eb_stageB_draw.py did on 2026-12-23. Only files written after that draw
are left out of the exclusion scan (data/eb_stageB_sample*, data/eb_test_*, data/eb_batch2_*), so the pool is the
same. It checks that positions 1–10,030 of the permutation equal the locked sample, in order, and refuses
otherwise. Positions 10,031 … 10,030 + N_B2 become batch 2, in that order. A star of test T1 or T2 is skipped and
counted (tests stay apart from the run).
"""
import os, sys, re, glob
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]
os.chdir(ROOT)
import b3b_fresh_set as BF
import numpy as np
import pandas as pd
from sampling import KNOWN_TICS, BLIND3_SNAPSHOT
import eb_stageB_draw as D

N_B2 = 40000
OUT = "data/eb_batch2_order_2026-12-23.csv"
LATER = ("eb_stageB_sample", "eb_test_", "eb_batch2_")


def main(list_dir):
    assert not os.path.exists(OUT), "never redraw"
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
    first = pool[perm[:len(locked)]].tolist()
    if first != locked:
        k = next(i for i, (a, b) in enumerate(zip(first, locked)) if a != b)
        sys.exit(f"Refusing: rebuilt order differs from the locked sample at position {k + 1}")
    tests = set()
    for t in ("data/eb_test_T1_2026-12-23.csv", "data/eb_test_T2_2026-12-23.csv"):
        if os.path.exists(t):
            tests |= set(pd.read_csv(t)["tic"].astype(int))
    rows, skipped = [], 0
    for k in range(len(locked), len(locked) + N_B2):
        t = int(pool[perm[k]])
        if t in tests:
            skipped += 1; continue
        fl = sorted(files[t])
        rows.append(dict(order=k + 1, tic=t, role="batch2", n_sectors_mast=len({s for s, _ in fl}),
                         lc_files=" ".join(f for _, f in fl[:D.MAX_SEC])))
    pd.DataFrame(rows).to_csv(OUT, index=False)
    print(f"pool {pool.size} (same as the stage-B draw: first {len(locked)} match the locked sample in order); "
          f"batch 2: positions {len(locked) + 1}–{len(locked) + N_B2}, {len(rows)} stars, {skipped} test stars skipped; "
          f"single-sector {sum(r['n_sectors_mast'] == 1 for r in rows)}")


if __name__ == "__main__":
    main(sys.argv[1])
