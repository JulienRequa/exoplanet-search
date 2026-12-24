"""EB search batch 3 (Julien 2026-12-24, scale-up: goal 50,000, stretch 100,000): positions 50,031–100,030 of the SAME
fixed random order.

    python scripts/eb_batch3_draw.py LIST_DIR     → data/eb_batch3_order_2026-12-24.csv

Rebuilds the stage-B pool exactly as eb_stageB_draw.py / eb_batch2_draw.py did (files written after the stage-B draw
are left out of the exclusion scan, so the pool is the same). Refuses unless positions 1–10,030 equal the locked
stage-B sample and the batch-2 file equals positions 10,031–50,030 (T1/T2 stars skipped). Positions 50,031–100,030
become batch 3, in order; T1/T2 stars are skipped here. The fresh tests T1′/T2′/T3′ are drawn after the lock, so their
stars are excluded at run time by the locked rule in eb_run.py (rows("B3") drops every T1p/T2p/T3p star). T3′ is
the first 1,200 non-test stars after position 50,030, so batch 3 in practice starts after them.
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

FIRST, LAST = 50031, 100030
OUT = "data/eb_batch3_order_2026-12-24.csv"
B2 = "data/eb_batch2_order_2026-12-23.csv"
TESTS = ("data/eb_test_T1_2026-12-23.csv", "data/eb_test_T2_2026-12-23.csv")
LATER = ("eb_stageB_sample", "eb_test_", "eb_batch2_", "eb_batch3_", "eb_retest_")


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
    if pool[perm[:len(locked)]].tolist() != locked:
        sys.exit("Refusing: rebuilt order differs from the locked stage-B sample")
    tests = set()
    for t in TESTS:
        tests |= set(pd.read_csv(t)["tic"].astype(int))
    b2 = pd.read_csv(B2)
    want = [int(pool[perm[k]]) for k in range(len(locked), FIRST - 1) if int(pool[perm[k]]) not in tests]
    if want != b2["tic"].astype(int).tolist() or int(b2["order"].max()) != FIRST - 1:
        sys.exit("Refusing: rebuilt order differs from the locked batch-2 order")
    rows, skipped = [], 0
    for k in range(FIRST - 1, min(LAST, pool.size)):
        t = int(pool[perm[k]])
        if t in tests:
            skipped += 1; continue
        fl = sorted(files[t])
        rows.append(dict(order=k + 1, tic=t, role="batch3", n_sectors_mast=len({s for s, _ in fl}),
                         lc_files=" ".join(f for _, f in fl[:D.MAX_SEC])))
    pd.DataFrame(rows).to_csv(OUT, index=False)
    print(f"pool {pool.size}; checks passed (stage B and batch 2 match in order); batch 3: positions {FIRST}–{LAST}, "
          f"{len(rows)} stars, {skipped} T1/T2 stars skipped; single-sector {sum(r['n_sectors_mast'] == 1 for r in rows)}; "
          f"mean sectors {np.mean([r['n_sectors_mast'] for r in rows]):.2f}")


if __name__ == "__main__":
    main(sys.argv[1])
