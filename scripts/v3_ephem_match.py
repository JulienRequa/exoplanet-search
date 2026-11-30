"""v3 ephemeris matching (Julien 2026-11-30): compare each signal's period and epoch with known eclipsing binaries
and TOIs nearby. An EXTRA check scored on top of the baseline verdict ((e) version 3); it does NOT change the
baseline. Rules below are committed before any run on dev stars. Idea: Coughlin et al. (2014, AJ 147, 119),
Kepler contamination by ephemeris matching.

    python scripts/v3_ephem_match.py PREPDIR   → results/v3_ephem_match_2026-11-30/ (matches.csv, SUMMARY.md)
       snapshots: data/toi_2026-11-30.csv (NASA Exoplanet Archive TOI table, TAP query),
                  data/v3_ephem_2026-11-30/<star>.json (VizieR + TIC within 5′, one per star)

=== METHOD (pre-registered) ===
Sources within 5′ (≈ 14 TESS pixels) of the target:
  TOIs (NASA Exoplanet Archive `toi` table: period, transit mid-time, errors, Tmag); the target's own TOIs (same
  TIC) and blind_v3 stars are excluded;
  VSX (B/vsx) eclipsing types EA/EB/EW/ELL (Epoch in JD; no period error given: σ_P/P = 1e-5 assumed);
  Gaia DR3 eclipsing binaries (I/358/veb: P = 1/Freq, epoch = TimeRef + PhaseE1·P, times BJD − 2455197.5);
  TESS EB catalogue (J/ApJS/258/16: BJD0 in BJD − 2457000, Per, errors).
  Each non-TOI source is tied to the nearest TIC star within 5″ for its Tmag.
Match: period ratio P_src / P_target within 0.1% of m ∈ {1/2, 1, 2}, AND epoch: the target's mid-transit time
  falls within 0.02 in phase of a source eclipse (m = 2: of the source's phase 0 or 0.5, since the target's events
  may be its primary and secondary; m = 1/2 and 1: phase 0). If propagating the source epoch to the target epoch
  accumulates a phase uncertainty > 0.02 (cycles × combined σ_P / P_src), the epoch is unconstrained → "period-only".
Status per star (extra check):
  FAIL  = period + epoch match with a source ≥ 2″ from the target that is bright enough to cause the signal
          (needed depth = depth × 10^(0.4 (Tmag_src − Tmag_target)) ≤ 1);
  WEAK  = period + epoch match with a source that is not bright enough or has no Tmag, or a period-only match;
  PASS  = no match; CANNOT_RUN = no position or no catalogue answer.
  A source within 2″ is the target itself: reported ("target catalogued as EB at this ephemeris"), counted as FAIL
  only for VSX/Gaia/TESS-EB sources (an eclipsing binary at the target's own position and ephemeris).

=== RULES (pre-registered; dev stars, scored on top of the baseline) ===
  EM1. Chance matches: with every target epoch shifted by U(0.1, 0.9) × P (seeded, 20 repeats) and, separately,
       every target period scaled by U(0.9, 1.1) (20 repeats), mean FAIL rate ≤ 1% of stars.
  EM2. No named known planet newly FAILed; dev planets newly FAILed (baseline not "likely false positive") ≤ 1%.
  Reported: dev FPs newly caught (baseline not "likely false positive" → FAIL), overlap with the baseline, WEAKs.
PASS requires EM1 and EM2. The baseline verdict is not changed by this run.
"""
import os, sys, json, socket, warnings
warnings.filterwarnings("ignore")
socket.setdefaulttimeout(120)
sys.path.insert(0, "."); sys.path.insert(0, "scripts")
import numpy as np
import pandas as pd

DATE = "2026-11-30"
RADIUS_ARCMIN = 5.0
P_TOL, PH_TOL, SELF_ARCSEC, TIE_ARCSEC = 0.001, 0.02, 2.0, 5.0
RATIOS = (0.5, 1.0, 2.0)
VSX_PREL = 1e-5
EB_TYPES = ("EA", "EB", "EW", "ELL")
TOI_SNAP = f"data/toi_{DATE}.csv"
SNAPDIR = f"data/v3_ephem_{DATE}"
OUT = f"results/v3_ephem_match_{DATE}"


# ---------------- pure matching ------------------------------------------------------------------------
def phase_of(t, T0, P):
    return ((t - T0) / P + 0.5) % 1 - 0.5


