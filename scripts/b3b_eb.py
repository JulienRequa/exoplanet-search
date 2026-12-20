"""Phase 1c eclipsing-binary checks for rule B3b (docs/design_sibling_B3b_2026-12-20.md §2, §3, §7; LOCKED
2026-12-20, lock docs/sibling_injection_test_1c.lock). Nothing here edits a frozen file.

    nohup caffeinate -i python scripts/b3b_eb.py run &     B-E1 and B-E2 side by side, then the rule results
    python scripts/b3b_eb.py rules                         rule results from what is done (counts only)

B-E1 (simulated): sims/density_v3b_sim.make_v3b, seeds 310,000,000 + N·1,000,000 + i (planets) and + 1,000,000 more
(EBs), 1,000 of each at N = 2, 4, 8, 16. Frozen = density FAIL; B3b = density FAIL not set aside by the
self-consistency guard and not moved by stage 2. Pass: B3b EB rate ≥ frozen − 5 points at every N.
B-E2 (real, blind): the 267 fresh FP TOIs (data/b3b_fresh_fp_2026-12-20.csv). Frozen v3's per-star chain
(v3_blind_run.star_one) runs unchanged on each, its fits recorded in-process; then B3b. Per-star records are
private and not opened; only counts are printed. Pass: drop (frozen likely FP → B3b not) ≤ 8.
Any open of data/blind_v3* raises (audit hook).
"""
import os, sys, json, time, io, contextlib, subprocess, threading, math, warnings
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE, os.path.join(ROOT, "sims")]
os.chdir(ROOT)


def _hook(event, args):
    if event == "open" and args and "blind_v3" in os.path.basename(str(args[0])):
        raise PermissionError("never open data/blind_v3*")


sys.addaudithook(_hook)
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd

TEST = bool(os.environ.get("B3B_TEST"))
PUB = os.environ.get("B3B_OUT", "results/sibling_b3b_1c")
PRIV = os.environ.get("B3B_PRIV", "private/sibling_b3b_1c")
DATA = os.environ.get("B3B_DATA", "/Volumes/Extreme SSD/ExoData/b3b_eb")
E1_OUT = os.path.join(PUB, "eb_e1.jsonl")             # simulated stars only: no star names
E2_DIR = os.path.join(PRIV, "e2")                     # real stars → private, not opened
FRESH = "data/b3b_fresh_fp_2026-12-20.csv"
SEED_E1 = 995_600_000 if TEST else 310_000_000        # smoke seeds in TEST, never the real ones
NS = (2, 4, 8, 16)
N_EACH = int(os.environ.get("B3B_N", "1000"))
E1_DROP, E2_K, E2_N = 0.05, 8, 267
CAP_S, WORKERS = 60 * 60, 3
LFP = "likely false positive"
EB_RE = r"\bEB\b|SEB|NEB|BEB|eclips"
PY = sys.executable


def say(m):
    os.makedirs(PUB, exist_ok=True)
    line = f"{time.strftime('%Y-%m-%d %H:%M')} [1c] {m}"
    print(line, flush=True)
    with open(os.path.join(PUB, "run.log"), "a") as fh:
        fh.write(line + "\n")


def put(path, rec):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as fh:
        fh.write(json.dumps(rec, default=float) + "\n"); fh.flush(); os.fsync(fh.fileno())


def read(path):
    if os.path.exists(path) and os.path.getsize(path):
        with open(path, "rb+") as fh:
            b = fh.read()
            if not b.endswith(b"\n"):
                fh.truncate(b.rfind(b"\n") + 1)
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


def mac_ok():
    import shutil
    return shutil.disk_usage(os.path.expanduser("~")).free / 1e9 > 10.0


def wait_ok(need_drive, who):
    said = False
    while not (power_ok() and mac_ok() and (drive_ok() or not need_drive)) or os.path.exists(os.path.join(PRIV, "HOLD")):
        if not said:
            say(f"{who}: paused (power, SSD, Mac disk or hold); nothing reading the SSD")
            said = True
        time.sleep(10)
    if said:
        say(f"{who}: resumed")


