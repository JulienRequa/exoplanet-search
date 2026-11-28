"""v3 design (d): Gaia upgrades — RUWE flag, Gaia binary catalogues, Gaia radius/mass fallback for
the density and size checks, explicit CANNOT_RUN. DEV DATA ONLY. Design: docs/design_v3_vetting.md (d).
Julien's go-ahead 2026-11-28 (D2: Gaia first). v2 (pipeline.py, VETTING_RULES.md) is not changed.

    python scripts/gaia_v3.py fetch     → data/gaia_dev_2026-11-28/ (dated catalogue snapshots)
    python scripts/gaia_v3.py check     → results/gaia_v3_dev_2026-11-28/ (checks.csv, SUMMARY.md)

=== PRE-REGISTERED RULES (committed before any Gaia value is fetched or looked at) ===

Stars. Every row of the final v2 dev results: results/devfull93_multistart_2026-11-25.csv (13 known
  planets, 20 v1 FPs, dev_v2), results/devfull200_multistart_2026-11-25.csv (dev_v3) and
  results/blind_v2_results_2026-11-25.csv (blind_v2, dev data since D1). Planets = kinds
  "known planet", "dev planet", "dev3 planet", "blind planet"; FPs = the "FP" kinds.
  blind_v3 is never queried: the code asserts that no dev TIC is in data/blind_v3.csv (no blind_v3
  star is printed or saved).

Data (dated snapshots, CLAUDE.md rule 6). TIC v8 (MAST) by TIC ID; known planets by name → nearest
  TIC within 30″ with |Tmag − TESSMAG of the v2 row| < 0.1. Gaia DR3 from VizieR (the ESA archive was
  down for maintenance on 2026-11-28; VizieR's copies are the same DR3 tables): I/355/gaiadr3 (RUWE,
  parallax, G), I/355/paramp (FLAME and GSP-Phot), I/357 (non-single-star orbits: tbosb1, tbosb1c,
  tbosb2, tbosb2c, tboasb1c, tboes, tboeb, and the astrometric tables), I/358/veb (eclipsing binaries).
  Cone of 5″ around each TIC position, kept to the matched source.

Gaia match. TIC position (J2000) moved to Gaia's epoch J2016.0 with the TIC proper motion. Match =
  nearest DR3 source within 2″ with |G − TIC GAIAmag| ≤ 1 mag (no GAIAmag: nearest within 2″).
  No match → every Gaia check is CANNOT_RUN ("no Gaia DR3 match within 2″").

Check G1, RUWE (a flag, never FAIL): RUWE > 1.4 → WEAK ("RUWE r > 1.4: unresolved companion or
  orbital wobble likely"); RUWE ≤ 1.4 → PASS; RUWE missing → CANNOT_RUN.

Check G2, Gaia binary catalogues. Harmonics H = {P/2, P, 2P}, P = the v2 fitted period (TOI period
  if the fit failed). Within 1% of a harmonic = "at the period".
  - FAIL if an eclipsing-binary solution (I/358/veb, P_EB = 1/Freq; or I/357 tboeb / tboes) is at
    the period, or a spectroscopic orbit (tbosb1, tbosb1c, tbosb2, tbosb2c, tboasb1c, tboes) is at the
    period with K1 > 1 km/s (too large for a planet at P < 10 d).
  - WEAK if any other non-single-star solution or EB solution exists for the source (a known binary,
    period unrelated): flag only.
  - PASS if matched and none of the above. CANNOT_RUN if no match.

Stellar values (feeds density and size). Order: header/TIC exactly as v2 used them (the v2 row's
  star_source) → Gaia FLAME → Gaia GSP-Phot. v2 values are never replaced; Gaia is only a fallback:
  size uses v2's radius when it had one; density uses v2's log g and radius when it had both; otherwise
  that check uses Gaia, with R and M (→ log g) from the same Gaia source:
  - FLAME: Rad-Flame and Mass-Flame present, FLAME flag first digit A ≤ 1 (A = 2: mass not available).
  - GSP-Phot: Rad present, GSP-Phot logg ≥ 3.8 (dwarf), parallax S/N ≥ 5, R within 0.1–1.5 R_sun;
    mass from the main-sequence relation M = R^1.25 (R ∝ M^0.8).
  - Otherwise CANNOT_RUN ("no reliable radius/mass: <reason>").
  log g = log10(G M / R²). The source is recorded for every star (stellar_source column).

Density and size with the fallback: the v2 rules exactly (VETTING_RULES.md, frozen thresholds:
  density FAIL if ratio < 0.5 or > 2 and > 3σ with catalogue ±30%, WEAK if transit density error > 50%;
  size FAIL if Rp ≥ 2.5 R_Jup, Rp/Rs-at-cap → lower limit), using the v2 row's fitted transit density,
  Rp/Rs and flags. Rows where v2 had the values keep the v2 status unchanged. v2 "N/A" → CANNOT_RUN
  with its reason if still no values. Rows where the v2 run crashed (error) → CANNOT_RUN ("no fit").

Consistency flag G3 (reported, not a FAIL): when TIC and Gaia radii both exist, |ln(R_Gaia/R_TIC)| > 0.3
  → WEAK; else PASS; one missing → CANNOT_RUN. R_Gaia = FLAME if usable as above, else GSP-Phot if usable.

Validation (design (d)); PASS requires V1, V2 and V5:
  V1. Dev stars with both TIC and Gaia radii: median |ln(R_Gaia/R_TIC)| ≤ 0.10 and 90th pct ≤ 0.30.
  V2. Dev planets lost to density or size (FAIL) with the fallback ≤ v2's count (same rows) + 1.
  V3. Reported: share of dev rows where density can run (not N/A/CANNOT_RUN), v2 vs with fallback.
  V4. Reported: rates of RUWE WEAK, G2 FAIL, G2 WEAK, G3 WEAK among dev planets vs dev FPs; a flag is
      called useful if ≥ 2× more common among FPs.
  V5. Every check returns one of PASS / WEAK / FAIL / CANNOT_RUN with a non-empty reason on every row.
  Also reported (not a gate): every dev planet that G2 FAILs, by kind and count only.
A FAIL is not fixed by changing these rules on the same data: any change is a new committed version.
"""
import os, sys, socket, warnings
warnings.filterwarnings("ignore")
socket.setdefaulttimeout(120)
import numpy as np
import pandas as pd

