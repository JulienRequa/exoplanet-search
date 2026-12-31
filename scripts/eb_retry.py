"""Hold and retry the network failures of a search stage (Julien 2026-12-30; rule in DEVLOG.md, 2026-12-30 10:10).

    python scripts/eb_retry.py run B3      wait for the first pass to end, take over from the driver, retry, finish the stage
    python scripts/eb_retry.py probe       are the services answering properly now?
    python scripts/eb_retry.py --test      self-test in a scratch folder, no network, no real records

Changes no locked file: every try is eb_run.py's own run_units() on the same star with the same code and settings.
- A star with status "network" is retried up to MAX_TRIES times. Every try counts, also one lost to a new outage.
- Before each batch the services must answer a known question properly; otherwise the retries are held and asked again every 10 min.
  While held, results/eb_search/PAUSED exists, so the watcher reports it.
- first_network.json (the first try) is never overwritten: the batch 3 test places each star by its first try.
- FINISHED_<stage> is written only when no star is left that may still be retried.
"""
import os, sys, json, glob, time, shutil, subprocess, collections, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eb_run as R
import eb_xmatch as XM

MAX_TRIES, BATCH, ASK_S, HOLD_CAP_S = 5, 60, 600, 48 * 3600
DONE = ("ok", "no data", "error")


# ------------------------------------------------------------------------------------------------ services
def vizier_ok():
    """The run's own server, both catalogues: a complete answer that contains the known entry."""
    C = json.load(open(os.path.join(R.ROOT, "results/eb_crosscheck_2026-12-26/controls.json")))
    for src, key, cols in (("B/vsx/vsx", "VSX", "Name,Type,Period"), ("I/358/veb", "Gaia EB", "Source,Freq,RA_ICRS,DE_ICRS")):
        ra, dec = C[key][:2]
        q = urllib.parse.urlencode({"-source": src, "-c": f"{ra:.6f} {dec:+.6f}", "-c.rm": XM.NEIGH_ARCMIN, "-out": cols,
                                    "-out.add": "_r", "-out.max": 500})
        t = XM.fetch(f"{XM.VIZ}?{q}", timeout=100)                    # the South Africa copy is slow
        if not XM.complete(t) or not len(XM.read_tsv(t)):
            return False
    return True


def mast_ok():
    """Neighbour list for the pixel check."""
    q = json.dumps(dict(service="Mast.Catalogs.Tic.Cone", format="json", params=dict(ra=10.684, dec=41.269, radius=0.02)))
    with urllib.request.urlopen("https://mast.stsci.edu/api/v0/invoke?request=" + urllib.parse.quote(q), timeout=60) as r:
        j = json.load(r)
    return j.get("status") == "COMPLETE" and len(j.get("data", [])) > 0


def services_ok():
    for name, f in (("VizieR", vizier_ok), ("MAST", mast_ok)):
        try:
            if not f():
                return f"{name}: empty or incomplete answer"
        except Exception as e:
            return f"{name}: {type(e).__name__} {e}"[:120].replace("\n", " ")
    return None


def hold_until_ok():
    """Returns once the services answer twice in a row, 1 min apart (at once if they answer now and nothing was held)."""
    why = services_ok()
    if why is None:
        return
    flag, t0, good = os.path.join(R.PUB, "PAUSED"), time.monotonic(), 0
    R.say(f"retries held: {why}")
    try:
        while good < 2:
            open(flag, "w").write(f"{time.strftime('%Y-%m-%d %H:%M')} retries held, waiting for {why or 'a second good answer'}\n")
            if time.monotonic() - t0 > HOLD_CAP_S:
                R.say("retries still held after 48 h: giving up the wait, Julien to be told"); sys.exit(30)
            time.sleep(60 if good else ASK_S)
            why = services_ok(); good = good + 1 if why is None else 0
    finally:
        if os.path.exists(flag):
            os.remove(flag)
    R.say("services answer again: retries start")


# ------------------------------------------------------------------------------------------------ taking over
def driver():
    p = subprocess.run(["pgrep", "-f", r"scripts/eb_run\.py auto"], capture_output=True, text=True).stdout.split()
    return [int(x) for x in p]


def take_over(stage):
    """The driver logs "<stage>: network re-run pass" when its first pass is over. Stop it there with its own STOPPED file."""
    line, log = f" {stage}: network re-run pass", os.path.join(R.PUB, "run.log")
    while not any(line in l for l in open(log)):
        if os.path.exists(os.path.join(R.PUB, f"FINISHED_{stage}")):
            return
        time.sleep(0.5)
    stop = os.path.join(R.PUB, "STOPPED")
    if driver():
        open(stop, "w").write(time.strftime("%Y-%m-%d %H:%M") + " eb_retry.py takes over the network re-run\n")
        t = time.monotonic()
        while driver():
            if time.monotonic() - t > 300:
                R.say("eb_retry: the driver did not stop within 5 min; nothing retried"); sys.exit(31)
            time.sleep(1)
    if os.path.exists(stop):
        os.remove(stop)


