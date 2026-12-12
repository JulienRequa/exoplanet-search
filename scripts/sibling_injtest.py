"""Driver for the sibling-search injection test, phase 1 (docs/design_sibling_injection_test.md, locked;
docs/sibling_injection_test.lock). Julien 2026-12-09: "start the full injection test in normal hours (weeknights
6 pm–7 am, weekends any time). Report each morning. If any pass rule fails, stop and tell me; the search doesn't run."

    nohup caffeinate -i python scripts/sibling_injtest.py run &      the whole test (resumes where it stopped)
    python scripts/sibling_injtest.py report                          progress and rule results (counts only)
    python scripts/sibling_injtest.py unit STAGE TIC                  one star's work for one stage (internal)

Stages, in order (each needs the previous one finished for every star):
  tier     each calibration star's noise tier (real data, all TOIs masked), σ_out, sectors
  plan     runs per star per tier: threshold runs max(21, ⌈2000/n⌉), validation max(20, ⌈2500/n⌉) (n = stars in the
           tier); tier-3 stars get no threshold, so no noise runs, injections or tests (counted, reported)
  thr      threshold runs: item 0 inverted, items 1.. scrambled (seed = item) → S*
           → rule T: per tier, the lowest SNR (rounded up to 0.1) with ≤ 0.1% of runs at S* ≥ it
  val      validation runs: scrambled, seeds 101.. → S*  → rule S1: false-alarm rate ≤ 0.2% per tier, else STOP
  inject   per star: test L (real data, all TOIs masked), test M (multi-planet hosts: only the deepest TOI masked),
           60 injections (seed = star index × 1000 + j); found injections vetted with the frozen v3 light-curve checks
           (scripts/sibling_vet.py)  → rules S2, S3, M, L; any FAIL → STOP
Results per star go to private/sibling_injtest/<stage>/<TIC>.jsonl (one line per item, saved as it finishes);
counts and rule results to results/sibling_injtest/. Each stage/star runs in a child process (unit time limit
UNIT_LIMIT s; each item ITEM_LIMIT s); a killed unit resumes from its saved items; an item that was started twice
without finishing is recorded as TIMEOUT. 3 workers (2 until 2026-12-12). Light curves are read from ExoData (read only); if the drive is
missing, the driver waits. Weekdays it stops at 07:00 (running units are stopped and resume at 18:00).
Refuses to start if frozen v3 code ≠ results/v3_freeze/MANIFEST.md5 or a locked file ≠ its md5 in the lock.
"""
import os, sys, json, time, math, signal, hashlib, subprocess, datetime as dt
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE, os.path.join(ROOT, "sims")]
PRIV = os.path.join(ROOT, "private/sibling_injtest")
PUB = os.path.join(ROOT, "results/sibling_injtest")
CAL = "data/sibling_calibration_2026-12-09.csv"
TOI = "data/toi_2026-11-26.csv"
LOCK = os.path.join(ROOT, "docs/sibling_injection_test.lock")
MANIFEST = os.path.join(ROOT, "results/v3_freeze/MANIFEST.md5")
STAGES = ["tier", "thr", "val", "inject"]
WORKERS, UNIT_LIMIT, ITEM_LIMIT = 3, 6 * 3600, 1800
MAC_FLOOR_GB = 9.0
FA_TARGET, S1_MAX = 0.001, 0.002
MIN_THR, MIN_VAL, BASE_THR, BASE_VAL = 2000, 2500, 21, 20
N_INJ, S2_MIN, S3_MAX, S3_BIN_MAX, M_MIN, L_MAX = 60, 0.90, 0.10, 0.15, 0.80, 0.01
DEPTH_BINS = [150, 250, 400, 600, 1000, 1500, 2000, 3000]
PY = sys.executable
TEST = bool(os.environ.get("SIBLING_TEST"))      # dev-star test: dev list, scratch folders, tiny counts, any hour
if TEST:
    import sibling_search as _S
    _S.LK_ROOTS.append(os.path.expanduser("~/exoplanet-data/v3_blind_devtest/mastDownload/TESS"))
    CAL = os.environ["SIBLING_TEST"]
    PRIV = PUB = os.environ["SIBLING_TEST_OUT"]
    MIN_THR, MIN_VAL, BASE_THR, BASE_VAL, N_INJ = 6, 6, 3, 3, 3


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def say(m):
    os.makedirs(PUB, exist_ok=True)
    line = f"{time.strftime('%Y-%m-%d %H:%M')} {m}"
    print(line, flush=True)
    open(os.path.join(PUB, "run.log"), "a").write(line + "\n")