DATE = "2026-11-28"
SNAP = f"data/gaia_dev_{DATE}"
OUT = f"results/gaia_v3_dev_{DATE}"
VIZIER = "vizier.cfa.harvard.edu"
RESULTS = {"devfull93": "results/devfull93_multistart_2026-11-25.csv",
           "devfull200": "results/devfull200_multistart_2026-11-25.csv",
           "blind_v2": "results/blind_v2_results_2026-11-25.csv"}
PLANET_KINDS = {"known planet", "dev planet", "dev3 planet", "blind planet"}
STATUSES = {"PASS", "WEAK", "FAIL", "CANNOT_RUN"}
SB_TABLES = ["tbosb1", "tbosb1c", "tbosb2", "tbosb2c", "tboasb1c", "tboes"]
EB_NSS_TABLES = ["tboeb", "tboes"]
OTHER_NSS = ["tbooc", "tbooac", "tbooavc", "tbootsc", "tbootsvc", "acc7", "acc9", "linspec1",
             "linspec2", "vimfl"]
R_JUP = 0.10045                                   # Jupiter radius in solar radii (as pipeline.py)
G_CGS, RSUN, MSUN = 6.674e-8, 6.957e10, 1.989e33
RUWE_MAX, MATCH_ARCSEC, DG_MAX, HARM_TOL, K1_MAX = 1.4, 2.0, 1.0, 0.01, 1.0
LNR_FLAG = 0.3


# ---------------------------------------------------------------------------- data
def dev_rows():
    out = []
    for src, f in RESULTS.items():
        d = pd.read_csv(f, keep_default_na=False, na_values=[""])   # keep the literal "N/A"
        d["source_file"] = src
        out.append(d)
    d = pd.concat(out, ignore_index=True)
    d["is_planet"] = d["kind"].isin(PLANET_KINDS)
    d["tic"] = d["star"].astype(str).str.extract(r"^TIC (\d+)$")[0].astype(float)
    return d


def assert_no_blind_v3(tics):
    b3 = set(pd.read_csv("data/blind_v3.csv")["TIC ID"].astype(int))
    n = len(b3 & {int(t) for t in tics if np.isfinite(t)})
    assert n == 0, f"{n} dev stars are in blind_v3 — stopping (nothing saved)"


