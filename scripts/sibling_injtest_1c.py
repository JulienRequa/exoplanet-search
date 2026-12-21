"""Driver for the sibling-search re-test, phase 1c: rule B3b (docs/design_sibling_B3b_2026-12-20.md §2, §4, LOCKED
2026-12-20; docs/sibling_injection_test_1c.lock). A copy of scripts/sibling_injtest_1b.py with only the locked phase-1c
changes: new seeds 3,000,000 + search_row × 100 + n, B3b vetting (scripts/sibling_vet_1c.py), the same 100 stars and
their phase-1b noise-tier records (copied read-only at start; noise only, no verdicts), new folders. The 1,212
phase-1b injection records are never read. The EB checks already ran (scripts/b3b_eb.py) before this starts.

    nohup caffeinate -i python scripts/sibling_injtest_1c.py run &   the whole re-test (resumes where it stopped)
    python scripts/sibling_injtest_1c.py report                       progress and rule results (counts only)
    python scripts/sibling_injtest_1c.py unit STAGE TIC               one star's work for one stage (internal)

The phase-1 driver (scripts/sibling_injtest.py) trimmed to what the re-test needs (design §3):
  tier     noise tier of each drawn star (real data, all TOIs masked; no search), in draw order per stratum until each
           stratum has its quota of non-tier-3 stars
  inject   per selected star: 60 injections (seed 3,000,000 + search_row × 100 + n), search with the locked phase-1
           thresholds (results/sibling_injtest/thresholds.json), recovery, frozen v3 vetting + B3b of found injections
           (scripts/sibling_vet_1c.py)  → rules B-S2, B-S3, B-H
Skipped (design §3): threshold and validation runs, tests M and L.
Blinding: only the detection that matches the injection is kept (recovered == "yes"); every other detection is dropped
without being written, logged or shown. No item stores anything about the star's real signals.
Same as phase 1: per-star results in private/sibling_injtest_1c/<stage>/<TIC>.jsonl (whole lines only), counts in
results/sibling_injtest_1c/, child process per star (UNIT_LIMIT, ITEM_LIMIT counting awake time), 3 workers, pause
at a checkpoint when power or the SSD is gone (or HOLD_AT is reached), md5 guards on frozen and locked files.
"""
import os, sys, json, time, math, signal, shutil, hashlib, subprocess, datetime as dt
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE, os.path.join(ROOT, "sims")]
PRIV = os.path.join(ROOT, "private/sibling_injtest_1c")
PUB = os.path.join(ROOT, "results/sibling_injtest_1c")
TIER_SRC = os.path.join(ROOT, "private/sibling_injtest_1b/tier")   # noise tiers only (design_sibling_B3b §4)
ORDER = "data/sibling_retest_1b_order_2026-12-19.csv"
TOI = "data/toi_2026-11-26.csv"
THR = os.path.join(ROOT, "results/sibling_injtest/thresholds.json")
LOCK = os.path.join(ROOT, "docs/sibling_injection_test_1c.lock")
MANIFEST = os.path.join(ROOT, "results/v3_freeze/MANIFEST.md5")
STAGES = ["tier", "inject"]
WORKERS, UNIT_LIMIT, ITEM_LIMIT = 3, 6 * 3600, 1800
MAC_FLOOR_GB = 9.0
N_INJ, SEED0, S2_MIN, S3_MAX, S3_BIN_MAX = 60, 3_000_000, 0.90, 0.10, 0.15
DEPTH_BINS = [150, 250, 400, 600, 1000, 1500, 2000, 3000]
LFP = "likely false positive"
PY = sys.executable
TMPROOT = os.path.expanduser("~/exoplanet-data/sibling_tmp_1c")
TEST = bool(os.environ.get("SIBLING_TEST"))      # dev-star test: a dev order file, scratch folders, tiny counts
if TEST:
    import sibling_search as _S
    _S.LK_ROOTS.append(os.path.expanduser("~/exoplanet-data/v3_blind_devtest/mastDownload/TESS"))
    ORDER = os.environ["SIBLING_TEST"]
    PRIV = PUB = os.environ["SIBLING_TEST_OUT"]
    N_INJ = int(os.environ.get("SIBLING_TEST_NINJ", "3"))
    TMPROOT = os.path.join(PUB, "tmp")
    _real = [os.path.realpath(x) for x in (os.path.join(ROOT, "private"), os.path.join(ROOT, "results"),
                                           os.path.expanduser("~/exoplanet-data"))]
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


