"""All-sectors dev re-run (Julien 2026-12-01, approved): re-run the v3 checks and the baseline (e) version 3 verdict
on the 448 dev stars using more sectors, WITHIN THE APPROVED LIMITS. Change no rules or thresholds.

Approved plan (Julien 2026-12-01):
  - Read-only from the drive (ExoData), one star's files at a time; all results on the Mac; no writes to the drive;
    clean stop if the drive drops (exit 75, progress kept, resumable).
  - The pixel check and detection use up to their approved sector counts (sims/allsectors_revalidation_sim.py,
    decision rule: N_max per part). Odd/even, secondary and density stay at 2 sectors (their stored results from
    the 2-sector baseline) until their own re-validation (sims/allsectors_lc_revalidation_sim.py) passes.
Sector choice (fixed before any result, as the re-validation decision rule): among a star's downloaded SPOC 2-min
sectors, the N with the most transits covered (a transit counts if the light curve has data within ±T14/2 of its
mid-time; ties: lower sector number), from coverage only, never from results.

    python scripts/allsectors_dev_rerun.py detect N_DET [WORKERS]   → OUT/detect.csv   (light curves, SNR, noise tier)
    python scripts/allsectors_dev_rerun.py pixel  N_PIX [WORKERS]   → OUT/pixel.csv, OUT/pixel_sectors.csv (only if N_PIX > 2)
    python scripts/allsectors_dev_rerun.py verdict [--lc]           → OUT/verdicts.csv, OUT/SUMMARY.md (scorecard)
    python scripts/allsectors_dev_rerun.py lc 0 WORKERS --n-sec 4 --n-dens 16          → OUT2/lc.csv
    python scripts/allsectors_dev_rerun.py verdict --n-det 16 --n-pix 2 --lc --n-sec 4 --n-dens 16
                                                                    → OUT2/verdicts.csv, OUT2/SUMMARY.md
    python scripts/allsectors_dev_rerun.py oe 0 WORKERS --n-oe 8                       → OUT3/oe.csv
    python scripts/allsectors_dev_rerun.py verdict --n-det 16 --n-pix 2 --lc --n-sec 4 --n-dens 16 --n-oe 8
                                                                    → OUT3/verdicts.csv, OUT3/SUMMARY.md
OUT = results/allsectors_dev_rerun_2026-12-01/   OUT2 = results/allsectors_dev_rerun_2026-12-02/ (second re-run)
OUT3 = results/allsectors_dev_rerun_2026-12-06/ (third re-run, Julien 2026-12-06: odd/even up to 8 sectors after its
re-validation passed at 4 and 8; 16-sector stage skipped. oe: odd/even version 3 on the N_OE chosen sectors with the
baseline's inputs, see oe_one; everything else exactly as the second re-run.)

Second re-run (Julien 2026-12-02, after the light-curve re-validation: secondary N_max 4, density N_max 16;
odd/even stays at 2 until its own re-validation finishes): lc reads all of a star's light curves (read-only, one
star at a time), chooses sectors by coverage as above, refits with the frozen v2 pipeline (unchanged), and runs
  secondary: v3_lc_checks.secondary_v3b(t, f, popt, TEFF) on the N_SEC-sector cleaned light curve (as the baseline,
             scripts/v3_dev_checks.run_check 'secondary2');
  density:   the N_DENS-sector fit's transit density (rho, sigma_rho), status by gaia_v3.density_status (the v2 rule)
             with the baseline's catalogue side: v2 header log g / radius for "v2 (header/TIC)" stars, the same Gaia
             fallback (gaia_v3.gaia_star on the 2026-11-28 snapshot) for Gaia-source stars; stars with no stellar
             values in the baseline keep the baseline density result.
Odd/even, size, Gaia, v2 checks: baseline results. Detection/tier: the 2026-12-01 detect run (16). Pixel: baseline (2).

detect: the frozen v2 pipeline (pipeline.analyze_star, unchanged, period hint as the baseline prep) on the chosen
  sectors, read from local files instead of MAST (pipeline.download is replaced in this process only; pipeline.py is
  not edited). SNR: the same formula as pipeline.vet_star (depth / (std out of transit / √n in transit)). Noise tier:
  two_tier_threshold_sim.beta2h / tier_of on the cleaned all-sector light curve (docs/v3_rules.md R2 thresholds,
  unchanged). Thresholds: normal 11.6 (follow-up band 10.0–11.6), strict 25.5 — scripts/v3_verdict.py, unchanged.
pixel: scripts/v3_pixel_check.pixel_v3 on the chosen pixel files; status = version 2 (combine, single_fail=False),
  exactly as scripts/v3_pixel_dev.py. With PIX_VERSION=3 (only after sims/pixel_v3c_sim.py passed every rule at every
  N): status_v3 = version 3 (combined offset) is stored too and used by the verdict; status_v2 is kept for the record.
verdict: scripts/v3_dev_rerun.assemble on the baseline inputs (2-sector prepared light curves on the drive,
  stored check results), then SNR / tier / beta replaced by detect, and the pixel status by pixel when N_PIX > 2;
  v3_verdict.verdict version 3, unchanged. --lc (second re-run, only after the light-curve re-validation passes):
  not implemented until then.
Never opens anything under data/blind_v3* (the 2-sector scripts' blind_v3 assertion reads that file, so this
script reads the dev result files directly instead; its star list is the 448 dev stars of the download status).
Names printed: only known planets.
"""
import os, sys, io, re, time, glob, contextlib, warnings, argparse
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
warnings.filterwarnings("ignore")
sys.path[:0] = [".", "scripts", "sims"]
import numpy as np
import pandas as pd
import exodata as X