def fetch():
    from astroquery.mast import Catalogs
    from astroquery.vizier import Vizier
    import astropy.units as u
    from astropy.coordinates import SkyCoord
    os.makedirs(SNAP, exist_ok=True)
    d = dev_rows()
    # known planets: name → TIC (nearest within 30″ with matching Tmag)
    for i in d.index[d["tic"].isna()]:
        q = Catalogs.query_object(str(d.at[i, "star"]), radius=30 / 3600, catalog="TIC").to_pandas()
        q = q[(q["Tmag"] - float(d.at[i, "TESSMAG"])).abs() < 0.1].sort_values("dstArcSec")
        if len(q):
            d.at[i, "tic"] = float(q.iloc[0]["ID"])
    assert_no_blind_v3(d["tic"])
    tics = sorted({int(t) for t in d["tic"].dropna()})
    tic = pd.concat([Catalogs.query_criteria(catalog="Tic", ID=tics[k:k + 200]).to_pandas()
                     for k in range(0, len(tics), 200)], ignore_index=True)
    keep = ["ID", "ra", "dec", "pmRA", "pmDEC", "Tmag", "GAIAmag", "GAIA", "rad", "e_rad", "mass",
            "logg", "Teff", "plx"]
    tic = tic[[c for c in keep if c in tic.columns]]
    tic.to_csv(f"{SNAP}/tic.csv", index=False)
    d[["source_file", "kind", "star", "tic"]].to_csv(f"{SNAP}/dev_rows_tic.csv", index=False)

    # positions at J2016.0 (Gaia DR3 epoch)
    dt = 16.0
    pmra = tic["pmRA"].fillna(0).to_numpy() / 3.6e6       # mas/yr → deg/yr
    pmde = tic["pmDEC"].fillna(0).to_numpy() / 3.6e6
    ra = tic["ra"].to_numpy() + dt * pmra / np.cos(np.radians(tic["dec"].to_numpy()))
    de = tic["dec"].to_numpy() + dt * pmde
    coords = SkyCoord(ra, de, unit="deg")
    COLS = {"I/355/gaiadr3": ["Source", "RA_ICRS", "DE_ICRS", "Plx", "RPlx", "RUWE", "Gmag", "pmRA",
                              "pmDE", "NSS", "VarFlag"],
            "I/355/paramp": ["Source", "Teff", "logg", "Rad", "Rad-Flame", "Mass-Flame", "Flags-Flame"],
            "I/358/veb": ["Source", "Freq"]}
    for t in SB_TABLES:
        COLS[f"I/357/{t}"] = ["Source", "NSSmodel", "Per", "K1"]
    for t in ["tboeb", "tbooc", "tbooac", "tbooavc", "tbootsc", "tbootsvc"]:
        COLS[f"I/357/{t}"] = ["Source", "NSSmodel", "Per"]
    for t in ["acc7", "acc9", "linspec1", "linspec2", "vimfl"]:
        COLS[f"I/357/{t}"] = ["Source", "NSSmodel"]
    cats = (["I/355/gaiadr3", "I/355/paramp", "I/358/veb"] +
            [f"I/357/{t}" for t in sorted(set(SB_TABLES + EB_NSS_TABLES + OTHER_NSS))])
    import time
    for cat in cats:
        fout = f"{SNAP}/{cat.replace('/', '_')}.csv"
        if os.path.exists(fout):                            # resumable: catalogue already saved
            continue
        parts = []
        v = Vizier(columns=COLS[cat] + ["_r", "_q"], row_limit=-1)
        v.VIZIER_SERVER = VIZIER
        v.TIMEOUT = 300
        big = cat in ("I/355/gaiadr3", "I/355/paramp")        # huge tables: one star per request
        step = 1 if big else 25

        def one(k):
            for a in range(4):
                try:
                    r = v.query_region(coords[k:k + step] if step > 1 else coords[k],
                                       radius=5 * u.arcsec, catalog=cat)
                    break
                except Exception:
                    if a == 3:
                        raise
                    time.sleep((30, 90, 180)[a])
            out = []
            for t in r.values():
                unit = str(t["_r"].unit or "")
                t = t.to_pandas()
                t["_r"] = t["_r"] * (60.0 if "arcmin" in unit else (3600.0 if unit == "deg" else 1.0))
                t["_q"] = (t["_q"] + k) if "_q" in t.columns else k + 1   # 1-based star index
                out.append(t)
            return out
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(4 if big else 1) as ex:
            for o in ex.map(one, range(0, len(coords), step)):
                parts += o
        t = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
        if len(t):
            t["tic"] = tic["ID"].to_numpy()[t["_q"].astype(int) - 1]
            t = t[[c for c in t.columns if not c.startswith("corvec")]]
        t.to_csv(fout, index=False)
        print(f"{cat}: {len(t)} rows")
    with open(f"{SNAP}/README.md", "w") as f:
        f.write(f"Gaia DR3 (VizieR mirror {VIZIER}) and TIC v8 (MAST) snapshots for the v3 Gaia "
                f"checks, fetched {DATE} by scripts/gaia_v3.py fetch. Dev stars only (no blind_v3). "
                f"Cones of 5\" at TIC positions moved to J2016.0; `tic` = the queried TIC, `_r` = "
                f"distance (arcsec) from the cone centre.\n")
    print(f"{len(tics)} TICs; {sum(d['tic'].isna())} rows without a TIC")