def hold_at():
    try:
        return dt.datetime.strptime(open(os.path.join(PRIV, "HOLD_AT")).read().strip(), "%Y-%m-%d %H:%M")
    except (OSError, ValueError):
        return None


def why_paused():
    r = []
    if not power_ok():
        r.append("power unplugged")
    if not drive_ok():
        r.append("SSD missing")
    h = hold_at()
    if h and dt.datetime.now() >= h:
        r.append(f"travel hold from {h:%Y-%m-%d %H:%M} (remove HOLD_AT to resume)")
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
    for line in open(LOCK):
        w = line.split()
        if len(w) >= 2 and len(w[1]) == 32 and os.path.exists(os.path.join(ROOT, w[0])):
            if md5(os.path.join(ROOT, w[0])) != w[1]:
                bad.append(w[0])
    if bad:
        sys.exit(f"Refusing: files differ from their freeze/lock md5: {bad[:6]}")


def order():
    return pd.read_csv(os.path.join(ROOT, ORDER))


def items_done(stage, tic):
    f = os.path.join(PRIV, stage, f"{tic}.jsonl")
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


# ------------------------------------------------------------------------------------------------ per-star work
class _Alarm(Exception):
    pass


class _Pause(BaseException):
    pass


_st = dict(crit=False, pending=False, m1=None)


def _alarm(*a):
    m1 = _st["m1"]
    if m1 is not None:
        left = ITEM_LIMIT - (time.monotonic() - m1)
        if left > 1:
            signal.alarm(int(math.ceil(left)))
            return
    raise _Alarm()


def _term(*a):
    if _st["crit"]:
        _st["pending"] = True
    else:
        raise _Pause()


def _files_under(d):
    return {os.path.join(a, f) for a, _, fs in os.walk(d) for f in fs} if os.path.isdir(d) else set()


def star_setup(tic, toi):
    import sibling_search as S
    files = S.star_files(tic)
    raw = S.load(files)
    kn = S.known_from_toi(tic, toi)
    row = toi[toi["TIC ID"] == tic].iloc[0]
    star = dict(R=row["Stellar Radius (R_Sun)"], M=row["Stellar Mass (M_Sun)"], Teff=row["Stellar Eff Temp (K)"],
                logg=row["Stellar log(g) (cm/s^2)"])
    return files, raw, kn, star


def box_expect(t, sig, P, t0, T14, depth_fn):
    ph = (t - t0 + 0.5 * P) % P - 0.5 * P
    inn = np.abs(ph) < T14 / 2
    if inn.sum() < 3:
        return 0.0, 0
    d = float(np.mean(depth_fn(t[inn])))
    _, c = np.unique(np.round((t[inn] - t0) / P), return_counts=True)
    return d / (sig / np.sqrt(inn.sum())), int((c >= 3).sum())


def unit(stage, tic):
    tic = int(tic)
    signal.signal(signal.SIGTERM, _term)
    if not drive_ok():
        sys.exit(3)
    toi = pd.read_csv(os.path.join(ROOT, TOI))
    od = order()
    row = int(od.loc[od["TIC ID"] == tic, "search_row"].iloc[0])
    os.makedirs(os.path.join(PRIV, stage), exist_ok=True)
    fpath = os.path.join(PRIV, stage, f"{tic}.jsonl")
    repair(fpath)
    fout = open(fpath, "a")
    done, started = items_done(stage, tic)
    snap = os.path.join(PRIV, "vet_snap")
    tmp = os.path.join(TMPROOT, str(os.getpid()))
    signal.signal(signal.SIGALRM, _alarm)

    def put(r):
        _st["crit"] = True
        try:
            fout.write(json.dumps(r, default=float) + "\n"); fout.flush(); os.fsync(fout.fileno())
        finally:
            _st["crit"] = False
        if _st["pending"]:
            raise _Pause()

    try:
        files, raw, kn, star = star_setup(tic, toi)
        _items_loop(stage, tic, row, files, raw, kn, star, done, started, put, snap, tmp)
    except _Pause:
        _st["crit"] = True
        signal.alarm(0)
        it = _st.get("cur")
        if it is not None:
            fout.write(json.dumps(dict(item=it, status="paused")) + "\n"); fout.flush(); os.fsync(fout.fileno())
        shutil.rmtree(tmp, ignore_errors=True)
        for f in _files_under(snap) - _st.get("snap_before", set()):
            try:
                os.remove(f)
            except OSError:
                pass
        sys.exit(3 if not drive_ok() else 4)