# ------------------------------------------------------------------------------------------------ B-E1
def e1_one(i, kind, devb, n):
    import pipeline as pl
    import secondary_v3_sim as SV
    import density_v3b_sim as DS
    import sibling_class_b3b as C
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
        t = np.asarray(cl.time.value, float)
        f = np.asarray(cl.flux.value, float)
        try:
            beta, _ = beta2h(t, f, fp[0], fp[1], t14_of(fp))
        except (IndexError, ValueError):
            beta = np.nan
        edges = [(float(np.nanmin(l.time.value)), float(np.nanmax(l.time.value))) for l in lcs]
        frozen = LFP if st == "FAIL" else "other"
        strong = ["density FAIL"] if st == "FAIL" else []
        g = C.self_guard(t, f, edges, fp, beta) if st == "FAIL" else None

        def stage2():
            return C.C3.profile(cl, fp, None, float(rec["rho_cat"]), beta)
        b = C.classify(frozen, strong, {"dens": g}, "dens", stage2)
        out.update(dens=st, frozen_caught=st == "FAIL", b3b_caught=b["b3_class"] == LFP,
                   guard_pass=None if g is None else g.get("passed"), guard_why=None if g is None else g.get("why"),
                   smear=None if g is None else g.get("smear"), d1p=None if g is None else g.get("d1p"),
                   n_measured=None if g is None else g.get("n_measured"), sqrtT=b.get("b3_sqrtT"),
                   aside=b["b3_stage1_aside"])
    except Exception as e:
        out.update(dens="CANNOT_RUN", frozen_caught=False, b3b_caught=False, error=f"{type(e).__name__}: {e}"[:150])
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
        wait_ok(False, "B-E1")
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
        fr, b3 = float(e.frozen_caught.mean()), float(e.b3b_caught.mean())
        passed = b3 >= fr - E1_DROP - 1e-12
        ok = ok if passed else False
        res[str(n)] = dict(n=len(e), frozen=fr, b3b=b3, PASS=bool(passed),
                           errors=int(e.get("error", pd.Series(dtype=object)).notna().sum()),
                           planets=dict(n=len(p), frozen_fail=int(p.frozen_caught.sum()),
                                        b3b_fail=int(p.b3b_caught.sum())))
    return dict(PASS=ok, by_N=res)


# ------------------------------------------------------------------------------------------------ B-E2
def e2_stars():
    if TEST:                                     # smoke test: dev FP stars only (data/dev_v3.csv), never fresh ones
        d = pd.read_csv("data/dev_v3.csv")
        d = d[d.group == "FP"].head(int(os.environ.get("B3B_E2_N", "2")))
    else:
        d = pd.read_csv(FRESH)
        assert len(d) == E2_N and d["TIC ID"].nunique() == E2_N
    return [dict(row=i, star=f"TIC {int(r['TIC ID'])}", P=float(r["Period (days)"]), TOI=r["TOI"],
                 disposition=r["TFOPWG Disposition"],
                 eb_comment=bool(pd.Series([str(r.get("Comments", ""))]).str.contains(EB_RE, case=False).iloc[0]))
            for i, (_, r) in enumerate(d.iterrows())]


class Spy:
    """Records every frozen-chain fit by stage (two, det, sec/dens, oe) with its cleaned light curve and sectors,
    and the catalogue values of the density check. In this process only."""

    def __init__(self):
        self.role, self.fits, self.lc_calls, self.dens_args, self.full = None, {}, 0, None, {}

    def install(self):
        import pipeline as pl
        import v3_blind_run as B
        import allsectors_dev_rerun as A
        import gaia_v3 as G
        self.orig = (pl.analyze_star, B.v2_step, A.detect_one, A.lc_one, A.oe_one, A.lc_density, G.density_status,
                     B.star_one)
        o_an, o_v2, o_det, o_lc, o_oe, o_ld, o_ds, o_so = self.orig
        spy = self

        def analyze_star(*a, **k):
            r = o_an(*a, **k)
            role = spy.role
            if role == "lc":
                role = "sec" if spy.lc_calls == 0 else "dens"
                spy.lc_calls += 1
            if role:
                popt = np.array([r[n][0] for n in pl.PARAM_NAMES], float)
                edges = []
                for l in r.get("raw_lcs") or []:
                    t = np.asarray(l.time.value, float)
                    t = t[np.isfinite(t)]
                    if t.size:
                        edges.append((float(t.min()), float(t.max())))
                lc = r.get("lc")
                spy.fits[role] = dict(popt=popt, edges=edges, r=r,
                                      t=None if lc is None else np.asarray(lc.time.value, float),
                                      f=None if lc is None else np.asarray(lc.flux.value, float))
            return r

        def wrap(fn, role):
            def g(*a, **k):
                spy.role = role
                try:
                    return fn(*a, **k)
                finally:
                    spy.role = None
            return g

        def lc_density(*a, **k):
            spy.role = "lcdens"
            try:
                return o_ld(*a, **k)
            finally:
                spy.role = None

        def density_status(rho, err, logg, R):
            if spy.role == "lcdens":
                spy.dens_args = (float(rho), float(err), float(logg), float(R))
            return o_ds(rho, err, logg, R)

        def star_one(*a, **k):
            r = o_so(*a, **k)
            spy.full = r
            return r

        pl.analyze_star = analyze_star
        B.star_one = star_one
        B.v2_step = wrap(o_v2, "two")
        A.detect_one = wrap(o_det, "det")
        A.lc_one = wrap(o_lc, "lc")
        A.oe_one = wrap(o_oe, "oe")
        A.lc_density = lc_density
        G.density_status = density_status

    def finish(self):
        if "sec" in self.fits and "dens" not in self.fits:   # one lc call: secondary and density share the fit
            self.fits["dens"] = self.fits["sec"]


