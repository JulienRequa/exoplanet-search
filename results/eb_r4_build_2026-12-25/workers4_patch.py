"""Worker rule change (Julien 2026-12-25): 4 workers at all times, with a memory guard. Speed only: how many stars run at
once; no search rule, threshold, star order or storage floor. Applied at a safe point (tests scored), never mid-test.

    python workers4_patch.py test OUT.py     patched copy of eb_run.py for testing
    python workers4_patch.py apply           patch eb_run.py, config, design §16, lock, DEVLOG (run stopped)"""
import os, sys, re, json, hashlib
os.chdir(os.path.expanduser("~/code/exoplanet-search"))
NEW = '''_W = {"n": None, "t": 0.0, "swap": None, "ok": 0}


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


def n_workers():
    """§16 (Julien 2026-12-25): 4 workers at all times, also while the Mac is in use. 3 when available memory is below
    0.8 GB or the Mac swaps heavily (≥ 1 GB written to swap per minute); back to 4 after 3 clear checks in a row.
    Checked once a minute; running stars are never stopped by this — it only decides whether a new star may start.
    If memory cannot be read, 3. Every switch is written to run.log for the daily report."""
    c = cfg()
    w = int(c.get("workers", WORKERS))
    if w <= WORKERS:
        return w
    now = time.monotonic()
    if _W["n"] is None or now - _W["t"] > 60:
        mem, sw = vm()
        rate = (sw - _W["swap"]) * 60 / (now - _W["t"]) if sw is not None and _W["swap"] is not None else 0.0
        low = mem is None or mem < float(c.get("min_free_mem_gb", 0.8))
        heavy = rate >= float(c.get("max_swap_gb_per_min", 1.0))
        _W["ok"] = 0 if low or heavy else _W["ok"] + 1
        old = _W["n"]
        n = WORKERS if low or heavy else w if old is None or _W["ok"] >= 3 else old
        if n != old and (old is not None or n != w):
            m = "unknown" if mem is None else f"{mem:.2f} GB"
            say(f"workers {old or w} → {n} (memory available {m}, swap {rate:.2f} GB/min)")
        _W.update(n=n, t=now, swap=sw)
    return _W["n"]


'''


def patched(s):
    a, b = s.index('_W = {"n": None, "t": 0.0}'), s.index("def free_gb(p):")
    assert "def user_idle_s" in s[a:b] and "def n_workers" in s[a:b]
    return s[:a] + NEW + s[b:]


md5 = lambda f: hashlib.md5(open(f, "rb").read()).hexdigest()
if sys.argv[1] == "test":
    open(sys.argv[2], "w").write(patched(open("scripts/eb_run.py").read()))
elif sys.argv[1] == "apply":
    s = patched(open("scripts/eb_run.py").read()); compile(s, "eb_run", "exec"); old = md5("scripts/eb_run.py")
    open("scripts/eb_run.py", "w").write(s)
    p = "docs/eb_search_config.json"; c = json.load(open(p)); note = c.pop("_note")
    c.update(workers=4, min_free_mem_gb=0.8, max_swap_gb_per_min=1.0)
    c["_note"] = note + " 2026-12-25 (Julien, §16): 4 workers always; 3 only below 0.8 GB available memory or ≥ 1 GB/min of swap writes."
    json.dump(c, open(p, "w"), indent=1, ensure_ascii=False)
    d = "docs/design_eb_search_2026-12-23.md"
    open(d, "a").write("""
## 16. Workers (Julien 2026-12-25) — replaces §13.5; speed only
4 workers at all times, also while the Mac is in use. 3 only while available memory (free + inactive + speculative) is
below 0.8 GB or the Mac swaps heavily, taken as ≥ 1 GB written to swap per minute (about 0.13 GB/min was measured with
3 workers in normal running); back to 4 after 3 clear one-minute checks in a row. A running star is never stopped for
this. Switches are logged in run.log and given in the daily report. Applied after the round-4 tests were scored, at the
start of stage A. No search rule, threshold, star order or storage floor changes; §13's test found 3 and 4 workers give
identical results.
""")
    L = "docs/eb_search.lock"; t = open(L).read()
    for f in ("scripts/eb_run.py", p, d):
        t, n = re.subn(rf"(?m)^{re.escape(f)} [0-9a-f]{{32}}$", f"{f} {md5(f)}", t); assert n == 1, f
    open(L, "w").write(t.rstrip("\n") + f"\n# 2026-12-25 worker rule §16 (Julien): 4 workers always with a memory guard; speed only. Old eb_run.py md5 {old}\n#   ran T1‴/T2‴/T3‴.\n")
    open("DEVLOG.md", "a").write("- 2026-12-25 worker rule (Julien; design §16): 4 workers at all times, 3 only below 0.8 GB available memory or ≥ 1 GB/min\n  of swap writes. Applied after the round-4 tests were scored, with one stop/restart at the start of stage A (stars\n  running at the stop are redone). Speed only.\n")
