"""Phase-1b eclipsing-binary checks for rule B3 (docs/design_sibling_B3_2026-12-19.md §2 B-E1, B-E2 and §5.5–5.7;
LOCKED 2026-12-19). Runs alongside scripts/sibling_injtest_1b.py in one process; if a rule fails it writes
results/sibling_injtest_1b/STOPPED and the re-test stops.

    nohup caffeinate -i python scripts/sibling_b3_eb.py run &      B-E1 then B-E2 (resumable)
    python scripts/sibling_b3_eb.py rules                           rule results from what is done (counts only)

B-E1 (simulated): sims/density_v3b_sim.py's star model, seeds 280,000,000 + N·1,000,000 + i (+1,000,000 for EBs),
1,000 EBs and 1,000 planets at N = 2, 4, 8, 16 sectors; the same fit as that simulation. Frozen v3 = density FAIL
(gaia_v3.density_status); B3 = density FAIL not set aside by stage 1 (reference = the true ephemeris and duration)
and not moved by stage 2. Pass: B3 EB rate ≥ frozen − 5 points at every N. Planets reported only.
B-E2 (real, dev): the 125 of 218 dev fakes frozen v3 calls likely false positive (results/allsectors_dev_rerun_
2026-12-06/verdicts.csv). Their secondary, density and odd/even fits are redone with the frozen functions
(allsectors_dev_rerun.lc_one / oe_one, same files and inputs); the 2-sector ephemeris is pixel_inputs.csv's. Reference
= the TOI catalogue (data/toi_2026-12-08.csv), τ widened by its propagated timing error at the latest sector the fit
used. Pass: (125 − B3 still likely false positive) ≤ 3% of 218.
"""
import os, sys, json, time, io, contextlib, subprocess, threading, warnings
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
os.chdir(ROOT)
sys.path[:0] = [ROOT, HERE, os.path.join(ROOT, "sims")]
PUB = os.environ.get("B3EB_OUT", os.path.join(ROOT, "results/sibling_injtest_1b"))
PRIV = os.environ.get("B3EB_PRIV", os.path.join(ROOT, "private/sibling_injtest_1b"))
E1_OUT = os.path.join(PUB, "eb_e1.jsonl")        # simulated stars only: no star names
E2_OUT = os.path.join(PRIV, "eb_e2.jsonl")       # dev star names → private
SEED_E1 = 280_000_000
NS, N_EACH = (2, 4, 8, 16), int(os.environ.get("B3EB_N", "1000"))
E1_DROP, E2_DROP = 0.05, 0.03
LFP = "likely false positive"
TEST = bool(os.environ.get("B3EB_TEST"))
if TEST:
    SEED_E1 = 995_500_000                        # smoke seeds, never the real ones


def say(m):
    os.makedirs(PUB, exist_ok=True)
    line = f"{time.strftime('%Y-%m-%d %H:%M')} [EB] {m}"
    print(line, flush=True)
    open(os.path.join(PUB, "run.log"), "a").write(line + "\n")


def put(path, rec):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as fh:
        fh.write(json.dumps(rec, default=float) + "\n"); fh.flush(); os.fsync(fh.fileno())


def repair(f):
    if os.path.exists(f) and os.path.getsize(f):
        with open(f, "rb+") as fh:
            b = fh.read()
            if not b.endswith(b"\n"):
                fh.truncate(b.rfind(b"\n") + 1)


