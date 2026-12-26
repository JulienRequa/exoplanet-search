"""§6 tests. No candidate is used: known binaries (T1‴) at catalogue periods, and made-up answers. Counts only.
    python crosscheck_test.py offline | known | chance"""
import os, sys, json, glob, socket, collections, tempfile, time
os.chdir(os.path.expanduser("~/code/exoplanet-search")); sys.path.insert(0, "scripts")
import numpy as np, pandas as pd
import eb_crosscheck as C, eb_xmatch as XM
ok = True
def check(name, c):
    global ok; ok &= bool(c); print("OK  " if c else "FAIL", name, flush=True)
mode = sys.argv[1]; print(f"== {mode}")
if mode == "offline":
    raw = [open(f).read() for f in glob.glob("private/eb_search/B/xmatch_cache/B_vsx*.tsv")]
    err = next(t for t in raw if "QUERY_STATUS=ERROR" in t); short = next(t for t in raw if "#Column" not in t and t != err and "ERROR" not in t)
    good = next(t for t in raw if XM.complete(t) and len(XM.read_tsv(t)) > 3); C.wait_memory = lambda cap=0: None
    def timeout(*a, **k): raise socket.timeout("timed out")
    def inc(f, name):
        C.send = f
        try: C.ask("x", tries=2, pause=0); check(name, False)
        except C.Incomplete: check(name + " → look-up incomplete", True)
    inc(lambda *a, **k: err, "saved VizieR error page"); inc(lambda *a, **k: short, "answer without a header")
    inc(lambda *a, **k: good.rstrip()[:good.rstrip().rfind("\t")], "answer cut off"); inc(timeout, "time-out")
    C.LIMIT = 3; inc(lambda *a, **k: good, "more rows than the limit"); C.LIMIT = 20000
    empty = "#Column\t_q\n#Column\t_RAJ2000\n"
    C.send = lambda *a, **k: empty; check("complete answer with no rows is accepted as empty", len(C.ask("x")) == 0)
    try: C.cones("x", "Name", [(1, 1)], 2, (2, 2)); check("empty control position", False)
    except C.Incomplete: check("empty control position → look-up incomplete", True)
    check("no match → outcome 8", C.outcome([], False, []) == 8); check("any failed catalogue → outcome 1", C.outcome([], True, ["VSX"]) == 1)
    h = lambda k, s, p: dict(kind=k, sep=s, pmatch=p)
    for name, m, toi, want in (("TOI before binary", [h("ecl", 1, True)], True, 2), ("planet type", [h("planet", 1, False)], False, 2),
            ("same period", [h("ecl", 20.9, True)], False, 3), ("other period", [h("ecl", 5, False), h("ecl", 60, True)], False, 4),
            ("nearby binary", [h("ecl", 21.1, True)], False, 5), ("nearby, period differs", [h("ecl", 60, False)], False, 8),
            ("variable", [h("var", 5, False)], False, 6), ("nearby binary beats variable", [h("var", 5, True), h("ecl", 60, True)], False, 5),
            ("nearby variable", [h("var", 60, True)], False, 7), ("beyond 2 arcmin", [h("ecl", 121, True)], False, 8)):
        check(f"order: {name} → {want}", C.outcome(m, toi, []) == want)
    ecl = "E EA EB EW EC ED ESD ELL EA/SD EB/KE EW/KW EA: EA|EB EA+ROT ELL+ROT E-DO DSCT+EA EA/RS E|ELL".split()
    var = "DSCT|GDOR|SXPHE BCEP BE DCEP DCEPS ACEP GCAS+SPBe V1093HER WTTS BE|GCAS|SDOR|WR ROT RRAB M SR YSO CEP RS BY EXOR".split()
    pl = "EP EP: EP+BY EP+ROT: EP:+ROT WTTS+EP".split()
    for want, L in (("ecl", ecl), ("var", var), ("planet", pl)):
        w = [t for t in L if C.vsx_kind(t) != want]; check(f"{len(L)} VSX types → {want} {w or ''}", not w)
    check("separation and motion", abs(C.sep(10, 60, 10 + 20 / 3600 / np.cos(np.radians(60)), 60) - 20) < .01
          and abs(C.sep(10, 60, *C.moved(10, 60, 1000, 0, 16)) - 16) < .01)
else:
    S = pd.read_csv("data/eb_retest_T1ppp_r4.csv").rename(columns={"P_cat": "P"})[["tic", "ra", "dec", "P", "group"]]
    T = C.load_tables(); t0 = time.time()
    if mode == "chance":
        S["dec"] += np.where(S["dec"] > 0, -1, 1) / 6
    M, failed = C.lookup(S, T, C.controls(), tic_join=(mode == "known"))
    print("failed catalogues:", failed, "| %.0f s" % (time.time() - t0)); check("every catalogue answered", not failed)
    o = [C.outcome(m, False, failed) for m in M]
    print("outcomes:", {C.OUTCOMES[k]: v for k, v in sorted(collections.Counter(o).items())})
    if mode == "known":
        a = sum(any(x["cat"] == "TESS EB" and x.get("by") == "TIC" and x["pmatch"] for x in m) for m in M)
        b = sum(any(x["cat"] == "TESS EB" and not x.get("by") and x["sep"] <= C.ON and x["pmatch"] for x in m) for m in M)
        check(f"TIC join {a}/200 (bar 196)", a >= 196); check(f"position join {b}/200 (bar 196)", b >= 196)
        for c in list(C.TABLES) + list(C.CONES):
            h = [[x for x in m if x["cat"] == c and x["sep"] <= C.ON] for m in M]
            print(f"  {c}: on target {sum(map(bool, h))}, period match {sum(any(x['pmatch'] for x in y) for y in h)}, classes",
                  dict(collections.Counter(f"{x['type']}={x['kind']}" if x["type"] else x["kind"] for y in h for x in y).most_common(9)))
        p = sum(any(x["cat"] not in ("TESS EB",) and x["kind"] == "ecl" and x["sep"] <= C.ON and x["pmatch"] for x in m) for m in M)
        print(f"  found with a matching period without the TESS EB catalogue: {p}/200")
    else:
        n = sum(x in (3, 5) for x in o); check(f"chance binary matches {n}/200 (bar 10)", n <= 10)
print("ALL OK" if ok else "SOME FAILED"); sys.exit(not ok)