def b3b_of(rec, spy):
    import sibling_class_b3b as C
    beta = rec.get("beta_2h")
    guards = {}
    for role in ("two", "det", "sec", "dens", "oe"):
        x = spy.fits.get(role)
        if x is None or x["t"] is None:
            guards[role] = None
            continue
        try:
            guards[role] = C.self_guard(x["t"], x["f"], x["edges"], x["popt"], beta)
        except Exception as e:
            guards[role] = dict(passed=None, why=f"{type(e).__name__}: {e}"[:150])
    dens_role = "dens" if spy.dens_args is not None else "two"
    strong = [s for s in str(rec.get("strong") or "").split("; ") if s]

    def stage2():
        x = spy.fits.get("dens")
        if x is None or spy.dens_args is None:
            return dict(sqrtT=None, why="no density fit kept")
        _, _, logg, R = spy.dens_args
        return C.C3.profile(x["r"]["lc"], x["popt"], x["r"].get("ld_prior"), C.C3.rho_cat_of(logg, R), beta)
    try:
        b = C.classify(rec.get("v3_class"), strong, guards, dens_role, stage2)
    except Exception as e:
        b = dict(b3_class=rec.get("v3_class"), b3_stage1_aside="", b3_sqrtT=None,
                 b3_error=f"{type(e).__name__}: {e}"[:200])      # an error keeps frozen v3's class
    slim = {k: ({x: v[x] for x in ("passed", "why", "smear", "d1p", "d1p_thr", "n_measured", "n_blocks", "tau")
                 if x in v} if v else None) for k, v in guards.items()}
    return dict(b3b_class=b["b3_class"], b3b_aside=b.get("b3_stage1_aside"), b3b_sqrtT=b.get("b3_sqrtT"),
                b3b_error=b.get("b3_error"), guards=slim, dens_role=dens_role)


def e2_star(i):
    """Child process: frozen v3 + B3b for one star. Writes PRIV/e2/<row>.json atomically."""
    import v3_blind_run as B
    st = e2_stars()[i]
    f = os.path.join(E2_DIR, f"{i:03d}.json")
    out = os.path.join(PRIV, "e2_out")
    os.makedirs(DATA, exist_ok=True)
    rec = dict(row=i, eb_comment=st["eb_comment"])
    spy = Spy()
    spy.install()
    t1 = time.time()
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            r = B.star_one(dict(star=st["star"], kind="fresh FP", TOI=st["TOI"], disposition=st["disposition"],
                                P=st["P"]), DATA, out)
        spy.finish()
        rec.update(star=st["star"], v3_class=r.get("v3_class"), strong=r.get("strong"), why=r.get("why"))
        if r.get("v3_class") in ("planet candidate", "needs follow-up", LFP):
            rec.update(b3b_of(r, spy))
        rec["status"] = "ok"
    except Exception as e:
        import traceback
        rec.update(star=st["star"], status="ERROR", error=f"{type(e).__name__}: {e}"[:300],
                   trace=traceback.format_exc()[-1200:])
    rec["seconds"] = round(time.time() - t1)
    os.makedirs(E2_DIR, exist_ok=True)
    tmp = f + ".part"
    with open(tmp, "w") as fh:
        json.dump(rec, fh, default=lambda x: x.item() if hasattr(x, "item") else str(x))
    os.replace(tmp, f)


def e2_done(i):
    f = os.path.join(E2_DIR, f"{i:03d}.json")
    if not os.path.exists(f):
        return False
    try:
        return json.load(open(f)).get("status") == "ok"
    except ValueError:
        return False


