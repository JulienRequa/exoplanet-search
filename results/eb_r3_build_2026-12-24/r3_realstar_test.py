"""Round 3 build check on the 30 speed-test stars (in no run or test list): round-2 code vs round-2 + FIX_R3, same
files. Reports crashes, time per star and how many detections round 3 changed (class / period). Counts only."""
import sys, os, json, time
from multiprocessing import Pool
import numpy as np, pandas as pd
ROOT = os.path.expanduser("~/code/exoplanet-search"); sys.path[:0] = [ROOT + "/scripts", ROOT]; os.chdir(ROOT)
LC = sys.argv[1]
def one(a):
    row, r3 = a
    import eb_search as E, sibling_search as S
    E.SPLIT_SINGLE = E.FLAT_MASK = True; E.FIX_R2 = E.FB_LEE = E.FB_REPEAT = E.SCAN_CLEAR = True; E.TWIN_ONE = False
    E.FIX_R3 = r3
    files = sorted((int(fn.split("-")[1][1:]), os.path.join(LC, fn)) for fn in row["lc_files"].split())
    t = time.time()
    try:
        o = E.search(S.load(files), dict(R=np.nan, logg=np.nan))
        return int(row["tic"]), r3, time.time() - t, [(d["cls"]["cls"], d["cls"]["P_adopt"]) for d in o["detections"]], None
    except Exception as e:
        return int(row["tic"]), r3, time.time() - t, None, f"{type(e).__name__}: {e}"
if __name__ == "__main__":
    rows = pd.read_csv("data/eb_stageB_sample_2026-12-23.csv")
    rows = rows[rows["role"] == "speedup_batch"].to_dict("records")
    with Pool(4, maxtasksperchild=1) as p:
        out = p.map(one, [(r, x) for x in (False, True) for r in rows], chunksize=1)
    a = {t: (s, d, e) for t, r3, s, d, e in out if not r3}; b = {t: (s, d, e) for t, r3, s, d, e in out if r3}
    err = sum(1 for v in b.values() if v[2]); same = sum(1 for t in a if a[t][1] == b[t][1])
    ncls = sum(1 for t in a if a[t][1] and b[t][1] and [c for c, _ in a[t][1]] != [c for c, _ in b[t][1]])
    print(f"stars {len(a)}; round-3 errors {err}; detections identical {same}/{len(a)}; class changed on {ncls} stars")
    print(f"mean seconds per star: round 2 {np.mean([v[0] for v in a.values()]):.1f}, round 3 {np.mean([v[0] for v in b.values()]):.1f}")
    nb = sum(1 for v in b.values() if v[1] for c, _ in v[1] if c in ("EB-2", "EB-T", "EB-1"))
    print(f"binary-class detections (round 3): {nb}")