def in_window(t=None):
    if TEST:
        return True
    t = t or dt.datetime.now()
    # one-day exceptions Julien grants in chat: a line "YYYY-MM-DD" in private/sibling_injtest/EXTRA_DAYS
    # makes that whole calendar day run hours (until the normal 07:00 stop does not apply that day).
    try:
        extra = {l.strip() for l in open(os.path.join(ROOT, "private/sibling_injtest/EXTRA_DAYS")) if l.strip()}
    except OSError:
        extra = set()
    if t.strftime("%Y-%m-%d") in extra:
        return True
    return t.weekday() >= 5 or t.hour >= 18 or t.hour < 7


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


def cal_list():
    return pd.read_csv(os.path.join(ROOT, CAL))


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
            else:
                done[r["item"]] = r
    return done, started


def load_json(p, default=None):
    return json.load(open(p)) if os.path.exists(p) else default


# ------------------------------------------------------------------------------------------------ per-star work
class _Alarm(Exception):
    pass


def _alarm(*a):
    raise _Alarm()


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
    """Expected SNR (same formula as the search) and transits with data for a signal on the cleaned real data."""
    ph = (t - t0 + 0.5 * P) % P - 0.5 * P
    inn = np.abs(ph) < T14 / 2
    if inn.sum() < 3:
        return 0.0, 0
    d = float(np.mean(depth_fn(t[inn])))
    _, c = np.unique(np.round((t[inn] - t0) / P), return_counts=True)
    return d / (sig / np.sqrt(inn.sum())), int((c >= 3).sum())


