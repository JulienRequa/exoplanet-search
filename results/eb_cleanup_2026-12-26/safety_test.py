"""Safety checks of scripts/eb_cleanup.py on a made-up SSD, records and git repo in a scratch folder. Nothing real is touched."""
import sys, os, json, time, subprocess, tempfile, hashlib
sys.path.insert(0, os.path.expanduser("~/code/exoplanet-search/scripts")); import eb_cleanup as C
T = os.path.realpath(tempfile.mkdtemp(dir=sys.argv[1])); J = os.path.join; old = time.time() - 7200
C.EXO, C.ROOT = J(T, "ssd/ExoData"), J(T, "repo"); C.PRIV, C.PUB, C.OUT = J(C.ROOT, "private"), J(C.ROOT, "pub"), J(C.ROOT, "out")
C.MAN, C.KEEP, C.GONE = J(C.OUT, "m.csv"), J(C.PRIV, "keep.csv"), J(C.PRIV, "gone.csv"); C.LISTS = {k: f"data/{k}.csv" for k in C.DIRS}; C.N_KEEP = 1
for d in (C.PUB, C.OUT, J(C.ROOT, "data"), J(C.PRIV, "B/stars"), C.EXO): os.makedirs(d)
open(J(C.EXO, ".exodata_marker"), "w").close(); dad = J(T, "ssd/dad.txt"); open(dad, "w").write("x")
name = lambda t, s: f"tess2020000000000-s{s:04d}-{t:016d}-0100-s_lc.fits"
def put(t, s=1, root="eb_search_B", age=old):
    d = J(C.EXO, root, "mastDownload/TESS", name(t, s)[:-8]); os.makedirs(d); p = J(d, name(t, s)); open(p, "w").write("data"); open(J(d, "._" + name(t, s)), "w").write("a"); os.utime(p, (age, age)); return p
det = {"cls": {"cls": "variable, not a binary"}}
K = {1: "no signal", 2: "detection", 3: "network", 4: "error", 5: "being searched", 6: "finished just now", 7: "kept sample", 8: ".part next to it",
     9: "file just written", 10: "also in a test list", 11: "link to a file elsewhere", 12: "no record", 13: "search status not ok", 14: "no signal, 2 files", 15: "unexpected extra file"}
P = {}
for t in K:
    if t != 11: P[t] = [put(t, age=time.time() if t == 9 else old)] + ([put(14, 2)] if t == 14 else [])
    if t == 12: continue
    r = dict(tic=t, status={3: "network", 4: "error"}.get(t, "ok"), search=dict(status="no" if t == 13 else "ok", detections=[det] if t == 2 else []))
    json.dump(r, open(C.rec_path("B", t), "w")); os.utime(C.rec_path("B", t), (time.time() if t == 6 else old,) * 2)
out = J(T, "ssd/dads_file.fits"); open(out, "w").write("x"); os.utime(out, (old, old)); d = J(C.EXO, "eb_search_B/mastDownload/TESS", name(11, 1)[:-8]); os.makedirs(d); os.symlink(out, J(d, name(11, 1))); P[11] = [J(d, name(11, 1)), out]
open(P[8][0] + ".part", "w").close(); open(J(os.path.dirname(P[15][0]), "notes.txt"), "w").close(); other = put(1, 3, "hunt_v3")
for k in C.DIRS:
    open(J(C.ROOT, C.LISTS[k]), "w").write("tic,lc_files\n" + ("".join(f"{t},{' '.join([name(t, 1)] + ([name(t, 2)] if t == 14 else []))}\n" for t in K) if k == "B" else ""))
open(J(C.ROOT, "data/eb_test_x.csv"), "w").write("tic\n10\n"); open(J(C.ROOT, "data/eb_stageA_targets_2026-12-23.csv"), "w").write("tic\n999\n")
open(C.KEEP, "w").write("tic\n7\n"); open(J(C.OUT, "kept_sample.md"), "w").write(hashlib.md5(b"tic\n7\n").hexdigest())
C.running = lambda: {5}
def ok(c, m): print("OK " if c else "BAD", m); assert c
C.commit_real = C.commit; C.commit = lambda *a: False
try: C.once(); r = False
except SystemExit: r = True
ok(r and all(os.path.lexists(p) for v in P.values() for p in v), "manifest cannot be committed: nothing deleted")
C.commit = C.commit_real; subprocess.run("git init -q && git config user.email t@t && git config user.name t && echo private > .gitignore && git add .gitignore && git commit -qm x", shell=True, cwd=C.ROOT, check=True)
C.halted_real = C.halted; C.halted = lambda: "run paused"; C.once(); ok(all(os.path.lexists(p) for v in P.values() for p in v), "run paused: nothing deleted"); C.halted = lambda: None
res = C.once(); print("   ", res)
for t, w in K.items():
    here = all(os.path.lexists(p) for p in P[t]); ok(here != (t in (1, 14)), f"{w}: {'kept' if here else 'deleted'}")
ok(not os.path.exists(os.path.dirname(P[1][0])), "empty folder removed too"); ok(os.path.exists(other), "same star in another ExoData folder: kept"); ok(os.path.exists(dad) and os.path.exists(out), "files outside ExoData: kept")
m = open(C.MAN).read(); ok("B,1,1\n" in m and "B,14,1 2\n" in m and "B,2,1\n" in m and "B,3," not in m, "manifest: every error-free star with its sectors, no verdicts")
ok(subprocess.run(["git", "log", "--oneline"], cwd=C.ROOT, capture_output=True, text=True).stdout.count("manifest") == 1, "manifest committed"); ok("gone.csv" not in subprocess.run(["git", "ls-files"], cwd=C.ROOT, capture_output=True, text=True).stdout, "deleted list not committed")
ok(C.once()["files"] == 0, "second round: nothing more to delete")
os.remove(J(C.EXO, ".exodata_marker")); ok(C.halted_real() == "SSD not there", "no ExoData marker: refuses")
