"""Density check v3b (docs/design_density_v3b.md, rules FINAL 2026-12-04).

  fetch   one-off public snapshots for the dev stars (no blind_v3: the star list is the 2026-12-02 dev re-run, whose
          stars are dev / dev3 / v1 FP / known / blind_v2 only):
            - Gaia DR3 FLAME 16th/84th percentiles (ESA Gaia archive TAP, gaiadr3.astrophysical_parameters) for the dev stars' matched sources
            - NASA Exoplanet Archive pscomppars host values for the dev TICs (published values: calibration only)
          → data/density_v3b_2026-12-04/
  calib   §2c: σ of ln(ρ_cat/ρ_pub) on dev planets with a published host density, FLAME and TIC separately,
          σ = 1.4826·MAD, floor 0.10. → results/density_v3b_calib_2026-12-04.json (committed before the simulation)

Never opens anything under data/blind_v3* (gaia_v3.check / assert_no_blind_v3 are not called).
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import gaia_v3 as G                                   # helpers only: gaia_match, gaia_star, constants
from allsectors_dev_rerun import stars as rerun_stars

DATE = "2026-12-04"
SNAP = f"data/density_v3b_{DATE}"
RERUN = "results/allsectors_dev_rerun_2026-12-02"
CALIB = f"results/density_v3b_calib_{DATE}.json"
RHO_SUN = 1.98892e33 / (4 / 3 * np.pi * 6.957e10 ** 3)   # g/cm³ (≈1.41)
SIG_FLOOR = 0.10
PLANET_KINDS = {"known planet", "dev planet", "dev3 planet", "blind planet"}


def rho_from_logg(logg, R):
    return 3 * 10 ** np.asarray(logg, float) / (4 * np.pi * G.G_CGS * np.asarray(R, float) * G.RSUN)


def dev_stars():
    """One row per dev re-run star: kind, star, tic, is_planet, TIC (header) log g / R, matched Gaia source and
    FLAME R, M (when gaia_star picks FLAME)."""
    L = pd.read_csv(f"{RERUN}/lc.csv")
    s = rerun_stars()[["star", "tic"]].drop_duplicates("star")
    d = L[["kind", "star", "logg_hdr", "rad_hdr", "rho_fit", "rho_fit_err"]].merge(s, on="star", how="left")
    d["is_planet"] = d["kind"].isin(PLANET_KINDS)
    tic = pd.read_csv(f"{G.SNAP}/tic.csv")
    gaia, ap = G._load("I_355_gaiadr3"), G._load("I_355_paramp")
    src, Rf, Mf, gsrc = [], [], [], []
    for t in d["tic"]:
        tr = tic[tic["ID"] == t]
        g = G.gaia_match(tr.iloc[0], gaia) if len(tr) else None
        R, M, how, _ = G.gaia_star(g, ap)
        src.append(int(g["Source"]) if g is not None else None)
        ok = how == "Gaia FLAME"
        Rf.append(R if ok else np.nan)
        Mf.append(M if ok else np.nan)
        gsrc.append(how or "")
    d["gaia_source"] = pd.array(src, dtype="Int64")      # 19-digit ids: never via float
    d["R_flame"], d["M_flame"], d["gaia_how"] = Rf, Mf, gsrc
    return d


def fetch():
    import requests
    os.makedirs(SNAP, exist_ok=True)
    d = dev_stars()
    # 1. FLAME percentiles (VizieR TAP, by source id)
    ids = sorted({int(x) for x in d.loc[d["R_flame"].notna(), "gaia_source"]})
    rows = []
    for k in range(0, len(ids), 100):
        q = ("SELECT source_id, radius_flame, radius_flame_lower, radius_flame_upper, mass_flame, mass_flame_lower, "
             "mass_flame_upper, flags_flame FROM gaiadr3.astrophysical_parameters WHERE source_id IN ("
             + ",".join(map(str, ids[k:k + 100])) + ")")
        r = requests.post("https://gea.esac.esa.int/tap-server/tap/sync",
                          data={"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}, timeout=300)
        r.raise_for_status()
        from io import StringIO
        rows.append(pd.read_csv(StringIO(r.text)))
    f = pd.concat(rows, ignore_index=True).rename(columns={
        "source_id": "Source", "radius_flame": "Rad-Flame", "radius_flame_lower": "b_Rad-Flame",
        "radius_flame_upper": "B_Rad-Flame", "mass_flame": "Mass-Flame", "mass_flame_lower": "b_Mass-Flame",
        "mass_flame_upper": "B_Mass-Flame", "flags_flame": "Flags-Flame"})
    f.to_csv(f"{SNAP}/flame_percentiles.csv", index=False)
    print(f"FLAME: {len(f)} rows for {len(ids)} sources")
    # 2. NASA Exoplanet Archive pscomppars, dev TICs only
    tics = sorted({int(t) for t in d["tic"].dropna()})
    parts = []
    for k in range(0, len(tics), 40):
        lst = ",".join(f"'TIC {t}'" for t in tics[k:k + 40])
        q = ("select pl_name,hostname,tic_id,pl_orbper,pl_orbeccen,st_rad,st_raderr1,st_raderr2,st_mass,st_masserr1,"
             "st_masserr2,st_dens,st_denserr1,st_denserr2,st_logg,st_dens_reflink from pscomppars where tic_id in (" + lst + ")")
        r = requests.get("https://exoplanetarchive.ipac.caltech.edu/TAP/sync",
                         params={"query": q, "format": "csv"}, timeout=300)
        r.raise_for_status()
        from io import StringIO
        parts.append(pd.read_csv(StringIO(r.text)))
    n = pd.concat(parts, ignore_index=True)
    n.to_csv(f"{SNAP}/nea_pscomppars.csv", index=False)
    with open(f"{SNAP}/README.md", "w") as fh:
        fh.write(f"Fetched {DATE} by scripts/density_v3b.py fetch, dev re-run stars only (no blind_v3).\n"
                 f"- flame_percentiles.csv: Gaia DR3 astrophysical_parameters (ESA Gaia archive TAP) FLAME radius/mass with 16th (b_) "
                 f"and 84th (B_) percentiles (renamed to the VizieR names), by Gaia source id.\n"
                 f"- nea_pscomppars.csv: NASA Exoplanet Archive pscomppars host values by TIC ID. Published values are "
                 f"used ONLY to calibrate catalogue errors (design §2a, Q1), never inside the check.\n")
    print(f"NEA: {len(n)} planets for {n['tic_id'].nunique()} TICs ({len(tics)} queried)")


def published_density(n):
    """{tic: (rho_pub, how)} — st_dens if given, else st_mass / st_rad³ (both published)."""
    out = {}
    for _, r in n.iterrows():
        t = int(str(r["tic_id"]).split()[-1])
        if np.isfinite(r.get("st_dens", np.nan)) and r["st_dens"] > 0:
            out.setdefault(t, (float(r["st_dens"]), "st_dens"))
        elif np.isfinite(r.get("st_mass", np.nan)) and np.isfinite(r.get("st_rad", np.nan)) and r["st_rad"] > 0:
            out.setdefault(t, (float(r["st_mass"] / r["st_rad"] ** 3 * RHO_SUN), "st_mass/st_rad^3"))
    return out


def robust_sigma(x):
    x = np.asarray(x, float)
    return 1.4826 * float(np.median(np.abs(x - np.median(x))))


def flame_stat_sigma(f):
    """Per-source σ of ln ρ★ from FLAME percentiles: half the 16–84% range in ln R and ln M, ρ ∝ M/R³ (R, M errors
    treated as independent)."""
    sR = 0.5 * (np.log(f["B_Rad-Flame"]) - np.log(f["b_Rad-Flame"]))
    sM = 0.5 * (np.log(f["B_Mass-Flame"]) - np.log(f["b_Mass-Flame"]))
    return dict(zip(f["Source"].astype("int64"), np.sqrt(sM ** 2 + 9 * sR ** 2)))


def calib():
    assert not os.path.exists(CALIB), f"{CALIB} exists — calibration is done once"
    d = dev_stars()
    n = pd.read_csv(f"{SNAP}/nea_pscomppars.csv")
    f = pd.read_csv(f"{SNAP}/flame_percentiles.csv")
    pub = published_density(n)
    fs = flame_stat_sigma(f)
    d["rho_tic"] = rho_from_logg(pd.to_numeric(d["logg_hdr"], errors="coerce"),
                                 pd.to_numeric(d["rad_hdr"], errors="coerce"))
    d["rho_flame"] = d["M_flame"] / d["R_flame"] ** 3 * RHO_SUN
    d["rho_pub"] = [pub.get(int(t), (np.nan, ""))[0] for t in d["tic"]]
    d["pub_how"] = [pub.get(int(t), (np.nan, ""))[1] for t in d["tic"]]
    d["flame_stat"] = [np.nan if pd.isna(s) else fs.get(int(s), np.nan) for s in d["gaia_source"]]
    P = d[d["is_planet"] & np.isfinite(d["rho_pub"])].copy()
    P["ln_tic"] = np.log(P["rho_tic"] / P["rho_pub"])
    P["ln_flame"] = np.log(P["rho_flame"] / P["rho_pub"])
    t, fl = P["ln_tic"].dropna(), P["ln_flame"].dropna()
    out = {
        "date": DATE, "design": "docs/design_density_v3b.md §2c",
        "sample": "dev re-run planets (2026-12-02) with a published host density (NASA Exoplanet Archive pscomppars); "
                  "no false positives, no verdicts used",
        "published_density": "st_dens when given, else st_mass / st_rad^3",
        "TIC": {"n": int(len(t)), "median_ln": float(np.median(t)), "sigma_mad": robust_sigma(t),
                "sigma_used": max(robust_sigma(t), SIG_FLOOR)},
        "FLAME": {"n": int(len(fl)), "median_ln": float(np.median(fl)), "sigma_mad": robust_sigma(fl),
                  "sigma_used": max(robust_sigma(fl), SIG_FLOOR),
                  "median_stat_sigma": float(np.nanmedian(P.loc[fl.index, "flame_stat"]))},
        "how_used": "FLAME stars: σ_ln(ρ_cat) = sqrt(stat² + FLAME.sigma_used²), stat = per-star FLAME percentile σ "
                    "(design §2a: systematic floor in quadrature). TIC stars: σ_ln(ρ_cat) = TIC.sigma_used.",
        "flame_share": {
            "all_dev": float(np.isfinite(d["rho_flame"]).mean()),
            "planets": float(np.isfinite(d.loc[d.is_planet, "rho_flame"]).mean()),
            "false_positives": float(np.isfinite(d.loc[~d.is_planet, "rho_flame"]).mean())},
        "n_pub_by_source": P["pub_how"].value_counts().to_dict(),
    }
    os.makedirs("results", exist_ok=True)
    with open(CALIB, "w") as fh:
        json.dump(out, fh, indent=2)
    P[["kind", "tic", "rho_tic", "rho_flame", "rho_pub", "pub_how", "ln_tic", "ln_flame", "flame_stat"]].to_csv(
        CALIB.replace(".json", "_stars.csv"), index=False)
    print(json.dumps(out, indent=2))


CALIB_R = f"results/density_v3b_calib_R_{DATE}.json"


def calib_r():
    """§2a size check ("same source order and errors for R"): σ of ln(R_cat/R_pub) on the same dev planets, TIC and
    FLAME separately, same method as §2c (1.4826·MAD, floor 0.05 — a radius error is ~1/3 of a density error).
    Also saves the dev catalogue radii (the simulation's host-radius distribution for the size part).
    Added 2026-12-04 before any simulation: the simulated stars all have R = 1, so S1's R > 1.5 subgroup needs
    host radii and their catalogue errors."""
    assert not os.path.exists(CALIB_R), f"{CALIB_R} exists — calibration is done once"
    d = dev_stars()
    n = pd.read_csv(f"{SNAP}/nea_pscomppars.csv")
    f = pd.read_csv(f"{SNAP}/flame_percentiles.csv")
    pub = {}
    for _, r in n.iterrows():
        if np.isfinite(r.get("st_rad", np.nan)) and r["st_rad"] > 0:
            pub.setdefault(int(str(r["tic_id"]).split()[-1]), float(r["st_rad"]))
    sR = dict(zip(f["Source"].astype("int64"), 0.5 * (np.log(f["B_Rad-Flame"]) - np.log(f["b_Rad-Flame"]))))
    d["R_tic"] = pd.to_numeric(d["rad_hdr"], errors="coerce")
    d["R_pub"] = [pub.get(int(t), np.nan) for t in d["tic"]]
    d["flame_stat_R"] = [np.nan if pd.isna(s) else sR.get(int(s), np.nan) for s in d["gaia_source"]]
    P = d[d["is_planet"] & np.isfinite(d["R_pub"])]
    t = np.log(P["R_tic"] / P["R_pub"]).dropna()
    fl = np.log(P["R_flame"] / P["R_pub"]).dropna()
    out = {"date": DATE, "design": "docs/design_density_v3b.md §2a (size: same source order and errors for R)",
           "sample": "dev re-run planets with a published host radius (pscomppars st_rad); no FPs, no verdicts",
           "TIC": {"n": int(len(t)), "median_ln": float(np.median(t)), "sigma_mad": robust_sigma(t),
                   "sigma_used": max(robust_sigma(t), 0.05)},
           "FLAME": {"n": int(len(fl)), "median_ln": float(np.median(fl)), "sigma_mad": robust_sigma(fl),
                     "sigma_used": max(robust_sigma(fl), 0.05),
                     "median_stat_sigma": float(np.nanmedian(d["flame_stat_R"]))},
           "how_used": "FLAME stars: σ_lnR = sqrt(stat_R² + FLAME.sigma_used²); TIC stars: TIC.sigma_used.",
           "R_cat_dev_all": [float(x) for x in d["R_tic"].dropna()],
           "flame_stat_rho_dev": [float(x) for x in pd.Series(list(flame_stat_sigma(f).values())).dropna()],
           "flame_stat_R_dev": [float(x) for x in d["flame_stat_R"].dropna()]}
    with open(CALIB_R, "w") as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps({k: v for k, v in out.items() if not k.endswith("_dev") and k != "R_cat_dev_all"}, indent=2))
    print("dev radii:", len(out["R_cat_dev_all"]), "FLAME stat lists:", len(out["flame_stat_rho_dev"]), len(out["flame_stat_R_dev"]))


if __name__ == "__main__":
    {"fetch": fetch, "calib": calib, "calib_r": calib_r}[sys.argv[1]]()