def unit(stage, tic):
    import sibling_search as S
    import pipeline as pl
    tic = int(tic)
    if not drive_ok():
        sys.exit(3)                  # nothing written; the driver retries when the drive is back
    toi = pd.read_csv(os.path.join(ROOT, TOI))
    cal = cal_list()
    idx = int(cal.index[cal["TIC ID"] == tic][0])
    os.makedirs(os.path.join(PRIV, stage), exist_ok=True)
    fout = open(os.path.join(PRIV, stage, f"{tic}.jsonl"), "a")
    done, started = items_done(stage, tic)
    files, raw, kn, star = star_setup(tic, toi)
    signal.signal(signal.SIGALRM, _alarm)

    def put(r):
        fout.write(json.dumps(r, default=float) + "\n"); fout.flush()

    def items():
        if stage == "tier":
            return ["tier"]
        plan = load_json(os.path.join(PUB, "plan.json"))
        tier = load_json(os.path.join(PRIV, "tier", "tiers.json"))[str(tic)]["tier"]
        if stage == "thr":
            return list(range(plan["thr_runs"][tier]))
        if stage == "val":
            return list(range(101, 101 + plan["val_runs"][tier]))
        multi = bool(cal.loc[idx, "multi"])
        return ["L"] + (["M"] if multi else []) + [f"i{j}" for j in range(N_INJ)]

    todo = [i for i in items() if i not in done]
    secs_real = None
    for it in todo:
        if started.get(it, 0) >= 2:
            put(dict(item=it, status="TIMEOUT")); continue
        put(dict(item=it, status="started"))
        t1 = time.time()
        signal.alarm(ITEM_LIMIT)
        try:
            if stage == "tier":
                secs = S.prepare(raw, kn)
                tier, beta, M = S.star_tier(secs)
                t, f, _, _ = S.stitch(secs)
                r = dict(tier=tier, beta=beta, M=M, sigma_out=float(np.std(f)), n_sectors=len(secs),
                         span=float(t.max() - t.min()))
            elif stage in ("thr", "val"):
                tr = "invert" if (stage == "thr" and it == 0) else "scramble"
                o = S.run(raw, kn, transform=tr, seed=None if tr == "invert" else int(it))
                r = dict(transform=tr, S=o["S"])
            else:
                thr = load_json(os.path.join(PUB, "thresholds.json"))
                tinfo = load_json(os.path.join(PRIV, "tier", "tiers.json"))[str(tic)]
                T = thr[tinfo["tier"]]
                if secs_real is None:
                    secs_real = S.prepare(raw, kn)
                    tr_, fr_, _, _ = S.stitch(secs_real)
                    sig = float(np.std(fr_))
                if it == "L":
                    o = S.run(raw, kn, threshold=T)
                    hit = any(abs(d["P"] / (m * k["P"]) - 1) < 0.01 for d in o["detections"] for k in kn for m in (1, 2, 0.5))
                    r = dict(test="L", leak=bool(hit), detections=o["detections"])
                elif it == "M":
                    rows = toi[toi["TIC ID"] == tic]
                    deep = rows.loc[rows["Depth (ppm)"].fillna(-1).idxmax()]
                    km = [k for k in kn if abs(k["P"] - deep["Period (days)"]) < 1e-6]
                    others = rows[(rows.index != deep.name) & rows["TFOPWG Disposition"].isin(["CP", "KP", "PC"])]
                    o = S.run(raw, km, threshold=T)
                    secs_m = S.prepare(raw, km)
                    tm_, fm_, _, _ = S.stitch(secs_m)
                    sig_m = float(np.std(fm_))
                    res = []
                    for _, ot in others.iterrows():
                        P, t0 = float(ot["Period (days)"]), float(ot["Epoch (BJD)"]) - 2457000.0
                        T14 = float(ot["Duration (hours)"]) / 24 if np.isfinite(ot["Duration (hours)"]) else 0.1
                        dep = float(ot["Depth (ppm)"]) * 1e-6 if np.isfinite(ot["Depth (ppm)"]) else 0.0
                        snr_e, ntr = box_expect(tm_, sig_m, P, t0, T14, lambda x: np.full(x.size, dep))
                        found = any(abs(d["P"] / P - 1) < 0.01 for d in o["detections"])
                        res.append(dict(P=P, in_range=bool(S.PMIN <= P <= S.PMAX), snr_exp=snr_e, n_transits=ntr,
                                        found=bool(found)))
                    r = dict(test="M", others=res, detections=o["detections"])
                else:
                    j = int(it[1:])
                    rng = np.random.default_rng(idx * 1000 + j)
                    inj = S.draw_injection(rng, star, raw[0]["t"][0])
                    model = lambda x: 1 - pl.transit_model(x, inj["t0"], inj["P"], inj["k"], inj["aRs"], inj["b"],
                                                           inj["u1"], inj["u2"])
                    snr_e, ntr = box_expect(tr_, sig, inj["P"], inj["t0"], inj["T14"], model)
                    o = S.run(raw, kn, threshold=T, inject=inj)
                    rec = S.recovered(inj, o["detections"], o["t_mid"])
                    r = dict(inj=inj, snr_exp=snr_e, n_transits=ntr, recovered=rec, detections=o["detections"],
                             depth_bin=int(np.searchsorted(DEPTH_BINS, inj["depth_target"] * 1e6, side="right") - 1))
                    if rec == "yes":
                        import sibling_vet as SV
                        d = [d for d in o["detections"] if abs(d["P"] / inj["P"] - 1) < 0.01][0]
                        tmp = os.path.expanduser(f"~/exoplanet-data/sibling_tmp/{os.getpid()}")
                        try:
                            r["vet"] = SV.vet(tic, files, inj, d, os.path.join(PRIV, "vet_snap"), tmp)
                        except _Alarm:
                            raise
                        except Exception as e:
                            r["vet"] = dict(v3_class="ERROR", why=f"{type(e).__name__}: {e}"[:200])
            r.update(item=it, status="ok", seconds=round(time.time() - t1, 1))
        except _Alarm:
            r = dict(item=it, status="TIMEOUT", seconds=round(time.time() - t1, 1))
        except Exception as e:
            r = dict(item=it, status="ERROR", error=f"{type(e).__name__}: {e}"[:300], seconds=round(time.time() - t1, 1))
        finally:
            signal.alarm(0)
        put(r)


