"""EB search driver (docs/design_eb_search_2026-12-23.md, LOCKED with §10; docs/eb_search.lock).

    python scripts/eb_run.py auto                 tests → score; all pass → stage A → stage B → batch 2 (on its own)
                                                  (round 2, §12: tests are T1p, T2p, T3p = T1′, T2′, T3′)
    python scripts/eb_run.py run STAGE            one stage (T1, T2, T3, A, B), resumable
    python scripts/eb_run.py unit STAGE TIC       child process: one star (never run by hand)
    python scripts/eb_run.py score                tests → results/eb_search/TESTS.md (+ TESTS_PASS / TESTS_FAIL)
    python scripts/eb_run.py summary              counts → results/eb_search/SUMMARY.md
    python scripts/eb_run.py check                guards only

Per star, one record private/eb_search/<STAGE>/stars/<TIC>.json written only when the star is finished
(no partial results): status ok | no data | network | error. Commits hold counts only (results/eb_search/).
Pauses (power unplugged, SSD missing) stop the running stars, which are redone from scratch. Network failures
are retried once at the end of each stage. Stage B: no new star after 2027-01-02 18:00 Pacific; then school nights
(Sun–Thu 18:00–07:00; no start after 06:45; a star running at 07:00 is stopped and redone).
"""
import os, sys, re, json, time, glob, shutil, signal, hashlib, subprocess, datetime as dt, threading
from concurrent.futures import ThreadPoolExecutor
import urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE, os.path.join(ROOT, "sims")]
import numpy as np
import pandas as pd
import exodata as X

PY = sys.executable
LOCK = os.path.join(ROOT, "docs/eb_search.lock")
CONFIG = os.path.join(ROOT, "docs/eb_search_config.json")
MANIFEST = os.path.join(ROOT, "results/v3_freeze/MANIFEST.md5")
DEV = os.environ.get("EB_DEV")                  # dev tests: records go to this scratch folder, never the run's
PRIV = os.path.join(DEV, "private") if DEV else os.path.join(ROOT, "private/eb_search")
PUB = os.path.join(DEV, "results") if DEV else os.path.join(ROOT, "results/eb_search")
TESTDIR = os.path.join(X.EXODATA, "eb_tests")
BDIR = os.path.join(X.EXODATA, "eb_search_B")
TPDIR = os.path.join(X.EXODATA, "eb_search_tp")
MACSTAGE = os.path.expanduser("~/exoplanet-data/eb_stage")
WORKERS, UNIT_LIMIT, MAX_ATTEMPTS, PREFETCH = 3, 45 * 60, 3, 6
MAC_FLOOR_GB, SSD_KEEP_GB, SSD_STOP_GB = 9.0, 115.0, 100.0
PILEUP_N, PILEUP_FRAC = 500, 0.25
PT = dt.timezone(dt.timedelta(hours=-8))           # Pacific standard time (no DST change before March)
B_CUTOFF = dt.datetime(2027, 1, 2, 18, 0, tzinfo=PT)
BINARY = ("EB-2", "EB-T", "EB-1")
MAST = "https://mast.stsci.edu/api/v0.1/Download/file?uri=mast:TESS/product/"
AWS = "https://stpubdata.s3.amazonaws.com/tess/public/tid/"
NET_MARKS = ("timed out", "timeout", "Timeout", "ConnectionError", "Connection reset", "Connection refused",
             "RemoteDisconnected", "NetworkError", "URLError", "HTTP 5", "503", "502", "504", "429",
             "Max retries", "Name or service not known", "nodename nor servname", "SSLError", "IncompleteRead")
STAGES = {"T1": "data/eb_test_T1_2026-12-23.csv", "T2": "data/eb_test_T2_2026-12-23.csv",
          "T3": "data/eb_stageA_targets_2026-12-23.csv", "A": "data/eb_stageA_targets_2026-12-23.csv",
          "B": "data/eb_stageB_sample_2026-12-23.csv", "B2": "data/eb_batch2_order_2026-12-23.csv",
          "T1p": "data/eb_retest_T1p_2026-12-24.csv", "T2p": "data/eb_retest_T2p_2026-12-24.csv",
          "T3p": "data/eb_retest_T3p_2026-12-24.csv", "B3": "data/eb_batch3_order_2026-12-24.csv",
          "T1pp": "data/eb_retest_T1pp_r3.csv", "T2pp": "data/eb_retest_T2pp_r3.csv",
          "T3pp": "data/eb_retest_T3pp_r3.csv",
          "T1ppp": "data/eb_retest_T1ppp_r4.csv", "T2ppp": "data/eb_retest_T2ppp_r4.csv",
          "T3ppp": "data/eb_retest_T3ppp_r4.csv",
          "B4": "data/eb_topup_order_2026-12-28.csv"}     # top-up to 100,000 (docs/design_eb_topup_2026-12-28.md)
RUN_LATE = ("B", "B2", "B3", "B4")                       # §13: cutoff Jan 2 18:00 PT, then school nights, in this order
TEST_STAGES = ("T1", "T2", "T3", "T1p", "T2p", "T3p", "T1pp", "T2pp", "T3pp",
               "T1ppp", "T2ppp", "T3ppp")
FLIPPED = ("T3", "T3p", "T3pp", "T3ppp")
B2DIR = os.path.join(X.EXODATA, "eb_search_B2")
B2_KEEP_GB = 150.0                                 # batch 2: keep light curves only while ≥ 150 GB free (§11.5)
KEEP_GB = 150.0                                    # §13 (Julien 2026-12-24): B, B2, B3 keep files only while ≥ 150 GB free
B3DIR = os.path.join(X.EXODATA, "eb_search_B3")
B4DIR = os.path.join(X.EXODATA, "eb_search_B4")
ROOTS = None


def cfg():
    return json.load(open(CONFIG))


def round2():
    """§12 (Julien 2026-12-24): fixes F-a…F-e on; the tests are the fresh T1′/T2′/T3′."""
    return bool(cfg().get("fixes_r2"))


def round3():
    """§14 (Julien 2026-12-24): period clean-up, period-edge flag, box-edge test; tests are T1″/T2″/T3″."""
    return bool(cfg().get("fixes_r3"))


def round4():
    """§15 (Julien 2026-12-25): period clean-up off, detection fixes b, c1, c2; tests are T1‴/T2‴/T3‴."""
    return bool(cfg().get("round4"))


