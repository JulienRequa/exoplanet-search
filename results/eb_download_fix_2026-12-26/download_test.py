"""Tests for the download fix, on a patched copy (the live script is not touched). Counts only.
   offline | files K N | mast N | unit K N     (K N = part K of N)     COPY = env EB_NEW, scratch = env EB_TMP"""
import os, sys, json, glob, time, hashlib, threading, socket, shutil, collections
R = os.path.expanduser("~/code/exoplanet-search"); os.chdir(R)
sys.path[:0] = [R, R + "/scripts", R + "/sims"]
TMP = os.environ["EB_TMP"]; mode = sys.argv[1]; os.makedirs(TMP, exist_ok=True)
if mode == "unit": os.environ["EB_DEV"] = os.path.join(TMP, "dev")
import types
M = types.ModuleType("eb_new"); M.__file__ = R + "/scripts/eb_run.py"; sys.modules["eb_new"] = M
exec(compile(open(os.environ["EB_NEW"]).read(), "eb_new", "exec"), M.__dict__)
fails = 0
def check(name, ok, extra=""):
    global fails; fails += not ok; print(("OK   " if ok else "FAIL ") + name, extra, flush=True)
md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()

def offline():
    hits = collections.Counter(); BODY = b"x" * 200000
    def serve(c):
        try:
            path = c.recv(65536).split()[1].decode().strip("/"); hits[path] += 1; n = hits[path]
            full = b"HTTP/1.1 200 OK\r\nContent-Length: 200000\r\nConnection: close\r\n\r\n"
            if path == "silent" or (path == "silent1" and n == 1): time.sleep(60)
            elif path == "half" or (path == "half1" and n == 1): c.sendall(full + BODY[:90000]); time.sleep(60)
            elif path == "slow":
                c.sendall(full)
                for i in range(10): c.sendall(BODY[i * 20000:(i + 1) * 20000]); time.sleep(.6)
            elif path == "e404": c.sendall(b"HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
            elif path == "e500" and n < 3: c.sendall(b"HTTP/1.1 500 Err\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
            else: c.sendall(full + BODY)
            c.close()
        except OSError: pass
    srv = socket.create_server(("127.0.0.1", 0)); U = f"http://127.0.0.1:{srv.getsockname()[1]}/"
    def loop():
        while True: threading.Thread(target=serve, args=(srv.accept()[0],), daemon=True).start()
    threading.Thread(target=loop, daemon=True).start()
    check("limits are 30 s (AWS) and 90 s (MAST)", M.STALL_S == {"aws": 30, "mast": 90})
    M.STALL_S.update(aws=2, mast=2); real = time.sleep; M.time = types.SimpleNamespace(**vars(time)); M.time.sleep = lambda s: None
    def run(path, fn=None):
        d = os.path.join(TMP, "f_" + path); t = time.monotonic(); e = None
        if os.path.exists(d): os.remove(d)
        try: (fn or (lambda: M.get(U + path, d)))()
        except Exception as x: e = x
        return e, time.monotonic() - t, os.path.exists(d) and os.path.getsize(d) == 200000, os.path.exists(d)
    for p in ("silent", "half"):
        e, t, ok, any_ = run(p); check(f"{p}: given up after one retry, filed as network, no file left", e is not None and M.is_net(e) and hits[p] == 2 and t < 6 and not any_, f"{hits[p]} tries {t:.1f} s")
    for p in ("silent1", "half1"):
        e, t, ok, _ = run(p); check(f"{p}: one stall then fine → whole file", e is None and ok and hits[p] == 2)
    e, t, ok, _ = run("slow"); check("slow but moving (6 s, limit 2 s) is not given up", e is None and ok and hits["slow"] == 1, f"{t:.1f} s")
    e, t, ok, _ = run("e404"); check("404: refused at once, not network (as before)", e is not None and not M.is_net(e) and hits["e404"] == 1)
    e, t, ok, _ = run("e500"); check("500 twice then fine: still 3 tries (as before)", e is None and ok and hits["e500"] == 3)
    import requests
    def rq():
        with M.stall_limit(): M.patient(lambda: requests.get(U + "silent", timeout=600), attempts=1)
    hits.clear(); e, t, *_ = run("rq", rq); check("astroquery/lightkurve route (600 s limit) gives up too", e is not None and M.is_net(e) and hits["silent"] == 2 and t < 6, f"{t:.1f} s")
    check("limit removed afterwards", requests.adapters.HTTPAdapter.send.__name__ == "send")
    n = [0]
    def bad(): n[0] += 1; raise ValueError("x")
    for a, want in ((3, 3), (1, 1)):
        n[0] = 0
        try: M.patient(bad, attempts=a)
        except ValueError: pass
        check(f"other failures keep {want} tries", n[0] == want)
    import sibling_vet_real as V, v3_blind_run as B
    keep, fr = V.tp_fetch, B._retry; src = []
    M.tp_fetch_aws = lambda *a: (_ for _ in ()).throw(ConnectionError("network: x")); V.tp_fetch = lambda t, d: src.append(B._retry is M.patient) or [(1, "f")]
    check("AWS fails → MAST used", M.tp_get(5, TMP) == ([(1, "f")], "mast") and src == [True] and B._retry is fr)
    M.tp_fetch_aws = lambda *a: []; check("AWS lists nothing → MAST asked", M.tp_get(5, TMP)[1] == "mast")
    def half(t, d):
        p = f"{d}/mastDownload/TESS/tess-s0001-{5:016d}-0-s"; os.makedirs(p, exist_ok=True); open(p + "/a_tp.fits", "w").write("x"); raise TimeoutError("timed out")
    V.tp_fetch = half
    try: M.tp_get(5, TMP); e = None
    except Exception as x: e = x
    check("both fail → network, half-written file removed", M.is_net(e) and not glob.glob(TMP + "/mastDownload/TESS/*-0000000000000005-*/*") and B._retry is fr)

def stars():        # stars with a saved pixel result, mixed outcomes, fixed order; files kept on the SSD
    out = collections.defaultdict(list)
    for s in ("B", "B2"):
        for f in sorted(glob.glob(f"private/eb_search/{s}/stars/*.json")):
            if f.endswith("first_network.json"): continue
            r = json.load(open(f))
            if r["status"] != "ok": continue
            for d in r["search"]["detections"]:
                if d.get("pixel") and "tp_from" not in d["pixel"]:
                    out[d["pixel"]["status"]].append((s, r["tic"], d)); break
    return out["FAIL"][:4] + out["PASS"][:6] + out["WEAK"][:3] + out["CANNOT_RUN"][:5]

def compare(tic, got, seen):
    old = {os.path.basename(p): p for p in glob.glob(f"{M.TPDIR0}/mastDownload/TESS/*-{int(tic):016d}-*/*_tp.fits")}
    return [os.path.basename(p) for _, p in got] == sorted(old) and all(md5(p) == md5(old[os.path.basename(p)]) for _, p in got)

if mode == "offline": offline()
elif mode in ("files", "mast"):
    M.TPDIR0 = M.TPDIR; M.TPDIR = os.path.join(TMP, "tp_" + mode + sys.argv[2]); M.X.subdir = lambda p: p
    k, n = (int(sys.argv[2]), int(sys.argv[3])) if mode == "files" else (0, 1)
    todo = stars()[k::n] if mode == "files" else stars()[1::6][:int(sys.argv[2])]
    if mode == "mast": M.tp_fetch_aws = lambda *a: (_ for _ in ()).throw(ConnectionError("network: test"))
    g, seen = M.tp_get, {}
    def spy(t, d): seen["x"] = g(t, d); return seen["x"]
    M.tp_get = spy
    for i, (s, tic, d) in enumerate(todo):
        p = d["pixel"]
        for tries in range(8):                      # MAST may be down: a clean network failure is right, but not the proof
            t = time.time()
            try: r = M.pixel_check(tic, d["cls"]); break
            except Exception as e:
                left = glob.glob(f"{M.TPDIR}/mastDownload/TESS/*/*")
                check(f"star {k + i * n}: MAST down → network, nothing left behind", M.is_net(e) and not left, f"{type(e).__name__} {time.time() - t:.0f} s")
                if mode == "files": raise
                time.sleep(20)
        else: check(f"star {k + i * n}: MAST answered", False); continue
        check(f"star {k + i * n}: files byte-identical, from {r['tp_from']}", compare(tic, *([seen["x"][0], 0])) and r["tp_from"] == ("aws" if mode == "files" else "mast"), f"{time.time() - t:.0f} s")
        check(f"star {k + i * n}: pixel result identical ({p['status']})", (r["status"], r["detail"]) == (p["status"], p["detail"]))
        shutil.rmtree(M.TPDIR)
elif mode == "unit":
    k, n = int(sys.argv[2]), int(sys.argv[3])
    def strip(o):
        if isinstance(o, dict): return {a: strip(b) for a, b in o.items() if a not in ("tp_from",)}
        return [strip(x) for x in o] if isinstance(o, list) else o
    real = "private/eb_search"; S = stars()
    for s, tic, _ in (S[0], S[5], S[11], S[14])[k::n]:
        t = time.time(); M.unit(s, tic); new = json.load(open(os.path.join(M.PRIV, s, "stars", f"{tic}.json"))); old = json.load(open(f"{real}/{s}/stars/{tic}.json"))
        a, b = strip(new), strip(old); diff = [x for x in ("status", "search", "star", "n_files") if a.get(x) != b.get(x)]
        check(f"whole star, stage {s}: record identical", not diff, f"{time.time() - t:.0f} s (first run {old['seconds']:.0f} s) {diff}")
print("ALL OK" if not fails else f"{fails} FAILED"); sys.stdout.flush(); os._exit(bool(fails))