# ------------------------------------------------------------------------------------------------ rules
def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, c - h), min(1.0, c + h)


def collect(stage):
    out = {}
    d = os.path.join(PRIV, stage)
    for tic in cal_list()["TIC ID"]:
        done, _ = items_done(stage, int(tic))
        out[int(tic)] = done
    return out


def tiers():
    return load_json(os.path.join(PRIV, "tier", "tiers.json"), {})


def make_tiers_and_plan():
    res = collect("tier")
    tj = {str(t): v["tier"] for t, v in res.items() if "tier" in v and v["tier"].get("status") == "ok"}
    full = {str(t): res[t]["tier"] for t in res if str(t) in tj}
    json.dump(full, open(os.path.join(PRIV, "tier", "tiers.json"), "w"), indent=0, default=float)
    n = pd.Series([v["tier"] for v in full.values()]).value_counts().to_dict()
    plan = dict(n_stars=n, n_failed=len(res) - len(full),
                thr_runs={t: max(BASE_THR, math.ceil(MIN_THR / n[t])) for t in ("normal", "strict") if n.get(t)},
                val_runs={t: max(BASE_VAL, math.ceil(MIN_VAL / n[t])) for t in ("normal", "strict") if n.get(t)})
    json.dump(plan, open(os.path.join(PUB, "plan.json"), "w"), indent=1)
    say(f"plan: stars per tier {n}; failed {plan['n_failed']}; threshold runs/star {plan['thr_runs']}; "
        f"validation runs/star {plan['val_runs']}")
    return plan


def s_values(stage):
    tj = tiers()
    out = {}
    for tic, done in collect(stage).items():
        if str(tic) not in tj:
            continue
        for r in done.values():
            if r.get("status") == "ok":
                out.setdefault(tj[str(tic)]["tier"], []).append(r["S"])
            else:
                out.setdefault(tj[str(tic)]["tier"] + "_failed", []).append(r.get("status"))
    return out


def rule_T():
    sv = s_values("thr")
    thr, rep = {}, {}
    for t in ("normal", "strict"):
        s = np.sort(np.asarray(sv.get(t, []), float))[::-1]
        if s.size == 0:
            continue
        k = int(math.floor(FA_TARGET * s.size))
        v = math.ceil(s[k] * 10 + 1e-9) / 10
        while (s >= v).sum() > k:
            v = round(v + 0.1, 1)
        thr[t] = v
        rep[t] = dict(runs=int(s.size), allowed=k, threshold=v, runs_at_or_above=int((s >= v).sum()),
                      failed_runs=len(sv.get(t + "_failed", [])))
    json.dump(thr, open(os.path.join(PUB, "thresholds.json"), "w"), indent=1)
    say(f"rule T: thresholds {thr}; {rep}")
    return thr, rep


def rule_S1():
    thr = load_json(os.path.join(PUB, "thresholds.json"))
    sv = s_values("val")
    rep, ok = {}, True
    for t, v in thr.items():
        s = np.asarray(sv.get(t, []), float)
        k = int((s >= v).sum())
        lo, hi = wilson(k, s.size)
        p = k / s.size if s.size else float("nan")
        passed = bool(s.size >= MIN_VAL and p <= S1_MAX)
        ok &= passed
        rep[t] = dict(runs=int(s.size), false_alarms=k, rate=p, wilson95=(lo, hi), PASS=passed,
                      failed_runs=len(sv.get(t + "_failed", [])))
    say(f"rule S1: {'PASS' if ok else 'FAIL'} {rep}")
    return ok, rep