def match_one(tgt, src):
    """tgt: dict(P, eP, t0) (t0 in BJD − 2457000). src: dict(P, eP, T0 [BJD − 2457000], ...).
    → (kind, m, phase) with kind ∈ {"epoch", "period-only", None}."""
    P, Ps = tgt["P"], src.get("P", np.nan)
    if not (np.isfinite(P) and np.isfinite(Ps) and P > 0 and Ps > 0):
        return None, None, None
    for m in RATIOS:
        if abs(Ps / (m * P) - 1) > P_TOL:
            continue
        T0 = src.get("T0", np.nan)
        if not np.isfinite(T0):
            return "period-only", m, None
        ncyc = abs(tgt["t0"] - T0) / Ps
        drift = ncyc * np.hypot(src.get("eP", np.nan) if np.isfinite(src.get("eP", np.nan)) else Ps * VSX_PREL,
                                m * (tgt.get("eP") or 0.0)) / Ps
        if not np.isfinite(drift) or drift > PH_TOL:
            return "period-only", m, None
        ph = phase_of(tgt["t0"], T0, Ps)
        targets = (0.0, 0.5) if m == 2.0 else (0.0,)
        d = min(abs(((ph - x) + 0.5) % 1 - 0.5) for x in targets)
        return ("epoch" if d <= PH_TOL else None), m, float(ph)
    return None, None, None


def status(tgt, sources):
    """→ (status, detail, best match dict or None)."""
    fails, weaks = [], []
    for s in sources:
        k, m, ph = match_one(tgt, s)
        if k is None:
            continue
        s = dict(s, match=k, ratio=m, phase=ph)
        self_pos = s.get("sep_arcsec", np.inf) < SELF_ARCSEC
        if k == "epoch" and self_pos and s["cat"] != "TOI":
            fails.append(dict(s, why="target catalogued as an EB at this ephemeris"))
        elif k == "epoch" and not self_pos and np.isfinite(s.get("needed_depth", np.nan)) and s["needed_depth"] <= 1:
            fails.append(dict(s, why="neighbour at the same ephemeris, bright enough"))
        else:
            weaks.append(dict(s, why="period-only match" if k == "period-only" else "same ephemeris, not shown bright enough"))
    if fails:
        b = fails[0]
        return "FAIL", f"{b['why']}: {b['cat']} {b.get('name', '')} {b.get('sep_arcsec', np.nan):.0f}″ P ratio {b['ratio']}", b
    if weaks:
        b = weaks[0]
        return "WEAK", f"{b['why']}: {b['cat']} {b.get('name', '')} {b.get('sep_arcsec', np.nan):.0f}″", b
    return "PASS", "no ephemeris match within 5′", None


# ---------------- catalogue access ----------------------------------------------------------------------
def toi_table():
    if not os.path.exists(TOI_SNAP):
        import urllib.request, urllib.parse
        q = "select tid,toi,ra,dec,pl_orbper,pl_orbpererr1,pl_tranmid,pl_tranmiderr1,st_tmag,tfopwg_disp from toi"
        url = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync?" + urllib.parse.urlencode(dict(query=q, format="csv"))
        os.makedirs("data", exist_ok=True)
        with urllib.request.urlopen(url, timeout=300) as r:
            open(TOI_SNAP, "wb").write(r.read())
    t = pd.read_csv(TOI_SNAP)
    b3 = set(pd.read_csv("data/blind_v3.csv")["TIC ID"].astype(int))
    return t[~t.tid.isin(b3)].reset_index(drop=True)          # blind_v3 stars never used