OUT = os.environ.get("RERUN_OUT", "results/allsectors_dev_rerun_2026-12-01")   # RERUN_OUT / RERUN_ONLY: tests only
OUT2 = os.environ.get("RERUN_OUT2", "results/allsectors_dev_rerun_2026-12-02")  # second re-run (--lc): lc.csv, verdicts, SUMMARY
OUT3 = os.environ.get("RERUN_OUT3", "results/allsectors_dev_rerun_2026-12-06")  # third re-run (--n-oe > 2): oe.csv, verdicts, SUMMARY
DL = "results/allsectors_download_2026-11-30"
TESS_DRIVE = os.path.join(X.LK_CACHE, "mastDownload", "TESS")
TESS_MAC = os.path.expanduser("~/.lightkurve/cache/mastDownload/TESS")   # the one star finished in Mac mode
PREP = os.path.join(X.PREPARED, "v3dev_raw")                               # 2-sector baseline prep (read only)
BASE = "results/v3_dev_verdict_2026-11-30_e3/verdicts.csv"
DEV_RESULTS = ["results/devfull93_multistart_2026-11-25.csv", "results/devfull200_multistart_2026-11-25.csv",
               "results/blind_v2_results_2026-11-25.csv"]
EXIT_DRIVE = 75
_LOCK = None


def stars():
    s = pd.read_csv(os.path.join(DL, "status.csv"))
    s = s.drop_duplicates("star", keep="last")
    inp = pd.read_csv(os.path.join(DL, "pixel_inputs.csv"))
    cen = pd.read_csv(os.path.join(DL, "sector_census.csv"))[["star", "tic"]].drop_duplicates("star")
    s = s[["kind", "star", "targets"]].merge(cen, on="star", how="left")
    # the star's own TIC: the census TIC (by TIC ID); stars found only by position search: first listed target
    s["tic"] = [int(c) if c == c and c > 0 else int(str(t).split()[0]) for c, t in zip(s.tic, s.targets)]
    return s.merge(inp, on="star", how="left")


def p_hints():
    import dev_set
    return {star: P for star, P, *_ in dev_set.targets() + dev_set.dev3_targets() + dev_set.blind_targets()}


def index_files():
    """{tic: {sector: {'lc': path, 'tp': path}}} from the drive (one directory listing) and the Mac cache."""
    idx = {}
    for root in (TESS_DRIVE, TESS_MAC):
        if not os.path.isdir(root):
            continue
        for d in os.listdir(root):
            m = re.match(r"tess\d+-s(\d{4})-(\d{16})-\d{4}-s$", d)
            if not m:
                continue
            sec, tic = int(m.group(1)), int(m.group(2))
            for kind, suf in (("lc", "_lc.fits"), ("tp", "_tp.fits")):
                p = os.path.join(root, d, d + suf)
                if os.path.exists(p):
                    idx.setdefault(tic, {}).setdefault(sec, {}).setdefault(kind, p)
    return idx


def n_transits(t, t0, P, T14):
    t = t[np.isfinite(t)]
    if t.size == 0:
        return 0
    n = np.arange(np.ceil((t.min() - t0) / P), np.floor((t.max() - t0) / P) + 1)
    mids = t0 + n * P
    ts = np.sort(t)
    i = np.searchsorted(ts, mids - T14 / 2)
    j = np.searchsorted(ts, mids + T14 / 2)
    return int(((j - i) > 0).sum())


def choose(cov, n):
    """cov: {sector: transits}. The n sectors with most transits; ties lower sector. Returned in sector order."""
    best = sorted(cov, key=lambda s: (-cov[s], s))[:n]
    return sorted(best)


def _init(lock):
    global _LOCK
    _LOCK = lock


def _read(paths, reader):
    """Read files one star at a time (a lock shared by all workers); the drive must be present for drive paths."""
    with _LOCK:
        if any(p.startswith(X.VOLUME) for p in paths) and not X.available():
            raise X.DriveMissing("drive not available")
        out = []
        for p in paths:
            try:
                out.append(reader(p))
            except OSError:
                if p.startswith(X.VOLUME) and not X.available():
                    raise X.DriveMissing("drive dropped while reading")
                raise
        return out


