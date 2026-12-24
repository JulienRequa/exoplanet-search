"""4th-worker test (Julien 2026-12-24): the 30 speedup-batch stars (in no run list), round-2 code, 3 vs 4 parallel
searches on the same files. Keep 4 only if faster with identical results. Light curves are fetched first (AWS), so
the timing is the search itself. Prints counts and timings only."""
import sys, os, json, time, hashlib, resource
from multiprocessing import Pool
import numpy as np, pandas as pd
ROOT = os.path.expanduser("~/code/exoplanet-search"); sys.path[:0] = [ROOT + "/scripts", ROOT]
os.chdir(ROOT)
LC = sys.argv[1]

def fetch(row):
    import eb_run as R
    out = []
    for fn in row["lc_files"].split():
        p = os.path.join(LC, fn)
        if not os.path.exists(p):
            R.get(R.aws_url(fn), p)
        out.append((int(fn.split("-")[1][1:]), p))
    return out

def one(row):
    import eb_search as E, sibling_search as S
    E.SPLIT_SINGLE = E.FLAT_MASK = True; E.FIX_R2 = E.FB_LEE = E.FB_REPEAT = E.SCAN_CLEAR = True; E.TWIN_ONE = False
    files = sorted(fetch(row)); t = time.time()
    o = E.search(S.load(files), dict(R=np.nan, logg=np.nan))
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9          # bytes on macOS
    h = hashlib.md5(json.dumps(o, sort_keys=True, default=str).encode()).hexdigest()
    return int(row["tic"]), h, time.time() - t, rss

if __name__ == "__main__":
    rows = pd.read_csv("data/eb_stageB_sample_2026-12-23.csv")
    rows = rows[rows["role"] == "speedup_batch"].to_dict("records")
    for r in rows:
        fetch(r)
    res = {}
    for n in (3, 4):
        t = time.time()
        with Pool(n, maxtasksperchild=1) as p:
            out = p.map(one, rows, chunksize=1)
        res[n] = dict(wall=time.time() - t, hashes={a: h for a, h, _, _ in out}, rss_max=max(x[3] for x in out),
                      cpu_mean=float(np.mean([x[2] for x in out])))
        print(f"{n} workers: {len(rows)} stars in {res[n]['wall']:.0f} s → {3600 * len(rows) / res[n]['wall']:.0f} stars/h; "
              f"mean {res[n]['cpu_mean']:.1f} s per star; largest process {res[n]['rss_max']:.2f} GB")
    same = res[3]["hashes"] == res[4]["hashes"]
    faster = res[4]["wall"] < res[3]["wall"]
    print(f"identical results: {same} ({sum(res[3]['hashes'][k] == res[4]['hashes'][k] for k in res[3]['hashes'])}/{len(rows)}); "
          f"4 faster: {faster} ({100 * (res[3]['wall'] / res[4]['wall'] - 1):+.0f} %) → keep 4: {same and faster}")
