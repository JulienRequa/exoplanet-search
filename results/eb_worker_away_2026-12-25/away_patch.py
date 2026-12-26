"""Worker rule §17 (Julien 2026-12-25): more workers while nobody is using the Mac. Speed only: how many stars run at once;
no search rule, threshold, star order or storage floor.
    python away_patch.py test OUT.py     patched copy of eb_run.py for testing
    python away_patch.py apply           patch eb_run.py, config, design §17, lock, DEVLOG (run stopped)"""
import os, sys, re, json, hashlib
os.chdir(os.path.expanduser("~/code/exoplanet-search"))
NEW = '''def user_idle_s():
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


'''


def patched(s):
    a, b = s.index("def n_workers():"), s.index("def free_gb(p):")
    assert "def user_idle_s" not in s and s[a:b].count("def ") == 1
    return s[:a] + NEW + s[b:]


md5 = lambda f: hashlib.md5(open(f, "rb").read()).hexdigest()
if sys.argv[1] == "test":
    open(sys.argv[2], "w").write(patched(open("scripts/eb_run.py").read()))
elif sys.argv[1] == "apply":
    s = patched(open("scripts/eb_run.py").read()); compile(s, "eb_run", "exec"); old = md5("scripts/eb_run.py")
    open("scripts/eb_run.py", "w").write(s)
    p = "docs/eb_search_config.json"; c = json.load(open(p)); note = c.pop("_note")
    c.update(workers_away=6, away_after_s=600, min_mem_extra_gb=1.1)
    c["_note"] = note + " 2026-12-25 (Julien, §17): up to 6 workers after 10 min without input, one at a time, with the §16 memory guard."
    json.dump(c, open(p, "w"), indent=1, ensure_ascii=False)
    d = "docs/design_eb_search_2026-12-23.md"
    open(d, "a").write("""
## 17. More workers while the Mac is not in use (Julien 2026-12-25) — extends §16; speed only
In use: 4 workers, as §16. Away (no keyboard, mouse or trackpad input for 10 minutes): one more worker after every 3
clear one-minute checks in a row, up to 6, and only with ≥ 1.1 GB of memory available. Input again: back to 4 at the next
check. Guard at all times: straight to 3 below 0.8 GB available; one fewer per check, down to 3, while ≥ 1 GB/min is
written to swap. A running star is never stopped for this. The cap is 6 because the Mac (M3) has 4 fast and 4 slow cores
and 8 GB of memory; whether 5–6 are faster than 4 was not measured beforehand and is read from the run log. Switches are
logged and reported daily. No search rule, threshold, star order or storage floor changes; each star is a separate process.
""")
    L = "docs/eb_search.lock"; t = open(L).read()
    for f in ("scripts/eb_run.py", p, d):
        t, n = re.subn(rf"(?m)^{re.escape(f)} [0-9a-f]{{32}}$", f"{f} {md5(f)}", t); assert n == 1, f
    open(L, "w").write(t.rstrip("\n") + f"\n# 2026-12-25 worker rule §17 (Julien): up to 6 workers while the Mac is not in use; speed only. Old eb_run.py md5 {old}.\n")
    open("DEVLOG.md", "a").write("- 2026-12-25 worker rule (Julien; design §17): up to 6 workers after 10 min without input, 4 while in use, same memory guard.\n  Applied during stage A with one stop/restart (stars running at the stop are redone). Speed only.\n")