# ------------------------------------------------------------------------------------------------ detect
def detect_one(job):
    import lightkurve as lk
    import pipeline as pl
    from two_tier_threshold_sim import beta2h, tier_of
    from v3_lc_checks import t14_of
    star, kind, tic, t0, P, T14, hint, files, nmax = job
    rec = dict(star=star, kind=kind, n_available=len(files))
    t1 = time.time()
    try:
        if not files:
            raise ValueError("no light-curve files")
        lcs_all = _read([files[s] for s in sorted(files)], lambda p: lk.read(p))
        cov = {s: n_transits(np.asarray(l.time.value, float), t0, P, T14) for s, l in zip(sorted(files), lcs_all)}
        use = choose(cov, nmax)
        rec.update(sectors_used=" ".join(map(str, use)), n_used=len(use), transits_used=sum(cov[s] for s in use))
        lcs = [l for s, l in zip(sorted(files), lcs_all) if s in use]
        orig = pl.download
        pl.download = lambda name, n_sectors=1, **k: lcs
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                r = pl.analyze_star(star, n_sectors=len(lcs), verbose=False, vet=False, period_hint=hint)
        finally:
            pl.download = orig
        lc = r["lc"]
        popt = np.array([r[n][0] for n in pl.PARAM_NAMES], float)
        t = np.asarray(lc.time.value, float); f = np.asarray(lc.flux.value, float)
        model = pl.transit_model(t, *popt)                       # SNR exactly as pipeline.vet_star
        in_tr = model < 1
        depth = 1 - model.min()
        snr = depth / (np.std(f[~in_tr]) / np.sqrt(in_tr.sum()))
        T14f = t14_of(popt)
        try:
            beta, M = beta2h(t, f, popt[0], popt[1], T14f)
        except (IndexError, ValueError):
            beta, M = np.nan, 0
        rec.update(status="ok", snr=float(snr), beta_2h=float(beta), n_bins=int(M), tier=tier_of(beta, M),
                   t0=popt[0], P=popt[1], rprs=popt[2], aRs=popt[3], b=popt[4], n_points=int(t.size))
    except X.DriveMissing as e:
        rec.update(status="DRIVE_MISSING", error=str(e))
    except Exception as e:
        rec.update(status="ERROR", error=f"{type(e).__name__}: {e}"[:200])
    rec["seconds"] = round(time.time() - t1, 1)
    return rec


# ------------------------------------------------------------------------------------------------ pixel
def pixel_one(job):
    import lightkurve as lk
    from v3_pixel_check import pixel_v3, combine, sector_rows
    from v3_pixel_dev import neighbours
    star, kind, tic, t0, P, T14, depth, files, nmax = job
    rec = dict(star=star, kind=kind, n_available=len(files))
    srows = []
    try:
        lcs_t = _read([files[s]["lc"] for s in sorted(files) if "lc" in files[s]],
                      lambda p: np.asarray(lk.read(p).time.value, float))
        lsec = [s for s in sorted(files) if "lc" in files[s]]
        cov = {s: n_transits(tt, t0, P, T14) for s, tt in zip(lsec, lcs_t)}
        cov = {s: c for s, c in cov.items() if "tp" in files[s]}
        use = choose(cov, nmax)
        rec.update(sectors_used=" ".join(map(str, use)), n_used=len(use))
        tpfs = _read([files[s]["tp"] for s in use], lambda p: lk.read(p))
        nb = neighbours(tpfs[0]) if tpfs else []
        ver = int(os.environ.get("PIX_VERSION", "2"))           # 3 only if sims/pixel_v3c_sim.py passed every rule
        r = pixel_v3(tpfs, tic, t0, P, T14, depth, nb, version=3 if ver == 3 else 2)
        srows = [dict(star=star, kind=kind, **x) for x in sector_rows(r)]
        rec.update(status="ok", status_v2=combine(r["sectors"], single_fail=False)[0], detail=r["detail"],
                   match=f"TIC {r['match']['tic']} ({r['match']['dist_px']:.2f} px)" if r["match"] else "")
        if ver == 3:
            rec.update(status_v3=r["status"], pix_version=3)
    except X.DriveMissing as e:
        rec.update(status="DRIVE_MISSING", detail=str(e))
    except Exception as e:
        rec.update(status="ERROR", detail=f"{type(e).__name__}: {e}"[:200])
    return rec, srows


# ------------------------------------------------------------------------------------------------ lc (second re-run)
def _fit(lcs, star, hint):
    import pipeline as pl
    orig = pl.download
    pl.download = lambda name, n_sectors=1, **k: lcs
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            return pl.analyze_star(star, n_sectors=len(lcs), verbose=False, vet=False, period_hint=hint)
    finally:
        pl.download = orig