def run_e2():
    stars = e2_stars()
    todo = [s["row"] for s in stars if not e2_done(s["row"])]
    say(f"B-E2: {len(stars)} stars, {len(stars) - len(todo)} done, {len(todo)} to go")
    tries = {i: 0 for i in todo}
    lock = threading.Lock()
    queue = list(todo)

    def worker():
        while True:
            with lock:
                if not queue:
                    return
                i = queue.pop(0)
            wait_ok(True, "B-E2")
            try:
                subprocess.run([PY, os.path.abspath(__file__), "e2star", str(i)], timeout=CAP_S,
                               stdout=subprocess.DEVNULL, stderr=open(os.path.join(PRIV, "e2_children.log"), "a"))
                why = "" if e2_done(i) else "error"
            except subprocess.TimeoutExpired:
                why = "60-minute cap"
            if why:
                if not (power_ok() and drive_ok()):         # lost power or SSD mid-star: not counted, re-queued
                    with lock:
                        queue.append(i)
                    continue
                tries[i] += 1
                if tries[i] < 2:
                    with lock:
                        queue.append(i)
                else:
                    say(f"B-E2: row {i} could not run after 2 tries ({why}); counted as 'frozen v3 can't run'")
    os.makedirs(PRIV, exist_ok=True)
    th = [threading.Thread(target=worker) for _ in range(WORKERS)]
    for t in th:
        t.start()
    for t in th:
        t.join()
    say("B-E2: finished")


def rules_e2():
    stars = e2_stars()
    recs = []
    for s in stars:
        f = os.path.join(E2_DIR, f"{s['row']:03d}.json")
        recs.append(json.load(open(f)) if os.path.exists(f) else dict(row=s["row"], status="MISSING"))
    d = pd.DataFrame(recs)
    ok = d[d.status == "ok"]
    fakes = ok[ok.v3_class.isin(["planet candidate", "needs follow-up", LFP])] if "v3_class" in ok else ok.iloc[:0]
    fr = fakes[fakes.v3_class == LFP]
    still = fr[fr.get("b3b_class", pd.Series(index=fr.index, dtype=object)) == LFP]
    drop = len(fr) - len(still)
    complete = int((d.status != "MISSING").sum()) == len(stars)
    res = dict(N=len(stars), K=E2_K, ran=int(len(ok)), cannot_run=int((d.status == "ERROR").sum()),
               missing=int((d.status == "MISSING").sum()), fakes=int(len(fakes)), frozen_lfp=int(len(fr)),
               b3b_still_lfp=int(len(still)), drop=int(drop),
               b3b_errors=int(fakes.get("b3b_error", pd.Series(dtype=object)).notna().sum()),
               moved_stage1=int(((fr.get("b3b_aside", pd.Series(dtype=object)).fillna("") != "")
                                 & (fr.get("b3b_class") != LFP)).sum()) if len(fr) else 0,
               moved_stage2=int((fr.get("b3b_sqrtT", pd.Series(dtype=float)).notna()
                                 & (fr.get("b3b_class") != LFP)).sum()) if len(fr) else 0)
    e = fr[fr.eb_comment.astype(bool)] if len(fr) else fr
    res["eb_comment"] = dict(frozen_lfp=int(len(e)), drop=int((e.get("b3b_class") != LFP).sum()) if len(e) else 0)
    res["PASS"] = (drop <= E2_K) if complete else None
    return res


def rules():
    r = dict(E1=rules_e1(), E2=rules_e2())
    os.makedirs(PUB, exist_ok=True)
    with open(os.path.join(PUB, "eb_rules.json.part"), "w") as fh:
        json.dump(r, fh, indent=1, default=float)
    os.replace(os.path.join(PUB, "eb_rules.json.part"), os.path.join(PUB, "eb_rules.json"))
    return r


def run():
    say("run started: B-E1 and B-E2 side by side" + (" (TEST)" if TEST else ""))
    ps = [subprocess.Popen([PY, os.path.abspath(__file__), part], stdout=subprocess.DEVNULL,
                           stderr=open(os.path.join(PRIV, f"{part}_stderr.log"), "a")) for part in ("e1", "e2")]
    for p in ps:
        p.wait()
    r = rules()
    say(f"EB checks finished: B-E1 {r['E1'] and r['E1']['PASS']}, B-E2 {r['E2']['PASS']} (counts in eb_rules.json)")
    with open(os.path.join(PUB, "FINISHED"), "w") as fh:
        fh.write(time.strftime("%Y-%m-%d %H:%M") + "\n")


if __name__ == "__main__":
    os.makedirs(PRIV, exist_ok=True)
    cmd = sys.argv[1]
    if cmd == "e2star":
        e2_star(int(sys.argv[2]))
    else:
        {"run": run, "e1": run_e1, "e2": run_e2,
         "rules": lambda: print(json.dumps(rules(), indent=1, default=float))}[cmd]()