def _items_loop(stage, tic, row, files, raw, kn, star, done, started, put, snap, tmp):
    import sibling_search as S
    import pipeline as pl
    items = ["tier"] if stage == "tier" else [f"i{j}" for j in range(N_INJ)]
    todo = [i for i in items if i not in done]
    secs_real = None
    for it in todo:
        if started.get(it, 0) >= 2:
            put(dict(item=it, status="TIMEOUT")); continue
        _st["snap_before"] = _files_under(snap)
        _st["cur"] = it
        put(dict(item=it, status="started"))
        t1 = time.monotonic()
        _st["m1"] = t1
        signal.alarm(ITEM_LIMIT)
        try:
            if stage == "tier":
                secs = S.prepare(raw, kn)
                tier, beta, M = S.star_tier(secs)
                t, f, _, _ = S.stitch(secs)
                r = dict(tier=tier, beta=beta, M=M, sigma_out=float(np.std(f)), n_sectors=len(secs),
                         span=float(t.max() - t.min()))
            else:
                thr = load_json(THR)
                T = thr[tiers()[str(tic)]["tier"]]
                if secs_real is None:
                    secs_real = S.prepare(raw, kn)
                    tr_, fr_, _, _ = S.stitch(secs_real)
                    sig = float(np.std(fr_))
                j = int(it[1:])
                rng = np.random.default_rng(SEED0 + row * 100 + j)
                inj = S.draw_injection(rng, star, raw[0]["t"][0])
                model = lambda x: 1 - pl.transit_model(x, inj["t0"], inj["P"], inj["k"], inj["aRs"], inj["b"],
                                                       inj["u1"], inj["u2"])
                snr_e, ntr = box_expect(tr_, sig, inj["P"], inj["t0"], inj["T14"], model)
                o = S.run(raw, kn, threshold=T, inject=inj)
                rec = S.recovered(inj, o["detections"], o["t_mid"])
                r = dict(inj=inj, snr_exp=snr_e, n_transits=ntr, recovered=rec, T=T,
                         depth_bin=int(np.searchsorted(DEPTH_BINS, inj["depth_target"] * 1e6, side="right") - 1))
                if rec == "yes":                 # blinding: only the detection that matches the injection is kept
                    d = matched(inj, o["detections"], o["t_mid"])
                    r["det"] = {k: d[k] for k in ("P", "t0", "D", "depth", "snr")}
                    import sibling_vet_1c as SV
                    try:
                        r["vet"] = SV.vet(tic, files, inj, d, snap, tmp)
                    except _Alarm:
                        raise
                    except Exception as e:
                        if not drive_ok():
                            raise _Pause()
                        r["vet"] = dict(v3_class="ERROR", why=f"{type(e).__name__}: {e}"[:200])
                del o
            r.update(item=it, status="ok", seconds=round(time.monotonic() - t1, 1))
        except _Alarm:
            r = dict(item=it, status="TIMEOUT", seconds=round(time.monotonic() - t1, 1))
        except Exception as e:
            if not drive_ok():
                raise _Pause()
            r = dict(item=it, status="ERROR", error=f"{type(e).__name__}: {e}"[:300],
                     seconds=round(time.monotonic() - t1, 1))
        finally:
            signal.alarm(0)
            _st["m1"] = None
        _st["crit"] = True
        _st["cur"] = None
        _st["crit"] = False
        put(r)


def matched(inj, dets, t_mid):
    """The detection sibling_search.recovered accepted as 'yes' (P within 1%, mid-transit within T14/2)."""
    n = np.round((t_mid - inj["t0"]) / inj["P"])
    tc = inj["t0"] + n * inj["P"]
    for d in dets:
        if abs(d["P"] / inj["P"] - 1) < 0.01:
            nd = np.round((tc - d["t0"]) / d["P"])
            if abs(d["t0"] + nd * d["P"] - tc) <= inj["T14"] / 2:
                return d
    raise ValueError("no matching detection")