def lc_one(job):
    """Second re-run (Julien 2026-12-02): secondary (b) on the N_SEC chosen sectors, density on the N_DENS chosen
    sectors. Same functions as the 2-sector baseline: v3_lc_checks.secondary_v3b on the cleaned light curve and the
    fit (as scripts/v3_dev_checks.run_check 'secondary2'); the transit density (rho, sigma_rho) from
    pipeline.analyze_star (the value pipeline.density_check uses). Catalogue side and status rule: verdict --lc."""
    import lightkurve as lk
    import pipeline as pl
    from v3_lc_checks import secondary_v3b
    star, kind, tic, t0, P, T14, hint, files, (n_sec, n_dens) = job
    rec = dict(star=star, kind=kind, n_available=len(files))
    t1 = time.time()
    try:
        if not files:
            raise ValueError("no light-curve files")
        secs = sorted(files)
        lcs_all = _read([files[s] for s in secs], lambda p: lk.read(p))
        cov = {s: n_transits(np.asarray(l.time.value, float), t0, P, T14) for s, l in zip(secs, lcs_all)}
        fits = {}
        for nm, n in (("sec", n_sec), ("dens", n_dens)):
            use = choose(cov, n)
            key = tuple(use)
            if key not in fits:
                fits[key] = _fit([l for s, l in zip(secs, lcs_all) if s in use], star, hint)
            rec[f"{nm}_sectors"] = " ".join(map(str, use)); rec[f"{nm}_n"] = len(use)
            r = fits[key]
            info = r.get("star_info", {}) or {}
            if nm == "sec":
                lc = r["lc"]
                popt = np.array([r[x][0] for x in pl.PARAM_NAMES], float)
                teff = info.get("TEFF")
                s = secondary_v3b(np.asarray(lc.time.value, float), np.asarray(lc.flux.value, float), popt,
                                  float(teff) if teff is not None else np.nan)
                rec.update(sec_v3=s["status"], sec_detail=s["detail"], sec_z=s["z"], sec_depth_ppm=s["depth_ppm"],
                           sec_sigma_ppm=s["sigma_ppm"], sec_limit_ppm=s["limit_ppm"])
            else:
                rho, rho_err = r["density"]
                rec.update(rho_fit=float(rho), rho_fit_err=float(rho_err), logg_hdr=info.get("LOGG"),
                           rad_hdr=info.get("RADIUS"))
        rec["status"] = "ok"
    except X.DriveMissing as e:
        rec.update(status="DRIVE_MISSING", error=str(e))
    except Exception as e:
        rec.update(status="ERROR", error=f"{type(e).__name__}: {e}"[:200])
    rec["seconds"] = round(time.time() - t1, 1)
    return rec


def oe_one(job):
    """Third re-run (Julien 2026-12-06): odd/even (a) version 3 on the N_OE chosen sectors. Same inputs as the
    2-sector baseline (scripts/v3_dev_prep.py --raw + scripts/v3_dev_checks.run_check 'oddeven3'): the uncleaned
    per-sector light curves the frozen v2 fit read (r['raw_lcs']), the cleaning parameters of its final cleaning
    call (pipeline.clean wrapped in this process only; pipeline.py unchanged), stitch = more than one sector."""
    import lightkurve as lk
    import pipeline as pl
    from v3_lc_checks import oddeven_v3c
    star, kind, tic, t0, P, T14, hint, files, n_oe = job
    rec = dict(star=star, kind=kind, n_available=len(files))
    t1 = time.time()
    calls = []
    orig_clean = pl.clean

    def spy(lc, *a, **k):
        if k.get("period") is not None:
            calls.append(tuple(pl.plain(k[n]) for n in ("period", "t0", "duration")))
        return orig_clean(lc, *a, **k)
    try:
        if not files:
            raise ValueError("no light-curve files")
        secs = sorted(files)
        lcs_all = _read([files[s] for s in secs], lambda p: lk.read(p))
        cov = {s: n_transits(np.asarray(l.time.value, float), t0, P, T14) for s, l in zip(secs, lcs_all)}
        use = choose(cov, n_oe)
        pl.clean = spy
        try:
            r = _fit([l for s, l in zip(secs, lcs_all) if s in use], star, hint)
        finally:
            pl.clean = orig_clean
        popt = np.array([r[x][0] for x in pl.PARAM_NAMES], float)
        lcs = r["raw_lcs"]
        raw = [(np.asarray(l.time.value, float), np.asarray(l.flux.value), np.asarray(l.flux_err.value),
                int(l.meta.get("SECTOR") or j)) for j, l in enumerate(lcs)]
        o = oddeven_v3c(raw, tuple(np.array(calls[-1], float)), popt, stitch=len(lcs) > 1, fmt=lcs[0].time.format)
        rec.update(oe_sectors=" ".join(map(str, use)), oe_n=len(use), oe_v3=o["status"], oe_detail=o["detail"],
                   oe_z=o["z"], oe_D=o["D"], oe_sigma=o["sigma"], oe_var_flag=o.get("var_flag"),
                   oe_n_events=o.get("n_events"))
        rec["status"] = "ok"
    except X.DriveMissing as e:
        rec.update(status="DRIVE_MISSING", error=str(e))
    except Exception as e:
        rec.update(status="ERROR", error=f"{type(e).__name__}: {e}"[:200])
    rec["seconds"] = round(time.time() - t1, 1)
    return rec