def query_star(star, ra, dec):
    """VizieR (3 catalogues) + TIC within 5′, saved as a dated snapshot; reused if present."""
    os.makedirs(SNAPDIR, exist_ok=True)
    f = os.path.join(SNAPDIR, star.replace(" ", "_") + ".json")
    if os.path.exists(f):
        return json.load(open(f))
    import astropy.units as u
    from astropy.coordinates import SkyCoord
    from astroquery.vizier import Vizier
    from astroquery.mast import Catalogs
    c = SkyCoord(ra, dec, unit="deg")
    v = Vizier(columns=["**", "+_r", "_RAJ2000", "_DEJ2000"], row_limit=500, vizier_server="vizier.cfa.harvard.edu")
    rows, errs = [], []
    for cat in ("B/vsx/vsx", "I/358/veb", "J/ApJS/258/16"):
        try:
            res = v.query_region(c, radius=RADIUS_ARCMIN * u.arcmin, catalog=cat)
        except Exception as e:
            errs.append(f"{cat}: {type(e).__name__}"); continue
        for tab in res:
            for r in tab:
                g = lambda k: (float(r[k]) if k in tab.colnames and r[k] is not np.ma.masked and str(r[k]).strip() not in ("", "--") else np.nan)
                rec = dict(cat=cat, ra=float(r["_RAJ2000"]), dec=float(r["_DEJ2000"]), sep_arcsec=float(r["_r"]) * 60)
                if cat == "B/vsx/vsx":
                    typ = str(r["Type"])
                    if not any(w in typ for w in EB_TYPES):
                        continue
                    ep = g("Epoch")
                    rec.update(name=str(r["Name"]), type=typ, P=g("Period"), eP=np.nan,
                               T0=ep - 2457000 if np.isfinite(ep) else np.nan)
                elif cat == "I/358/veb":
                    fq = g("Freq"); P = 1 / fq if fq and np.isfinite(fq) else np.nan
                    efq = g("e_Freq"); ph = g("PhaseE1") if np.isfinite(g("PhaseE1")) else g("PhaseGauss1")
                    tr = g("TimeRef")
                    rec.update(name=f"Gaia {r['Source']}", type="EB (Gaia DR3)", P=P,
                               eP=(efq / fq ** 2) if np.isfinite(efq) and fq else np.nan,
                               T0=(tr + 2455197.5 - 2457000 + ph * P) if np.isfinite(tr) and np.isfinite(ph) else np.nan)
                else:
                    rec.update(name=f"TIC {r['TIC']}", type="EB (TESS EB cat.)", P=g("Per"), eP=g("e_Per"), T0=g("BJD0"),
                               tmag=g("Tmag"))
                rows.append(rec)
    tic = []
    try:
        tt = Catalogs.query_region(c, radius=RADIUS_ARCMIN * u.arcmin, catalog="TIC")
        tic = [dict(tic=int(r["ID"]), ra=float(r["ra"]), dec=float(r["dec"]), tmag=float(r["Tmag"])) for r in tt if np.isfinite(r["Tmag"])]
    except Exception as e:
        errs.append(f"TIC: {type(e).__name__}")
    snap = dict(ra=ra, dec=dec, rows=rows, tic=tic, errors=errs)
    json.dump(snap, open(f, "w"), default=float)
    return snap


def sources_for(snap, toi, tgt_tic, tmag_t, depth):
    from astropy.coordinates import SkyCoord
    import astropy.units as u
    out = []
    c = SkyCoord(snap["ra"], snap["dec"], unit="deg")
    tic = snap.get("tic", [])
    for r in snap.get("rows", []):
        r = dict(r)
        if not np.isfinite(r.get("tmag", np.nan)):
            best, bd = None, TIE_ARCSEC
            for t in tic:
                dd = np.hypot((t["ra"] - r["ra"]) * np.cos(np.radians(r["dec"])), t["dec"] - r["dec"]) * 3600
                if dd <= bd:
                    best, bd = t, dd
            r["tmag"] = best["tmag"] if best else np.nan
        out.append(r)
    near = toi[np.abs(toi.dec - snap["dec"]) < RADIUS_ARCMIN / 60 + 0.01]
    if len(near):
        sep = c.separation(SkyCoord(near.ra.values, near.dec.values, unit="deg")).arcsec
        for (_, t), s in zip(near.iterrows(), sep):
            if s > RADIUS_ARCMIN * 60 or int(t.tid) == tgt_tic:
                continue
            out.append(dict(cat="TOI", name=f"TOI {t.toi}", type=str(t.tfopwg_disp), P=t.pl_orbper, eP=t.pl_orbpererr1,
                            T0=t.pl_tranmid - 2457000 if np.isfinite(t.pl_tranmid) else np.nan, tmag=t.st_tmag, sep_arcsec=float(s)))
    for r in out:
        r["needed_depth"] = depth * 10 ** (0.4 * (r["tmag"] - tmag_t)) if np.isfinite(r.get("tmag", np.nan)) and np.isfinite(tmag_t) else np.nan
    return out