# ------------------------------------------------------------------------------------------------ selection
def tiers():
    out = {}
    for tic in order()["TIC ID"]:
        done, _ = items_done("tier", int(tic))
        r = done.get("tier")
        if r and r.get("status") == "ok":
            out[str(int(tic))] = r
    return out


def selection():
    """→ (selected TICs, TICs whose tier is still needed). Per stratum, rank order, first `quota` non-tier-3 stars;
    a star whose tier stage failed is skipped like a tier-3 star (reported)."""
    od = order().sort_values(["sec_bin", "host_type", "rank"])
    tj = tiers()
    sel, need = [], []
    for (_, _), g in od.groupby(["sec_bin", "host_type"]):
        q, got, pending = int(g["quota"].iloc[0]), 0, 0
        for tic in g["TIC ID"].astype(int):
            if got + pending >= q:
                break
            if str(tic) in tj:
                if tj[str(tic)]["tier"] in ("normal", "strict"):
                    sel.append(tic); got += 1
            elif tier_failed(tic):
                continue
            else:
                need.append(tic); pending += 1
    return sel, need


def tier_failed(tic):
    done, _ = items_done("tier", tic)
    r = done.get("tier")
    return r is not None and r.get("status") != "ok"


def unit_finished(stage, tic):
    done, _ = items_done(stage, tic)
    return ("tier" in done) if stage == "tier" else len(done) >= N_INJ


# ------------------------------------------------------------------------------------------------ rules
def collect():
    out = []
    sel, _ = selection()
    for tic in sel:
        done, _ = items_done("inject", tic)
        for it, r in done.items():
            r = dict(r); r["tic"] = tic
            out.append(r)
    return out


def rules_final():
    rs = collect()
    failed = sum(r.get("status") != "ok" for r in rs)
    inj = [r for r in rs if r.get("status") == "ok"]
    strong = [r for r in inj if r["snr_exp"] >= 1.5 * r["T"] and r["n_transits"] >= 3]
    s2 = float(np.mean([r["recovered"] == "yes" for r in strong])) if strong else float("nan")
    found = [r for r in inj if r["recovered"] == "yes"]

    def s3(get):
        cl = [get(r) for r in found]
        ok = [(c == LFP, r["depth_bin"]) for c, r in zip(cl, found) if c not in (None, "ERROR")]
        v = float(np.mean([a for a, _ in ok])) if ok else float("nan")
        bins = {}
        for a, b in ok:
            bins.setdefault(b, []).append(a)
        bb = {f"{DEPTH_BINS[b]}-{DEPTH_BINS[b + 1]}": (float(np.mean(x)), len(x)) for b, x in sorted(bins.items())}
        bins_ok = all(f <= S3_BIN_MAX for k, (f, n) in bb.items() if int(k.split("-")[1]) <= 2000)
        return dict(value=v, n=len(ok), bins=bb, errors=sum(c == "ERROR" or c is None for c in cl),
                    PASS=bool(bool(ok) and v <= S3_MAX and bins_ok))
    frozen = s3(lambda r: r.get("vet", {}).get("v3_class"))
    b3 = s3(lambda r: (r.get("vet", {}).get("b3") or {}).get("b3_class") if r.get("vet", {}).get("v3_class") not in (None, "ERROR") else "ERROR")
    moved1 = sum(1 for r in found if (r.get("vet", {}).get("b3") or {}).get("b3_stage1_aside")
                 and r["vet"]["b3"]["b3_class"] != LFP)
    moved2 = sum(1 for r in found if (r.get("vet", {}).get("b3") or {}).get("b3_sqrtT") is not None
                 and r["vet"]["b3"]["b3_class"] != LFP)
    s2r = dict(value=s2, n=len(strong), PASS=bool(bool(strong) and s2 >= S2_MIN))
    bh = dict(frozen_S3=frozen, blocks=bool(frozen["PASS"]))
    return dict(B_S2=s2r, B_S3=b3, B_H=bh, moved_stage1=moved1, moved_stage2=moved2, injections=len(inj),
                found=len(found), alias=sum(r["recovered"] == "alias" for r in inj), failed_items=failed,
                stars=len(set(r["tic"] for r in rs)))


