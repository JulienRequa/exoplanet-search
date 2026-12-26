"""Old against new look-up code. Counts only."""
import os, sys, glob, json, collections, tempfile, importlib.util, random
os.chdir(os.path.expanduser("~/code/exoplanet-search")); sys.path.insert(0, "scripts")
def load(p, n):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    m.SNAP = os.path.abspath("data/eb_catalogs_2026-12-23"); return m
N, O = load(sys.argv[1], "new"), load(sys.argv[2], "old")
import eb_run as R
ok = True
def check(name, c):
    global ok; ok &= bool(c); print("OK  " if c else "FAIL", name)
raw = {"error": [], "short": [], "good": []}
for s in ("A", "B", "B2"):
    for f in glob.glob(f"private/eb_search/{s}/xmatch_cache/*.tsv"):
        t = open(f).read()
        raw["error" if "QUERY_STATUS=ERROR" in t else "short" if "#Column" not in t else "good"].append(t)
print({k: len(v) for k, v in raw.items()})
check("every saved error page is refused", raw["error"] and not any(map(N.complete, raw["error"])))
check("every header-less answer is refused", raw["short"] and not any(map(N.complete, raw["short"])))
check("every good answer is accepted", all(map(N.complete, raw["good"])))
check("good answers read the same", all(N.read_tsv(t).equals(O.read_tsv(t)) for t in raw["good"]))
rows = next(t for t in raw["good"] if len(N.read_tsv(t)) > 2)
check("answer cut off inside a row is refused", not N.complete(rows.rstrip()[:rows.rstrip().rfind("\t")]))
for name, page in (("error page", raw["error"][0]), ("header-less answer", raw["short"][0])):
    N.fetch = lambda u, timeout=120, p=page: p
    with tempfile.TemporaryDirectory() as d:
        try:
            N.crossmatch(1, 10.0, 10.0, 3.0, d); check(name + " raises", False)
        except Exception as e:
            check(f"{name} → filed as network, nothing saved", R.is_net(e) and not os.listdir(d))
        with open(os.path.join(d, "B_vsx_vsx_10.00000_10.00000.tsv"), "w") as f: f.write(page)
        N.fetch = lambda u, timeout=120: rows
        N.cone("B/vsx/vsx", 10.0, 10.0, "x", d); check(name + " already saved → asked again", N.complete(open(f.name).read()))
n = same = 0                        # finished signals with good answers: old and new must give the same label
boom = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("asked the server"))
N.fetch = O.fetch = boom
fs = glob.glob("private/eb_search/A/stars/*.json") + glob.glob("private/eb_search/B2/stars/*.json"); random.Random(1).shuffle(fs)
for f in fs:
    if n >= 150: break
    if "first_network" in f: continue
    j = json.load(open(f)); s = os.path.basename(os.path.dirname(os.path.dirname(f)))
    for q in (j.get("search") or {}).get("detections", []):
        if not q.get("xmatch"): continue
        a = (j["tic"], j["star"]["ra"], j["star"]["dec"], q["cls"]["P_adopt"], f"private/eb_search/{s}/xmatch_cache")
        try: x = N.crossmatch(*a)
        except RuntimeError: continue
        n += 1; same += json.dumps(x) == json.dumps(O.crossmatch(*a)) and x["category"] == q["xmatch"]["category"]
check(f"same result on finished signals: {same}/{n}", n >= 100 and same == n)
print("ALL OK" if ok else "SOME FAILED"); sys.exit(not ok)
