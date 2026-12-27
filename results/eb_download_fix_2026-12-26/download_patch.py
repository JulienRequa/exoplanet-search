"""Download fix (Julien 2026-12-26): (1) a download with no data for a short time is given up and tried once more, then
it is a network failure (the stage's one re-run); (2) pixel files come from AWS first, MAST only as the fallback.
No search rule, threshold or star list changes.   python download_patch.py test OUT.py | apply"""
import os, sys, re, hashlib
os.chdir(os.path.expanduser("~/code/exoplanet-search"))
EDITS = [
('''def get(url, dest):
    last = None
    for k in range(3):
        try:
            with urllib.request.urlopen(url, timeout=120) as r,''',
'''STALL_S = {"aws": 30, "mast": 90}                  # 2026-12-26 (Julien): no data for this long = stalled


def stalled(e):
    """Did the connection go silent (a timeout), also when wrapped in another error?"""
    seen = 0
    while e is not None and seen < 10:
        if isinstance(e, TimeoutError) or "timed out" in str(e) or "Timeout" in type(e).__name__:
            return True
        e, seen = getattr(e, "reason", None) if isinstance(getattr(e, "reason", None), BaseException) \\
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
                re.findall(r"<Key>([^<]+_tp\\.fits)</Key>.*?<Size>(\\d+)</Size>", x)]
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
            with urllib.request.urlopen(url, timeout=STALL_S["aws" if url.startswith(AWS) else "mast"]) as r,'''),
('''        except Exception as e:
            last = f"{type(e).__name__}: {e}"
            time.sleep(10)
    raise ConnectionError(f"network: {last}")''',
'''        except Exception as e:
            last = f"{type(e).__name__}: {e}"
            stalls += stalled(e)
            if stalls >= 2:
                break
            time.sleep(10)
    raise ConnectionError(f"network: {last}")'''),
('''    from sibling_vet_real import tp_fetch
    from v3_pixel_check import pixel_v3
''', '''    from v3_pixel_check import pixel_v3
'''),
('''    got = tp_fetch(tic, tpdir)
    tpfs''', '''    got, src = tp_get(tic, tpdir)
    tpfs'''),
('''        return dict(status="CANNOT_RUN", detail="no pixel files")
    nb = neighbours(tpfs[0])
''', '''        return dict(status="CANNOT_RUN", detail="no pixel files")
    with stall_limit():
        nb = patient(lambda: neighbours(tpfs[0]), attempts=1)
'''),
('''    return dict(status=r["status"], detail=r["detail"])
''', '''    return dict(status=r["status"], detail=r["detail"], tp_from=src)
'''),
('import os, sys, json, time, glob, shutil,', 'import os, sys, re, json, time, glob, shutil,'),
]
P, L = "scripts/eb_run.py", "docs/eb_search.lock"
md5 = lambda b: hashlib.md5(b).hexdigest()
s = open(P).read(); old = md5(s.encode()); lock = open(L).read()
assert f"\nscripts/eb_run.py {old}\n" in lock, "eb_run.py is not the locked file"
for a, b in EDITS:
    assert s.count(a) == 1, a[:60]
    s = s.replace(a, b)
compile(s, "eb_run", "exec")
if sys.argv[1] == "test":
    open(sys.argv[2], "w").write(s)
else:
    t, n = re.subn(r"(?m)^scripts/eb_run\.py [0-9a-f]{32}$", f"scripts/eb_run.py {md5(s.encode())}", lock); assert n == 1
    t = t.rstrip("\n") + ("\n# 2026-12-26 downloads (Julien): a stalled download is given up after 30 s (AWS) or 90 s (MAST) without data and tried\n"
        "#   once more, then network; pixel files from AWS first, MAST as fallback. No search rule, threshold or star list\n"
        f"#   changed. Old eb_run.py md5 {old}.\n")
    for p, x in ((P, s), (L, t)):
        open(p + ".new", "w").write(x); os.replace(p + ".new", p)
print("ok", md5(s.encode()))
