"""blind_v3 runner — the frozen v3 on one star list, run once. Written and dev-tested BEFORE the v3-freeze tag.

    python scripts/v3_blind_run.py run --dev-test [WORKERS]   → results/v3_blind_devtest/   (dev stars only)
    python scripts/v3_blind_run.py run [WORKERS]              → results/v3_blind_<date>/    (blind_v3; after the tag)
    python scripts/v3_blind_run.py report [--dev-test]        → verdicts.csv, SUMMARY.md (rebuilt from stars/*.json)

Real mode reads data/blind_v3.csv only after its md5 matches the lock (v3_frozen.BLIND_MD5) and refuses to start
unless HEAD is the v3-freeze tag with a clean tree, and unless no earlier blind run exists (run once). Dev-test mode
never opens data/blind_v3* (it uses dev stars from data/blind_v2.csv, dev data since D1) and writes to its own
folders. Blind stars are never printed: the log shows the row number and the class only.

Per star (one child process each, killed after v3_frozen.STAR_TIMEOUT_S, retried once with twice the time):
  1. fetch   SPOC 2-min light curves of every sector and the target pixel files of the first 2 distinct TPF
             sectors, from MAST (socket timeout NET_TIMEOUT_S, 3 attempts) into DATA (on the Mac; never the drive).
  2. v2      the frozen v2 pipeline (regression.row_for: analyze_star 2 sectors, period hint, vet=True) on the
             first 2 distinct sectors in MAST order — pipeline.download is replaced in this process only by the
             downloaded files in that order; pipeline.py is unchanged. Gives the v2 verdict and the v2 checks, and
             the 2-sector light curve used by the noise tier fallback and the label measures (as v3_dev_prep).
  3. detect / lc / oe  the dev re-run's own functions (allsectors_dev_rerun.detect_one, lc_one, oe_one), unchanged,
             at N_DET / (N_SEC, N_DENS) / N_OE sectors chosen by coverage around the 2-sector fit's ephemeris.
  4. pixel   v3_pixel_check.pixel_v3, version 2, on the 2 pixel files; neighbours from TIC within 60″
             (v3_pixel_dev.neighbours); planet inputs from the 2-sector fit (as v3_pixel_dev.star_inputs).
  5. Gaia    TIC row + Gaia DR3 cone (5″ at the J2016 position) saved as a per-star snapshot, then the same
             per-star steps as gaia_v3.check("v2") (gaia_row below; each step calls the gaia_v3 function).
  6. verdict v3_dev_rerun.assemble on the 2-sector inputs, then SNR/tier, pixel, secondary, density and odd/even
             replaced exactly as allsectors_dev_rerun.verdict; v3_verdict.verdict(s, 3); labels fp_label(s, 3) with
             the catalogue cross-match (v3_eb_xmatch.rows_for) for stars that are not planet candidates.
A stage that errors: detection → the 2-sector SNR/tier (as the dev re-run); density → the 2-sector Gaia-check
density (as the dev re-run); secondary, odd/even, pixel → CANNOT_RUN (recorded). Nothing else is ever substituted.
"""
import os, sys, io, re, json, time, glob, shutil, hashlib, socket, argparse, contextlib, subprocess, warnings, threading
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE, os.path.join(ROOT, "sims")]
import numpy as np
import pandas as pd
import v3_frozen as F

socket.setdefaulttimeout(F.NET_TIMEOUT_S)
DEVTEST_N = int(os.environ.get("V3B_DEVTEST_N", "8"))
EXIT_DISK = 76


