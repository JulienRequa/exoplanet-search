"""Driver for the sibling search on the 731 search-set stars (docs/design_sibling_search_run_2026-12-20.md, LOCKED
2026-12-21; docs/sibling_search_run.lock). The search itself is the locked scripts/sibling_search.py, unchanged.

    nohup caffeinate -i python scripts/sibling_search_run.py run b3b|frozen &   whole run (resumes where it stopped)
    python scripts/sibling_search_run.py report                                  progress and counts (no names)
    python scripts/sibling_search_run.py unit TIC                                one star (internal)

The classifier is fixed by the locked run order (design_sibling_B3b §5) and given once at the first start; a restart
with a different classifier is refused.

Per star (one child process, items written as whole JSON lines to private/sibling_search/stars/<TIC>.jsonl):
  search  noise tier (sibling_search.star_tier), then sibling_search.run with the tier's threshold (normal 13.2,
          strict 30.1; tier 3: the strict threshold, "low confidence" only, design §3 (a)); all TOIs masked; up to 3
          detections.
  vet:k   each detection k: scripts/sibling_vet_real.py (frozen v3 chain, every check on; B3b on top if in use);
          the §2 match check, the density-only tag, the §4 alias and harmonic checks, the §4/§5 category.
Time caps: SEARCH_LIMIT per search, ITEM_LIMIT (30 min) per vetting, UNIT_LIMIT (6 h) per star; one retry
(a vetting that timed out twice is recorded "not vetted: TIMEOUT"). Pauses when power or the SSD is gone, md5
guards (v3 freeze manifest, the 1c lock, this run's lock), Mac floor 9 GB. Nothing names a star outside private/.
"""
import os, sys, json, time, math, signal, shutil, hashlib, socket, subprocess, datetime as dt
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE, os.path.join(ROOT, "sims")]
PRIV = os.path.join(ROOT, "private/sibling_search")
PUB = os.path.join(ROOT, "results/sibling_search")
STARS = "data/sibling_search_set_2026-12-09.csv"
STARS_MD5 = "a1d66c22"
TOI = "data/toi_2026-11-26.csv"
THR = os.path.join(ROOT, "results/sibling_injtest/thresholds.json")
MANIFEST = os.path.join(ROOT, "results/v3_freeze/MANIFEST.md5")
LOCKS = [os.path.join(ROOT, "docs/sibling_injection_test_1c.lock"), os.path.join(ROOT, "docs/sibling_search_run.lock")]
TP_DIR = "/Volumes/Extreme SSD/ExoData/sibling_search_tp"
WORKERS, UNIT_LIMIT, ITEM_LIMIT, SEARCH_LIMIT = 3, 6 * 3600, 1800, 2 * 3600
MAC_FLOOR_GB = 9.0
LFP, PC, NFU = "likely false positive", "planet candidate", "needs follow-up"
NET_CAT = "not vetted (network)"
RETRY = os.environ.get("SIBLING_NET_RETRY") == "1"   # set by the driver for the end-of-run network re-run pass
HARMONICS = [6.85]                    # TESS orbit harmonics inside 0.5-10 d (design §4.5)
PY = sys.executable
TEST = bool(os.environ.get("SIBLING_TEST"))      # dev-star test: a dev star list, scratch folders
if TEST:
    import sibling_search as _S
    _S.LK_ROOTS.append(os.path.expanduser("~/exoplanet-data/v3_blind_devtest/mastDownload/TESS"))
    STARS = os.environ["SIBLING_TEST"]
    PRIV = PUB = os.environ["SIBLING_TEST_OUT"]
    TP_DIR = os.path.join(PUB, "tp")
    WORKERS = int(os.environ.get("SIBLING_TEST_WORKERS", "1"))
    _real = [os.path.realpath(x) for x in (os.path.join(ROOT, "private"), os.path.join(ROOT, "results"),
                                           os.path.expanduser("~/exoplanet-data"), "/Volumes/Extreme SSD")]
    _out = os.path.realpath(PUB)
    if any(_out == r or _out.startswith(r + os.sep) for r in _real):
        sys.exit(f"Refusing: test folder {PUB} is inside a real-run folder; use a scratch folder")


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def say(m):
    os.makedirs(PUB, exist_ok=True)
    line = f"{time.strftime('%Y-%m-%d %H:%M')} {m}"
    print(line, flush=True)
    open(os.path.join(PUB, "run.log"), "a").write(line + "\n")


