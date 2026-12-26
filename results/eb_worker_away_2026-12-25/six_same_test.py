"""Are results the same whatever the number of stars running at once? Re-runs finished stars, 2 at a time, beside the live
run's 4 (6 at once), through the star code itself (written to a scratch folder), and compares the search output with the
stored record: 20 T3‴ stars stored with 3 workers, 20 stage-B stars stored with 6. Counts only."""
import sys, os, json, random, glob, time, tempfile, subprocess
ROOT = os.path.expanduser("~/code/exoplanet-search"); sys.path[:0] = [ROOT + "/scripts", ROOT]; os.chdir(ROOT)
if sys.argv[1] == "one":
    import eb_run as R, eb_search as E, sibling_search as S
    stage, tic, out = sys.argv[2], int(sys.argv[3]), sys.argv[4]; R.set_flags(E, stage)
    row = next(r for r in R.rows(stage) if int(r["tic"]) == tic)
    want = str(row["lc_files"]).split(); files = sorted((int(f.split("-")[1][1:]), R.find_existing(f)) for f in want); assert all(p for _, p in files)
    R.dump(dict(search=E.search(S.load(files), R.header(files[0][1]), flip=(stage in R.FLIPPED), timing={})), out); sys.exit()
import eb_run as R
from concurrent.futures import ThreadPoolExecutor
os.environ["EB_ROOTS"] = json.dumps([os.path.join(R.X.EXODATA, d, "mastDownload", "TESS") for d in ("eb_tests/T3ppp", "eb_search_B")]); tmp = tempfile.mkdtemp(dir=sys.argv[1]); random.seed(17)
def pick(stage, n, after):
    fs = [f for f in sorted(glob.glob(f"private/eb_search/{stage}/stars/*.json")) if after < os.path.getmtime(f)]
    return [(stage, f) for f in random.sample(fs, 3 * n) if json.load(open(f))["status"] == "ok"][:n]
six = time.mktime(time.strptime("2026-12-26 01:00", "%Y-%m-%d %H:%M"))
def go(a):
    stage, f = a; o = f"{tmp}/{stage}_{os.path.basename(f)}"
    p = subprocess.run(["nice", "-n", "10", sys.executable, os.path.abspath(__file__), "one", stage, os.path.basename(f)[:-5], o], capture_output=True, text=True)
    if p.returncode: return stage, None, p.stderr[-300:], 0
    a, b = json.load(open(f))["search"], json.load(open(o))["search"]
    for s in (a, b):
        for d in s["detections"]:
            for k in ("xmatch", "pixel", "category"): d.pop(k, None)          # added after the search
    return stage, json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True), "", len(a["detections"])
t = time.time()
with ThreadPoolExecutor(2) as ex: res = list(ex.map(go, pick("T3ppp", 20, 0) + pick("B", 20, six)))
for st, w in (("T3ppp", "3 workers"), ("B", "6 workers")):
    r = [x for x in res if x[0] == st]
    print(f"{st} (stored with {w}): identical {sum(x[1] is True for x in r)}/{len(r)}, could not run {sum(x[1] is None for x in r)}, detections compared {sum(x[3] for x in r)}")
print(next((x[2] for x in res if x[1] is None), ""), f"{time.time() - t:.0f} s")
