"""AWS's own file list (the patched tp_list_aws, with its retry) against the pixel files MAST gave earlier: every star
stored before the switch, names and sizes. Counts only.   list_test.py K N"""
import glob, os, sys, time, collections, types
R = os.path.expanduser("~/code/exoplanet-search"); os.chdir(R); sys.path[:0] = [R, R + "/scripts", R + "/sims"]
M = types.ModuleType("eb_new"); M.__file__ = R + "/scripts/eb_run.py"; sys.modules["eb_new"] = M
exec(compile(open(os.environ["EB_NEW"]).read(), "eb_new", "exec"), M.__dict__)
have = collections.defaultdict(dict)
for p in glob.glob(M.TPDIR + "/mastDownload/TESS/*/*_tp.fits"):
    f = os.path.basename(p); have[int(f.split("-")[2])][f] = os.path.getsize(p)
c = collections.Counter(); tt = []
for t, h in sorted(have.items())[int(sys.argv[1])::int(sys.argv[2])]:
    t0 = time.time(); d = {}
    for s, f, z in M.tp_list_aws(t): d.setdefault(s, (f, z))
    tt.append(time.time() - t0); q = dict(list(d.values())[:2])
    k = "same names and sizes" if q == h else "same names, sizes differ" if set(q) == set(h) else "stored has fewer" if set(h) < set(q) else "different"
    c[k] += 1
    if q != h: print(k, "| AWS sectors", sorted(f.split("-")[1] for f in q), "| stored", sorted((f.split("-")[1], z) for f, z in h.items()))
tt.sort(); print(f"part {sys.argv[1]}: {dict(c)}; list time median {tt[len(tt)//2]:.1f} s, max {tt[-1]:.1f} s")