# ------------------------------------------------------------------------------------------------ star lists
def dev_test_stars(n=DEVTEST_N):
    """Dev stars only (blind_v2 rows, dev data since D1): the first n/2 FPs and n/2 planets in file order whose
    dev scorecard class exists. Never opens data/blind_v3*."""
    b = pd.read_csv(os.path.join(ROOT, "data/blind_v2.csv"))
    v = pd.read_csv(os.path.join(ROOT, "results/allsectors_dev_rerun_2026-12-06/verdicts.csv"))
    ok = set(v[v.v3_class.isin(["planet candidate", "needs follow-up", "likely false positive"])].star)
    out = []
    for grp, kind in (("FP", "blind FP"), ("CP/KP", "blind planet")):
        g = b[(b.group == grp) & b["TIC ID"].map(lambda t: f"TIC {int(t)}" in ok)].head(n // 2)
        out += [dict(star=f"TIC {int(r['TIC ID'])}", P=float(r["Period (days)"]), kind=kind, TOI=r["TOI"],
                     disposition=r["TFOPWG Disposition"], comment=r["Comments"]) for _, r in g.iterrows()]
    return out


def dev_test_wide(per=2):
    """Wider dev test (V3B_DEVTEST=wide): from the final dev scorecard, in file order, the first `per` stars with each
    of: secondary / odd/even / pixel / density / size / Gaia-orbit FAIL, Gaia orbit WEAK, strict tier, tier 3, needs
    follow-up, plus the `per` + 2 known planets with the most downloaded sectors. Chosen by the dev scorecard's stored
    checks, never by the runner's results. Dev stars only (dev_set lists; never data/blind_v3*)."""
    import dev_set
    v = pd.read_csv(os.path.join(ROOT, "results/allsectors_dev_rerun_2026-12-06/verdicts.csv"))
    v = v[v.v3_class.isin(["planet candidate", "needs follow-up", "likely false positive"])]
    g = pd.read_csv(os.path.join(ROOT, "results/gaia_v3_dev_2026-11-28_g2v2/checks.csv")).drop_duplicates("star")
    v = v.merge(g[["star", "G2 binary"]], on="star", how="left")
    cen = pd.read_csv(os.path.join(ROOT, "results/allsectors_download_2026-11-30/sector_census.csv")).drop_duplicates("star")
    picks = []
    for m in (v.sec_status == "FAIL", v.oe_status == "FAIL", v.pix_status == "FAIL", v.dens_status == "FAIL",
              v.size_status == "FAIL", v["G2 binary"] == "FAIL", v["G2 binary"] == "WEAK", v.tier == "strict",
              v.tier == "tier3", v.v3_class == "needs follow-up"):
        picks += [s for s in v[m].star if s not in picks][:per]
    kp = cen[cen.kind == "known planet"].sort_values("n_avail", ascending=False).star
    picks += [s for s in kp if s not in picks and s in set(v.star)][:per + 2]
    T = {s: (P, kind, toi) for s, P, kind, toi, _ in dev_set.targets() + dev_set.dev3_targets() + dev_set.blind_targets()}
    return [dict(star=s, P=float(T[s][0]), kind=T[s][1], TOI=T[s][2], disposition="", comment="") for s in picks if s in T]


def blind_stars():
    """data/blind_v3.csv after its md5 matches the lock. → list of dicts (never printed)."""
    raw = open(os.path.join(ROOT, F.BLIND_FILE), "rb").read()
    md5 = hashlib.md5(raw).hexdigest()
    if md5 != F.BLIND_MD5:
        sys.exit(f"Refusing: {F.BLIND_FILE} md5 {md5} ≠ lock {F.BLIND_MD5}")
    b = pd.read_csv(io.BytesIO(raw))
    assert len(b) == F.BLIND_ROWS and b["TIC ID"].nunique() == F.BLIND_ROWS
    return [dict(star=f"TIC {int(r['TIC ID'])}", P=float(r["Period (days)"]),
                 kind="blind3 FP" if r["group"] == "FP" else "blind3 planet", TOI=r["TOI"],
                 disposition=r["TFOPWG Disposition"], comment=r["Comments"]) for _, r in b.iterrows()]


def paths(dev):
    if dev:
        out = os.path.join(ROOT, "results/v3_blind_devtest" + ("_wide" if os.environ.get("V3B_DEVTEST") == "wide" else ""))
        data = os.path.expanduser("~/exoplanet-data/v3_blind_devtest")
    else:
        runs = sorted(glob.glob(os.path.join(ROOT, "results/v3_blind_2*")))
        out = runs[0] if runs else os.path.join(ROOT, f"results/v3_blind_{time.strftime('%Y-%m-%d')}")
        data = os.path.expanduser("~/exoplanet-data/v3_blind")
    return out, os.environ.get("V3B_DATA", data)


def star_list(dev):
    if dev:
        return dev_test_wide() if os.environ.get("V3B_DEVTEST") == "wide" else dev_test_stars()
    return blind_stars()


# ------------------------------------------------------------------------------------------------ fetch
def _retry(fn, attempts=3, waits=(30, 90)):
    for a in range(attempts):
        try:
            return fn()
        except Exception:
            if a == attempts - 1:
                raise
            time.sleep(waits[min(a, len(waits) - 1)])


def _first_per_sector(sr):
    """Search result → [(sector, row index)] keeping the first product of each sector, in MAST order
    (exactly pipeline.download's dedupe by the 'mission' column)."""
    seen, keep = set(), []
    for i, m in enumerate(sr.table["mission"]):
        if str(m) not in seen:
            seen.add(str(m))
            keep.append((int(re.search(r"(\d+)", str(m)).group(1)), i))
    return keep


def _local(sr_row, data):
    """Path a lightkurve download_dir download lands at."""
    t = sr_row.table[0]
    return os.path.join(data, "mastDownload", "TESS", str(t["obs_id"]), str(t["productFilename"]))


def fetch(star, data):
    """→ dict(lc=[(sector, path)] in MAST order, tp=[(sector, path)] first 2 distinct sectors in MAST order)."""
    import lightkurve as lk
    man = {}
    for kind, search, n in (("lc", lk.search_lightcurve, None), ("tp", lk.search_targetpixelfile, F.N_PIX)):
        sr = _retry(lambda: search(star, mission="TESS", author="SPOC", exptime=120))
        keep = _first_per_sector(sr) if len(sr) else []
        keep = keep[:n] if n else keep
        got = []
        for sec, i in keep:
            p = _local(sr[i], data)
            if not (os.path.exists(p) and os.path.getsize(p) > 0):
                _retry(lambda: sr[i].download(download_dir=data))
            if os.path.exists(p):
                got.append((sec, p))
        man[kind] = got
    return man


# ------------------------------------------------------------------------------------------------ per-star steps
class _NoLock:
    def __enter__(self): return self
    def __exit__(self, *a): return False


def v2_step(star, P_pub, lc_files):
    """Frozen v2 on the first 2 distinct sectors (MAST order). → (v2 row dict, analyze_star results or None, clean calls)."""
    import lightkurve as lk
    import pipeline as pl
    from regression import row_for
    lcs = [lk.read(p) for _, p in lc_files[:F.N_V2]]
    if not lcs:
        return {"star": star, "error": f"ValueError: No TESS 2-minute data found for {star}"}, None, []
    keep, calls = {}, []
    orig_dl, orig_clean = pl.download, pl.clean

    def spy(lc, *a, **k):
        if k.get("period") is not None:
            calls.append(tuple(pl.plain(k[n]) for n in ("period", "t0", "duration")))
        return orig_clean(lc, *a, **k)
    pl.download = lambda name, n_sectors=1, **k: lcs[:n_sectors]
    pl.clean = spy
    try:
        row = row_for(star, F.N_V2, P_pub, hint=True, extra=lambda r: keep.update(r=r) or {})
    finally:
        pl.download, pl.clean = orig_dl, orig_clean
    return row, keep.get("r"), calls


def prepared(r):
    """The 2-sector prepared light curve exactly as v3_dev_prep.one (--raw) saves it."""
    import pipeline as pl
    lc = r["lc"]
    popt = np.array([r[n][0] for n in pl.PARAM_NAMES], float)
    si = r["star_info"]
    lcs = r["raw_lcs"]
    secs = [int(l.meta.get("SECTOR") or j) for j, l in enumerate(lcs)]
    parts = [(np.asarray(l.time.value, float), np.asarray(l.flux.value), np.asarray(l.flux_err.value)) for l in lcs]
    return dict(t=np.asarray(lc.time.value, float), f=np.asarray(lc.flux.value, float),
                sector=np.asarray(lc["sector"]) if "sector" in lc.colnames else np.zeros(len(lc), int), popt=popt,
                teff=np.nan if si.get("TEFF") is None else si["TEFF"], logg=np.nan if si.get("LOGG") is None else si["LOGG"],
                rad=np.nan if si.get("RADIUS") is None else si["RADIUS"],
                raw_t=np.concatenate([p[0] for p in parts]), raw_f=np.concatenate([p[1] for p in parts]),
                raw_fe=np.concatenate([p[2] for p in parts]),
                raw_sec=np.concatenate([np.full(p[0].size, s) for p, s in zip(parts, secs)]))


def planet_inputs(popt):
    """As v3_pixel_dev.star_inputs (t0, P, T14, depth from the 2-sector fit)."""
    import pipeline as pl
    from report_cards import t14
    p = popt
    inc = np.degrees(np.arccos(min(p[4] / p[3], 1.0)))
    return dict(t0=float(p[0]), P=float(p[1]), T14=float(t14(p[1], p[2], p[3], p[4], inc)),
                depth=float(1 - pl.transit_model(np.array([p[0]]), *p)[0]))


def pixel_step(tic, tp_files, inp):
    import lightkurve as lk
    from v3_pixel_check import pixel_v3, combine
    from v3_pixel_dev import neighbours
    tpfs = [lk.read(p) for _, p in tp_files]
    nb = _retry(lambda: neighbours(tpfs[0])) if tpfs else []
    r = pixel_v3(tpfs, tic, inp["t0"], inp["P"], inp["T14"], inp["depth"], nb, version=F.PIX_VERSION)
    assert r["status"] == combine(r["sectors"], single_fail=False)[0]
    return dict(status_v2=r["status"], detail=r["detail"], n_tpf=len(tpfs), sectors=" ".join(str(s) for s, _ in tp_files),
                match=f"TIC {r['match']['tic']} ({r['match']['dist_px']:.2f} px)" if r["match"] else "")


GAIA_CATS = ["I/355/gaiadr3", "I/355/paramp", "I/358/veb"]


def gaia_fetch(tic, snapdir):
    """Per-star snapshot: TIC row (MAST) and every Gaia catalogue gaia_v3 uses, cone 5″ at the TIC position moved
    to J2016.0 (as gaia_v3.fetch / fetch2; all columns, so the G2 v2 orbit columns are included). Reused if saved."""
    import gaia_v3 as G
    os.makedirs(snapdir, exist_ok=True)
    done = os.path.join(snapdir, "COMPLETE")
    if not os.path.exists(done):
        from astroquery.mast import Catalogs
        from astroquery.vizier import Vizier
        import astropy.units as u
        from astropy.coordinates import SkyCoord
        tr = _retry(lambda: Catalogs.query_criteria(catalog="Tic", ID=int(tic)).to_pandas())
        tr.to_csv(os.path.join(snapdir, "tic.csv"), index=False)
        cats = GAIA_CATS + [f"I/357/{t}" for t in sorted(set(G.SB_TABLES + G.EB_NSS_TABLES + G.OTHER_NSS))]
        if len(tr):
            r = tr.iloc[0]
            pmra = (0 if pd.isna(r["pmRA"]) else r["pmRA"]) / 3.6e6
            pmde = (0 if pd.isna(r["pmDEC"]) else r["pmDEC"]) / 3.6e6
            c = SkyCoord(r["ra"] + 16.0 * pmra / np.cos(np.radians(r["dec"])), r["dec"] + 16.0 * pmde, unit="deg")
            v = Vizier(columns=["**", "+_r"], row_limit=-1)
            v.VIZIER_SERVER, v.TIMEOUT = G.VIZIER, F.NET_TIMEOUT_S
            for cat in cats:
                res = _retry(lambda: v.query_region(c, radius=5 * u.arcsec, catalog=cat))
                parts = []
                for t in res.values():
                    unit = str(t["_r"].unit or "")
                    t = t.to_pandas()
                    t["_r"] = t["_r"] * (60.0 if "arcmin" in unit else (3600.0 if unit == "deg" else 1.0))
                    parts.append(t)
                t = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
                if len(t):
                    t["tic"] = int(tic)
                    t = t[[x for x in t.columns if not x.startswith("corvec")]]
                t.to_csv(os.path.join(snapdir, cat.replace("/", "_") + ".csv"), index=False)
        open(done, "w").write(time.strftime("%Y-%m-%d %H:%M") + "\n")
    return snapdir


def _load(snapdir, name):
    f = os.path.join(snapdir, name + ".csv")
    if not os.path.exists(f) or os.path.getsize(f) < 5:
        return pd.DataFrame(columns=["tic", "Source"])
    return pd.read_csv(f)


def gaia_row(v2row, tic, P_toi, snapdir, label):
    """One star through the per-row body of gaia_v3.check("v2"), with the per-star snapshot. The orbit Monte Carlo
    gets a fresh generator per star (seed gaia_v3.SEED_MC). → (row dict like gaia_v3 checks.csv, (R, M, src) or None)."""
    import gaia_v3 as G
    tic_t = _load(snapdir, "tic")
    gaia, ap = _load(snapdir, "I_355_gaiadr3"), _load(snapdir, "I_355_paramp")
    nss_all = {t: _load(snapdir, f"I_357_{t}") for t in sorted(set(G.SB_TABLES + G.EB_NSS_TABLES + G.OTHER_NSS))}
    nss_all["veb"] = _load(snapdir, "I_358_veb")
    rng = np.random.default_rng(G.SEED_MC)
    o = {}
    tr = tic_t[tic_t["ID"] == tic] if "ID" in tic_t.columns else tic_t.iloc[:0]
    g = G.gaia_match(tr.iloc[0], gaia) if len(tr) else None
    P = pd.to_numeric(v2row.get("period"), errors="coerce")
    if not np.isfinite(P):
        P = P_toi
    o["G1 RUWE"], o["G1 detail"] = G.check_ruwe(g)
    nss = {} if g is None else {t: x[x["Source"] == g["Source"]] for t, x in nss_all.items() if "Source" in x.columns}
    o["G2 binary"], o["G2 detail"], o["G2 label"] = G.check_binary_v2(
        g, P, dict(nss), tr.iloc[0] if len(tr) else None, ap, rng, [], label)
    Rt = tr.iloc[0]["rad"] if len(tr) else np.nan
    Rg = G.gaia_radius_any(g, ap)
    if np.isfinite(Rt) and Rg is not None:
        lr = abs(np.log(Rg / Rt))
        o["G3 radius"], o["G3 detail"] = ("WEAK" if lr > G.LNR_FLAG else "PASS"), f"|ln(R_Gaia/R_TIC)| = {lr:.2f}"
    else:
        o["G3 radius"], o["G3 detail"] = "CANNOT_RUN", "TIC or Gaia radius missing"
    R_, M_, gsrc_, _ = G.gaia_star(g, ap)
    grm = (R_, M_, gsrc_) if R_ is not None else None
    src = str(v2row.get("star_source", ""))
    miss_R, miss_g = "RADIUS=missing" in src, "LOGG=missing" in src
    err = v2row.get("error")
    rprs = pd.to_numeric(v2row.get("Rp/Rs"), errors="coerce")
    crashed = (isinstance(err, str) and err.strip() != "") or not np.isfinite(rprs)
    v2d, v2s = str(v2row.get("check: Density", "")), str(v2row.get("check: Planet size", ""))
    if crashed:
        o["stellar_source"] = "none (no fit)"
        for k in ("density", "size"):
            o[f"v3 {k}"], o[f"v3 {k} detail"] = "CANNOT_RUN", "no fit (v2 run had no result)"
        return o, grm
    o["stellar_source"] = "v2 (header/TIC)"
    if not (miss_R or miss_g):
        o["v3 density"], o["v3 density detail"] = G.V2MAP.get(v2d, "CANNOT_RUN"), str(v2row.get("detail: Density", "")) or "v2"
    if not miss_R:
        o["v3 size"], o["v3 size detail"] = G.V2MAP.get(v2s, "CANNOT_RUN"), str(v2row.get("detail: Planet size", "")) or "v2"
    if miss_R or miss_g:
        R, M, gsrc, why = G.gaia_star(g, ap)
        if R is None:
            if miss_R:
                o["stellar_source"] = "none"
            o["v3 density"], o["v3 density detail"] = "CANNOT_RUN", f"no reliable radius/mass: {why}"
            if miss_R:
                o["v3 size"], o["v3 size detail"] = "CANNOT_RUN", f"no reliable radius: {why}"
        else:
            o["stellar_source"] = gsrc if miss_R else f"v2 radius; density from {gsrc}"
            logg = np.log10(G.G_CGS * M * G.MSUN / (R * G.RSUN) ** 2)
            rf, rfe = (pd.to_numeric(v2row.get(k), errors="coerce") for k in ("density", "density_err"))
            if np.isfinite(rf) and np.isfinite(rfe) and rf > 0:
                st, de = G.density_status(rf, rfe, logg, R)
                o["v3 density"], o["v3 density detail"] = st, de + f" [{gsrc}]"
            else:
                o["v3 density"], o["v3 density detail"] = "CANNOT_RUN", "no transit density from the fit"
            if miss_R:
                st, de = G.size_status(rprs, v2row.get("flags", ""), R)
                o["v3 size"], o["v3 size detail"] = st, de + f" [{gsrc}]"
    return o, grm


def _js(x):
    if isinstance(x, (np.floating, float)):
        return None if not np.isfinite(x) else float(x)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    if isinstance(x, dict):
        return {k: _js(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_js(v) for v in x]
    return x


def star_one(st, data, out):
    """Everything for one star. → record dict (also the v2 row, prefixed v2:)."""
    import allsectors_dev_rerun as A
    import v3_verdict as V
    from v3_dev_rerun import assemble, sigma_from, PLANETS, V2_FP
    from v3_eb_xmatch import rows_for
    A._LOCK = _NoLock()
    star, kind = st["star"], st["kind"]
    rec = dict(star=star, kind=kind, TOI=st["TOI"], disposition=st["disposition"],
               is_planet=kind in PLANETS or kind == "blind3 planet", stage="fetch")
    t1 = time.time()
    man = fetch(star, data)
    if star.startswith("TIC "):
        tic = int(star[4:])
    else:                                      # named star (dev test only): the TIC of its light-curve header
        from astropy.io import fits
        tic = int(fits.getheader(man["lc"][0][1], 0)["TICID"]) if man["lc"] else -1
    rec.update(n_lc_sectors=len(man["lc"]), n_tp_files=len(man["tp"]), lc_sectors_mast_order=" ".join(str(s) for s, _ in man["lc"]))
    rec["stage"] = "v2"
    v2row, r, _ = v2_step(star, st["P"], man["lc"])
    rec.update({f"v2:{k}": v for k, v in v2row.items() if not k.startswith("detail")})
    rec.update(v2_verdict=v2row.get("verdict"), v2_testable=not (isinstance(v2row.get("error"), str) and v2row.get("error")),
               v2_P_match=v2row.get("P match"), v2_v2fp=v2row.get("verdict") == V2_FP)
    if r is None:
        rec.update(v3_class="NOT_TESTABLE", why="no 2-sector v2 fit: " + str(v2row.get("error", ""))[:150], stage="done")
        return rec
    z = prepared(r)
    inp = planet_inputs(z["popt"])
    files = {s: p for s, p in man["lc"]}
    job = (star, kind, tic, inp["t0"], inp["P"], inp["T14"], st["P"], files)
    rec["stage"] = "detect"
    det = A.detect_one(job + (F.N_DET,))
    rec["stage"] = "lc"
    L = A.lc_one(job + ((F.N_SEC, F.N_DENS),))
    rec["stage"] = "oe"
    O = A.oe_one(job + (F.N_OE,))
    rec["stage"] = "pixel"
    try:
        pix = pixel_step(tic, man["tp"], inp) if man["tp"] else dict(status_v2="CANNOT_RUN", detail="no TPF", n_tpf=0, match="")
    except Exception as e:
        pix = dict(status_v2="CANNOT_RUN", detail=f"error: {type(e).__name__}: {e}"[:200], n_tpf=len(man["tp"]), match="")
    rec["stage"] = "gaia"
    snap = gaia_fetch(tic, os.path.join(out, "gaia_snap", f"{tic}"))
    grow, grm = gaia_row(v2row, tic, st["P"], snap, kind)
    rec["stage"] = "verdict"
    s = assemble(v2row, {}, {}, pix, grow, z=z)
    s.update(sec_status="CANNOT_RUN", oe_status="CANNOT_RUN")          # replaced below when their stage ran
    rec.update(snr_2sec=s.get("snr"), tier_2sec=s.get("tier"))
    if det.get("status") == "ok":
        s.update(snr=float(det["snr"]), tier=det["tier"], beta_2h=float(det["beta_2h"]), n_bins=int(det["n_bins"]))
        rec.update(det_sectors=int(det["n_used"]), det_sector_list=det.get("sectors_used"))
    else:
        rec.update(det_sectors="2-sector fallback (detect failed)", det_error=det.get("error"))
    rec.update(pix_sectors=pix.get("sectors", ""), pix_detail=pix.get("detail"))
    rec.update(dens_2sec=s.get("dens_status"))
    if L.get("status") == "ok":
        s.update(sec_status=L["sec_v3"], sec_z=L["sec_z"], sec_depth_ppm=L["sec_depth_ppm"],
                 sec_sigma_ppm=L["sec_sigma_ppm"], sec_limit_ppm=L["sec_limit_ppm"])
        rec.update(sec_sectors=int(L["sec_n"]), sec_detail=L.get("sec_detail"))
        dd = A.lc_density(s, pd.Series(L), {(kind, star): grm} if grm else {}, (kind, star))
        if dd is not None:
            s.update(dens_status=dd[0], dens_sigma=sigma_from(dd[1]))
            rec.update(dens_sectors=int(L["dens_n"]), dens_detail=dd[1])
        else:
            rec.update(dens_sectors="2-sector (no stellar values)")
    else:
        rec.update(sec_sectors="CANNOT_RUN (lc stage failed)", dens_sectors="2-sector fallback (lc stage failed)",
                   lc_error=L.get("error"))
    if O.get("status") == "ok":
        s.update(oe_status=O["oe_v3"], oe_z=O["oe_z"], oe_D=O["oe_D"], oe_sigma=O["oe_sigma"],
                 oe_var_flag=str(O["oe_var_flag"]) == "True")
        rec.update(oe_sectors=int(O["oe_n"]), oe_detail=O.get("oe_detail"))
    else:
        rec.update(oe_sectors="CANNOT_RUN (oe stage failed)", oe_error=O.get("error"))
    cls, strong, fu = V.verdict(s, F.VERDICT_VERSION)
    xerr = ""
    if cls != "planet candidate":
        s["cat_rows"], _, errs = rows_for(star, s["depth"], os.path.join(out, "eb_xmatch"))
        xerr = "; ".join(errs)
    lab, why = V.fp_label(s, F.LABEL_VERSION)
    rec.update({k: s.get(k) for k in ("sec_status", "sec_z", "oe_status", "oe_z", "pix_status", "ruwe_status",
                                      "g2_status", "g3_status", "dens_status", "dens_sigma", "stellar_source",
                                      "size_status", "rp_jup", "tier", "beta_2h", "snr", "grazing", "neighbor",
                                      "centroid", "ls_ratio", "single_sector", "single_event", "P", "depth")})
    rec.update(v3_class=cls, strong="; ".join(strong), followup="; ".join(fu), flags="; ".join(V.flags_v3(s)),
               label=lab, label_why=why, eb_list=V.eb_list_status(lab, s["P"], s["cat_rows"]), xmatch_errors=xerr,
               stage="done", seconds=round(time.time() - t1))
    return rec


# ------------------------------------------------------------------------------------------------ driver
def no_blind_v3_guard():
    """Dev test: any attempt by this process to open a data/blind_v3* file raises (Python audit hook)."""
    def hook(event, args):
        if event == "open" and args and "blind_v3" in os.path.basename(str(args[0])):
            raise PermissionError("dev test must never open data/blind_v3*")
    sys.addaudithook(hook)


def child(i, dev):
    if dev:
        no_blind_v3_guard()
    out, data = paths(dev)
    st = star_list(dev)[i]
    f = os.path.join(out, "stars", f"{i:03d}.json")
    rec = dict(row=i, kind=st["kind"])
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            rec.update(star_one(st, data, out))
        rec["status"] = "ok"
    except Exception as e:
        import traceback
        rec.update(status="ERROR", error=f"{type(e).__name__}: {e}"[:300],
                   trace=traceback.format_exc()[-1500:])
    rec["row"] = i
    tmp = f + ".tmp"
    json.dump(_js(rec), open(tmp, "w"), indent=0, default=str)
    os.replace(tmp, f)


def free_gb(path):
    return shutil.disk_usage(path).free / 1e9


def guards(dev):
    """Real mode: run once, only on the v3-freeze tag, clean tree."""
    if dev:
        return
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    tag = subprocess.run(["git", "rev-parse", "v3-freeze^{commit}"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if not tag or head != tag:
        sys.exit("Refusing: HEAD is not the v3-freeze tag (Julien approves the freeze; the tag comes first).")
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT, capture_output=True,
                           text=True).stdout.strip()
    if dirty:
        sys.exit("Refusing: tracked files changed since the tag.")


def run(dev, workers=3):
    if dev:
        no_blind_v3_guard()
    guards(dev)
    out, data = paths(dev)
    os.makedirs(os.path.join(out, "stars"), exist_ok=True)
    os.makedirs(data, exist_ok=True)
    if not dev:
        lock = os.path.join(out, "RUN_STARTED")
        if os.path.exists(lock) and not os.environ.get("V3B_RESUME"):
            sys.exit(f"Refusing: blind run already started ({lock}). Resume after a crash only: V3B_RESUME=1 (logged).")
        if not os.path.exists(lock):
            head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
            open(lock, "w").write(f"started {time.strftime('%Y-%m-%d %H:%M')} at {head}\n")
        else:
            open(lock, "a").write(f"resumed {time.strftime('%Y-%m-%d %H:%M')} (crash recovery)\n")
    n = len(star_list(dev))
    log = open(os.path.join(out, "run.log"), "a")
    say = lambda m: (log.write(time.strftime("%H:%M ") + m + "\n"), log.flush(), print(time.strftime("%H:%M ") + m, flush=True))

    def status(i):
        f = os.path.join(out, "stars", f"{i:03d}.json")
        return json.load(open(f)).get("status") if os.path.exists(f) else None

    for attempt, tmo in ((1, F.STAR_TIMEOUT_S), (2, 2 * F.STAR_TIMEOUT_S)):
        todo = [i for i in range(n) if status(i) != "ok" and not (attempt == 1 and status(i) is not None)]
        say(f"pass {attempt}: {len(todo)} stars, {workers} workers, timeout {tmo} s, {free_gb(data):.1f} GB free")
        running = {}
        while todo or running:
            while todo and len(running) < workers:
                if free_gb(data) < F.DISK_FLOOR_GB + F.DISK_MARGIN_GB:
                    say(f"STOP: {free_gb(data):.1f} GB free (< {F.DISK_FLOOR_GB} + {F.DISK_MARGIN_GB}); progress kept")
                    for p, _ in running.values():
                        p.wait()
                    sys.exit(EXIT_DISK)
                i = todo.pop(0)
                cmd = [sys.executable, os.path.abspath(__file__), "one", str(i)] + (["--dev-test"] if dev else [])
                running[i] = (subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL), time.time())
            time.sleep(2)
            for i, (p, t0) in list(running.items()):
                if p.poll() is not None:
                    del running[i]
                    say(f"row {i:03d}: {status(i) or 'no result'} " + _cls(out, i))
                elif time.time() - t0 > tmo:
                    p.kill(); p.wait()
                    del running[i]
                    f = os.path.join(out, "stars", f"{i:03d}.json")
                    json.dump(dict(row=i, status="TIMEOUT", error=f"killed after {tmo} s (attempt {attempt})"), open(f, "w"))
                    say(f"row {i:03d}: TIMEOUT after {tmo} s")
    report(dev)


def _cls(out, i):
    f = os.path.join(out, "stars", f"{i:03d}.json")
    if not os.path.exists(f):
        return ""
    r = json.load(open(f))
    return f"{r.get('kind', '')} → {r.get('v3_class', r.get('error', ''))[:80]}"


# ------------------------------------------------------------------------------------------------ report
def _rate(k, n):
    from v3_dev_rerun import _rate as R
    return R(k, n)


def report(dev):
    from allsectors_dev_rerun import scorecard
    out, _ = paths(dev)
    recs = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(out, "stars", "*.json")))]
    d = pd.DataFrame(recs)
    d.to_csv(os.path.join(out, "verdicts.csv"), index=False)
    CL = ["planet candidate", "needs follow-up", "likely false positive"]
    ok = d[d.get("v3_class", pd.Series(dtype=str)).isin(CL)] if "v3_class" in d else d.iloc[:0]
    L = [f"# v3 {'runner dev test (dev stars only)' if dev else 'blind_v3 run'} — {time.strftime('%Y-%m-%d %H:%M')}", "",
         f"Settings: scripts/v3_frozen.py (detection {F.N_DET}, pixel {F.N_PIX} v{F.PIX_VERSION}, secondary {F.N_SEC}, "
         f"density {F.N_DENS}, odd/even {F.N_OE} sectors; v3_verdict version {F.VERDICT_VERSION}).", "",
         f"Stars {len(d)}: scored {len(ok)}; not testable {int((d.get('v3_class') == 'NOT_TESTABLE').sum()) if 'v3_class' in d else 0}; "
         f"errors/timeouts {int((d.status != 'ok').sum())}.", ""]
    if len(ok):
        pl_, fp = ok[ok.is_planet.astype(bool)], ok[~ok.is_planet.astype(bool)]
        L += ["## Pre-registered metrics: share of planets and of FPs in each class (95% Wilson intervals)", "",
              "| class | planets | false positives |", "|---|---|---|"]
        for c in CL:
            L.append(f"| {c} | {_rate(int((pl_.v3_class == c).sum()), len(pl_))} | {_rate(int((fp.v3_class == c).sum()), len(fp))} |")
        v2s = ok[ok.v2_testable.astype(bool)]
        v2c = v2s.v2_verdict.map(lambda v: "FP" if v == "LIKELY FALSE POSITIVE" else "candidate")
        sc = pd.DataFrame({"v2 (frozen), same stars": scorecard(v2c, v2s.is_planet.astype(bool), v2=True),
                           "v3": scorecard(ok.v3_class, ok.is_planet.astype(bool))})
        L += ["", "## Scorecard next to v2 (same stars; for comparison only)", "```", sc.to_string(), "```", "",
              f"v2 period mismatches among scored stars: {int((~ok.v2_P_match.isin(['yes', '½×', '2×'])).sum())} "
              "(counted as run; listed for the reader).", ""]
    if dev:
        L += dev_compare(d)
    md = "\n".join(L) + "\n"
    open(os.path.join(out, "SUMMARY.md"), "w").write(md)
    print(md)