# ---------------------------------------------------------------------------- checks
def _load(name):
    f = f"{SNAP}/{name}.csv"
    if not os.path.exists(f) or os.path.getsize(f) < 5:
        return pd.DataFrame(columns=["tic", "Source"])
    return pd.read_csv(f)


def gaia_match(tic_row, gaia):
    """Matched DR3 row (Series) or None."""
    c = gaia[gaia["tic"] == tic_row["ID"]].copy()
    if not len(c):
        return None
    c["sep"] = c["_r"]                                      # arcsec (converted at fetch)
    c = c[c["sep"] <= MATCH_ARCSEC]
    if np.isfinite(tic_row.get("GAIAmag", np.nan)):
        c = c[(c["Gmag"] - tic_row["GAIAmag"]).abs() <= DG_MAX]
    return None if not len(c) else c.sort_values("sep").iloc[0]


def at_period(p, P):
    return any(abs(p - h) / h < HARM_TOL for h in (P / 2, P, 2 * P)) if np.isfinite(p) else False


def check_ruwe(g):
    if g is None:
        return "CANNOT_RUN", "no Gaia DR3 match within 2″"
    r = g.get("RUWE", np.nan)
    if not np.isfinite(r):
        return "CANNOT_RUN", "RUWE not available"
    if r > RUWE_MAX:
        return "WEAK", f"RUWE {r:.2f} > 1.4: unresolved companion or orbital wobble likely"
    return "PASS", f"RUWE {r:.2f}"


def check_binary(g, P, nss):
    """nss: dict table → DataFrame of rows for this source."""
    if g is None:
        return "CANNOT_RUN", "no Gaia DR3 match within 2″"
    if not np.isfinite(P):
        return "CANNOT_RUN", "no period"
    veb = nss.get("veb", pd.DataFrame())
    for _, r in veb.iterrows():
        if r.get("Freq", 0) and at_period(1.0 / r["Freq"], P):
            return "FAIL", f"Gaia eclipsing binary at P_EB = {1 / r['Freq']:.4f} d (P = {P:.4f} d)"
    for t in EB_NSS_TABLES:
        for _, r in nss.get(t, pd.DataFrame()).iterrows():
            if at_period(r.get("Per", np.nan), P):
                return "FAIL", f"Gaia eclipsing-binary orbit ({t}) at {r['Per']:.4f} d"
    for t in SB_TABLES:
        for _, r in nss.get(t, pd.DataFrame()).iterrows():
            if at_period(r.get("Per", np.nan), P) and r.get("K1", 0) > K1_MAX:
                return "FAIL", f"Gaia spectroscopic orbit ({t}) at {r['Per']:.4f} d, K1 {r['K1']:.1f} km/s"
    found = [t for t, x in nss.items() if len(x)]
    if found:
        return "WEAK", "Gaia binary solution, period unrelated: " + ", ".join(sorted(found))
    return "PASS", "no Gaia binary solution"


