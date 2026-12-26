"""Real test on 5 stars: checksum their files, clean them, download them again from the committed manifest, compare byte for
byte, re-search and compare with the stored results; every other finished record must be unchanged. Counts only."""
import sys, os, json, glob, hashlib, csv, subprocess, time
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.expanduser("~/code/exoplanet-search"); sys.path[:0] = [ROOT + "/scripts", ROOT]; os.chdir(ROOT)
import eb_cleanup as C
h = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
if sys.argv[1] == "one":
    import eb_run as R, eb_search as E, sibling_search as L
    tic, dest = int(sys.argv[2]), sys.argv[3]; R.set_flags(E, "B")
    fl = sorted((int(C.FN.match(f)[1]), os.path.join(dest, f)) for f in C.rows("B")[tic])
    R.dump(E.search(L.load(fl), R.header(fl[0][1]), flip=False, timing={}), os.path.join(dest, f"{tic}.json")); sys.exit()
dest = os.path.join(sys.argv[1], f"five_{int(time.time())}"); os.makedirs(dest)
t0 = time.time() - 60; recs = {p: h(p) for p in glob.glob(C.PRIV + "/*/stars/*.json") if os.path.getmtime(p) < t0}
todo = C.candidates()[:5]; before = {os.path.basename(p): (p, h(p)) for s, t, n in todo for p in C.star_files(s, t, n)}
if C.halted(): sys.exit(C.halted())
r = C.once(5); print("cleaned", r)
print("files gone:", sum(not os.path.exists(p) for p, _ in before.values()), "of", len(before))
man = subprocess.run(["git", "show", "HEAD:" + os.path.relpath(C.MAN, ROOT)], capture_output=True, text=True).stdout
m = {int(x["tic"]): x["sectors"] for x in csv.DictReader(man.splitlines())}; print("in committed manifest:", sum(t in m for _, t, _ in todo), "of 5")
C.restore(dest, [t for _, t, _ in todo if t in m])
print("downloaded again, byte for byte the same:", sum(h(os.path.join(dest, f)) == x for f, (_, x) in before.items()), "of", len(before))
def go(t): return subprocess.run([sys.executable, os.path.abspath(__file__), "one", str(t), dest], capture_output=True, text=True).returncode
with ThreadPoolExecutor(2) as ex: list(ex.map(go, [t for _, t, _ in todo]))
j = lambda p: json.dumps(json.load(open(p)), sort_keys=True)
print("searched again, same result:", sum(json.dumps(json.load(open(C.rec_path("B", t)))["search"], sort_keys=True) == j(f"{dest}/{t}.json") for _, t, _ in todo), "of 5")
print("finished records unchanged:", sum(os.path.exists(p) and h(p) == x for p, x in recs.items()), "of", len(recs))