def run(mode, nmax, workers):
    from multiprocessing import Pool, Manager
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join({"lc": OUT2, "oe": OUT3}.get(mode, OUT), f"{mode}.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    done = set(pd.read_csv(out).query("status == 'ok'").star) if os.path.exists(out) else set()
    S = stars()
    idx = index_files()
    hints = p_hints()
    jobs = []
    for _, r in S.iterrows():
        if r.star in done or not np.isfinite(r.P):
            continue
        if os.environ.get("RERUN_ONLY") and r.star not in os.environ["RERUN_ONLY"].split(","):
            continue
        tic = int(r.tic)
        f = idx.get(tic, {})
        if mode in ("detect", "lc", "oe"):
            jobs.append((r.star, r.kind, tic, r.t0, r.P, r.T14, hints.get(r.star, r.P),
                         {s: v["lc"] for s, v in f.items() if "lc" in v}, nmax))
        else:
            jobs.append((r.star, r.kind, tic, r.t0, r.P, r.T14, r.depth, f, nmax))
    print(time.strftime("%H:%M"), f"{mode}: {len(done)} done, {len(jobs)} to go, N_max {nmax}, {workers} workers", flush=True)
    known = set(S[S.kind == "known planet"].star)
    stop = False
    with Manager() as man:
        lock = man.Lock()
        with Pool(workers, initializer=_init, initargs=(lock,)) as p:
            fn = {"detect": detect_one, "pixel": pixel_one, "lc": lc_one, "oe": oe_one}[mode]
            for res in p.imap_unordered(fn, jobs):
                rec, srows = res if mode == "pixel" else (res, [])
                if rec["status"] == "DRIVE_MISSING":
                    stop = True
                    print(time.strftime("%H:%M"), "DRIVE MISSING — stopping drive reads cleanly; progress kept", flush=True)
                    p.terminate()
                    break
                pd.DataFrame([rec]).to_csv(out, mode="a", header=not os.path.exists(out), index=False)
                if srows:
                    so = os.path.join(OUT, "pixel_sectors.csv")
                    pd.DataFrame(srows).to_csv(so, mode="a", header=not os.path.exists(so), index=False)
                nm = rec["star"] if rec["star"] in known else f"({rec['kind']})"
                print(time.strftime("%H:%M"), nm, rec["status"], rec.get("n_used", ""), rec.get("tier", rec.get("status_v2", "")),
                      f"SNR {rec['snr']:.1f}" if "snr" in rec and rec.get("snr") == rec.get("snr") else "", flush=True)
    if stop:
        sys.exit(EXIT_DRIVE)
    d = pd.read_csv(out)
    print(time.strftime("%H:%M"), f"{mode} finished: {d.status.value_counts().to_dict()}", flush=True)


# ------------------------------------------------------------------------------------------------ verdict
def dev_v2_rows():
    d = pd.concat([pd.read_csv(f, keep_default_na=False, na_values=[""]) for f in DEV_RESULTS], ignore_index=True)
    return d.drop_duplicates(["kind", "star"])


def scorecard(cls, is_planet, v2=False):
    """cls: series of classes (v2: 'FP' / 'candidate'). → dict of counts and rates."""
    pl_ = cls[is_planet]; fp = cls[~is_planet]
    if v2:
        cand_pl, cand_fp = int((pl_ == "candidate").sum()), int((fp == "candidate").sum())
        pl_fp, fp_fp = int((pl_ == "FP").sum()), int((fp == "FP").sum())
        fu = 0
    else:
        cand_pl, cand_fp = int((pl_ == "planet candidate").sum()), int((fp == "planet candidate").sum())
        pl_fp, fp_fp = int((pl_ == "likely false positive").sum()), int((fp == "likely false positive").sum())
        fu = int((cls == "needs follow-up").sum())
    n_pl, n_fp, n = len(pl_), len(fp), len(cls)
    pct = lambda k, m: f"{k}/{m} = {100 * k / m:.1f}%" if m else "—"
    return {"planets called fake (likely FP)": pct(pl_fp, n_pl), "fakes caught (likely FP)": pct(fp_fp, n_fp),
            "fakes passed as candidate": pct(cand_fp, n_fp), "planets as candidate": pct(cand_pl, n_pl),
            "reliability (candidates that are planets)": pct(cand_pl, cand_pl + cand_fp),
            "needs follow-up rate": pct(fu, n) if not v2 else "— (v2 has no follow-up class)"}


GAIA_SOURCES = ("Gaia FLAME", "v2 radius; density from Gaia FLAME", "Gaia GSP-Phot + MS mass")


def gaia_RM():
    """{(kind, star): (R, M, source)} for dev stars whose baseline density used the Gaia fallback, recomputed with
    the same gaia_v3 helpers (gaia_match, gaia_star) on its local snapshot (no network). gaia_v3.check() is not
    called: its blind_v3 assertion opens data/blind_v3.csv."""
    import gaia_v3 as G
    d = G.dev_rows()
    d["tic"] = pd.read_csv(f"{G.SNAP}/dev_rows_tic.csv")["tic"].to_numpy()
    base = pd.read_csv("results/gaia_v3_dev_2026-11-28_g2v2/checks.csv")
    want = set(zip(base[base.stellar_source.isin(GAIA_SOURCES)].kind, base[base.stellar_source.isin(GAIA_SOURCES)].star))
    tic, gaia, ap = pd.read_csv(f"{G.SNAP}/tic.csv"), G._load("I_355_gaiadr3"), G._load("I_355_paramp")
    out = {}
    for _, r in d.iterrows():
        if (r.kind, r.star) not in want or not np.isfinite(r.tic):
            continue
        tr = tic[tic["ID"] == r.tic]
        g = G.gaia_match(tr.iloc[0], gaia) if len(tr) else None
        R, M, src, _ = G.gaia_star(g, ap)
        if R is not None:
            out[(r.kind, r.star)] = (R, M, src)
    return out


def lc_density(s, L, grm, key):
    """Density status on the N_DENS-sector fit, catalogue side exactly as the baseline (gaia_v3.check): v2 header
    log g / radius for 'v2 (header/TIC)' stars, the Gaia fallback (R, M → log g) for Gaia-source stars.
    → (status, detail) or None (keep the baseline result: no stellar values in the baseline)."""
    from gaia_v3 import density_status, G_CGS, MSUN, RSUN
    src = s.get("stellar_source")
    rho, err = float(L.rho_fit), float(L.rho_fit_err)
    if src == "v2 (header/TIC)":
        logg, R = pd.to_numeric(L.logg_hdr, errors="coerce"), pd.to_numeric(L.rad_hdr, errors="coerce")
        if not (np.isfinite(logg) and np.isfinite(R)):
            return None
    elif src in GAIA_SOURCES and key in grm:
        R, M, _ = grm[key]
        logg = np.log10(G_CGS * M * MSUN / (R * RSUN) ** 2)
    else:
        return None
    if not (np.isfinite(rho) and np.isfinite(err) and rho > 0):
        return "CANNOT_RUN", "no transit density from the fit"
    return density_status(rho, err, logg, R)


def verdict(n_det, n_pix, lc=False, n_sec=2, n_dens=2, n_oe=2):
    import v3_verdict as V
    from v3_dev_rerun import assemble, _get, comment_label, PLANETS, V2_FP, IN
    from v3_eb_xmatch import rows_for
    X.require()
    det = pd.read_csv(os.path.join(OUT, "detect.csv")).drop_duplicates("star", keep="last").set_index("star")
    pix = None
    if n_pix > 2 and os.path.exists(os.path.join(OUT, "pixel.csv")):
        pix = pd.read_csv(os.path.join(OUT, "pixel.csv")).drop_duplicates("star", keep="last").set_index("star")
    lcr, grm = None, {}
    if lc:
        lcr = pd.read_csv(os.path.join(OUT2, "lc.csv")).drop_duplicates("star", keep="last").set_index("star")
        grm = gaia_RM()
    oer = None
    if n_oe > 2:
        oer = pd.read_csv(os.path.join(OUT3, "oe.csv")).drop_duplicates("star", keep="last").set_index("star")
    v2 = dev_v2_rows()
    t = {k: pd.read_csv(f, keep_default_na=False, na_values=[""]).drop_duplicates(["kind", "star"]) for k, f in IN.items()}
    snap_old, snap_new = "data/v3_eb_xmatch_2026-11-30", "data/v3_eb_xmatch_2026-12-01"
    dev = set(stars().star)
    recs = []
    for _, r in v2.iterrows():
        v2row = r.to_dict(); kind, star = v2row["kind"], v2row["star"]
        if star not in dev:
            continue
        rec = dict(kind=kind, star=star, is_planet=kind in PLANETS, v2_verdict=v2row.get("verdict"),
                   v2_testable=not (isinstance(v2row.get("error"), str) and v2row.get("error")))
        f = os.path.join(PREP, star.replace(" ", "_") + ".npz")
        if not os.path.exists(f):
            rec.update(v3_class="NOT_TESTABLE", why="no prepared light curve"); recs.append(rec); continue
        try:
            z = np.load(f, allow_pickle=False)
            s = assemble(v2row, *(_get(t[k], kind, star) for k in ("sec", "oe", "pix", "gaia")), z=z)
            rec.update(snr_2sec=s.get("snr"), tier_2sec=s.get("tier"), pix_2sec=s.get("pix_status"))
            if star in det.index and det.loc[star, "status"] == "ok":
                d = det.loc[star]
                s.update(snr=float(d.snr), tier=d.tier, beta_2h=float(d.beta_2h), n_bins=int(d.n_bins))
                rec.update(det_sectors=int(d.n_used))
            else:
                rec.update(det_sectors="baseline (all-sectors detect failed)")
            if pix is not None and star in pix.index and pix.loc[star, "status"] == "ok":
                pr = pix.loc[star]
                m = re.match(r"TIC (\d+)", str(pr.get("match", "")))
                st = pr.status_v3 if "status_v3" in pr.index and isinstance(pr.status_v3, str) else pr.status_v2
                s.update(pix_status=st, pix_match_tic=int(m.group(1)) if m else None)
                rec.update(pix_sectors=int(pr.n_used))
            rec.update(sec_2sec=s.get("sec_status"), dens_2sec=s.get("dens_status"))
            if lcr is not None and star in lcr.index and lcr.loc[star, "status"] == "ok":
                L = lcr.loc[star]
                s.update(sec_status=L.sec_v3, sec_z=L.sec_z, sec_depth_ppm=L.sec_depth_ppm,
                         sec_sigma_ppm=L.sec_sigma_ppm, sec_limit_ppm=L.sec_limit_ppm)
                rec.update(sec_sectors=int(L.sec_n))
                dd = lc_density(s, L, grm, (kind, star))
                if dd is not None:
                    from v3_dev_rerun import sigma_from
                    s.update(dens_status=dd[0], dens_sigma=sigma_from(dd[1]))
                    rec.update(dens_sectors=int(L.dens_n))
                else:
                    rec.update(dens_sectors="baseline (no stellar values)")
            elif lcr is not None:
                rec.update(sec_sectors="baseline (all-sectors lc failed)", dens_sectors="baseline (all-sectors lc failed)")
            rec.update(oe_2sec=s.get("oe_status"))
            if oer is not None and star in oer.index and oer.loc[star, "status"] == "ok":
                O = oer.loc[star]
                s.update(oe_status=O.oe_v3, oe_z=O.oe_z, oe_D=O.oe_D, oe_sigma=O.oe_sigma,
                         oe_var_flag=str(O.oe_var_flag) == "True")
                rec.update(oe_sectors=int(O.oe_n))
            elif oer is not None:
                rec.update(oe_sectors="baseline (all-sectors odd/even failed)")
            cls, strong, fu = V.verdict(s, 3)
            if cls != "planet candidate":
                snap = snap_old if os.path.exists(os.path.join(snap_old, star.replace(" ", "_") + ".json")) else snap_new
                s["cat_rows"], _, errs = rows_for(star, s["depth"], snap)
            lab, why = V.fp_label(s, 3)
            rec.update({k: s.get(k) for k in ("sec_status", "oe_status", "pix_status", "dens_status", "size_status", "tier",
                                              "beta_2h", "snr")})
            rec.update(v3_class=cls, strong="; ".join(strong), followup="; ".join(fu), flags="; ".join(V.flags_v3(s)),
                       label=lab, label_why=why, comment_label=comment_label(v2row.get("Comments")))
        except X.DriveMissing:
            print("DRIVE MISSING during verdict — stopping cleanly"); sys.exit(EXIT_DRIVE)
        except Exception as e:
            rec.update(v3_class="ERROR", why=f"{type(e).__name__}: {e}"[:200])
        recs.append(rec)
    d = pd.DataFrame(recs)
    od = OUT3 if n_oe > 2 else (OUT2 if lc else OUT)
    d.to_csv(os.path.join(od, "verdicts.csv"), index=False)
    base = pd.read_csv(BASE)
    ok = d[d.v3_class.isin(["planet candidate", "needs follow-up", "likely false positive"])]
    b = base[base.star.isin(ok.star) & base.v3_class.isin(["planet candidate", "needs follow-up", "likely false positive"])]
    v2s = ok[ok.v2_testable]
    v2c = v2s.v2_verdict.map(lambda v: "FP" if v == V2_FP else "candidate")
    cols = {"v2 (frozen)": scorecard(v2c, v2s.is_planet, v2=True),
            "v3 baseline (2 sectors)": scorecard(b.v3_class, b.is_planet.astype(bool))}
    if lc:
        p1 = pd.read_csv(os.path.join(OUT, "verdicts.csv"))
        p1 = p1[p1.star.isin(ok.star) & p1.v3_class.isin(["planet candidate", "needs follow-up", "likely false positive"])]
        cols["v3 2026-12-01 (detection 16)"] = scorecard(p1.v3_class, p1.is_planet.astype(bool))
    if n_oe > 2:
        p2 = pd.read_csv(os.path.join(OUT2, "verdicts.csv"))
        p2 = p2[p2.star.isin(ok.star) & p2.v3_class.isin(["planet candidate", "needs follow-up", "likely false positive"])]
        cols["v3 2026-12-02 (sec 4, dens 16)"] = scorecard(p2.v3_class, p2.is_planet.astype(bool))
    cols["v3 all sectors (this run)"] = scorecard(ok.v3_class, ok.is_planet)
    sc = pd.DataFrame(cols)
    lim = (f"secondary up to {n_sec} sectors, density up to {n_dens} sectors; odd/even "
           + (f"up to {n_oe} sectors (this run)" if n_oe > 2 else "at 2 (baseline)") if lc
           else "odd/even, secondary, density at 2 sectors (baseline results)")
    L = [f"# All-sectors dev re-run — scorecard ({'2026-12-06, third re-run' if n_oe > 2 else ('2026-12-02, second re-run' if lc else '2026-12-01')})", "",
         f"Approved limits: detection/noise tier up to {n_det} sectors; pixel check up to {n_pix} sectors"
         f"{' (= its validated 2: baseline pixel results kept)' if n_pix <= 2 else ''}; {lim}. "
         "Rules and thresholds unchanged (v3_verdict version 3).", "",
         f"Stars scored: {len(ok)} (v2 testable {len(v2s)}); not testable {int((d.v3_class == 'NOT_TESTABLE').sum())}; "
         f"errors {int((d.v3_class == 'ERROR').sum())}.", "", "```", sc.to_string(), "```", "",
         "## Class changes, baseline → all sectors", "```",
         pd.crosstab(b.set_index('star').v3_class.rename("baseline"),
                     ok.set_index('star').v3_class.rename("all sectors")).to_string(), "```", "",
         "## Tier changes, baseline → all sectors", "```",
         pd.crosstab(ok.tier_2sec.fillna("none").rename("baseline"), ok.tier.fillna("none").rename("all sectors")).to_string(), "```"]
    if lc:
        L += ["", "## Class changes, 2026-12-01 run → this run", "```",
              pd.crosstab(p1.set_index('star').v3_class.rename("2026-12-01"),
                          ok.set_index('star').v3_class.rename("this run")).to_string(), "```",
              "", "## Secondary changes, 2 sectors → this run", "```",
              pd.crosstab(ok.sec_2sec.fillna("none").rename("2 sectors"), ok.sec_status.fillna("none").rename("this run")).to_string(), "```",
              "", "## Density changes, 2 sectors → this run", "```",
              pd.crosstab(ok.dens_2sec.fillna("none").rename("2 sectors"), ok.dens_status.fillna("none").rename("this run")).to_string(), "```"]
    if n_oe > 2:
        L += ["", "## Class changes, 2026-12-02 run → this run", "```",
              pd.crosstab(p2.set_index('star').v3_class.rename("2026-12-02"),
                          ok.set_index('star').v3_class.rename("this run")).to_string(), "```",
              "", "## Odd/even changes, 2 sectors → this run", "```",
              pd.crosstab(ok.oe_2sec.fillna("none").rename("2 sectors"), ok.oe_status.fillna("none").rename("this run")).to_string(), "```"]
    md = "\n".join(L) + "\n"
    open(os.path.join(od, "SUMMARY.md"), "w").write(md)
    print(md)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["detect", "pixel", "lc", "oe", "verdict"])
    ap.add_argument("n", nargs="?", type=int, default=None)
    ap.add_argument("workers", nargs="?", type=int, default=3)
    ap.add_argument("--n-det", type=int); ap.add_argument("--n-pix", type=int); ap.add_argument("--lc", action="store_true")
    ap.add_argument("--n-sec", type=int, default=2); ap.add_argument("--n-dens", type=int, default=2)
    ap.add_argument("--n-oe", type=int, default=2)
    a = ap.parse_args()
    if a.mode in ("detect", "pixel"):
        X.require()
        run(a.mode, a.n, a.workers)
    elif a.mode == "lc":
        X.require()
        run("lc", (a.n_sec, a.n_dens), a.workers)
    elif a.mode == "oe":
        X.require()
        run("oe", a.n_oe, a.workers)
    else:
        verdict(a.n_det, a.n_pix, a.lc, a.n_sec, a.n_dens, a.n_oe)