def gaia_star(g, ap):
    """(R, M, source, reason) from Gaia: FLAME, else GSP-Phot + main-sequence mass."""
    if g is None:
        return None, None, None, "no Gaia DR3 match within 2″"
    a = ap[ap["Source"] == g["Source"]]
    if not len(a):
        return None, None, None, "no Gaia astrophysical parameters"
    a = a.iloc[0]
    rf, mf, fl = a.get("Rad-Flame", np.nan), a.get("Mass-Flame", np.nan), a.get("Flags-Flame", np.nan)
    if np.isfinite(rf) and np.isfinite(mf) and np.isfinite(fl) and int(fl) // 10 <= 1:
        return float(rf), float(mf), "Gaia FLAME", ""
    rg, lg, plx_sn = a.get("Rad", np.nan), a.get("logg", np.nan), g.get("RPlx", np.nan)
    if not np.isfinite(rg):
        return None, None, None, "no FLAME mass/radius and no GSP-Phot radius"
    if not (np.isfinite(lg) and lg >= 3.8):
        return None, None, None, "GSP-Phot: not a dwarf (logg < 3.8), main-sequence mass invalid"
    if not (np.isfinite(plx_sn) and plx_sn >= 5):
        return None, None, None, "GSP-Phot: parallax S/N < 5"
    if not 0.1 <= rg <= 1.5:
        return None, None, None, "GSP-Phot radius outside 0.1–1.5 R_sun (main-sequence relation)"
    return float(rg), float(rg) ** 1.25, "Gaia GSP-Phot + MS mass", ""


def gaia_radius_any(g, ap):
    R, M, src, _ = gaia_star(g, ap)
    return R


def density_status(rho_fit, rho_fit_err, logg, R):
    """v2 rule exactly (pipeline.density_check + vet_star)."""
    g = 10 ** float(logg)
    rho_cat = 3 * g / (4 * np.pi * G_CGS * float(R) * RSUN)
    rho_cat_err = 0.3 * rho_cat
    ratio = rho_fit / rho_cat
    sig = abs(rho_fit - rho_cat) / np.sqrt(rho_fit_err ** 2 + rho_cat_err ** 2)
    if rho_fit_err > 0.5 * rho_fit:
        return "WEAK", f"transit / catalog = {ratio:.2f} ({sig:.1f}σ), transit density too uncertain"
    if (ratio < 0.5 or ratio > 2) and sig > 3:
        return "FAIL", f"transit / catalog = {ratio:.2f} ({sig:.1f}σ)"
    return "PASS", f"transit / catalog = {ratio:.2f} ({sig:.1f}σ)"


def size_status(rprs, flags, R):
    rp = rprs * float(R) / R_JUP
    if "Rp/Rs" in str(flags) and rprs > 0.5:
        return ("FAIL" if rp >= 2.5 else "WEAK"), f"Rp ≥ {rp:.2f} R_Jup (Rp/Rs at its cap → lower limit)"
    return ("PASS" if rp < 2.5 else "FAIL"), f"Rp = {rp:.2f} R_Jup"


V2MAP = {"PASS": "PASS", "WEAK": "WEAK", "FAIL": "FAIL", "N/A": "CANNOT_RUN"}