def rules_final():
    tj = tiers()
    thr = load_json(os.path.join(PUB, "thresholds.json"))
    inj, L, M, vet_err, failed = [], [], [], 0, 0
    for tic, done in collect("inject").items():
        if str(tic) not in tj or tj[str(tic)]["tier"] not in thr:
            continue
        T = thr[tj[str(tic)]["tier"]]
        for it, r in done.items():
            if r.get("status") != "ok":
                failed += 1; continue
            if it == "L":
                L.append(r["leak"])
            elif it == "M":
                M += [o["found"] for o in r["others"] if o["in_range"] and o["snr_exp"] >= 1.5 * T and o["n_transits"] >= 3]
            else:
                r["T"] = T
                inj.append(r)
    strong = [r for r in inj if r["snr_exp"] >= 1.5 * r["T"] and r["n_transits"] >= 3]
    s2 = np.mean([r["recovered"] == "yes" for r in strong]) if strong else float("nan")
    found = [r for r in inj if r["recovered"] == "yes"]
    cls = [r.get("vet", {}).get("v3_class") for r in found]
    fp = [c == "likely false positive" for c in cls if c not in (None, "ERROR")]
    s3 = np.mean(fp) if fp else float("nan")
    bins = {}
    for r in found:
        c = r.get("vet", {}).get("v3_class")
        if c in (None, "ERROR"):
            continue
        bins.setdefault(r["depth_bin"], []).append(c == "likely false positive")
    s3_bins = {f"{DEPTH_BINS[b]}-{DEPTH_BINS[b + 1]}": (float(np.mean(v)), len(v)) for b, v in sorted(bins.items())}
    s3_bins_ok = all(f <= S3_BIN_MAX for b, (f, n) in s3_bins.items() if int(b.split("-")[1]) <= 2000)
    m = np.mean(M) if M else float("nan")
    l = np.mean(L) if L else float("nan")
    res = dict(S2=dict(value=s2, n=len(strong), PASS=bool(bool(strong) and s2 >= S2_MIN)),
               S3=dict(value=s3, n=len(fp), bins=s3_bins, vet_errors=cls.count("ERROR"),
                       PASS=bool(bool(fp) and s3 <= S3_MAX and s3_bins_ok)),
               M=dict(value=m, n=len(M), PASS=bool(m >= M_MIN) if M else None),
               L=dict(value=l, n=len(L), PASS=bool(bool(L) and l <= L_MAX)),
               injections=len(inj), found=len(found), alias=sum(r["recovered"] == "alias" for r in inj),
               failed_items=failed)
    return res


# ------------------------------------------------------------------------------------------------ driver
def free_gb(p):
    import shutil
    return shutil.disk_usage(p).free / 1e9


def drive_ok():
    if TEST:
        return True
    return os.path.isdir("/Volumes/Extreme SSD/ExoData/lightkurve_cache")


def stage_units(stage):
    tj = tiers()
    thr = load_json(os.path.join(PUB, "thresholds.json"), {})
    out = []
    for tic in cal_list()["TIC ID"]:
        tic = int(tic)
        if stage != "tier":
            if str(tic) not in tj or tj[str(tic)]["tier"] not in ("normal", "strict"):
                continue
            if stage == "inject" and tj[str(tic)]["tier"] not in thr:
                continue
        out.append(tic)
    return out


def unit_finished(stage, tic):
    done, _ = items_done(stage, tic)
    if stage == "tier":
        return "tier" in done
    plan = load_json(os.path.join(PUB, "plan.json"))
    tier = tiers()[str(tic)]["tier"]
    n = {"thr": plan["thr_runs"][tier], "val": plan["val_runs"][tier]}.get(stage)
    if n is None:
        cal = cal_list()
        multi = bool(cal.loc[cal["TIC ID"] == tic, "multi"].iloc[0])
        n = N_INJ + 1 + int(multi)
    return len(done) >= n