def run_config():
    """§15.4: which configuration the search stages use — written once by score() after T1‴/T2‴/T3‴."""
    p = os.path.join(PUB, "RUN_CONFIG.json")
    return json.load(open(p))["config"] if os.path.exists(p) else None


def tests():
    if round4():
        return ("T1ppp", "T2ppp", "T3ppp")
    if round3():
        return ("T1pp", "T2pp", "T3pp")
    return ("T1p", "T2p", "T3p") if round2() else ("T1", "T2", "T3")


def set_flags(E, stage=None):
    c = cfg()
    E.SPLIT_SINGLE, E.FLAT_MASK = bool(c.get("split_single")), bool(c.get("flat_mask"))
    E.FIX_R2 = bool(c.get("fixes_r2"))
    E.FB_LEE = E.FB_REPEAT = bool(c.get("fb_corrected"))
    E.SCAN_CLEAR = bool(c.get("scan_clear"))
    E.TWIN_ONE = bool(c.get("twin_one"))
    E.FIX_R3 = bool(c.get("fixes_r3"))
    E.PERIOD_CLEANUP = bool(c.get("period_cleanup", True))
    r4 = round4() and not (stage in ("A",) + RUN_LATE and run_config() == "round 3, clean-up off")    # §15.4
    E.FIX_R4B, E.FIX_R4C1, E.FIX_R4C2 = (bool(r4 and c.get(k)) for k in ("fix_r4b", "fix_r4c1", "fix_r4c2"))


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def say(msg, stage=None):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    print(line, flush=True)
    os.makedirs(PUB, exist_ok=True)
    open(os.path.join(PUB, "run.log"), "a").write(line + "\n")


def dump(obj, path):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    os.replace(tmp, path)


# ------------------------------------------------------------------------------------------------ guards
def guards():
    bad = []
    for line in open(MANIFEST):
        h, f = line.split(maxsplit=1); f = f.strip()
        if f.endswith(".py") and (not os.path.exists(os.path.join(ROOT, f)) or md5(os.path.join(ROOT, f)) != h):
            bad.append(f)
    for line in open(LOCK):
        w = line.split()
        if line.startswith("#") or len(w) < 2 or len(w[1]) != 32:
            continue
        p = os.path.join(X.EXODATA, w[0][len("ExoData/"):]) if w[0].startswith("ExoData/") else os.path.join(ROOT, w[0])
        if not os.path.exists(p) or md5(p) != w[1]:
            bad.append(w[0])
    need = ["scripts/eb_run.py", "scripts/eb_search.py", "docs/eb_search_config.json"]
    locked = {l.split()[0] for l in open(LOCK) if l.strip() and not l.startswith("#")}
    bad += [f"{n} (not in lock)" for n in need if n not in locked]
    if bad:
        sys.exit(f"Refusing: files differ from or are missing in the lock: {bad[:8]}")