def copy_tiers():
    """Phase-1b noise-tier records (noise only, design_sibling_B3b §4) → this run's tier folder, once, read-only source.
    A star with no phase-1b tier record is measured here as in phase 1b."""
    if TEST:
        return
    os.makedirs(os.path.join(PRIV, "tier"), exist_ok=True)
    n = 0
    for tic in order()["TIC ID"].astype(int):
        src, dst = os.path.join(TIER_SRC, f"{tic}.jsonl"), os.path.join(PRIV, "tier", f"{tic}.jsonl")
        if os.path.exists(src) and not os.path.exists(dst):
            shutil.copyfile(src, dst); n += 1
    say(f"copied {n} phase-1b noise-tier records (noise only)")


# ------------------------------------------------------------------------------------------------ driver
def free_gb(p):
    return shutil.disk_usage(p).free / 1e9


def run_units(stage, todo):
    say(f"stage {stage}: {len(todo)} stars to do")
    running, attempts = {}, {}
    todo = list(todo)
    while todo or running:
        if os.path.exists(os.path.join(PUB, "STOPPED")):
            pause_units(stage, running); running.clear()
            say("STOPPED file found: units paused, re-test stops")
            write_summary(); sys.exit(2)
        for tic, (p, t0) in list(running.items()):
            if p.poll() is not None:
                del running[tic]
                if p.returncode != 0:
                    repair(os.path.join(PRIV, stage, f"{tic}.jsonl"))
                if p.returncode in (3, 4) and not unit_finished(stage, tic):
                    todo.insert(0, tic); continue
                if not unit_finished(stage, tic):
                    attempts[tic] = attempts.get(tic, 0) + 1
                    if attempts[tic] < 4:
                        todo.append(tic)
                    else:
                        say(f"stage {stage}: a star stopped finishing after 4 attempts; left incomplete")
            elif time.monotonic() - t0 > UNIT_LIMIT:
                os.killpg(p.pid, signal.SIGKILL)
        why = why_paused()
        if why:
            pause_units(stage, running)
            todo = list(running) + todo
            running.clear()
            say(f"stage {stage}: paused ({', '.join(why)}); {len(todo)} stars left; no unit running, "
                f"nothing reading the SSD: safe to eject")
            while why_paused():
                time.sleep(10)
            say(f"stage {stage}: resumed")
            continue
        if free_gb(ROOT) < MAC_FLOOR_GB:
            say(f"Mac below {MAC_FLOOR_GB} GB free: stopping"); sys.exit(76)
        while todo and len(running) < WORKERS:
            tic = todo.pop(0)
            log = open(os.path.join(PRIV, "children.log"), "a")
            p = subprocess.Popen([PY, os.path.abspath(__file__), "unit", stage, str(tic)], cwd=ROOT,
                                 start_new_session=True, stdout=log, stderr=subprocess.STDOUT)
            running[tic] = (p, time.monotonic())
        time.sleep(5)


def pause_units(stage, running):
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
            f = os.path.join(PRIV, stage, f"{tic}.jsonl")
            repair(f)
            done, started = items_done(stage, tic)
            with open(f, "a") as fh:
                for it in [it for it, n in started.items() if n > 0 and it not in done]:
                    fh.write(json.dumps(dict(item=it, status="paused")) + "\n")
            say(f"stage {stage}: a unit did not pause in 120 s; stopped, its item marked paused")
            shutil.rmtree(os.path.join(TMPROOT, str(p.pid)), ignore_errors=True)


def stop(msg):
    dump(f"{time.strftime('%Y-%m-%d %H:%M')} {msg}\n", os.path.join(PUB, "STOPPED"), text=True)
    say("STOPPED: " + msg)
    write_summary()
    sys.exit(2)