def run_stage(stage):
    todo = [t for t in stage_units(stage) if not unit_finished(stage, t)]
    say(f"stage {stage}: {len(todo)} stars to do")
    running = {}
    attempts = {}
    while todo or running:
        for tic, (p, t0) in list(running.items()):
            if p.poll() is not None:
                del running[tic]
                if not unit_finished(stage, tic):
                    attempts[tic] = attempts.get(tic, 0) + 1
                    if attempts[tic] < 4:
                        todo.append(tic)
                    else:
                        say(f"stage {stage}: a star stopped finishing after 4 attempts; left incomplete")
            elif time.time() - t0 > UNIT_LIMIT:
                os.killpg(p.pid, signal.SIGKILL)
        if not in_window():
            for tic, (p, _) in running.items():
                os.killpg(p.pid, signal.SIGKILL)
                todo.insert(0, tic)
            running.clear()
            say(f"stage {stage}: 07:00, paused for run hours ({len(todo)} stars left)")
            while not in_window():
                time.sleep(60)
            say(f"stage {stage}: resumed")
            continue
        if not drive_ok():
            say("ExoData missing: waiting");
            while not drive_ok():
                time.sleep(300)
            say("ExoData back")
        if free_gb(ROOT) < MAC_FLOOR_GB:
            say(f"Mac below {MAC_FLOOR_GB} GB free: stopping"); sys.exit(76)
        while todo and len(running) < WORKERS:
            tic = todo.pop(0)
            log = open(os.path.join(PRIV, "children.log"), "a")
            p = subprocess.Popen([PY, os.path.abspath(__file__), "unit", stage, str(tic)], cwd=ROOT,
                                 start_new_session=True, stdout=log, stderr=subprocess.STDOUT)
            running[tic] = (p, time.time())
        time.sleep(5)
    left = [t for t in stage_units(stage) if not unit_finished(stage, t)]
    say(f"stage {stage}: finished ({len(left)} stars incomplete)")


def stop(msg):
    open(os.path.join(PUB, "STOPPED"), "w").write(f"{time.strftime('%Y-%m-%d %H:%M')} {msg}\n")
    say("STOPPED: " + msg)
    write_summary()
    sys.exit(2)


def run():
    guards()
    os.makedirs(PRIV, exist_ok=True); os.makedirs(PUB, exist_ok=True)
    if os.path.exists(os.path.join(PUB, "STOPPED")):
        sys.exit("Refusing: the test was stopped by a failed rule (results/sibling_injtest/STOPPED)")
    me = {f: md5(os.path.join(ROOT, f)) for f in ("scripts/sibling_injtest.py", "scripts/sibling_vet.py",
                                                  "scripts/sibling_search.py")}
    open(os.path.join(PUB, "RUN_STARTED"), "a").write(f"{time.strftime('%Y-%m-%d %H:%M')} {me}\n")
    while not in_window():
        time.sleep(60)
    run_stage("tier")
    make_tiers_and_plan()
    run_stage("thr")
    rule_T()
    run_stage("val")
    ok, _ = rule_S1()
    write_summary()
    if not ok:
        stop("rule S1 failed (false alarms above 0.2% in a tier)")
    run_stage("inject")
    res = rules_final()
    json.dump(res, open(os.path.join(PUB, "rules_final.json"), "w"), indent=1, default=float)
    say(f"final rules: { {k: res[k]['PASS'] for k in ('S2', 'S3', 'M', 'L')} }")
    write_summary()
    if not all(res[k]["PASS"] for k in ("S2", "S3", "L")) or res["M"]["PASS"] is False:
        stop("a final rule failed: " + ", ".join(k for k in ("S2", "S3", "M", "L") if res[k]["PASS"] is False))
    open(os.path.join(PUB, "FINISHED"), "w").write(time.strftime("%Y-%m-%d %H:%M") + " all rules passed\n")
    say("FINISHED: all rules passed. The search set is NOT searched until Julien says so.")


def write_summary():
    L = [f"# Sibling injection test, phase 1 — status {time.strftime('%Y-%m-%d %H:%M')} (counts only)", ""]
    plan = load_json(os.path.join(PUB, "plan.json"))
    for st in STAGES:
        try:
            units = stage_units(st) if (st == "tier" or plan) else []
            fin = sum(unit_finished(st, t) for t in units) if units else 0
            L.append(f"- stage {st}: {fin}/{len(units)} stars finished")
        except Exception:
            L.append(f"- stage {st}: not started")
    if plan:
        L.append(f"- plan: {json.dumps(plan)}")
    for f in ("thresholds.json", "rules_final.json"):
        v = load_json(os.path.join(PUB, f))
        if v:
            L.append(f"- {f}: {json.dumps(v, default=float)}")
    if os.path.exists(os.path.join(PUB, "STOPPED")):
        L.append("- **STOPPED**: " + open(os.path.join(PUB, "STOPPED")).read().strip())
    open(os.path.join(PUB, "SUMMARY.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "unit":
        unit(sys.argv[2], sys.argv[3])
    elif cmd == "run":
        run()
    elif cmd == "report":
        write_summary()
