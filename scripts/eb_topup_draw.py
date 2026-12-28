"""EB search top-up (Julien 2026-12-28; docs/design_eb_topup_2026-12-28.md): the next 302 stars of the SAME fixed random order, after batch 3.

    python scripts/eb_topup_draw.py LIST_DIR     → data/eb_topup_order_2026-12-28.csv

Rebuilds the pool as scripts/eb_batch3_draw.py does. The exclusion scan leaves out every table written after the batch 3 draw (file time), so the
pool is the one batch 3 came from. Refuses unless positions 1–100,030 give the locked stage-B, batch-2 and batch-3 files exactly. Then goes on from
position 100,031 in order, skipping every test star (T1…T3‴), as batch 3 does at run time. Counts only are printed.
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

N = 302
OUT, B2, B3 = "data/eb_topup_order_2026-12-28.csv", "data/eb_batch2_order_2026-12-23.csv", "data/eb_batch3_order_2026-12-24.csv"
T12 = ("data/eb_test_T1_2026-12-23.csv", "data/eb_test_T2_2026-12-23.csv")
RETESTS = tuple(f"data/eb_retest_{t}_2026-12-24.csv" for t in ("T1p", "T2p", "T3p")) + tuple(
    f"data/eb_retest_{t}pp_r3.csv" for t in ("T1", "T2", "T3")) + tuple(f"data/eb_retest_{t}ppp_r4.csv" for t in ("T1", "T2", "T3"))
LATER = ("eb_stageB_sample", "eb_test_", "eb_batch2_", "eb_batch3_", "eb_retest_", "eb_topup_")


def tics(paths):
    return set().union(*(set(pd.read_csv(p)["tic"].astype(int)) for p in paths))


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
    drawn = os.path.getmtime(B3); new = [f for f in tabs if os.path.getmtime(f) > drawn]
    used = set(KNOWN_TICS.values())
    for f in tabs:
        if f not in new:
            used |= BF.tics_of(f, toi2tic)
    blind = pd.read_csv(BF.BLIND_RUN, usecols=["star"])["star"].astype(str).str.extract(r"TIC\s*(\d+)")[0]
    blind = set(blind.dropna().astype(int))
    stage_a = set(pd.read_csv(D.STAGE_A)["tic"].astype(int))
    pool = np.array(sorted(set(files) - used - blind - stage_a), dtype=np.int64)
    order = pool[np.random.default_rng(D.SEED).permutation(pool.size)].tolist()
    t12, locked = tics(T12), pd.read_csv(D.OUT)["tic"].astype(int).tolist()
    b2, b3 = pd.read_csv(B2), pd.read_csv(B3); e2, e3 = int(b2["order"].max()), int(b3["order"].max())
    if order[:len(locked)] != locked:
        sys.exit("Refusing: rebuilt order differs from the locked stage-B sample")
    if [t for t in order[len(locked):e2] if t not in t12] != b2["tic"].astype(int).tolist():
        sys.exit("Refusing: rebuilt order differs from the locked batch-2 order")
    if [t for t in order[e2:e3] if t not in t12] != b3["tic"].astype(int).tolist() or e3 != 100030:
        sys.exit("Refusing: rebuilt order differs from the locked batch-3 order")
    skip, rows, skipped, k = t12 | tics(RETESTS), [], 0, e3
    while len(rows) < N:
        t = order[k]; k += 1
        if t in skip:
            skipped += 1; continue
        fl = sorted(files[t])
        rows.append(dict(order=k, tic=t, role="topup", n_sectors_mast=len({s for s, _ in fl}), lc_files=" ".join(f for _, f in fl[:D.MAX_SEC])))
    seen = set(locked) | set(b2["tic"].astype(int)) | set(b3["tic"].astype(int)) | stage_a | skip
    assert not seen & {r["tic"] for r in rows}
    pd.DataFrame(rows).to_csv(OUT, index=False)
    print(f"pool {pool.size}; tables scanned {len(tabs) - len(new)}, newer ones left out {len(new)}; positions 1-{e3} rebuilt exactly; top-up: positions "
          f"{rows[0]['order']}-{rows[-1]['order']}, {len(rows)} stars, {skipped} test stars skipped; single-sector "
          f"{sum(r['n_sectors_mast'] == 1 for r in rows)}; mean sectors {np.mean([r['n_sectors_mast'] for r in rows]):.2f}")


if __name__ == "__main__":
    main(sys.argv[1])