def dump(obj, path, text=False, **kw):
    tmp = path + ".part"
    with open(tmp, "w") as fh:
        fh.write(obj) if text else json.dump(obj, fh, **kw)
        fh.flush(); os.fsync(fh.fileno())
    os.replace(tmp, path)


def load_json(p, default=None):
    return json.load(open(p)) if os.path.exists(p) else default


def power_ok():
    if TEST:
        return not os.path.exists(os.path.join(PUB, "FAKE_NO_POWER"))
    try:
        return "AC Power" in subprocess.run(["pmset", "-g", "ps"], capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return False


def drive_ok():
    if TEST:
        return not os.path.exists(os.path.join(PUB, "FAKE_NO_DRIVE"))
    return os.path.isdir("/Volumes/Extreme SSD/ExoData/lightkurve_cache")


def why_paused():
    r = []
    if not power_ok():
        r.append("power unplugged")
    if not drive_ok():
        r.append("SSD missing")
    return r


def repair(f):
    if not os.path.exists(f) or os.path.getsize(f) == 0:
        return
    with open(f, "rb+") as fh:
        b = fh.read()
        if not b.endswith(b"\n"):
            fh.truncate(b.rfind(b"\n") + 1)


def guards():
    bad = []
    for line in open(MANIFEST):
        h, f = line.split(maxsplit=1)
        f = f.strip()
        if f.endswith(".py") and (not os.path.exists(os.path.join(ROOT, f)) or md5(os.path.join(ROOT, f)) != h):
            bad.append(f)
    for lock in LOCKS:
        for line in open(lock):
            w = line.split()
            if len(w) >= 2 and len(w[1]) == 32 and os.path.exists(os.path.join(ROOT, w[0])):
                if md5(os.path.join(ROOT, w[0])) != w[1]:
                    bad.append(w[0])
    if not TEST and not md5(os.path.join(ROOT, STARS)).startswith(STARS_MD5):
        bad.append(STARS)
    if bad:
        sys.exit(f"Refusing: files differ from their freeze/lock md5: {bad[:6]}")


def stars():
    return [int(t) for t in pd.read_csv(os.path.join(ROOT, STARS))["TIC ID"]]


def items_done(tic):
    f = os.path.join(PRIV, "stars", f"{tic}.jsonl")
    done, started = {}, {}
    if os.path.exists(f):
        for line in open(f):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("status") == "started":
                started[r["item"]] = started.get(r["item"], 0) + 1
            elif r.get("status") == "paused":
                started[r["item"]] = started.get(r["item"], 0) - 1
            else:
                done[r["item"]] = r
    return done, started


def needs_net_retry(r):
    return r.get("category") == NET_CAT and not r.get("network_retry")


def star_finished(tic):
    done, _ = items_done(tic)
    if RETRY:
        return not any(needs_net_retry(r) for it, r in done.items() if it.startswith("vet:"))
    s = done.get("search")
    if s is None:
        return False
    if s.get("status") != "ok":
        return True
    return all(f"vet:{k}" in done for k in range(len(s["detections"])))


# ------------------------------------------------------------------------------------------------ classification
def alias_of(P, known):
    """§4.4: period within 1% of k/m × a known TOI period, k, m ≤ 4 → that TOI's index in `known`, else None."""
    for j, kn in enumerate(known):
        for k in range(1, 5):
            for m in range(1, 5):
                if abs(P / (kn["P"] * k / m) - 1) < 0.01:
                    return j
    return None


def harmonic(P):
    """§4.5: period within 2% of a TESS orbit harmonic inside 0.5-10 d."""
    return any(abs(P / h - 1) < 0.02 for h in HARMONICS)


NET_MARKS = ("Timeout", "timed out", "ConnectionError", "ConnectionPool", "Max retries", "RemoteDisconnected",
             "Connection reset", "Connection refused", "URLError", "Name or service not known",
             "nodename nor servname", "Temporary failure in name resolution")


def network_failed(vet):
    """Julien 2026-12-22: a vetting that failed only because a server did not answer (timeout / connection) is
    "not vetted (network)" and is re-run once at the end with the same frozen code. Our own time caps
    (status TIMEOUT from ITEM_LIMIT) are not network failures."""
    if vet.get("status") == "ok" and vet.get("v3_class") not in (None, "ERROR"):
        return False
    txt = " ".join(str(x) for x in (vet.get("error"), vet.get("why"), (vet.get("b3b") or {}).get("error")) if x)
    return any(m in txt for m in NET_MARKS)


def category(srch, det, vet, known, classifier):
    """§4 / §5. → (category, sibling_candidate, reported_class, alias_index)."""
    a = alias_of(det["P"], known)
    cls = (vet.get("b3b") or {}).get("b3b_class") if classifier == "b3b" else vet.get("v3_class")
    if cls is None:
        cls = vet.get("v3_class")
    if srch["tier"] not in ("normal", "strict"):
        return "low confidence (tier 3)", False, cls, a
    if a is not None:
        return "alias of a known TOI", False, cls, a
    if harmonic(det["P"]):
        return "TESS-orbit harmonic", False, cls, a
    if network_failed(vet):
        return NET_CAT, False, None, a
    if vet.get("status") != "ok" or vet.get("v3_class") in (None, "ERROR", "NOT_TESTABLE"):
        return "not vetted", False, None, a
    if not vet.get("matched"):
        return "not vetted: vetting fit locked onto another signal", False, None, a
    if cls == LFP:
        return "likely false positive", False, cls, a
    ok = det["snr"] >= srch["T"] and det.get("n_transits", 0) >= 3 and det.get("halves_ok", False)
    if cls == PC and ok:
        return "sibling candidate", True, cls, a
    if cls == NFU and ok:
        return "needs-follow-up-only", True, cls, a
    return "other: " + str(cls), False, cls, a


# ------------------------------------------------------------------------------------------------ per-star work
class _Alarm(Exception):
    pass


class _Pause(BaseException):
    pass


_st = dict(crit=False, pending=False)


def _alarm(*a):
    raise _Alarm()


def _term(*a):
    if _st["crit"]:
        _st["pending"] = True
    else:
        raise _Pause()


def unit(tic):
    import v3_frozen as F
    tic = int(tic)
    signal.signal(signal.SIGTERM, _term)
    signal.signal(signal.SIGALRM, _alarm)
    socket.setdefaulttimeout(F.NET_TIMEOUT_S)
    if not drive_ok():
        sys.exit(3)
    classifier = open(os.path.join(PRIV, "CLASSIFIER")).read().strip()
    toi = pd.read_csv(os.path.join(ROOT, TOI))
    os.makedirs(os.path.join(PRIV, "stars"), exist_ok=True)
    fpath = os.path.join(PRIV, "stars", f"{tic}.jsonl")
    repair(fpath)
    fout = open(fpath, "a")

    def put(r):
        _st["crit"] = True
        try:
            fout.write(json.dumps(r, default=float) + "\n"); fout.flush(); os.fsync(fout.fileno())
        finally:
            _st["crit"] = False
        if _st["pending"]:
            raise _Pause()

    try:
        _work(tic, toi, classifier, put)
    except _Pause:
        _st["crit"] = True
        signal.alarm(0)
        it = _st.get("cur")
        if it is not None:
            fout.write(json.dumps(dict(item=it, status="paused")) + "\n"); fout.flush(); os.fsync(fout.fileno())
        sys.exit(3 if not drive_ok() else 4)


def _work(tic, toi, classifier, put):
    import sibling_search as S
    done, started = items_done(tic)
    files = S.star_files(tic)
    known = S.known_from_toi(tic, toi)
    if TEST and os.environ.get("SIBLING_TEST_NOMASK"):   # dev test only: leave known TOIs unmasked to exercise vetting
        known = []
    raw = None
    if "search" not in done:
        if started.get("search", 0) >= 2:
            put(dict(item="search", status="TIMEOUT")); return
        _st["cur"] = "search"
        put(dict(item="search", status="started"))
        t1 = time.monotonic()
        signal.alarm(SEARCH_LIMIT)
        try:
            raw = S.load(files)
            secs = S.prepare(raw, known)
            tier, beta, M = S.star_tier(secs)
            thr = load_json(THR)
            T = thr[tier] if tier in thr else thr["strict"]          # tier 3: strict threshold (design §3 a)
            tm = {}
            o = S.run(raw, known, threshold=T, timing=tm)
            dets = []
            for d in o["detections"]:
                dets.append({k: (float(v) if isinstance(v, (float, np.floating)) else v)
                             for k, v in d.items() if isinstance(v, (int, float, np.integer, np.floating, str, bool))})
            r = dict(item="search", status="ok", tier=tier, beta_2h=float(beta), M=int(M), T=float(T),
                     S=float(o["S"]), t_mid=o["t_mid"], detections=dets, n_sectors=len(files),
                     known=[dict(P=k["P"], t0=k["t0"], T14=k["T14"]) for k in known])
        except _Alarm:
            r = dict(item="search", status="TIMEOUT")
        except Exception as e:
            if not drive_ok():
                raise _Pause()
            r = dict(item="search", status="ERROR", error=f"{type(e).__name__}: {e}"[:300])
        finally:
            signal.alarm(0)
        r["seconds"] = round(time.monotonic() - t1, 1)
        _st["cur"] = None
        put(r)
        done["search"] = r
    srch = done["search"]
    if srch.get("status") != "ok":
        return
    import sibling_vet_real as V
    out = os.path.join(PRIV, "vet_out")
    for k, det in enumerate(srch["detections"]):
        it = f"vet:{k}"
        first = None
        if it in done:
            if not (RETRY and needs_net_retry(done[it])):
                continue
            first = done[it]
            started[it] = 0
        elif RETRY:
            continue
        if started.get(it, 0) >= 2:
            put(dict(item=it, status="TIMEOUT", category="not vetted", sibling_candidate=False)); continue
        _st["cur"] = it
        put(dict(item=it, status="started"))
        t1 = time.monotonic()
        signal.alarm(ITEM_LIMIT)
        try:
            v = V.vet(tic, files, det, srch["t_mid"], out, TP_DIR, classifier == "b3b")
            v["status"] = "ok"
        except _Alarm:
            v = dict(status="TIMEOUT")
        except Exception as e:
            if not drive_ok():
                raise _Pause()
            v = dict(status="ERROR", error=f"{type(e).__name__}: {e}"[:300])
        finally:
            signal.alarm(0)
        cat, cand, cls, a = category(srch, det, v, srch["known"], classifier)
        r = dict(item=it, status=v.get("status"), det=det, vet=v, category=cat, sibling_candidate=cand,
                 reported_class=cls, classifier=classifier, alias_of_known=a,
                 density_only_tag=bool(v.get("density_only_tag")), seconds=round(time.monotonic() - t1, 1))
        if first is not None:
            r["network_retry"] = True
            r["first_try"] = dict(category=first.get("category"), error=(first.get("vet") or {}).get("error")
                                  or (first.get("vet") or {}).get("why"))
        _st["cur"] = None
        put(r)


# ------------------------------------------------------------------------------------------------ counts
def counts():
    c = dict(stars=0, searched=0, search_failed=0, by_tier={}, detections=0, categories={}, candidates=0,
             vet_errors=0, vet_timeouts=0, density_only_tags=0, unfinished=0,
             network_first_pass=0, network_retried=0, network_still_failed=0)
    for tic in stars():
        done, _ = items_done(tic)
        c["stars"] += 1
        s = done.get("search")
        if s is None:
            c["unfinished"] += 1; continue
        if s.get("status") != "ok":
            c["search_failed"] += 1; continue
        c["searched"] += 1
        c["by_tier"][s["tier"]] = c["by_tier"].get(s["tier"], 0) + 1
        for k in range(len(s["detections"])):
            c["detections"] += 1
            v = done.get(f"vet:{k}")
            if v is None:
                c["unfinished"] += 1; continue
            c["categories"][v["category"]] = c["categories"].get(v["category"], 0) + 1
            c["candidates"] += bool(v.get("sibling_candidate"))
            c["vet_errors"] += v.get("status") == "ERROR"
            c["vet_timeouts"] += v.get("status") == "TIMEOUT"
            c["density_only_tags"] += bool(v.get("density_only_tag"))
            first_net = v["category"] == NET_CAT or (v.get("first_try") or {}).get("category") == NET_CAT
            c["network_first_pass"] += first_net
            c["network_retried"] += bool(v.get("network_retry"))
            c["network_still_failed"] += v["category"] == NET_CAT and bool(v.get("network_retry"))
    n12 = sum(v for k, v in c["by_tier"].items() if k in ("normal", "strict"))
    c["expected_false_alarms_tier12"] = round(0.001 * n12, 2)
    return c


def write_summary():
    L = [f"# Sibling search on the search set — status {time.strftime('%Y-%m-%d %H:%M')} (counts only, no names)", ""]
    try:
        cl = open(os.path.join(PRIV, "CLASSIFIER")).read().strip() if os.path.exists(os.path.join(PRIV, "CLASSIFIER")) else "?"
        c = counts()
        L.append(f"- classifier: {cl}")
        L.append(f"- stars searched: {c['searched']}/{c['stars']} (search failed {c['search_failed']}); by tier: {c['by_tier']}")
        L.append(f"- detections: {c['detections']}; vetted categories: {c['categories']}")
        L.append(f"- sibling candidates (incl. needs-follow-up-only): {c['candidates']}; expected false alarms "
                 f"(0.1% per tier-1/2 star): {c['expected_false_alarms_tier12']}")
        L.append(f"- vetting errors {c['vet_errors']}, timeouts {c['vet_timeouts']}; density-only tags {c['density_only_tags']}; "
                 f"unfinished items {c['unfinished']}")
        L.append(f"- not vetted (network) on the first pass: {c['network_first_pass']}; re-run at the end: "
                 f"{c['network_retried']}; still failed after the re-run: {c['network_still_failed']}")
        dump(c, os.path.join(PUB, "counts.json"), indent=1)
    except Exception as e:
        L.append(f"- status unavailable: {type(e).__name__}")
    if os.path.exists(os.path.join(PUB, "STOPPED")):
        L.append("- **STOPPED**: " + open(os.path.join(PUB, "STOPPED")).read().strip())
    dump("\n".join(L) + "\n", os.path.join(PUB, "SUMMARY.md"), text=True)
    print("\n".join(L))


# ------------------------------------------------------------------------------------------------ driver
def free_gb(p):
    return shutil.disk_usage(p).free / 1e9


def pause_units(running):
    for tic, (p, _) in running.items():
        if p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
    t = time.monotonic()
    while any(p.poll() is None for p, _ in running.values()) and time.monotonic() - t < 120:
        time.sleep(1)
    for tic, (p, _) in running.items():
        if p.poll() is None:
            os.killpg(p.pid, signal.SIGKILL); p.wait()
            f = os.path.join(PRIV, "stars", f"{tic}.jsonl")
            repair(f)
            done, started = items_done(tic)
            with open(f, "a") as fh:
                for it in [it for it, n in started.items() if n > 0 and it not in done]:
                    fh.write(json.dumps(dict(item=it, status="paused")) + "\n")
            say("a unit did not pause in 120 s; stopped, its item marked paused")


def run_units(todo):
    say(f"{len(todo)} stars to do")
    running, attempts, n_done = {}, {}, 0
    todo = list(todo)
    while todo or running:
        if os.path.exists(os.path.join(PUB, "STOPPED")):
            pause_units(running); running.clear()
            say("STOPPED file found: units paused, run stops"); write_summary(); sys.exit(2)
        for tic, (p, t0) in list(running.items()):
            if p.poll() is not None:
                del running[tic]
                if p.returncode != 0:
                    repair(os.path.join(PRIV, "stars", f"{tic}.jsonl"))
                if p.returncode in (3, 4) and not star_finished(tic):
                    todo.insert(0, tic); continue
                if not star_finished(tic):
                    attempts[tic] = attempts.get(tic, 0) + 1
                    if attempts[tic] < 4:
                        todo.append(tic)
                    else:
                        say("a star stopped finishing after 4 attempts; left incomplete")
                else:
                    n_done += 1
                    if n_done % 10 == 0:
                        write_summary()
            elif time.monotonic() - t0 > UNIT_LIMIT:
                os.killpg(p.pid, signal.SIGKILL)
        why = why_paused()
        if why:
            pause_units(running)
            todo = list(running) + todo
            running.clear()
            say(f"paused ({', '.join(why)}); {len(todo)} stars left; no unit running, nothing reading the SSD: safe to eject")
            while why_paused():
                time.sleep(10)
            say("resumed")
            continue
        if free_gb(ROOT) < MAC_FLOOR_GB:
            say(f"Mac below {MAC_FLOOR_GB} GB free: stopping"); sys.exit(76)
        while todo and len(running) < WORKERS:
            tic = todo.pop(0)
            log = open(os.path.join(PRIV, "children.log"), "a")
            p = subprocess.Popen([PY, os.path.abspath(__file__), "unit", str(tic)], cwd=ROOT,
                                 start_new_session=True, stdout=log, stderr=subprocess.STDOUT)
            running[tic] = (p, time.monotonic())
        time.sleep(5)


def run(classifier):
    if classifier not in ("b3b", "frozen"):
        sys.exit("classifier must be b3b or frozen")
    guards()                                      # real-run guards also in the dev test (Julien 2026-12-21)
    os.makedirs(PRIV, exist_ok=True); os.makedirs(PUB, exist_ok=True)
    if os.path.exists(os.path.join(PUB, "STOPPED")):
        sys.exit("Refusing: the run was stopped (STOPPED file)")
    cf = os.path.join(PRIV, "CLASSIFIER")
    if os.path.exists(cf) and open(cf).read().strip() != classifier:
        sys.exit(f"Refusing: this run started with classifier {open(cf).read().strip()}")
    if not os.path.exists(cf):
        dump(classifier + "\n", cf, text=True)
        dump(classifier + "\n", os.path.join(PUB, "CLASSIFIER"), text=True)
    me = {f: md5(os.path.join(ROOT, f)) for f in ("scripts/sibling_search_run.py", "scripts/sibling_vet_real.py",
                                                  "scripts/sibling_search.py", "scripts/b3b_eb.py",
                                                  "scripts/sibling_class_b3b.py", "scripts/sibling_vet_1c.py")}
    open(os.path.join(PUB, "RUN_STARTED"), "a").write(f"{time.strftime('%Y-%m-%d %H:%M')} {classifier} {me}\n")
    if why_paused():
        say(f"waiting to start: {', '.join(why_paused())}")
    while why_paused():
        time.sleep(10)
    os.makedirs(TP_DIR, exist_ok=True)
    say(f"classifier {classifier}")
    run_units([t for t in stars() if not star_finished(t)])
    write_summary()
    global RETRY
    RETRY = True                                  # end-of-run pass: network failures re-run once, same frozen code
    os.environ["SIBLING_NET_RETRY"] = "1"         # children inherit it
    redo = [t for t in stars() if not star_finished(t)]
    say(f"network re-run pass: {len(redo)} stars with 'not vetted (network)' items")
    if redo:
        run_units(redo)
    RETRY = False
    os.environ.pop("SIBLING_NET_RETRY", None)
    write_summary()
    c = counts()
    dump(time.strftime("%Y-%m-%d %H:%M") + f" {c['searched']} stars searched, {c['detections']} detections, "
         f"{c['candidates']} sibling candidates\n", os.path.join(PUB, "FINISHED"), text=True)
    say("FINISHED. Counts only here; per-signal records in private/sibling_search/. Waiting for Julien.")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "unit":
        unit(sys.argv[2])
    elif cmd == "run":
        run(sys.argv[2])
    elif cmd == "report":
        write_summary()