def dev_compare(d):
    """Dev test only: the runner's class vs the final dev scorecard on the same stars."""
    v = pd.read_csv(os.path.join(ROOT, "results/allsectors_dev_rerun_2026-12-06/verdicts.csv"))
    base = os.path.join(ROOT, "results/gaia_v3_dev_2026-11-28_g2v2/checks.csv")
    gb = pd.read_csv(base).drop_duplicates(["kind", "star"]).set_index("star")
    m = d.merge(v, on="star", how="left", suffixes=("", "_dev"))
    L = ["## Dev test: runner vs the final dev scorecard (results/allsectors_dev_rerun_2026-12-06)", "",
         "| row | kind | class (runner) | class (dev) | same | checks that differ |", "|---|---|---|---|---|---|"]
    for _, r in m.iterrows():
        diff = [k for k in ("sec_status", "oe_status", "pix_status", "dens_status", "size_status", "tier")
                if str(r.get(k)) != str(r.get(k + "_dev"))]
        g = gb.loc[r.star] if r.star in gb.index else None
        if g is not None:
            diff += [f"gaia {k}" for k, kk in (("ruwe_status", "G1 RUWE"), ("g2_status", "G2 binary"), ("g3_status", "G3 radius"))
                     if str(r.get(k)) != str(g.get(kk))]
        L.append(f"| {int(r.row):03d} | {r.kind} | {r.get('v3_class')} | {r.get('v3_class_dev')} | "
                 f"{'yes' if r.get('v3_class') == r.get('v3_class_dev') else 'NO'} | {', '.join(diff)} |")
    same = int((m.v3_class == m.v3_class_dev).sum())
    L += ["", f"Same class: {same}/{len(m)}.", ""]
    return L


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["run", "one", "report"])
    ap.add_argument("arg", nargs="?", type=int, default=None)
    ap.add_argument("--dev-test", action="store_true")
    a = ap.parse_args()
    if a.mode == "one":
        child(a.arg, a.dev_test)
    elif a.mode == "run":
        run(a.dev_test, a.arg or 3)
    else:
        report(a.dev_test)