def check():
    os.makedirs(OUT, exist_ok=True)
    d = dev_rows()
    rt = pd.read_csv(f"{SNAP}/dev_rows_tic.csv")
    d["tic"] = rt["tic"].to_numpy()
    assert_no_blind_v3(d["tic"])
    tic = pd.read_csv(f"{SNAP}/tic.csv")
    gaia = _load("I_355_gaiadr3")
    ap = _load("I_355_paramp")
    nss_all = {t: _load(f"I_357_{t}") for t in sorted(set(SB_TABLES + EB_NSS_TABLES + OTHER_NSS))}
    nss_all["veb"] = _load("I_358_veb")
    toi_P = {}
    for f in ["data/dev_v2.csv", "data/dev_v3.csv", "data/blind_v2.csv", "data/fp_sample_v1.csv"]:
        x = pd.read_csv(f)
        toi_P.update(dict(zip(x["TIC ID"].astype(int), x["Period (days)"])))
    rows = []
    for i, r in d.iterrows():
        o = {"source_file": r["source_file"], "kind": r["kind"], "is_planet": r["is_planet"],
             "star": r["star"]}
        tr = tic[tic["ID"] == r["tic"]]
        g = gaia_match(tr.iloc[0], gaia) if len(tr) else None
        P = r.get("period", np.nan)
        if not np.isfinite(P):
            P = toi_P.get(int(r["tic"]), np.nan) if np.isfinite(r["tic"]) else np.nan
        o["G1 RUWE"], o["G1 detail"] = check_ruwe(g)
        nss = {} if g is None else {t: x[x["Source"] == g["Source"]] for t, x in nss_all.items()
                                     if "Source" in x.columns}
        o["G2 binary"], o["G2 detail"] = check_binary(g, P, nss)
        # G3: TIC vs Gaia radius
        Rt = tr.iloc[0]["rad"] if len(tr) else np.nan
        Rg = gaia_radius_any(g, ap)
        o["R_TIC"], o["R_Gaia"] = Rt, Rg
        if np.isfinite(Rt) and Rg is not None:
            lr = abs(np.log(Rg / Rt))
            o["G3 radius"], o["G3 detail"] = ("WEAK" if lr > LNR_FLAG else "PASS"), f"|ln(R_Gaia/R_TIC)| = {lr:.2f}"
        else:
            o["G3 radius"], o["G3 detail"] = "CANNOT_RUN", "TIC or Gaia radius missing"
        # stellar values for density / size: v2 first, Gaia fallback (only for what v2 lacked)
        src = str(r.get("star_source", ""))
        miss_R, miss_g = "RADIUS=missing" in src, "LOGG=missing" in src
        err = r.get("error")
        crashed = (isinstance(err, str) and err.strip() != "") or not np.isfinite(r.get("Rp/Rs", np.nan))
        v2d, v2s = str(r.get("check: Density", "")), str(r.get("check: Planet size", ""))
        o["v2 density"], o["v2 size"] = v2d, v2s
        if crashed:
            o["stellar_source"] = "none (no fit)"
            for k in ("density", "size"):
                o[f"v3 {k}"], o[f"v3 {k} detail"] = "CANNOT_RUN", "no fit (v2 run had no result)"
            rows.append(o)
            continue
        o["stellar_source"] = "v2 (header/TIC)"
        if not (miss_R or miss_g):
            o["v3 density"], o["v3 density detail"] = V2MAP.get(v2d, "CANNOT_RUN"), str(r.get("detail: Density", "")) or "v2"
        if not miss_R:
            o["v3 size"], o["v3 size detail"] = V2MAP.get(v2s, "CANNOT_RUN"), str(r.get("detail: Planet size", "")) or "v2"
        if miss_R or miss_g:
            R, M, gsrc, why = gaia_star(g, ap)
            if R is None:
                if miss_R:
                    o["stellar_source"] = "none"
                o["v3 density"], o["v3 density detail"] = "CANNOT_RUN", f"no reliable radius/mass: {why}"
                if miss_R:
                    o["v3 size"], o["v3 size detail"] = "CANNOT_RUN", f"no reliable radius: {why}"
            else:
                o["stellar_source"] = gsrc if miss_R else f"v2 radius; density from {gsrc}"
                logg = np.log10(G_CGS * M * MSUN / (R * RSUN) ** 2)
                rf, rfe = r.get("density", np.nan), r.get("density_err", np.nan)
                if np.isfinite(rf) and np.isfinite(rfe) and rf > 0:
                    st, de = density_status(rf, rfe, logg, R)
                    o["v3 density"], o["v3 density detail"] = st, de + f" [{gsrc}]"
                else:
                    o["v3 density"], o["v3 density detail"] = "CANNOT_RUN", "no transit density from the fit"
                if miss_R:
                    st, de = size_status(r["Rp/Rs"], r.get("flags", ""), R)
                    o["v3 size"], o["v3 size detail"] = st, de + f" [{gsrc}]"
        rows.append(o)
    c = pd.DataFrame(rows)
    c.to_csv(f"{OUT}/checks.csv", index=False)
    summary(c)