# ------------------------------------------------------------------------------------------------ retries
def retry(stage):
    sdir = os.path.join(R.PRIV, stage, "stars"); tf = os.path.join(R.PRIV, stage, "net_tries.json")
    tries = collections.Counter(json.load(open(tf)) if os.path.exists(tf) else {})
    allt = [int(r["tic"]) for r in R.rows(stage)]
    kept = lambda t: os.path.join(sdir, f"{t}.first_network.json")
    todo = allt                                                       # narrowed after the first look: a finished star stays finished
    left = lambda: [t for t in todo if (R.record(stage, t) or {}).get("status") not in DONE]
    todo = left()
    for t in left():
        if not os.path.exists(kept(t)) and R.record(stage, t):       # keep the first try; never overwrite it
            r = R.record(stage, t); r["first_try"] = "network"; R.dump(r, kept(t))
    R.say(f"{stage}: {len(left())} network failures to retry, up to {MAX_TRIES} tries each")
    while True:
        may = sorted((t for t in left() if tries[str(t)] < MAX_TRIES), key=lambda t: tries[str(t)])
        if not may:
            break
        hold_until_ok()
        now = may[:BATCH]
        for t in now:
            tries[str(t)] += 1
        R.dump(dict(tries), tf)                                       # counted before the try: a crash cannot give extra ones
        R.run_units(stage, now, retry_pass=True)
    R.write_summary()
    c, never = R.counts(stage), left()
    used = collections.Counter(tries.values())
    open(os.path.join(R.PUB, f"FINISHED_{stage}"), "w").write(f"{time.strftime('%Y-%m-%d %H:%M')} {json.dumps(c)}\n")
    R.say(f"{stage} FINISHED: {c['done']} stars done; {len(tries)} retried (tries used: {dict(sorted(used.items()))}); never recovered: {len(never)}")


def run(stage):
    subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])
    R.guards()
    take_over(stage)
    if os.path.exists(os.path.join(R.PUB, f"FINISHED_{stage}")):
        R.say(f"{stage} already finished"); return
    R.guards()
    R.ROOTS = None; os.environ.pop("EB_ROOTS", None); os.environ["EB_ROOTS"] = json.dumps(R.roots())     # as run() does
    retry(stage)


# ------------------------------------------------------------------------------------------------ self-test
def selftest():
    import tempfile
    global services_ok, driver, ASK_S
    d = tempfile.mkdtemp(prefix="eb_retry_test_"); R.PRIV, R.PUB = os.path.join(d, "private"), os.path.join(d, "results")
    s = os.path.join(R.PRIV, "X", "stars"); os.makedirs(s); os.makedirs(R.PUB)
    R.rows = lambda stage: [dict(tic=t) for t in range(1, 201)]
    R.write_summary = lambda: None
    R.counts = lambda stage: dict(done=sum((R.record("X", t) or {}).get("status") == "ok" for t in range(1, 201)))
    p = lambda t, k="": os.path.join(s, f"{t}{k}.json")
    # 1-100 ok; 101-190 network, kept copy already made by the driver, record gone; 191-195 network, not yet copied; 196-200 no record
    for t in range(1, 101):
        R.dump(dict(tic=t, status="ok"), p(t))
    for t in range(101, 191):
        R.dump(dict(tic=t, status="network", started="first"), p(t, ".first_network"))
    for t in range(191, 196):
        R.dump(dict(tic=t, status="network", started="first"), p(t))
    calls, up = collections.Counter(), {"n": 0}
    never, late = {101, 102, 103}, {110: 2, 111: 5, 112: 6}           # 112 would need a 6th try: must not get it
    def units(stage, todo, retry_pass=False):
        assert retry_pass and up["ok"] and not os.path.exists(os.path.join(R.PUB, "PAUSED")) and len(todo) <= BATCH
        for t in todo:
            calls[t] += 1
            R.dump(dict(tic=t, status="network" if t in never or calls[t] < late.get(t, 1) else "ok", started="retry", net_retried=True), p(t))
    R.run_units = units
    def svc():                                                       # down, up once, down, then up; one more outage later
        up["n"] += 1; up["ok"] = up["n"] not in (1, 2, 4, 8)
        return None if up["ok"] else "test outage"
    services_ok = svc; real, slept = time.sleep, []
    seen = []
    def nap(x):
        slept.append(x); seen.append(os.path.exists(os.path.join(R.PUB, "PAUSED")))
    time.sleep = nap
    alive = {"n": 3}
    def drv():
        alive["n"] -= os.path.exists(os.path.join(R.PUB, "STOPPED")); return [1] if alive["n"] > 0 else []
    driver = drv
    R.say("X: network re-run pass: 95 stars"); take_over("X")
    ok = [("driver stopped, STOPPED file gone", alive["n"] <= 0 and not os.path.exists(os.path.join(R.PUB, "STOPPED")))]
    retry("X"); time.sleep = real
    st = {t: R.record("X", t)["status"] for t in range(1, 201)}
    ok += [("finished stars never touched", not any(calls[t] for t in range(1, 101))),
           ("never more than 5 tries", max(calls.values()) == 5 and all(calls[t] == 5 for t in never | {111, 112})),
           ("a recovered star is not tried again", calls[110] == 2 and calls[150] == 1),
           ("left over: only 101-103 and 112", {t for t in st if st[t] != "ok"} == never | {112}),
           ("first try kept", all(json.load(open(p(t, ".first_network")))["started"] == "first" for t in range(101, 196))),
           ("held during outages with PAUSED on", ASK_S in slept and seen.count(True) >= 4),
           ("PAUSED gone, FINISHED written", not os.path.exists(os.path.join(R.PUB, "PAUSED")) and os.path.exists(os.path.join(R.PUB, "FINISHED_X"))),
           ("count of never recovered logged", "never recovered: 4" in open(os.path.join(R.PUB, "run.log")).read())]
    for n, v in ok:
        print("PASS" if v else "FAIL", n)
    shutil.rmtree(d); print("ALL OK" if all(v for _, v in ok) else "FAILED"); sys.exit(not all(v for _, v in ok))


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "--test":
        selftest()
    elif a == "probe":
        print(services_ok() or "services answer properly")
    elif a == "run":
        run(sys.argv[2])