# ---------------- dev run ------------------------------------------------------------------------------
def main(prep):
    import pipeline as pl
    import v3_dev_rerun as R
    base = pd.read_csv("results/v3_dev_verdict_2026-11-30_e3/verdicts.csv")
    base = base[base.v3_class.isin(["planet candidate", "needs follow-up", "likely false positive"])]
    v2, _ = R.tables()
    perr = v2.drop_duplicates(["kind", "star"]).set_index(["kind", "star"]).period_err
    toi = toi_table()
    os.makedirs(OUT, exist_ok=True)
    rows, keep = [], []
    for r in base.itertuples():
        f = os.path.join(prep, r.star.replace(" ", "_") + ".npz")
        rec = dict(kind=r.kind, star=r.star, is_planet=r.is_planet, baseline=r.v3_class)
        try:
            z = np.load(f)
            p = z["popt"]
            depth = float(1 - pl.transit_model(np.array([p[0]]), *p)[0])
            tinfo = target_info(r.star, toi)
            snap = query_star(r.star, tinfo["ra"], tinfo["dec"])
            src = sources_for(snap, toi, tinfo["tic"], tinfo["tmag"], depth)
            tgt = dict(P=float(p[1]), eP=float(perr.get((r.kind, r.star), np.nan)) if np.isfinite(perr.get((r.kind, r.star), np.nan)) else 0.0,
                       t0=float(p[0]))
            st, det, b = status(tgt, src)
            rec.update(status=st, detail=det, n_sources=len(src), errors="; ".join(snap.get("errors", [])))
            keep.append((rec, tgt, src))
        except Exception as e:
            rec.update(status="CANNOT_RUN", detail=f"{type(e).__name__}: {e}"[:150])
        rows.append(rec)
        print(r.star if r.kind == "known planet" else f"({r.kind})", rec["status"], flush=True)
    d = pd.DataFrame(rows)
    d.to_csv(os.path.join(OUT, "matches.csv"), index=False)
    # EM1 chance matches
    rng = np.random.default_rng(20261130)
    rates = {"epoch shift": [], "period scale": []}
    for rep in range(20):
        for mode in rates:
            n = 0
            for rec, tgt, src in keep:
                t2 = dict(tgt)
                if mode == "epoch shift":
                    t2["t0"] = tgt["t0"] + rng.uniform(0.1, 0.9) * tgt["P"]
                else:
                    t2["P"] = tgt["P"] * rng.uniform(0.9, 1.1)
                n += status(t2, src)[0] == "FAIL"
            rates[mode].append(n / max(len(keep), 1))
    em1 = {k: float(np.mean(v)) for k, v in rates.items()}
    P = d.is_planet.astype(bool)
    newp = d[P & (d.status == "FAIL") & (d.baseline != "likely false positive")]
    newf = d[~P & (d.status == "FAIL") & (d.baseline != "likely false positive")]
    known_new = newp[newp.kind == "known planet"]
    r1 = all(v <= 0.01 for v in em1.values())
    r2 = len(known_new) == 0 and len(newp) <= 0.01 * P.sum()
    L = [f"# Ephemeris matching on dev stars (extra check on top of the baseline), {DATE}", "",
         "Rules: scripts/v3_ephem_match.py header (committed before running). Baseline verdict unchanged.", "",
         f"Stars: {len(d)}; status: {d.status.value_counts().to_dict()}", "",
         "```", pd.crosstab(d.kind, d.status).to_string(), "```", "",
         f"EM1 chance FAIL rate (mean of 20): epoch shift {em1['epoch shift']:.2%}, period scale {em1['period scale']:.2%} (≤ 1%) → {'PASS' if r1 else 'FAIL'}",
         f"EM2 named known planets newly FAILed: {len(known_new)}; dev planets newly FAILed: {len(newp)}/{int(P.sum())} (≤ 1%) → {'PASS' if r2 else 'FAIL'}",
         f"Overall: {'PASS' if r1 and r2 else 'FAIL'}", "",
         f"(reported) dev FPs newly caught (baseline not likely FP → FAIL): {len(newf)}/{int((~P).sum())}; "
         f"FAILs among FPs already likely FP: {int((~P & (d.status == 'FAIL') & (d.baseline == 'likely false positive')).sum())}",
         f"(reported) baseline class of newly caught FPs: {newf.baseline.value_counts().to_dict()}",
         f"(reported) WEAK: planets {int((P & (d.status == 'WEAK')).sum())}, FPs {int((~P & (d.status == 'WEAK')).sum())}",
         "(reported) FAIL reasons: " + str(d[d.status == 'FAIL'].detail.str.split(':').str[0].value_counts().to_dict())]
    open(os.path.join(OUT, "SUMMARY.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def target_info(star, toi):
    """TIC id, position, Tmag: from the TOI table for 'TIC n' stars, else the dev xmatch snapshot or MAST."""
    if star.startswith("TIC "):
        tic = int(star[4:])
        x = toi[toi.tid == tic]
        if len(x):
            x = x.iloc[0]
            return dict(tic=tic, ra=float(x.ra), dec=float(x.dec), tmag=float(x.st_tmag))
    f = f"data/v3_eb_xmatch_{DATE}/{star.replace(' ', '_')}.json"
    if os.path.exists(f):
        return json.load(open(f))["target"]
    from v3_eb_xmatch import target
    return target(star)


if __name__ == "__main__":
    main(sys.argv[1])