def read(path):
    repair(path)
    out = []
    if os.path.exists(path):
        for line in open(path):
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def power_ok():
    if TEST:
        return True
    try:
        return "AC Power" in subprocess.run(["pmset", "-g", "ps"], capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return False


def drive_ok():
    return os.path.isdir("/Volumes/Extreme SSD/ExoData/lightkurve_cache")


def wait_ok(need_drive):
    said = False
    while not (power_ok() and (drive_ok() or not need_drive)) or os.path.exists(os.path.join(PRIV, "HOLD_EB")):
        if not said:
            say("paused (power, SSD or hold); nothing reading the SSD")
            said = True
        time.sleep(10)
    if said:
        say("resumed")


def stopped():
    return os.path.exists(os.path.join(PUB, "STOPPED"))


# ------------------------------------------------------------------------------------------------ B-E1
def e1_one(i, kind, devb, n):
    import pipeline as pl
    import secondary_v3_sim as SV
    import density_v3b_sim as DS
    import sibling_class_b3 as C3
    from allsectors_lc_revalidation_sim import starts
    from v3_lc_checks import t14_of
    from gaia_v3 import density_status, G_CGS, RSUN
    from two_tier_threshold_sim import beta2h
    SV.STARTS = starts(n)
    seed0 = SEED_E1 + n * 1_000_000
    rec, lcs, popt = DS.make_v3b(i, kind, devb, seed0)
    out = dict(kind=kind, n_sec=n, seed=rec["seed"])
    t1 = time.time()
    try:
        T14 = t14_of(popt)
        depth = float(popt[2]) ** 2
        with contextlib.redirect_stdout(io.StringIO()):
            cl = pl.clean_all(lcs, period=popt[1], t0=popt[0], duration=T14)
            fp, errs, inc, inc_err, flags = pl.fit_transit(cl, popt[1], popt[0], T14, max(depth, 1e-4))
        rho = 3 * np.pi / (pl.G * (fp[1] * 86400) ** 2) * fp[3] ** 3 / 1000
        rho_err = rho * 3 * errs[3] / fp[3]
        if not (np.isfinite(rho) and np.isfinite(rho_err) and rho > 0):
            raise ValueError("non-finite density")
        logg_cat = np.log10(rec["rho_cat"] * 4 * np.pi * G_CGS * 1.0 * RSUN / 3)
        st, _ = density_status(rho, rho_err, logg_cat, 1.0)
        edges = [(float(np.nanmin(l.time.value)), float(np.nanmax(l.time.value))) for l in lcs]
        g = C3.guard(dict(P=float(popt[1]), t0=float(popt[0]), D=float(T14)),
                     dict(P=float(fp[1]), t0=float(fp[0]), depth=C3.fit_depth(fp)), edges)
        frozen = LFP if st == "FAIL" else "other"
        strong = ["density FAIL"] if st == "FAIL" else []

        def stage2():
            t = np.asarray(cl.time.value, float); f = np.asarray(cl.flux.value, float)
            try:
                beta, _ = beta2h(t, f, fp[0], fp[1], t14_of(fp))
            except (IndexError, ValueError):
                beta = np.nan
            return C3.profile(cl, fp, None, float(rec["rho_cat"]), beta)
        b = C3.classify(frozen, strong, {"dens": g}, "dens", stage2)
        out.update(dens=st, frozen_caught=st == "FAIL", b3_caught=b["b3_class"] == LFP, guard_pass=g["passed"],
                   smear=g["smear"], offset=g["offset"], sqrtT=b.get("b3_sqrtT"), aside=b["b3_stage1_aside"])
    except Exception as e:
        out.update(dens="CANNOT_RUN", frozen_caught=False, b3_caught=False, error=f"{type(e).__name__}: {e}"[:150])
    out["seconds"] = round(time.time() - t1, 1)
    return out


def run_e1():
    import secondary_v3_sim as SV
    devb = pd.read_csv(SV.DEVTAB).beta_2h.dropna().values
    done = {(r["kind"], r["n_sec"], r["seed"]) for r in read(E1_OUT)}
    todo = [(i, k, n) for n in NS for k in ("eb", "planet") for i in range(N_EACH)]
    say(f"B-E1: {len(done)} done, {len(todo) - len(done)} to go")
    for i, k, n in todo:
        seed = SEED_E1 + n * 1_000_000 + (0 if k == "planet" else 1_000_000) + i
        if (k, n, seed) in done:
            continue
        if stopped():
            return
        wait_ok(False)
        put(E1_OUT, e1_one(i, k, devb, n))
    say("B-E1: finished")


def rules_e1():
    d = pd.DataFrame(read(E1_OUT))
    if d.empty:
        return None
    res, ok = {}, True
    for n in NS:
        e = d[(d.kind == "eb") & (d.n_sec == n)]
        p = d[(d.kind == "planet") & (d.n_sec == n)]
        if len(e) < N_EACH:
            res[str(n)] = dict(n=len(e), complete=False)
            ok = None if ok is not False else False
            continue
        fr, b3 = float(e.frozen_caught.mean()), float(e.b3_caught.mean())
        passed = b3 >= fr - E1_DROP - 1e-12
        if not passed:
            ok = False
        res[str(n)] = dict(n=len(e), frozen=fr, b3=b3, PASS=bool(passed),
                           planets=dict(n=len(p), frozen_fail=int(p.frozen_caught.sum()),
                                        b3_fail=int(p.b3_caught.sum())))
    return dict(PASS=ok, by_N=res)


# ------------------------------------------------------------------------------------------------ B-E2
def e2_inputs():
    import allsectors_dev_rerun as A
    v = pd.read_csv("results/allsectors_dev_rerun_2026-12-06/verdicts.csv").drop_duplicates("star", keep="last")
    fakes = v[~v.is_planet.astype(bool) & v.v3_class.isin(["planet candidate", "needs follow-up", LFP])]
    caught = fakes[fakes.v3_class == LFP]
    S = A.stars().drop_duplicates("star", keep="last").set_index("star")
    return fakes, caught, S


def e2_one(r, S, idx, hints, grm, src, toi, nsec2):
    import pipeline as pl
    import allsectors_dev_rerun as A
    import gaia_v3 as G
    import v3_frozen as F
    import sibling_class_b3 as C3
    from astropy.io import fits
    star, kind = r.star, r.kind
    out = dict(star=star, kind=kind, frozen=r.v3_class, strong=r.strong)
    s = S.loc[star]
    tic = int(s.tic)
    files = {sec: v["lc"] for sec, v in idx.get(tic, {}).items() if "lc" in v}
    hint = hints.get(star, s.P)
    calls, keep, dens_args = [], {}, []
    o_an, o_ds = pl.analyze_star, G.density_status

    def an(*a, **k):
        res = o_an(*a, **k)
        calls.append(res)
        return res

    def ds(rho, err, logg, R):
        dens_args.append((float(rho), float(err), float(logg), float(R)))
        return o_ds(rho, err, logg, R)
    pl.analyze_star = an
    try:
        L = A.lc_one((star, kind, tic, s.t0, s.P, s.T14, hint, files, (F.N_SEC, F.N_DENS)))
        lc_calls = list(calls); calls.clear()
        O = A.oe_one((star, kind, tic, s.t0, s.P, s.T14, hint, files, F.N_OE))
        oe_calls = list(calls)
    finally:
        pl.analyze_star = o_an
    fits_ = {}
    if L.get("status") == "ok" and lc_calls:
        keep["sec"] = lc_calls[0]
        keep["dens"] = lc_calls[1] if len(lc_calls) > 1 else lc_calls[0]
    if O.get("status") == "ok" and oe_calls:
        keep["oe"] = oe_calls[-1]
    for role, res in keep.items():
        popt = np.array([res[n][0] for n in pl.PARAM_NAMES], float)
        edges = []
        for l in res.get("raw_lcs") or []:
            t = np.asarray(l.time.value, float); t = t[np.isfinite(t)]
            if t.size:
                edges.append((float(t.min()), float(t.max())))
        fits_[role] = dict(t0=popt[0], P=popt[1], depth=C3.fit_depth(popt), edges=edges, popt=popt)
    # 2-sector fit: frozen v2 ephemeris (pixel_inputs.csv), its first n sectors in MAST (ascending) order
    n2 = nsec2.get(star, 2)
    e2 = []
    for sec in sorted(files)[:n2]:
        with fits.open(files[sec]) as h:
            t = np.asarray(h[1].data["TIME"], float); t = t[np.isfinite(t)]
        if t.size:
            e2.append((float(t.min()), float(t.max())))
    if np.isfinite(s.t0) and np.isfinite(s.P):
        fits_["two"] = dict(t0=float(s.t0), P=float(s.P), depth=float(s.depth) if np.isfinite(s.depth) else 0.0,
                            edges=e2)
    # density catalogue side, exactly as the dev re-run (lc_density with the baseline stellar source)
    dens_role = "two"
    if L.get("status") == "ok":
        G.density_status = ds
        try:
            dd = A.lc_density({"stellar_source": src.get((kind, star))}, pd.Series(L), grm, (kind, star))
        finally:
            G.density_status = o_ds
        if dd is not None and dens_args:
            dens_role = "dens"
            out["repro_dens"] = dd[0]
    out.update(repro_sec=L.get("sec_v3"), repro_oe=O.get("oe_v3"), stored_sec=r.sec_status, stored_oe=r.oe_status,
               stored_dens=r.dens_status, lc_status=L.get("status"), oe_status_run=O.get("status"))
    # reference = catalogue
    P_h = hints.get(star, np.nan)
    c = toi[toi.tic == tic]
    c = c.iloc[(c.Pcat - P_h).abs().argsort()[:1]] if len(c) and np.isfinite(P_h) else c.iloc[:0]
    guards = {}
    if len(c) and abs(c.iloc[0].Pcat / P_h - 1) < 0.01:
        cr = c.iloc[0]
        D = cr.dur_h / 24 if cr.dur_h == cr.dur_h and cr.dur_h > 0 else float(s.T14)
        ref = dict(P=float(cr.Pcat), t0=float(cr.E), D=float(D))
        for role, f in fits_.items():
            tmax = max(b for _, b in f["edges"]) if f["edges"] else cr.E
            nn = abs(np.round((tmax - cr.E) / cr.Pcat))
            widen = float(np.hypot(np.nan_to_num(cr.E_err), nn * np.nan_to_num(cr.Pcat_err)))
            guards[role] = C3.guard(ref, f, f["edges"], widen)
        out["ref"] = "catalogue"
    else:
        out["ref"] = "no catalogue match (failures kept)"
    strong = [x for x in str(r.strong or "").split("; ") if x and x != "nan"]
    beta = float(r.beta_2h) if "beta_2h" in r.index and r.beta_2h == r.beta_2h else None

    def stage2():
        res = keep.get("dens")
        if res is None or not dens_args:
            return dict(sqrtT=None, why="no density fit")
        _, _, logg, R = dens_args[-1]
        return C3.profile(res["lc"], fits_["dens"]["popt"], res.get("ld_prior"), C3.rho_cat_of(logg, R), beta)
    b = C3.classify(r.v3_class, strong, guards, dens_role, stage2)
    out.update(b3_class=b["b3_class"], aside=b["b3_stage1_aside"], sqrtT=b.get("b3_sqrtT"), dens_role=dens_role,
               guards={k: (None if g is None else {x: g[x] for x in ("passed", "smear", "offset", "tau")})
                       for k, g in guards.items()})
    return out


def run_e2():
    import allsectors_dev_rerun as A
    A._LOCK = threading.Lock()
    fakes, caught, S = e2_inputs()
    idx = A.index_files()
    hints = A.p_hints()
    grm = A.gaia_RM()
    base = pd.read_csv("results/gaia_v3_dev_2026-11-28_g2v2/checks.csv")
    src = {(k, s): v for k, s, v in zip(base.kind, base.star, base.stellar_source)}
    toi = pd.read_csv("data/toi_2026-12-08.csv", comment="#").rename(columns={
        "Period (days)": "Pcat", "Period (days) err": "Pcat_err", "Duration (hours)": "dur_h", "TIC ID": "tic",
        "Epoch (BJD)": "E", "Epoch (BJD) err": "E_err"})
    toi["E"] = toi.E - 2457000.0
    nsec2 = {}
    for f in ("results/devfull93_multistart_2026-11-25.csv", "results/devfull200_multistart_2026-11-25.csv",
              "results/blind_v2_results_2026-11-25.csv"):
        for _, x in pd.read_csv(f).iterrows():
            if x.n_sectors == x.n_sectors:
                nsec2[x.star] = int(x.n_sectors)
    done = {r["star"] for r in read(E2_OUT) if r.get("status") == "ok"}
    todo = [r for _, r in caught.iterrows() if r.star not in done]
    if TEST:
        todo = todo[: int(os.environ.get("B3EB_E2_N", "3"))]
    say(f"B-E2: {len(fakes)} dev fakes, {len(caught)} caught by frozen v3; {len(done)} done, {len(todo)} to go")
    for r in todo:
        if stopped():
            return
        while True:
            wait_ok(True)
            t1 = time.time()
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    o = e2_one(r, S, idx, hints, grm, src, toi, nsec2)
                o.update(status="ok")
            except Exception as e:
                if not drive_ok():
                    continue                     # the SSD went away: redo this star when it is back
                o = dict(star=r.star, status="ERROR", error=f"{type(e).__name__}: {e}"[:200])
            o["seconds"] = round(time.time() - t1, 1)
            put(E2_OUT, o)
            break
    say("B-E2: finished")


def rules_e2():
    fakes, caught, _ = e2_inputs()
    rs = [r for r in read(E2_OUT)]
    ok = {r["star"]: r for r in rs if r.get("status") == "ok"}
    err = {r["star"] for r in rs if r.get("status") == "ERROR"} - set(ok)
    if not ok and not err:
        return None
    still = sum(1 for r in ok.values() if r["b3_class"] == LFP) + len(err)   # an error keeps frozen's call
    complete = len(ok) + len(err) >= len(caught)
    drop = (len(caught) - still) / len(fakes) if complete else None
    agree = {k: sum(1 for r in ok.values() if r.get(f"repro_{k}") == r.get(f"stored_{k}")) for k in ("sec", "oe", "dens")}
    return dict(PASS=(bool(drop <= E2_DROP + 1e-12) if complete else None), fakes=len(fakes), frozen_caught=len(caught),
                b3_caught=still if complete else None, drop=drop, done=len(ok), errors=len(err),
                moved_stage1=sum(1 for r in ok.values() if r.get("aside") and r["b3_class"] != LFP),
                moved_stage2=sum(1 for r in ok.values() if r.get("sqrtT") is not None and r["b3_class"] != LFP),
                reproduced_same_status=agree)


def rules():
    res = dict(E1=rules_e1(), E2=rules_e2())
    tmp = os.path.join(PUB, "eb_rules.json.part")
    json.dump(res, open(tmp, "w"), indent=1, default=float)
    os.replace(tmp, os.path.join(PUB, "eb_rules.json"))
    return res


def run():
    os.makedirs(PUB, exist_ok=True); os.makedirs(PRIV, exist_ok=True)
    run_e1()
    r = rules()
    if r["E1"] and r["E1"]["PASS"] is False:
        stop("B-E1 failed (simulated EBs: B3 catches more than 5 points fewer than frozen v3 at some N)")
        return
    run_e2()
    r = rules()
    if r["E2"] and r["E2"]["PASS"] is False:
        stop("B-E2 failed (dev fakes: B3 drops more than 3 points)")
        return
    say(f"EB checks finished: B-E1 {r['E1'] and r['E1']['PASS']}, B-E2 {r['E2'] and r['E2']['PASS']}")


def stop(msg):
    p = os.path.join(PUB, "STOPPED")
    with open(p + ".part", "w") as fh:
        fh.write(f"{time.strftime('%Y-%m-%d %H:%M')} {msg}\n")
    os.replace(p + ".part", p)
    say("STOPPED: " + msg)


if __name__ == "__main__":
    {"run": run, "rules": lambda: print(json.dumps(rules(), indent=1, default=float)),
     "e1": run_e1, "e2": run_e2}[sys.argv[1]]()