def run():
    if not TEST:
        guards()
    os.makedirs(PRIV, exist_ok=True); os.makedirs(PUB, exist_ok=True)
    if os.path.exists(os.path.join(PUB, "STOPPED")):
        sys.exit("Refusing: the re-test was stopped (results/sibling_injtest_1c/STOPPED)")
    me = {f: md5(os.path.join(ROOT, f)) for f in ("scripts/sibling_injtest_1c.py", "scripts/sibling_vet_1c.py",
                                                  "scripts/sibling_class_b3b.py", "scripts/b3b_eb.py", "scripts/sibling_vet.py",
                                                  "scripts/sibling_search.py")}
    open(os.path.join(PUB, "RUN_STARTED"), "a").write(f"{time.strftime('%Y-%m-%d %H:%M')} {me}\n")
    for d in (os.listdir(TMPROOT) if os.path.isdir(TMPROOT) else []):
        try:
            os.kill(int(d), 0)
        except (ValueError, ProcessLookupError):
            shutil.rmtree(os.path.join(TMPROOT, d), ignore_errors=True)
        except PermissionError:
            pass
    if why_paused():
        say(f"waiting to start: {', '.join(why_paused())}")
    while why_paused():
        time.sleep(10)
    copy_tiers()
    while True:                                   # tiers in draw order until every stratum has its quota
        sel, need = selection()
        need = [t for t in need if not unit_finished("tier", t)]
        if not need:
            break
        run_units("tier", need)
    sel, _ = selection()
    od = order()
    say(f"selected {len(sel)} stars (quota {int(od.groupby(['sec_bin', 'host_type'])['quota'].first().sum())}); "
        f"tier-3 or failed skipped: {sum(1 for t in tiers().values() if t['tier'] not in ('normal', 'strict')) + sum(tier_failed(int(t)) for t in od['TIC ID'])}")
    dump(dict(selected=len(sel)), os.path.join(PUB, "selection.json"), indent=1)
    dump("\n".join(str(t) for t in sel) + "\n", os.path.join(PRIV, "selected.txt"), text=True)
    write_summary()
    run_units("inject", [t for t in sel if not unit_finished("inject", t)])
    res = rules_final()
    dump(res, os.path.join(PUB, "rules_final.json"), indent=1, default=float)
    say(f"final rules: B-S2 {res['B_S2']['PASS']}, B-S3 {res['B_S3']['PASS']}, B-H blocks {res['B_H']['blocks']}")
    write_summary()
    if not (res["B_S2"]["PASS"] and res["B_S3"]["PASS"]) or res["B_H"]["blocks"]:
        stop("a re-test rule failed or B-H blocks: " + json.dumps({k: res[k].get("PASS", res[k].get("blocks"))
                                                                  for k in ("B_S2", "B_S3", "B_H")}))
    dump(time.strftime("%Y-%m-%d %H:%M") + " B-S2, B-S3 passed and B-H does not block\n",
         os.path.join(PUB, "FINISHED"), text=True)
    say("FINISHED. The search set is NOT searched until Julien says so.")


def write_summary():
    L = [f"# Sibling re-test phase 1c (B3b) — status {time.strftime('%Y-%m-%d %H:%M')} (counts only)", ""]
    try:
        sel, need = selection()
        tdone = sum(unit_finished("tier", int(t)) for t in order()["TIC ID"])
        L.append(f"- tier: {tdone} stars measured; selected {len(sel)}; still needed {len(need)}")
        n_items = sum(len(items_done("inject", t)[0]) for t in sel)
        L.append(f"- inject: {sum(unit_finished('inject', t) for t in sel)}/{len(sel)} stars finished; "
                 f"{n_items}/{len(sel) * N_INJ} injections done")
    except Exception as e:
        L.append(f"- status unavailable: {type(e).__name__}")
    for f in ("rules_final.json", "eb_rules.json"):
        v = load_json(os.path.join(PUB, f))
        if v:
            L.append(f"- {f}: {json.dumps(v, default=float)}")
    if os.path.exists(os.path.join(PUB, "STOPPED")):
        L.append("- **STOPPED**: " + open(os.path.join(PUB, "STOPPED")).read().strip())
    dump("\n".join(L) + "\n", os.path.join(PUB, "SUMMARY.md"), text=True)
    print("\n".join(L))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "unit":
        unit(sys.argv[2], sys.argv[3])
    elif cmd == "run":
        run()
    elif cmd == "report":
        write_summary()