# ------------------------------------------------------------------------------------------------ conditions
def power_ok():
    try:
        return "AC Power" in subprocess.run(["pmset", "-g", "ps"], capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return False


def drive_ok():
    return X.available()


def why_paused():
    r = []
    if not power_ok():
        r.append("power unplugged")
    if not drive_ok():
        r.append("SSD missing")
    return r


_W = {"n": None, "t": 0.0, "swap": None, "ok": 0}


def mem_avail_gb():
    return vm()[0]


def vm():
    """→ (available memory GB: free + inactive + speculative; total swapped out so far, GB), or (None, None)."""
    try:
        out = subprocess.run(["vm_stat"], capture_output=True, text=True, timeout=20).stdout
        page = int(out.split("page size of ")[1].split()[0])
        get = lambda k: int(next(l for l in out.splitlines() if l.startswith(k)).split(":")[1].strip(" ."))
        return (get("Pages free") + get("Pages inactive") + get("Pages speculative")) * page / 1e9, get("Swapouts") * page / 1e9
    except Exception:
        return None, None


def user_idle_s():
    """Seconds since the last keyboard, mouse or trackpad input; 0 (= in use) if it cannot be read."""
    try:
        out = subprocess.run(["ioreg", "-c", "IOHIDSystem", "-d", "4"], capture_output=True, text=True, timeout=20).stdout
        return int(next(l for l in out.splitlines() if '"HIDIdleTime"' in l).split("=")[1]) / 1e9
    except Exception:
        return 0.0


def n_workers():
    """§16 + §17 (Julien 2026-12-25). In use: 4 workers. Away (no input for 10 min): one more after every 3 clear checks
    in a row, up to 6, only with ≥ 1.1 GB of memory available. Back in use: 4. Guard, always: straight to 3 below 0.8 GB
    available (or if memory cannot be read); one fewer per check, down to 3, while ≥ 1 GB/min is written to swap.
    Checked once a minute; running stars are never stopped by this — it only decides whether a new star may start.
    Every switch is written to run.log for the daily report."""
    c = cfg()
    w = int(c.get("workers", WORKERS))
    if w <= WORKERS:
        return w
    now = time.monotonic()
    if _W["n"] is None or now - _W["t"] > 60:
        mem, sw = vm()
        idle = user_idle_s()
        away = idle >= float(c.get("away_after_s", 600))
        cap = max(w, int(c.get("workers_away", w))) if away else w
        rate = (sw - _W["swap"]) * 60 / (now - _W["t"]) if sw is not None and _W["swap"] is not None else 0.0
        low = mem is None or mem < float(c.get("min_free_mem_gb", 0.8))
        heavy = rate >= float(c.get("max_swap_gb_per_min", 1.0))
        old = _W["n"]
        ok = 0 if low or heavy else _W["ok"] + 1
        n = w if old is None else min(old, cap)
        if low:
            n = WORKERS
        elif heavy:
            n = max(WORKERS, n - 1)
        elif ok >= 3 and n < cap and (n < w or mem >= float(c.get("min_mem_extra_gb", 1.1))):
            n, ok = n + 1, 0
        if n != old and (old is not None or n != w):
            m = "unknown" if mem is None else f"{mem:.2f} GB"
            say(f"workers {old or w} → {n} (memory available {m}, swap {rate:.2f} GB/min, {'away' if away else 'in use'})")
        _W.update(n=n, t=now, swap=sw, ok=ok)
    return _W["n"]


def free_gb(p):
    return shutil.disk_usage(p).free / 1e9


def now_pt():
    return dt.datetime.now(PT)


def school_night(t):
    """Sun–Thu evenings 18:00 → 07:00 next morning. Returns (may_start, must_stop)."""
    wd, hm = t.weekday(), t.hour * 60 + t.minute           # Mon=0 … Sun=6
    evening = wd in (6, 0, 1, 2, 3) and hm >= 18 * 60
    morning = wd in (0, 1, 2, 3, 4) and hm < 7 * 60
    may_start = evening or (morning and hm < 6 * 60 + 45)
    must_stop = wd in (0, 1, 2, 3, 4) and 7 * 60 <= hm < 18 * 60          # a school night just ended at 07:00
    return may_start, must_stop


def b_window():
    """→ (may_start, must_stop_running, phase) for stage B."""
    t = now_pt()
    if t < B_CUTOFF:
        return True, False, "break"
    s, stop = school_night(t)
    if t < B_CUTOFF + dt.timedelta(hours=13):      # Jan 2 18:00 → Jan 3 07:00: started stars finish, none start
        return False, False, "cutoff"
    return s, stop, "school nights"


# ------------------------------------------------------------------------------------------------ data
def roots():
    global ROOTS
    if ROOTS is None:
        env = os.environ.get("EB_ROOTS")
        if env:                                    # speed only (2026-12-24): the driver searches the SSD once per stage
            have = set(json.loads(env))            # and hands the folder list to every star; the stage's own download
            for d in (BDIR, B2DIR, B3DIR, B4DIR) + tuple(os.path.join(TESTDIR, s) for s in TEST_STAGES):   # folders are
                p = os.path.join(d, "mastDownload", "TESS")                                          # re-checked so a
                if os.path.isdir(p):                                                                 # folder made later
                    have.add(p)                                                                      # is never missed
            ROOTS = sorted(have)
        else:
            ROOTS = sorted(glob.glob(os.path.join(X.EXODATA, "**", "mastDownload", "TESS"), recursive=True))
    return ROOTS


def rows(stage):
    d = pd.read_csv(os.path.join(ROOT, STAGES[stage]))
    if stage == "B":
        d = d[d["role"] == "stageB"].sort_values("order")
    if stage in ("B2", "B3", "B4"):
        d = d.sort_values("order")
    if stage in ("B3", "B4"):                              # §13: T1′/T2′/T3′ stars (drawn after the lock) never run in batch 3
        tt = set()
        for k in ("T1p", "T2p", "T3p", "T1pp", "T2pp", "T3pp", "T1ppp", "T2ppp", "T3ppp"):   # §14, §15 tests too
            f = os.path.join(ROOT, STAGES[k])
            if os.path.exists(f):
                tt |= set(pd.read_csv(f)["tic"].astype(int))
        d = d[~d["tic"].astype(int).isin(tt)]
    return d.to_dict("records")


def aws_url(fn):
    sec, tic = fn.split("-")[1], fn.split("-")[2]
    return f"{AWS}{sec}/{tic[0:4]}/{tic[4:8]}/{tic[8:12]}/{tic[12:16]}/{fn}"


STALL_S = {"aws": 30, "mast": 90}                  # 2026-12-26 (Julien): no data for this long = stalled


def stalled(e):
    """Did the connection go silent (a timeout), also when wrapped in another error?"""
    seen = 0
    while e is not None and seen < 10:
        if isinstance(e, TimeoutError) or "timed out" in str(e) or "Timeout" in type(e).__name__:
            return True
        e, seen = getattr(e, "reason", None) if isinstance(getattr(e, "reason", None), BaseException) \
            else (e.__cause__ or e.__context__), seen + 1
    return False


def patient(fn, attempts=3, waits=(30, 90)):
    """The frozen retry (3 tries, 30 s and 90 s waits), except that a stalled connection is tried once more only."""
    stalls = 0
    for a in range(attempts + 1):
        try:
            return fn()
        except Exception as e:
            s = stalled(e)
            stalls += s
            if stalls >= 2 or (not s and a - stalls >= attempts - 1):
                raise
            time.sleep(5 if s else waits[min(a, len(waits) - 1)])


class stall_limit:
    """Inside this block every requests call (astroquery, lightkurve: 600 s by default) gives up after STALL_S without data."""
    def __enter__(self):
        import requests.adapters as ra
        self.ra, self.send = ra, ra.HTTPAdapter.send
        send = self.send

        def quick(a, request, stream=False, timeout=None, **k):
            return send(a, request, stream=stream, timeout=STALL_S["mast"], **k)
        ra.HTTPAdapter.send = quick

    def __exit__(self, *x):
        self.ra.HTTPAdapter.send = self.send


def tp_list_aws(tic):
    """AWS's own list of a star's 2-min pixel files → [(sector, file name, bytes)] in sector order."""
    T = f"{int(tic):016d}"

    def one(s):
        q = (f"{AWS[:AWS.index('/tess/')]}/?list-type=2&prefix=tess/public/tid/s{s:04d}/"
             f"{T[:4]}/{T[4:8]}/{T[8:12]}/{T[12:]}/")

        def ask():
            with urllib.request.urlopen(q, timeout=STALL_S["aws"]) as r:
                return r.read().decode()
        x = patient(ask, attempts=2, waits=(5,))
        if "<ListBucketResult" not in x or "<IsTruncated>false" not in x:
            raise ConnectionError("network: incomplete AWS file list")
        return [(s, k.split("/")[-1], int(z)) for k, z in
                re.findall(r"<Key>([^<]+_tp\.fits)</Key>.*?<Size>(\d+)</Size>", x)]
    with ThreadPoolExecutor(12) as ex:
        return [y for r in ex.map(one, range(1, 131)) for y in r]


def tp_fetch_aws(tic, tpdir):
    """Same files as the frozen fetch (first F.N_PIX sectors, one per sector, same folder), from AWS. Sizes are checked."""
    import v3_frozen as F
    first = {}
    for s, fn, z in tp_list_aws(tic):
        first.setdefault(s, (fn, z))
    out = []
    for s, (fn, z) in list(first.items())[:F.N_PIX]:
        d = os.path.join(tpdir, "mastDownload", "TESS", fn[:-len("_tp.fits")])
        p = os.path.join(d, fn)
        if not (os.path.exists(p) and os.path.getsize(p) == z):
            os.makedirs(d, exist_ok=True)
            get(aws_url(fn), p)
            if os.path.getsize(p) != z:
                os.remove(p)
                raise ConnectionError(f"network: {fn} incomplete")
        out.append((s, p))
    return out


def tp_get(tic, tpdir):
    """→ (files, source). AWS first; MAST (the frozen fetch) when AWS fails or lists nothing."""
    import v3_blind_run as B
    from sibling_vet_real import tp_fetch
    try:
        got = tp_fetch_aws(tic, tpdir)
        if got:
            return got, "aws"
    except Exception as e:
        print(f"TIC {tic}: pixel files from MAST, AWS failed: {type(e).__name__}: {e}"[:200], flush=True)
    pat = os.path.join(tpdir, "mastDownload", "TESS", f"*-{int(tic):016d}-*", "*")
    had, frozen = set(glob.glob(pat)), B._retry
    B._retry = patient
    try:
        with stall_limit():
            return tp_fetch(tic, tpdir), "mast"
    except Exception:
        for p in set(glob.glob(pat)) - had:         # never leave a half-written file for a later run to trust
            os.remove(p)
        raise
    finally:
        B._retry = frozen


def get(url, dest):
    last, stalls = None, 0
    for k in range(3):
        try:
            with urllib.request.urlopen(url, timeout=STALL_S["aws" if url.startswith(AWS) else "mast"]) as r, open(dest + ".part", "wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
            os.replace(dest + ".part", dest)
            return
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code == 429:
                say("HTTP 429 from the archive: downloads wait 10 min"); time.sleep(600)
            elif e.code < 500:
                raise RuntimeError(f"download refused: {last}")
            time.sleep(10)
        except Exception as e:
            last = f"{type(e).__name__}: {e}"
            stalls += stalled(e)
            if stalls >= 2:
                break
            time.sleep(10)
    raise ConnectionError(f"network: {last}")


def find_existing(fn):
    obs = fn[:-len("_lc.fits")]
    for r in roots():
        p = os.path.join(r, obs, fn)
        if os.path.exists(p) and os.path.getsize(p) > 0:
            return p
    return None


def dest_dir(stage):
    if stage in TEST_STAGES:
        return os.path.join(TESTDIR, stage)
    if free_gb(X.EXODATA) < keep_gb(stage):
        return MACSTAGE                                # process-and-delete (§10.5, §11.5, §13)
    return {"B2": B2DIR, "B3": B3DIR, "B4": B4DIR}.get(stage, BDIR)


def keep_gb(stage):
    return KEEP_GB if (stage in RUN_LATE and round2()) else (B2_KEEP_GB if stage == "B2" else SSD_KEEP_GB)


def ensure_files(stage, row, streams=1):
    """→ [(sector, path)] ≤ 6 earliest, downloading what is missing with the locked method."""
    import sibling_search as S
    if stage in ("A", "T3"):
        return S.star_files(int(row["tic"]), roots())[:6]
    out, todo = [], []
    for fn in str(row["lc_files"]).split():
        sec = int(fn.split("-")[1][1:])
        p = find_existing(fn)
        if p:
            out.append((sec, p)); continue
        d = dest_dir(stage)
        base = d if d == MACSTAGE else X.subdir(os.path.join(d, "mastDownload", "TESS", fn[:-len("_lc.fits")]))
        os.makedirs(base, exist_ok=True)
        todo.append((sec, fn, os.path.join(base, fn)))
    method = cfg()["download"]
    url = (lambda fn: aws_url(fn)) if method == "aws" else (lambda fn: MAST + fn)
    with ThreadPoolExecutor(max(1, streams)) as ex:
        list(ex.map(lambda x: get(url(x[1]), x[2]), todo))
    out += [(s, p) for s, _, p in todo]
    return sorted(out)


def header(path):
    from astropy.io import fits
    h = fits.getheader(path, 0)
    g = lambda k: float(h[k]) if h.get(k) not in (None, "") else np.nan
    return dict(ra=g("RA_OBJ"), dec=g("DEC_OBJ"), R=g("RADIUS"), logg=g("LOGG"), teff=g("TEFF"), tmag=g("TESSMAG"))


def crowdsap(files):
    """F-a: each sector's crowding value (fraction of aperture flux from the target), recorded with the depths."""
    from astropy.io import fits
    out = {}
    for sec, p in files:
        try:
            v = fits.getheader(p, 1).get("CROWDSAP")
            out[str(sec)] = float(v) if v not in (None, "") else None
        except Exception:
            out[str(sec)] = None
    return out


NET_TYPES = ("RemoteServiceError", "RequestException", "URLError", "HTTPException", "ConnectionError", "TimeoutError",
             "SSLError", "gaierror", "ProtocolError", "HTTPError")


def is_net(e):
    """Server or connection failure? By message (NET_MARKS) or by type, also for an error raised while handling one
    (2026-12-26: MAST's RemoteServiceError was filed as "error" and so never retried). A 4xx reply other than 408 or 429
    means the request itself was refused: not a network failure."""
    seen = 0
    while e is not None and seen < 10:
        code = getattr(e, "code", None) or getattr(getattr(e, "response", None), "status_code", None)
        refused = isinstance(code, int) and 400 <= code < 500 and code not in (408, 429)
        if not refused:
            if any(m in f"{type(e).__name__}: {e}" for m in NET_MARKS):
                return True
            if any(k.__name__ in NET_TYPES for k in type(e).__mro__):
                return True
        e, seen = e.__cause__ or e.__context__, seen + 1
    return False


# ------------------------------------------------------------------------------------------------ one star
def pixel_check(tic, c):
    import lightkurve as lk
    import v3_frozen as F
    from v3_pixel_check import pixel_v3
    from v3_pixel_dev import neighbours
    tpdir = X.subdir(TPDIR) if free_gb(X.EXODATA) >= (KEEP_GB if round2() else SSD_KEEP_GB) else os.path.join(MACSTAGE, "tp")
    os.makedirs(tpdir, exist_ok=True)
    got, src = tp_get(tic, tpdir)
    tpfs = [lk.read(p) for _, p in got]
    if not tpfs:
        return dict(status="CANNOT_RUN", detail="no pixel files")
    with stall_limit():
        nb = patient(lambda: neighbours(tpfs[0]), attempts=1)
    r = pixel_v3(tpfs, int(tic), c["t0"], c["P_adopt"], c["D1"], c["depth1"], nb, version=F.PIX_VERSION)
    if tpdir.startswith(MACSTAGE):
        for _, p in got:
            os.remove(p)
    return dict(status=r["status"], detail=r["detail"], tp_from=src)


def category(det, xm, pix):
    c = det["cls"]["cls"]
    if xm["category"] != "no catalogue match":
        return xm["category"]
    if c in BINARY:
        if pix is None:
            return "new, source not checked"
        if pix["status"] == "FAIL":
            return "neighbour, new"
        if pix["status"] == "CANNOT_RUN":
            return "new, source not checked"
        return "new binary candidate"
    if c == "EW-like":
        return "EW-like, no catalogue match"
    return "not a binary class"


def unit(stage, tic):
    import eb_search as E
    import eb_xmatch as XM
    set_flags(E, stage)
    tic = int(tic)
    row = next(r for r in rows(stage) if int(r["tic"]) == tic)
    out = os.path.join(PRIV, stage, "stars", f"{tic}.json")
    rec = dict(tic=tic, stage=stage, started=time.strftime("%Y-%m-%d %H:%M:%S"))
    t0 = time.time()
    staged = []
    try:
        files = ensure_files(stage, row)
        staged = [p for _, p in files if p.startswith(MACSTAGE)]
        if not files:
            rec.update(status="no data")
        else:
            import sibling_search as S
            raw = S.load(files)
            star = header(files[0][1])
            tm = {}
            o = E.search(raw, star, flip=(stage in FLIPPED), timing=tm)
            star["crowdsap"] = crowdsap(files)
            rec.update(status="ok" if o["status"] == "ok" else "no data", search=o, star=star, timing=tm,
                       n_files=len(files), process_and_delete=bool(staged))
            if stage in ("A", "B", "B2", "B3", "B4") and o["status"] == "ok":
                cache = os.path.join(PRIV, stage, "xmatch_cache")
                for d in o["detections"]:
                    cl = d["cls"]["cls"]
                    if cl not in BINARY + ("EW-like",) or d.get("same_system_as") is not None:
                        continue
                    xm = XM.crossmatch(tic, star["ra"], star["dec"], d["cls"]["P_adopt"], cache)
                    pix = None
                    if cl in BINARY and xm["category"] == "no catalogue match":
                        pix = pixel_check(tic, d["cls"])
                    d["xmatch"], d["pixel"] = xm, pix
                    d["category"] = category(d, xm, pix)
    except Exception as e:
        import traceback
        rec.update(status="network" if is_net(e) else "error", error=f"{type(e).__name__}: {e}"[:400],
                   trace=traceback.format_exc()[-1500:])
    finally:
        for p in staged:
            try:
                os.remove(p)
            except OSError:
                pass
    rec["seconds"] = round(time.time() - t0, 1)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    dump(rec, out)


# ------------------------------------------------------------------------------------------------ stage loop
def record(stage, tic):
    p = os.path.join(PRIV, stage, "stars", f"{int(tic)}.json")
    return json.load(open(p)) if os.path.exists(p) else None


def finished(stage, tic, retry_net=False):
    r = record(stage, tic)
    if r is None:
        return False
    if r["status"] == "network":
        return not retry_net or r.get("net_retried", False)
    return r["status"] in ("ok", "no data", "error")


def stop_units(running):
    for tic, (p, _) in running.items():
        if p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
    t = time.monotonic()
    while any(p.poll() is None for p, _ in running.values()) and time.monotonic() - t < 60:
        time.sleep(1)
    for p, _ in running.values():
        if p.poll() is None:
            os.killpg(p.pid, signal.SIGKILL); p.wait()


class Prefetch:
    """§10.6 (d): the next stars' light curves are fetched while the current ones are searched."""
    def __init__(self, stage, streams):
        self.stage, self.streams, self.q, self.busy = stage, streams, [], set()
        self.lock = threading.Lock()

    def ahead(self, todo_rows):
        with self.lock:
            want = [r for r in todo_rows[:PREFETCH] if int(r["tic"]) not in self.busy]
            for r in want:
                self.busy.add(int(r["tic"]))
                threading.Thread(target=self._get, args=(r,), daemon=True).start()

    def _get(self, r):
        try:
            if not why_paused():
                ensure_files(self.stage, r, self.streams)
        except Exception:
            pass                                     # the unit itself will retry and record a network failure


def run_units(stage, todo, retry_pass=False):
    c = cfg()
    pre = Prefetch(stage, c.get("streams", 1)) if (stage in ("T1", "T2", "T1p", "T2p", "T3p", "T1pp", "T2pp", "T3pp", "T1ppp", "T2ppp", "T3ppp", "B", "B2", "B3", "B4") and c.get("prefetch")) else None
    byt = {int(r["tic"]): r for r in rows(stage)}
    running, attempts = {}, {}
    todo = list(todo)
    say(f"{stage}: {len(todo)} stars to do" + (" (network re-run pass)" if retry_pass else ""))
    last_free = None
    while todo or running:
        if os.path.exists(os.path.join(PUB, "STOPPED")):
            stop_units(running); say("STOPPED file found: run stops"); sys.exit(2)
        for tic, (p, t0) in list(running.items()):
            if p.poll() is not None:
                del running[tic]
                r = record(stage, tic)
                if r is None:
                    attempts[tic] = attempts.get(tic, 0) + 1
                    if attempts[tic] < MAX_ATTEMPTS:
                        todo.append(tic)
                    else:
                        dump(dict(tic=tic, stage=stage, status="error", error="unit died 3 times"),
                             os.path.join(PRIV, stage, "stars", f"{tic}.json"))
                elif retry_pass and r["status"] in ("network", "ok", "no data", "error"):
                    r["net_retried"] = True
                    dump(r, os.path.join(PRIV, stage, "stars", f"{tic}.json"))
            elif time.monotonic() - t0 > UNIT_LIMIT:
                os.killpg(p.pid, signal.SIGKILL)
        why = why_paused()
        if why:
            stop_units(running); todo = list(running) + todo; running.clear()
            open(os.path.join(PUB, "PAUSED"), "w").write(f"{time.strftime('%Y-%m-%d %H:%M')} {', '.join(why)}\n")
            say(f"paused ({', '.join(why)}); running stars stopped, redone later; nothing reading the SSD")
            while why_paused():
                time.sleep(10)
            os.remove(os.path.join(PUB, "PAUSED")); say("resumed")
            continue
        if free_gb(ROOT) < MAC_FLOOR_GB:
            stop_units(running); say(f"Mac below {MAC_FLOOR_GB} GB free: stopping"); sys.exit(76)
        f = free_gb(X.EXODATA)
        keep = keep_gb(stage)
        if stage in RUN_LATE and f < keep and (last_free is None or last_free >= keep):
            open(os.path.join(PUB, "STORAGE_PROCESS_AND_DELETE"), "a").write(f"{time.strftime('%Y-%m-%d %H:%M')} "
                                                                           f"SSD {f:.0f} GB free\n")
            say(f"{stage}: SSD {f:.0f} GB free (< {keep:.0f}): light curves now process-and-delete; Julien to be told")
        last_free = f
        may = True
        late = stage in RUN_LATE and (round2() or stage == "B")
        if stage == "B2" and not round2() and now_pt() >= B_CUTOFF:
            if not running:
                say(f"B2: cutoff reached; every started star finished; {len(todo)} batch-2 stars left unsearched")
                return
            may = False
        if late:
            may, must_stop, phase = b_window()
            if must_stop and running and phase == "school nights":
                stop_units(running); todo = list(running) + todo; running.clear()
                say("07:00: running stars stopped (redone next school night)")
            if not may and not running and phase == "cutoff" and not os.path.exists(os.path.join(PUB, "B_CUTOFF_REPORT")):
                write_summary()
                open(os.path.join(PUB, "B_CUTOFF_REPORT"), "w").write(
                    f"{time.strftime('%Y-%m-%d %H:%M')} " + json.dumps({k: counts(k) for k in RUN_LATE + ("A",)
                                                                        if os.path.isdir(os.path.join(PRIV, k, "stars"))}) + "\n")
                say(f"cutoff reached and every started star finished ({stage} running); report due by Jan 3 07:00")
            if not may and not running:
                if not os.path.exists(os.path.join(PUB, "B_WAITING")):
                    open(os.path.join(PUB, "B_WAITING"), "w").write(time.strftime("%Y-%m-%d %H:%M") + "\n")
                    say(f"{stage} outside its window ({phase}); waiting; {len(todo)} stars left")
                    write_summary()
                time.sleep(60); continue
            if may and os.path.exists(os.path.join(PUB, "B_WAITING")):
                os.remove(os.path.join(PUB, "B_WAITING")); say(f"{stage} window open: starting stars")
        while may and todo and len(running) < n_workers():
            tic = todo.pop(0)
            log = open(os.path.join(PRIV, "children.log"), "a")
            p = subprocess.Popen([PY, os.path.abspath(__file__), "unit", stage, str(tic)], cwd=ROOT,
                                 start_new_session=True, stdout=log, stderr=subprocess.STDOUT)
            running[tic] = (p, time.monotonic())
        if pre is not None:
            pre.ahead([byt[t] for t in todo if t in byt])
        if stage == "A" and not retry_pass:
            pile = pileup(stage)
            if pile:
                stop_units(running)
                open(os.path.join(PUB, "PILEUP_PAUSE"), "w").write(pile + "\n")
                say(f"edge pile-up stop (§4.3): {pile}"); write_summary(); sys.exit(20)
        time.sleep(3)


def detections(stage):
    out = []
    for p in glob.glob(os.path.join(PRIV, stage, "stars", "*.json")):
        r = json.load(open(p))
        if r.get("status") == "ok":
            for d in r["search"]["detections"]:
                out.append((r, d))
    return out


def edge_count(ds):
    """§4.3 edge pile-up; F-e (§12, after seeing the round-1 tests): only binary-class detections count."""
    if round2():
        ds = [d for d in ds if d["cls"]["cls"] in BINARY]
    if round3():        # §14 box-edge test (after seeing round 2): the longest box counts only if it cut the eclipse short
        return sum(1 for d in ds if d["cls"]["edge_short"] or d["cls"].get("box_cut")), len(ds)
    return sum(1 for d in ds if d["cls"]["edge_short"] or d["cls"]["edge_long"]), len(ds)


def pileup(stage):
    recs = [json.load(open(p)) for p in glob.glob(os.path.join(PRIV, stage, "stars", "*.json"))]
    if len(recs) < PILEUP_N or os.path.exists(os.path.join(PUB, f"PILEUP_CHECKED_{stage}")):
        return None
    ds = [d for r in recs if r.get("status") == "ok" for d in r["search"]["detections"]]
    edge, n = edge_count(ds)
    open(os.path.join(PUB, f"PILEUP_CHECKED_{stage}"), "w").write(f"{len(recs)} stars, {n} counted detections, "
                                                                 f"{edge} at an edge\n")
    if n and edge / n > PILEUP_FRAC:
        return f"{edge} of {n} counted detections at the shortest-period or longest-duration edge"
    return None


def run(stage):
    guards()
    os.makedirs(os.path.join(PRIV, stage, "stars"), exist_ok=True); os.makedirs(PUB, exist_ok=True)
    if os.path.exists(os.path.join(PUB, f"FINISHED_{stage}")):
        say(f"{stage} already finished"); return
    if os.path.exists(os.path.join(PUB, "STOPPED")):
        sys.exit("Refusing: STOPPED file")
    me = {f: md5(os.path.join(ROOT, f)) for f in ("scripts/eb_run.py", "scripts/eb_search.py", "scripts/eb_xmatch.py",
                                                  "docs/eb_search_config.json")}
    open(os.path.join(PUB, "RUN_STARTED"), "a").write(f"{time.strftime('%Y-%m-%d %H:%M')} {stage} {me}\n")
    while why_paused():
        time.sleep(10)
    global ROOTS                                   # speed only: one SSD folder search per stage, shared with the stars
    os.environ.pop("EB_ROOTS", None); ROOTS = None
    os.environ["EB_ROOTS"] = json.dumps(roots())
    allt = [int(r["tic"]) for r in rows(stage)]
    run_units(stage, [t for t in allt if not finished(stage, t)])
    redo = [t for t in allt if (record(stage, t) or {}).get("status") == "network"]
    say(f"{stage}: network re-run pass: {len(redo)} stars")
    if redo:
        for t in redo:
            r = record(stage, t); r["first_try"] = "network"
            dump(r, os.path.join(PRIV, stage, "stars", f"{t}.json"))
            os.rename(os.path.join(PRIV, stage, "stars", f"{t}.json"),
                      os.path.join(PRIV, stage, "stars", f"{t}.first_network.json"))
        run_units(stage, redo, retry_pass=True)
    write_summary()
    c = counts(stage)
    open(os.path.join(PUB, f"FINISHED_{stage}"), "w").write(f"{time.strftime('%Y-%m-%d %H:%M')} {json.dumps(c)}\n")
    say(f"{stage} FINISHED: {c['done']} stars done")


# ------------------------------------------------------------------------------------------------ counts, tests
def counts(stage):
    allt = [int(r["tic"]) for r in rows(stage)]
    recs = [record(stage, t) for t in allt]
    st = pd.Series([r["status"] if r else "not started" for r in recs]).value_counts().to_dict()
    netfirst = len(glob.glob(os.path.join(PRIV, stage, "stars", "*.first_network.json")))
    ds = [(r, d) for r in recs if r and r["status"] == "ok" for d in r["search"]["detections"]]
    cls = pd.Series([d["cls"]["cls"] for _, d in ds if d.get("same_system_as") is None]).value_counts().to_dict()
    cat = pd.Series([d.get("category") for _, d in ds if d.get("category")]).value_counts().to_dict()
    low = sum(1 for _, d in ds if d.get("low_confidence"))
    secs = [r["seconds"] for r in recs if r and r.get("seconds")]
    done = sum(1 for r in recs if r and r["status"] in ("ok", "no data"))
    return dict(stage=stage, n=len(allt), done=done, status=st, network_first_pass=netfirst,
                network_still_failed=st.get("network", 0), detections_by_class=cls, categories=cat,
                low_confidence=low, mean_seconds=round(float(np.mean(secs)), 1) if secs else None)


def write_lists():
    """§15.4: private lists. Binary-class detections in one; EW-like and "eclipse-like, not confirmed" in a separate
    lower-tier list for review. Never committed (private/ is git-ignored)."""
    up, lo = [], []
    for s in ("A",) + RUN_LATE:
        for r, d in detections(s):
            c = d["cls"]
            if d.get("same_system_as") is not None or c["cls"] not in BINARY + ("EW-like", "eclipse-like, not confirmed"):
                continue
            (up if c["cls"] in BINARY else lo).append(dict(
                stage=s, tic=r["tic"], cls=c["cls"], why=c["why"], P=c["P_adopt"], P_or_2P=c["twin_ambiguous"],
                period_note="may be a harmonic" if round4() else "", t0=c["t0"], depth1=c["depth1"], depth2=c["depth2"],
                D1=c["D1"], snr=d["snr"], low_confidence=d.get("low_confidence"), category=d.get("category")))
    for name, x in (("binaries", up), ("lower_tier", lo)):
        if x:
            pd.DataFrame(x).to_csv(os.path.join(PRIV, f"list_{name}.csv"), index=False)
    return len(up), len(lo)


def write_summary():
    os.makedirs(PUB, exist_ok=True)
    if round4():
        write_lists()
    out = {s: counts(s) for s in STAGES if os.path.exists(os.path.join(ROOT, STAGES[s]))
           and os.path.isdir(os.path.join(PRIV, s, "stars"))}
    out["running_total"] = sum(out[k]["done"] for k in ("A", "B", "B2", "B3", "B4") if k in out)   # §13 goal 50,000 / 100,000
    out["ssd_free_gb"] = round(free_gb(X.EXODATA), 1) if X.available() else None
    out["time"] = time.strftime("%Y-%m-%d %H:%M")
    dump(out, os.path.join(PUB, "counts.json"))
    with open(os.path.join(PUB, "SUMMARY.md"), "w") as f:
        f.write(f"# EB search counts ({out['time']}; counts only)\n\nSSD free: {out['ssd_free_gb']} GB\n\n"
                f"Running total searched (A + B + batch 2 + batch 3 + top-up B4): {out['running_total']} "
                f"(goal 50,000; stretch 100,000)\n\n")
        for s, c in out.items():
            if isinstance(c, dict) and "done" in c:
                f.write(f"## {s}: {c['done']} of {c['n']} done\n- status: {c['status']}\n- network: first pass "
                        f"{c['network_first_pass']}, still failed {c['network_still_failed']}\n- classes: "
                        f"{c['detections_by_class']}\n- categories: {c['categories']}\n- low confidence: "
                        f"{c['low_confidence']}\n- mean seconds per star: {c['mean_seconds']}\n\n")


def best_det(r):
    ds = r["search"]["detections"] if r and r.get("status") == "ok" else []
    return ds


def score():
    """§6 pass bars (unchanged) on this round's tests → results/eb_search/TESTS.md; TESTS_PASS or TESTS_FAIL.
    Round 2 (§12): T1′, T2′, T3′; edge pile-up counted over binary-class detections only (F-e)."""
    s1, s2, s3 = tests()
    res, off = {}, []
    t1 = pd.read_csv(os.path.join(ROOT, STAGES[s1]))
    rec_det, rec_all, any_det, any_all = [], [], [], []
    for _, s in t1.iterrows():
        r = record(s1, s["tic"])
        anyp_bin = anyp_all = False
        hit_bin = hit_any = False
        for d in best_det(r):
            c = d["cls"]
            if c["cls"] in BINARY:                              # §14 fallback: called a binary at any period
                anyp_bin = True
            if c["cls"] in BINARY or (c["cls"] == "EW-like" and s["morph"] >= 0.7):
                anyp_all = True
            Pa, Pc = c["P_adopt"], s["P_cat"]
            ms = (1.0,) + ((0.5, 2.0) if c["twin_ambiguous"] else ())
            if any(abs(Pa / (m * Pc) - 1) < 0.005 for m in ms):
                if c["cls"] in BINARY:
                    hit_bin = True
                if c["cls"] in BINARY or (c["cls"] == "EW-like" and s["morph"] >= 0.7):
                    hit_any = True
        if s["group"] == "detached":
            rec_det.append(hit_bin); any_det.append(anyp_bin)
        rec_all.append(hit_any); any_all.append(anyp_all)
    f_det, f_all = float(np.mean(rec_det)), float(np.mean(rec_all))
    res[s1] = dict(detached=f"{sum(rec_det)}/{len(rec_det)}", all=f"{sum(rec_all)}/{len(rec_all)}",
                   passed=bool(f_det >= 0.90 and f_all >= 0.80),
                   detached_any_period=f"{sum(any_det)}/{len(any_det)}", all_any_period=f"{sum(any_all)}/{len(any_all)}",
                   any_period_ok=bool(np.mean(any_det) >= 0.90 and np.mean(any_all) >= 0.80))
    for stage, binbar, ewbar in ((s2, 0.02, 0.10), (s3, 0.01, None)):
        allt = [int(r["tic"]) for r in rows(stage)]
        recs = [record(stage, t) for t in allt]
        n = sum(1 for r in recs if r and r["status"] == "ok")
        nb = sum(1 for r in recs if r and r["status"] == "ok" and any(d["cls"]["cls"] in BINARY for d in best_det(r)))
        ne = sum(1 for r in recs if r and r["status"] == "ok" and any(d["cls"]["cls"] == "EW-like" for d in best_det(r)))
        p = bool(n > 0 and nb / n <= binbar and (ewbar is None or ne / n <= ewbar))
        res[stage] = dict(searched=n, binary_class=nb, ew_like=ne, passed=p)
    for stage in (s1, s2, s3):
        c = counts(stage)
        bad = c["status"].get("error", 0) + c["status"].get("network", 0)
        res[stage]["errors"] = bad
        if bad > 0.02 * c["n"]:
            off.append(f"{stage}: {bad} errors/network of {c['n']}")
        ds = [d for r in [record(stage, t) for t in [int(x["tic"]) for x in rows(stage)]] if r and r["status"] == "ok"
              for d in r["search"]["detections"]]
        edge, n = edge_count(ds)
        res[stage]["edge"] = f"{edge}/{n}" + (" binary-class" if round2() else "")
        if n and edge / n > PILEUP_FRAC:
            off.append(f"{stage}: edge pile-up {edge}/{n}")
    ok_all = all(res[s]["passed"] for s in (s1, s2, s3)) and not off
    # §14 fallback (set by Julien 2026-12-24 before any round-3 result): T1 fails only on period accuracy, ≥ 90 % of
    # detached and ≥ 80 % of all called binaries at any period, T2 and T3 pass, errors ≤ 2 %, edge check passes
    fallback = bool(round3() and not ok_all and not res[s1]["passed"] and res[s1]["any_period_ok"]
                    and res[s2]["passed"] and res[s3]["passed"] and not off)
    # §15.4 (set by Julien 2026-12-25 before any round-4 result): T1 fails and the fallback does not apply → no round 5;
    # round-4 configuration if its T2 and T3 pass, otherwise round 3 with the period clean-up off. A test with > 2 %
    # errors has not passed. The edge check is recorded; the locked stage-A pile-up stop (§4.3) still applies.
    rule4 = None
    if round4() and not (ok_all or fallback):
        good = all(res[s]["passed"] and res[s]["errors"] <= 0.02 * counts(s)["n"] for s in (s2, s3))
        rule4 = "round 4" if good else "round 3, clean-up off"
    with open(os.path.join(PUB, "TESTS.md"), "w") as f:
        f.write(f"# EB search tests ({time.strftime('%Y-%m-%d %H:%M')}; counts only)\n\n")
        f.write(f"- {s1} catalogue binaries: detached recovered as a binary class {res[s1]['detached']} (bar ≥ 90%); "
                f"all {res[s1]['all']} (bar ≥ 80%) → {'PASS' if res[s1]['passed'] else 'FAIL'}\n")
        f.write(f"- {s2} variables: binary class {res[s2]['binary_class']}/{res[s2]['searched']} (bar ≤ 2%), EW-like "
                f"{res[s2]['ew_like']} (bar ≤ 10%) → {'PASS' if res[s2]['passed'] else 'FAIL'}\n")
        f.write(f"- {s3} flipped: binary class {res[s3]['binary_class']}/{res[s3]['searched']} (bar ≤ 1%); EW-like "
                f"{res[s3]['ew_like']} (reported) → {'PASS' if res[s3]['passed'] else 'FAIL'}\n")
        f.write(f"- errors: " + ", ".join(f"{s} {res[s]['errors']}" for s in (s1, s2, s3)) + "; edge: "
                + ", ".join(f"{s} {res[s]['edge']}" for s in (s1, s2, s3)) + "\n")
        if round3():
            f.write(f"- {s1} called a binary at any period: detached {res[s1]['detached_any_period']} (bar ≥ 90%), all "
                    f"{res[s1]['all_any_period']} (bar ≥ 80%) (§14 fallback)\n")
        f.write(f"- anything off: {off or 'nothing'}\n\n")
        f.write("**ALL PASS**\n" if ok_all else "**FALLBACK APPLIES (§14): the chain starts; periods are reported as "
                "\"may be a harmonic\"**\n" if fallback else f"**NOT ALL PASS; T1 fails the pre-set bar. Rule §15.4: the search "
                f"runs with the configuration \"{rule4}\"; no round 5**\n" if rule4 else "**NOT ALL PASS: nothing starts**\n")
    res["fallback"] = fallback
    dump(res, os.path.join(PUB, "tests.json"))
    if fallback:
        open(os.path.join(PUB, "TESTS_FALLBACK"), "w").write(time.strftime("%Y-%m-%d %H:%M") + " periods may be a "
                                                                  "harmonic; period accuracy in TESTS.md\n")
    open(os.path.join(PUB, "TESTS_PASS" if (ok_all or fallback) else "TESTS_FAIL"), "w").write(
        time.strftime("%Y-%m-%d %H:%M") + "\n")
    if round4():
        res["rule4"] = rule4
        dump(res, os.path.join(PUB, "tests.json"))
        dump(dict(config=rule4 or "round 4", reason="all pass" if ok_all else "fallback" if fallback else "rule §15.4",
                  time=time.strftime("%Y-%m-%d %H:%M")), os.path.join(PUB, "RUN_CONFIG.json"))
    return ok_all or fallback or bool(rule4)


def auto():
    guards()
    for s in tests():
        run(s)
    if not score():
        say("tests did not all pass (or something looked off): nothing starts; waiting for Julien"); sys.exit(10)
    if round4():
        say("tests scored: " + json.dumps(json.load(open(os.path.join(PUB, "RUN_CONFIG.json")))) + ": stage A starts")
    else:
        say("tests passed" + (" by the §14 fallback (periods may be a harmonic)" if os.path.exists(os.path.join(PUB, "TESTS_FALLBACK")) else "") + ": stage A starts")
    run("A")
    if round2():                                   # §13: B, batch 2, batch 3 in order; each waits for its windows
        for s in RUN_LATE:
            run(s)
    elif now_pt() < B_CUTOFF:
        run("B")
        if now_pt() < B_CUTOFF:
            run("B2")
    else:
        run("B")
    say("auto: done")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "unit":
        unit(sys.argv[2], sys.argv[3])
    elif cmd == "run":
        run(sys.argv[2])
    elif cmd == "auto":
        auto()
    elif cmd == "score":
        print(score())
    elif cmd == "summary":
        write_summary()
    elif cmd == "check":
        guards(); print("OK")