def summary(c):
    L = [f"# Gaia v3 checks on dev data — {DATE}", "",
         "Rules: scripts/gaia_v3.py header (committed before the fetch). Dev data only; blind_v3 never queried.",
         f"Rows: {len(c)} ({int(c.is_planet.sum())} planets, {int((~c.is_planet).sum())} FPs).", ""]
    # V1
    both = c.dropna(subset=["R_TIC", "R_Gaia"])
    lr = np.abs(np.log(both["R_Gaia"].astype(float) / both["R_TIC"].astype(float)))
    med, p90 = (float(np.median(lr)), float(np.percentile(lr, 90))) if len(lr) else (np.nan, np.nan)
    v1 = len(lr) > 0 and med <= 0.10 and p90 <= 0.30
    L += [f"## V1 radius agreement: {'PASS' if v1 else 'FAIL'}",
          f"{len(lr)} rows with both radii: median |ln(R_Gaia/R_TIC)| = {med:.3f} (≤ 0.10), 90th pct = {p90:.3f} (≤ 0.30).",
          "Caveat: TIC v8 radii were themselves derived from Gaia DR2 parallaxes, so this is a consistency check, not an independent one.", ""]
    # V2
    pl = c[c.is_planet]
    v2_lost = int(((pl["v2 density"] == "FAIL") | (pl["v2 size"] == "FAIL")).sum())
    v3_lost = int(((pl["v3 density"] == "FAIL") | (pl["v3 size"] == "FAIL")).sum())
    v2ok = v3_lost <= v2_lost + 1
    L += [f"## V2 planets lost to density or size: {'PASS' if v2ok else 'FAIL'}",
          f"v2: {v2_lost}; with the Gaia fallback: {v3_lost} (limit {v2_lost + 1}).", ""]
    # V3
    ran_v2 = c["v2 density"].isin(["PASS", "WEAK", "FAIL"]).mean()
    ran_v3 = c["v3 density"].isin(["PASS", "WEAK", "FAIL"]).mean()
    L += ["## V3 density coverage (reported)",
          f"Density check runs on {ran_v2:.1%} of rows in v2 → {ran_v3:.1%} with the fallback.",
          "Stellar-value source: " + ", ".join(f"{k} {v}" for k, v in c["stellar_source"].value_counts().items()), ""]
    # V4
    L += ["## V4 flag rates, planets vs FPs (reported)", "| Flag | planets | FPs | FP/planet | useful (≥ 2×) |", "|---|---|---|---|---|"]
    for name, col, val in [("RUWE > 1.4", "G1 RUWE", "WEAK"), ("Gaia binary at period (FAIL)", "G2 binary", "FAIL"),
                           ("Gaia binary, other period", "G2 binary", "WEAK"), ("TIC/Gaia radius mismatch", "G3 radius", "WEAK")]:
        a = (pl[col] == val).mean()
        b = (c[~c.is_planet][col] == val).mean()
        ratio = b / a if a > 0 else np.inf
        L.append(f"| {name} | {a:.1%} | {b:.1%} | {ratio:.1f} | {'yes' if ratio >= 2 else 'no'} |")
    L.append("")
    # V5
    cols = ["G1 RUWE", "G2 binary", "G3 radius", "v3 density", "v3 size"]
    bad = sum((~c[k].isin(STATUSES)).sum() for k in cols)
    det = {"G1 RUWE": "G1 detail", "G2 binary": "G2 detail", "G3 radius": "G3 detail",
           "v3 density": "v3 density detail", "v3 size": "v3 size detail"}
    blank = sum((c[det[k]].fillna("").astype(str).str.strip() == "").sum() for k in cols)
    v5 = bad == 0 and blank == 0
    L += [f"## V5 every check returns a status with a reason: {'PASS' if v5 else 'FAIL'}",
          f"{len(c)} rows × {len(cols)} checks; non-status values {bad}; empty reasons {blank}.",
          "Status counts:"] + [f"- {k}: " + ", ".join(f"{s} {n}" for s, n in c[k].value_counts().items()) for k in cols] + [""]
    gf = pl[pl["G2 binary"] == "FAIL"]
    L += ["## Dev planets failed by the Gaia binary check (reported)",
          f"{len(gf)}" + (": " + ", ".join(f"{k} {n}" for k, n in gf["kind"].value_counts().items()) if len(gf) else ""), ""]
    overall = v1 and v2ok and v5
    L += [f"## Overall: {'PASS' if overall else 'FAIL'} (V1, V2, V5)"]
    open(f"{OUT}/SUMMARY.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    {"fetch": fetch, "check": check}[sys.argv[1]]()
