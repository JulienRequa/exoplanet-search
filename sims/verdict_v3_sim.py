"""v3 (e) three-way verdict and (f) false-positive labels — VALIDATION SIMULATION (combined population).
DEVELOPMENT ONLY. Rules below are committed before any run (Julien 2026-11-29: "build the (e) and (f)
simulations and commit their rules, but don't run them. I'll approve the run in the morning").

    python sims/verdict_v3_sim.py smoke [N]          → a few stars on smoke seeds (995,000,000+), not results
    python sims/verdict_v3_sim.py run [WORKERS]      → results/verdict_v3_sim_<DATE>.csv   (needs Julien's OK)
    python sims/verdict_v3_sim.py summary            → sims/verdict_v3_sim_results_<DATE>.md

Method under test (frozen, as committed): scripts/v3_verdict.py verdict / flags_v3 / fp_label / companion, (e)
version 3 (c4e1d5c; Julien 2026-11-30: run with (e) version 3 after its dev rules passed); checks (b) secondary_v3b, (a) oddeven_v3c (|z| ≥ 4.47),
(c) pixel_v3 version 2, density and size as (d) (gaia_v3.density_status / size_status).

=== STARS (seeds 180,000,000 + 1,000,000·class + i; NEW) ===
One star model shared by every check, so the light curve and the pixel stamps describe the same star.
  Classes and counts: planet 2,000; EB (on target) 1,000; blended EB (BEB) 1,000; NEB 1,000;
  variable (spotted, no eclipse) 1,000; systematic 1,000.
  Target: Tmag U(8, 14), Teff U(4500, 7000) K, R = 1 R_sun, M = 1 M_sun (catalogue log g 4.438 and R = 1;
  stellar values "TIC"), a/R = 4.2·P^(2/3) for bodies orbiting the target. P log-U(0.5, 8) d.
  Field (pixel model of sims/pixel_v3_sim.py, unchanged): 11×11 stamps, Poisson(1.5) neighbours within 3 px
  with ΔT U(0, 8), PSF σ U(0.65, 0.90) px, jitter U(0.01, 0.05) px, target-position error N(0, 0.06) px,
  background U(100, 400) e⁻. Dilution: flux share in the SPOC-like aperture (≥ 1% of the target's light).
  Light curve: 2 sectors (2 × 12.5 d, 1 d gap, 700 d apart), 2-min cadence; white noise σ_w from the photon
    + background counts in the aperture (Tmag 8 → ~0.3 ppt, Tmag 14 → ~5 ppt); AR(1) red noise (τ 1 h) with
    α from a random dev star's beta_2h (as all v3 simulations); a share SPOT_FRAC of planets / EBs / BEBs / NEBs
    spotted — SPOT_FRAC set before the run by `calibrate` (Julien 2026-11-30: "spot settings matched to the dev
    stars' tier mix"): grid 0.5, 0.4, 0.3, 0.2, 0.1, 0; closest simulated tier mix to the dev mix; result in
    sims/verdict_v3_sim_spotcal_<DATE>.md and committed before the run. TIER-MIX FIX (Julien 2026-11-30, method
    committed before calibrating): (1) `calibrate_alpha` builds THIS simulation's own α → median measured beta_2h
    table (quiet hosts, seeds 997,000,000+, α grid 0–1.5, 150 per α), because the rednoise table came from a
    different star model (white noise 3–5 ppt); (2) quiet hosts then get α = this table's inverse at a random dev
    star's beta_2h; (3) `calibrate` re-picks SPOT_FRAC on the same grid and seeds 996,000,000+; the match to the
    dev (baseline) tier mix is reported, not gated. TIER-MIX RETRY, "match the whole spread" (Julien 2026-11-30,
    method committed before fitting or running): (4) `fit_alpha_weights` chooses how often each α on ALPHA_GRID
    is used so that the simulated MEASURED beta_2h distribution matches the dev stars' measured beta_2h
    distribution (the 448 dev rerun stars, results/v3_dev_verdict_2026-11-30_e3/verdicts.csv; unmeasured beta
    is its own bin). Kernel K[bin, α] = share of the α table's quiet hosts (seeds 997,000,000+, already run)
    measured in each bin; bins: <0.90, 0.90–0.95, 0.95–1.00, 1.00–1.05, 1.05–1.10, 1.10–1.15, 1.15–1.20,
    1.20–1.30, 1.30–1.40, 1.40–1.60, 1.60–1.80, 1.80–2.00, 2.00–2.50, 2.50–3.00, 3.00–3.50, 3.50–4.00, ≥4.00,
    unmeasured. Weights w ≥ 0, Σw = 1, by non-negative least squares on Σ_bins (K·w − dev share)² (sum-to-one
    as a heavily weighted extra row). Saved to ALPHA_W. (5) Quiet hosts then get α drawn from w (grid values
    exactly) instead of the median-table inverse. (6) `calibrate` re-picks SPOT_FRAC on the same grid and the
    same seeds 996,000,000+. Adoption rule: the retry is used for the run only if its best distance is below
    0.186 (the current method's); otherwise the current method stays. Reported, either way; spotted
    (rotation log-U 0.5–20 d, semi-amplitude log-U 0.1–3%, evolving spots as the (b) simulation). Spotted
    stars get no extra AR(1) noise (a dev star's beta_2h already contains its spot residual; using both
    double-counts variability — found in the smoke test, before any run).
  planet: observed depth log-U(0.05%, 2%) (k = √depth), b U(0, 0.7), u = (0.4, 0.2); true secondary
    U(0, 1) × planet limit; phase curve (reflection U(0, 300), ellipsoidal U(0, 200), beaming U(0, 20) ppm).
  EB on target: k U(0.1, 0.4), b U(0, 0.7); companion temperature T2 U(3000 K, Teff); secondary depth =
    k²·SB(T2)/SB(Teff) (full occultation, TESS band); odd events shallower by Δ U(0, 30%); ellipsoidal
    U(0, 1000) ppm; 30% eccentric (e U(0, 0.3), ω U(0, 2π), secondary at 0.5 + (2/π) e cos ω).
  BEB: an EB on a star 0–0.1 px from the target (unresolved), ΔT U(0, 4) mag fainter; eclipsed star
    R_e U(0.3, 1.2) R_sun, M_e = R_e, its Teff_e from the Mamajek table at R_e, own a/R_e; k U(0.1, 0.5),
    b U(0, 0.9), companion T2 U(2800 K, Teff_e), secondary k²·SB(T2)/SB(Teff_e), Δ U(0, 30%). The whole EB
    signal is diluted by its flux share. Draws with observed depth < 0.05% are redrawn.
  NEB: as the pixel simulation's NEB (separation U(0.1, 2) px, ΔT U(0, 6), observed depth log-U(0.05%, 2%)
    after dilution); the eclipsed star is an EB as in BEB (k, b, T2, Δ), scaled to the observed depth.
  variable: target spotted (rotation log-U 0.5–20 d, semi-amplitude log-U 0.3–3%), no eclipse; the
    "signal" is at P = P_rot or P_rot/2 (equal odds), depth for the fit start = the semi-amplitude.
    Pixel stamps: the dimming is on the target (depth = the semi-amplitude).
  systematic: no astrophysical signal; half: box dips (depth log-U 0.05%–0.5%, duration 1–4 h) at P in ONE
    sector only; half: box dips in both sectors at P = 6.85 or 13.7 d × U(0.99, 1.01) (TESS-orbit harmonics).
    Pixel stamps: no dimming on any star (a systematic is not an astrophysical source).
Processing for every star (the same code as the dev rerun, scripts/v3_dev_rerun.py):
  clean with pipeline.clean_all at the true P, t0, T14 (systematics and variables: the injected P, t0 and
  T14 = 2 h); fit with pipeline.fit_transit (two starts, v2); density from the fit as v2 (3π a³/(G P²));
  b upper limit = b + 2σ_b (simplification of v2's profile scan, which is too slow for 7,000 stars);
  checks (b), (a) on the fitted parameters; (c) on the stamps with the observed depth; density and size
  with the (d) functions; v2 secondary and odd/even (for the variability label); noise tier from beta_2h
  and v2-style SNR = depth / (out-of-transit scatter / √N_in-transit). Label 4–5 measures with
  v3_verdict.lc_measures.
Not simulated (set as stated, noted in the results): Gaia (RUWE, orbits, radius check → CANNOT_RUN, which
  never blocks a candidate); v2 grazing, neighbour depth and centroid → PASS; catalogue cross-match → no rows
  (label 1 only through the pixel check). Their real-data behaviour is covered by the dev rerun.

=== PRE-REGISTERED RULES ===
(e) — design (e), limits unchanged:
  1. Planets → likely FP ≤ 2% (of all simulated planets).
  2. Planets → planet candidate ≥ 80%.
  3. EBs with strong signatures → likely FP ≥ 85%. "Strong signature" (on-target EBs, fixed now from the
     truth): (i) circular, true secondary ≥ 2 × planet limit with white-noise significance ≥ 10; or
     (ii) quiet star, odd/even difference Δ·depth ≥ 6 × the white-noise error of odd − even; or
     (iii) k ≥ 0.3 with b ≤ 0.5 (Rp ≥ 3 R_Jup, b well constrained).
  Reported (no gate): class shares for every population; NEBs with separation ≥ 0.4 px and pixel S/N ≥ 10 in
  both sectors; BEBs; variables; systematics; flags on planet candidates.
(f) — design (f), limits unchanged; "correct" = neighbour EB for NEB, EB on target for EB, blended EB for
  BEB, variability for variable, systematic for systematic. Denominator: stars of that class that get a label
  (needs follow-up or likely FP), as in the dev rule; the share left as planet candidate is reported.
  1. Correct label ≥ 80% of labelled NEBs and ≥ 80% of labelled on-target EBs.
  2. Correct label ≥ 60% of labelled BEBs, ≥ 60% of labelled variables, ≥ 60% of labelled systematics.
  3. Companion temperature within 20% of the true T2 for ≥ 70% of on-target EBs whose secondary has
     white-noise significance ≥ 5 (circular orbits; any class result).
  (4. unit test, PASS; 5. dev rule, run 2026-11-29: see results/v3_dev_verdict_2026-11-30/.)
PASS of (e) requires 1–3 here plus dev rules 4–6; PASS of (f) requires 1–3 here plus 4–5.
A failed rule is recorded as is; any change is a new committed version on new seeds.
"""
import os, sys, io, contextlib, time, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "."); sys.path.insert(0, "scripts"); sys.path.insert(0, "sims")
import numpy as np
import pandas as pd

DATE = "2026-11-30"
SEED0, SEED_SMOKE, SEED_CAL = 180_000_000, 995_000_000, 996_000_000
SPOT_FRAC = 0.0          # calibrated 2026-11-30 (closest to the dev tier mix; still not a match); share of planet / EB / BEB / NEB hosts that are spotted; set by `calibrate` (see header)
SPOT_GRID = (0.5, 0.4, 0.3, 0.2, 0.1, 0.0)
DEV_TIERS = dict(normal=288 / 448, strict=113 / 448, tier3=47 / 448)   # dev rerun 2026-11-30 (448 scored stars)
SEED_ACAL = 997_000_000
SEED_EVTEST = 250_000_000                                         # evidence-score test (design §6)
OUT_EVTEST = "results/verdict_v3_sim_evtest_2026-12-03.csv"
ALPHA_GRID = (0.0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.6, 0.8, 1.0, 1.5)
ALPHA_CAL = "sims/verdict_v3_sim_alphacal_2026-11-30.csv"      # this simulation's own α → beta_2h table (calibrate_alpha)
ALPHA_W = "sims/verdict_v3_sim_alphaweights_2026-11-30.csv"     # α weights, "match the whole spread" (fit_alpha_weights)
ADOPT_ALPHA_W = True      # 2026-11-30: retry passed its adoption rule (distance 0.068 < 0.186; sims/verdict_v3_sim_spotcal_spread_2026-11-30.md)
USE_ALPHA_W = ADOPT_ALPHA_W or os.environ.get("V3SIM_SPREAD") == "1"    # V3SIM_SPREAD=1: retry calibration only
BETA_EDGES = (0.90, 0.95, 1.00, 1.05, 1.10, 1.15, 1.20, 1.30, 1.40, 1.60, 1.80, 2.00, 2.50, 3.00, 3.50, 4.00)


def alpha_for_beta(b):
    """α giving median measured beta_2h = b in THIS simulation's star model (own table if built, else the
    rednoise calibration table used by the earlier simulations)."""
    if os.path.exists(ALPHA_CAL):
        c = pd.read_csv(ALPHA_CAL).groupby("alpha").beta.median()
        return float(np.interp(b, c.values, c.index.values, left=0.0, right=c.index.max()))
    from secondary_v3_sim import beta_to_alpha
    return beta_to_alpha(b)
COUNTS = dict(planet=2000, EB=1000, BEB=1000, NEB=1000, variable=1000, systematic=1000)
CLASSES = list(COUNTS)
OUT = f"results/verdict_v3_sim_{DATE}.csv"
MD = f"sims/verdict_v3_sim_results_{DATE}.md"
TRUE_LABEL = dict(NEB="neighbour EB", EB="EB on target", BEB="blended EB", variable="variability",
                  systematic="systematic")
R_JUP = 0.10045
LOGG_SUN = 4.438
NPIX = 11


# ------------------------------------------------------------------------------------------------
def _eb_body(rng, R_e, teff_e, k_rng, b_rng, P):
    import v3_verdict as V
    k = rng.uniform(*k_rng); b = rng.uniform(*b_rng)
    a = 4.2 * P ** (2 / 3) * R_e ** (1 / 3) / R_e         # M_e = R_e (solar units)
    T2 = rng.uniform(2800 if R_e < 1 else 3000, teff_e)
    sec = k ** 2 * V.sb_ratio(T2, teff_e)
    return dict(k=k, b=b, a=a, T2=T2, sec_frac=float(sec), delta=rng.uniform(0, 0.30))


def _field(rng, tx, ty, T):
    stars = [dict(tic=1, x=tx, y=ty, tmag=T)]
    for j in range(rng.poisson(1.5)):
        r, a = 3 * np.sqrt(rng.uniform()), rng.uniform(0, 2 * np.pi)
        stars.append(dict(tic=100 + j, x=tx + r * np.cos(a), y=ty + r * np.sin(a), tmag=T + rng.uniform(0, 8)))
    return stars


def _shares(stars, ap):
    from v3_pixel_check import pix_frac, flux_of
    sh = np.array([flux_of(s["tmag"]) * pix_frac(s["x"], s["y"], (NPIX, NPIX))[ap].sum() for s in stars])
    return sh / sh.sum(), sh


def draw(seed, cls):
    """One star: truth dict (the light-curve model and the pixel model share it)."""
    import v3_verdict as V
    from v3_pixel_check import pix_frac
    rng = np.random.default_rng(seed)
    for _ in range(500):
        T = rng.uniform(8, 14); teff = rng.uniform(4500, 7000)
        P = float(np.exp(rng.uniform(np.log(0.5), np.log(8))))
        t0 = rng.uniform(0.3, 1.5); a = 4.2 * P ** (2 / 3)
        tx, ty = 5 + rng.uniform(-0.5, 0.5, 2)
        stars = _field(rng, tx, ty, T)
        ap = pix_frac(tx, ty, (NPIX, NPIX)) >= 0.01
        tr = dict(cls=cls, seed=seed, Tmag=T, teff=teff, P=P, t0=t0, a=a, b=rng.uniform(0, 0.7), k=np.nan,
                  delta=0.0, sec_frac=0.0, T2=np.nan, ecc=0.0, phsec=0.5, A_r=0.0, A_e=0.0, A_b=0.0, dil=1.0,
                  sep=np.nan, dT=np.nan, ecl_tic=1, spotted=False, prot=np.nan, spot_amp=0.0, sys_mode="")
        if cls in ("planet", "EB", "BEB", "NEB"):
            tr["spotted"] = rng.uniform() < SPOT_FRAC
        if cls == "planet":
            d = float(np.exp(rng.uniform(np.log(5e-4), np.log(2e-2))))
            tr.update(k=np.sqrt(d))
            from v3_lc_checks import planet_limit
            tr["sec_frac"] = rng.uniform(0, 1) * planet_limit(tr["k"], a, teff) * 1e-6
            tr.update(A_r=rng.uniform(0, 300e-6), A_e=rng.uniform(0, 200e-6), A_b=rng.uniform(0, 20e-6))
        elif cls == "EB":
            e = _eb_body(rng, 1.0, teff, (0.1, 0.4), (0.0, 0.7), P)
            e["a"] = a
            tr.update(e); tr["A_e"] = rng.uniform(0, 1000e-6)
            if rng.uniform() < 0.3:
                ecc, om = rng.uniform(0, 0.3), rng.uniform(0, 2 * np.pi)
                tr.update(ecc=ecc, phsec=0.5 + (2 / np.pi) * ecc * np.cos(om))
        elif cls in ("BEB", "NEB"):
            if cls == "BEB":
                sep, dT = rng.uniform(0, 0.1), rng.uniform(0, 4)
            else:
                sep, dT = rng.uniform(0.1, 2.0), rng.uniform(0, 6)
            ang = rng.uniform(0, 2 * np.pi)
            stars.append(dict(tic=2, x=tx + sep * np.cos(ang), y=ty + sep * np.sin(ang), tmag=T + dT))
            f, _ = _shares(stars, ap)
            R_e = rng.uniform(0.3, 1.2)
            teff_e = float(np.interp(R_e, V.MS_R[(V.MS_TEFF > 2500) & (V.MS_TEFF < 10000)],
                                     V.MS_TEFF[(V.MS_TEFF > 2500) & (V.MS_TEFF < 10000)]))
            e = _eb_body(rng, R_e, teff_e, (0.1, 0.5), (0.0, 0.9), P)
            if cls == "NEB":                                       # scale to an observed depth, as the pixel sim
                d_obs = float(np.exp(rng.uniform(np.log(5e-4), np.log(2e-2))))
                d_star = d_obs / f[-1]
                if d_star > 0.9:
                    continue
                e["k"] = min(np.sqrt(d_star) * 1.05, 0.95)
                e["sec_frac"] = e["k"] ** 2 * V.sb_ratio(e["T2"], teff_e)
            tr.update(e); tr.update(sep=sep, dT=dT, ecl_tic=2, dil=float(f[-1]), teff_ecl=teff_e, R_ecl=R_e)
        elif cls == "variable":
            prot = float(np.exp(rng.uniform(np.log(0.5), np.log(20))))
            amp = float(np.exp(rng.uniform(np.log(3e-3), np.log(3e-2))))
            tr.update(spotted=True, prot=prot, spot_amp=amp, P=prot * (1.0 if rng.uniform() < 0.5 else 0.5),
                      k=np.sqrt(amp))
        else:
            mode = "single sector" if rng.uniform() < 0.5 else "orbit harmonic"
            if mode == "orbit harmonic":
                tr["P"] = (6.85 if rng.uniform() < 0.5 else 13.7) * rng.uniform(0.99, 1.01)
            d = float(np.exp(rng.uniform(np.log(5e-4), np.log(5e-3))))
            tr.update(sys_mode=mode, k=np.sqrt(d), sys_depth=d, sys_dur=rng.uniform(1, 4) / 24)
        if tr["spotted"] and cls != "variable":
            tr.update(prot=float(np.exp(rng.uniform(np.log(0.5), np.log(20)))),
                      spot_amp=float(np.exp(rng.uniform(np.log(1e-3), np.log(3e-2)))))
        f, sh = _shares(stars, ap)
        tr.update(stars=stars, ap=ap, tx=tx, ty=ty, f_target=float(f[0]))
        tr["T14"] = _t14(tr)
        tr["d_obs"] = _depth_obs(tr)
        if cls in ("BEB",) and tr["d_obs"] < 5e-4:
            continue
        return tr
    return None


def _t14(tr):
    from v3_lc_checks import t14_of
    if tr["cls"] in ("variable",):
        return 2 / 24
    if tr["cls"] == "systematic":
        return tr["sys_dur"]
    return float(t14_of(np.array([tr["t0"], tr["P"], tr["k"], tr["a"], tr["b"], 0.4, 0.2])))


def _depth_obs(tr):
    import pipeline as pl
    if tr["cls"] == "variable":
        return tr["spot_amp"]
    if tr["cls"] == "systematic":
        return tr["sys_depth"]
    d = 1 - pl.transit_model(np.array([tr["t0"]]), tr["t0"], tr["P"], tr["k"], tr["a"], tr["b"], 0.4, 0.2)[0]
    return float(d * tr["dil"])


def light_curves(tr, rng, devb):
    """Two lightkurve sectors of the target's (normalised, aperture) light curve."""
    import lightkurve as lk
    import pipeline as pl
    from secondary_v3_sim import sector, STARTS, beta_to_alpha, ar1, spots, occultation
    from v3_pixel_check import flux_of
    # noise from counts: all stars in the aperture + background, per 2-min cadence
    _, sh = _shares(tr["stars"], tr["ap"])
    S = sh.sum() * 15000 * 120
    sw = float(np.sqrt(S + tr["ap"].sum() * 250) / S)        # background 250 e⁻ per pixel per cadence (mean)
    # Red noise: quiet stars get AR(1) with α from a random dev star's beta_2h. Spotted stars get the spots
    # only: a dev star's beta_2h already includes its own spot residual after cleaning, so adding both
    # would count stellar variability twice (found in the smoke test, before any run).
    if tr["spotted"]:
        alpha = 0.0
    elif USE_ALPHA_W and devb.size > 1:          # devb of size 1 = the α-table calibration (fixed α)
        w = pd.read_csv(ALPHA_W)
        alpha = float(rng.choice(w.alpha.values, p=w.weight.values / w.weight.sum()))
    else:
        alpha = alpha_for_beta(devb[rng.integers(devb.size)])
    tr.update(sigma_w=sw, alpha=alpha)
    P, t0, k, a, b = tr["P"], tr["t0"], tr["k"], tr["a"], tr["b"]
    lcs = []
    for si, s0 in enumerate(STARTS):
        Tm = sector(s0)
        ph = ((Tm - t0) / P) % 1
        flux = np.ones(Tm.size)
        c = tr["cls"]
        if c in ("planet", "EB", "BEB", "NEB"):
            n = np.round((Tm - t0) / P)
            dip = 1 - pl.transit_model(Tm, t0, P, k, a, b, 0.4, 0.2)
            dip = dip * np.where(n % 2 == 1, 1 - tr["delta"], 1.0)
            sec = tr["sec_frac"] * occultation(Tm, t0 + tr["phsec"] * P, P, k, a, b)
            sig = dip + sec
            sig = sig - (tr["A_r"] * (1 - np.cos(2 * np.pi * ph)) / 2 - tr["A_e"] * np.cos(4 * np.pi * ph)
                         + tr["A_b"] * np.sin(2 * np.pi * ph))
            flux = 1 - tr["dil"] * sig
        elif c == "systematic":
            on = tr["sys_mode"] == "orbit harmonic" or si == 0
            dt = (Tm - t0 + P / 2) % P - P / 2
            if on:
                flux = 1 - tr["sys_depth"] * (np.abs(dt) < tr["sys_dur"] / 2)
        if tr["spotted"]:
            flux = flux * (1 + spots(rng, Tm, tr["prot"], tr["spot_amp"]))
        flux = flux + rng.normal(0, sw, Tm.size) + ar1(rng, Tm.size, alpha * sw)
        lc = lk.LightCurve(time=Tm, flux=flux, flux_err=np.full(Tm.size, sw))
        lc.meta["SECTOR"] = si + 1
        lcs.append(lc)
    return lcs


def pixel_result(tr, rng):
    from pixel_v3_sim import sector as pix_sector, make_wcs
    from v3_pixel_check import pixel_v3
    stars = [dict(s) for s in tr["stars"]]
    for s in stars:
        s["depth"] = 0.0
    if tr["cls"] in ("planet", "EB", "variable"):
        stars[0]["depth"] = tr["d_obs"] / tr["f_target"] if tr["cls"] != "variable" else tr["d_obs"]
    elif tr["cls"] in ("BEB", "NEB"):
        stars[-1]["depth"] = min(tr["d_obs"] / tr["dil"], 1.0)
    s = dict(P=tr["P"], T14=tr["T14"], t0=tr["t0"] % tr["P"], stars=stars, ap=tr["ap"])
    w = make_wcs(150.0, 20.0)
    nb = []
    for st in stars:
        ra, dec = w.pixel_to_world_values(st["x"], st["y"])
        nb.append(dict(tic=st["tic"], ra=float(ra), dec=float(dec), tmag=st["tmag"]))
    tpfs = [pix_sector(rng, s, k) for k in range(2)]
    return pixel_v3(tpfs, 1, s["t0"], s["P"], s["T14"], tr["d_obs"], nb, version=2)


def white_sig(tr):
    """White-noise significances fixed from the truth (rule 3 and (f) rule 3)."""
    from secondary_v3_sim import sector, STARTS
    t = np.concatenate([sector(s0) for s0 in STARTS])
    P, t0, T14 = tr["P"], tr["t0"], tr["T14"]
    dph = ((t - t0) / P - tr["phsec"] + 0.5) % 1 - 0.5
    n_sec = int((np.abs(dph) * P <= T14 / 2).sum())
    n = np.round((t - t0) / P)
    intr = np.abs((t - t0 + P / 2) % P - P / 2) <= T14 / 2
    n_odd, n_even = int((intr & (n % 2 == 1)).sum()), int((intr & (n % 2 == 0)).sum())
    sw = tr["sigma_w"]
    sec_sig = tr["sec_frac"] * tr["dil"] / (sw / np.sqrt(max(n_sec, 1)))
    oe_sig = (tr["delta"] * tr["d_obs"] / (sw * np.sqrt(1 / max(n_odd, 1) + 1 / max(n_even, 1)))
              if tr["delta"] > 0 else 0.0)
    return float(sec_sig), float(oe_sig)


def run_one(job):
    import pipeline as pl
    import v3_verdict as V
    from v3_lc_checks import secondary_v3b, oddeven_v3c, preclean, reclean, t14_of
    from gaia_v3 import density_status, size_status
    from two_tier_threshold_sim import beta2h, tier_of
    seed, cls, devb = job
    t1 = time.time()
    tr = draw(seed, cls)
    rec = dict(cls=cls, seed=seed)
    if tr is None:
        rec.update(error="no valid draw"); return rec
    rng = np.random.default_rng(seed + 7)
    rec.update({k: tr[k] for k in ("Tmag", "teff", "P", "k", "b", "delta", "T2", "ecc", "dil", "sep", "dT",
                                   "spotted", "prot", "spot_amp", "sys_mode", "T14", "d_obs")})
    rec["sec_ppm_true"] = tr["sec_frac"] * tr["dil"] * 1e6
    try:
        lcs = light_curves(tr, rng, devb)
        rec.update(sigma_w=tr["sigma_w"], alpha=tr["alpha"])
        rec["sec_wsig"], rec["oe_wsig"] = white_sig(tr)
        from v3_lc_checks import planet_limit
        rec["limit_ppm_true"] = planet_limit(tr["k"], tr["a"], tr["teff"]) if cls == "EB" else np.nan
        P, t0, T14 = tr["P"], tr["t0"], tr["T14"]
        with contextlib.redirect_stdout(io.StringIO()):
            cl = pl.clean_all(lcs, period=P, t0=t0, duration=T14)
            popt, errs, inc, inc_err, flags = pl.fit_transit(cl, P, t0, T14, max(tr["d_obs"], 1e-4))
            _, _, s2oe = pl.odd_even(cl, popt)
            d2, e2, s2, r2 = pl.secondary_eclipse(cl, popt)
        t = np.asarray(cl.time.value, float); f = np.asarray(cl.flux.value, float)
        secarr = np.where(t < 350, 1, 2)
        T14f = float(t14_of(popt)) if np.isfinite(t14_of(popt)) else T14
        depth = float(1 - pl.transit_model(np.array([popt[0]]), *popt)[0])
        rho = 3 * np.pi / (pl.G * (popt[1] * 86400) ** 2) * popt[3] ** 3 / 1000
        rho_err = rho * 3 * errs[3] / popt[3]
        dens, dens_det = density_status(rho, rho_err, LOGG_SUN, 1.0)
        size, size_det = size_status(popt[2], flags, 1.0)
        b_up = float(min(popt[4] + 2 * errs[4], 1.2)) if np.isfinite(errs[4]) else 1.2
        sb = secondary_v3b(t, f, popt, tr["teff"])
        raw = [(np.asarray(l.time.value), np.asarray(l.flux.value), np.asarray(l.flux_err.value), l.meta["SECTOR"])
               for l in lcs]
        ob = oddeven_v3c(raw, (P, t0, T14), popt)
        px = pixel_result(tr, rng)
        try:
            beta, M = beta2h(t, f, popt[0], popt[1], T14f)
        except (IndexError, ValueError):                 # beta not measurable → tier 3 (A1), as the dev rerun
            beta, M = np.nan, 0
        ph = ((t - popt[0]) / popt[1] + 0.5) % 1 - 0.5
        intr = np.abs(ph) * popt[1] < T14f / 2
        snr = depth / (np.std(f[~intr]) / np.sqrt(max(intr.sum(), 1)))
        m = px.get("match") or {}
        s = dict(sec_status=sb["status"], sec_z=sb["z"], sec_depth_ppm=sb["depth_ppm"], sec_sigma_ppm=sb["sigma_ppm"],
                 sec_limit_ppm=sb["limit_ppm"], oe_status=ob["status"], oe_z=ob["z"], oe_D=ob["D"],
                 oe_sigma=ob["sigma"], oe_var_flag=bool(ob.get("var_flag")), pix_status=px["status"],
                 pix_match_tic=m.get("tic"), tic=1, ruwe_status="CANNOT_RUN", g2_status="CANNOT_RUN",
                 g2_label=None, g3_status="CANNOT_RUN", dens_status=dens, dens_sigma=R_sigma(dens_det),
                 stellar_source="v2 (header/TIC)", size_status=size, rp_jup=popt[2] / R_JUP, b_upper=b_up,
                 grazing="PASS", centroid="PASS", neighbor="PASS", tier=tier_of(beta, M), snr=snr,
                 v2_sec="FAIL" if (s2 > 3 and r2 > 0.1) else "PASS",
                 v2_oe="CANNOT_RUN" if s2oe is None else ("FAIL" if s2oe >= 3 else "PASS"),
                 P=float(popt[1]), depth=depth, k=float(popt[2]), teff=tr["teff"], R_star=1.0, cat_rows=[])
        s.update(V.lc_measures(t, f, secarr, np.concatenate([r[0] for r in raw]), np.concatenate([r[1] for r in raw]),
                               popt[0], popt[1], T14f, depth))
        cls_v, strong, fu = V.verdict(s)
        lab, why = V.fp_label(s)
        comp = V.companion(s)
        rec.update(fit_k=popt[2], fit_b=popt[4], fit_a=popt[3], depth_fit=depth, beta_2h=beta, tier=s["tier"], snr=snr,
                   sec_status=sb["status"], oe_status=ob["status"], oe_z=ob["z"], pix_status=px["status"],
                   pix_match=m.get("tic"), dens_status=dens, size_status=size, v2_sec=s["v2_sec"], v2_oe=s["v2_oe"],
                   ls_ratio=s["ls_ratio"], single_sector=s["single_sector"], single_event=s["single_event"],
                   v3_class=cls_v, strong="; ".join(strong), followup="; ".join(fu), flags="; ".join(V.flags_v3(s)),
                   label=lab, label_why=why, T2_meas=comp["T2"])
    except Exception as e:
        rec.update(error=f"{type(e).__name__}: {e}"[:200])
    rec["runtime_s"] = time.time() - t1
    return rec


def R_sigma(detail):
    import re
    m = re.search(r"\(([\d.]+)σ\)", str(detail))
    return float(m.group(1)) if m else np.nan


def tier_only(job):
    """Calibration: noise tier of a simulated planet host (true ephemeris; no checks). job[3] (optional): a fixed α
    for a quiet host (α table); otherwise α from a random dev star's beta."""
    import pipeline as pl
    from two_tier_threshold_sim import beta2h, tier_of
    seed, frac, devb, *fix = job
    global SPOT_FRAC
    SPOT_FRAC = frac
    tr = draw(seed, "planet")
    rng = np.random.default_rng(seed + 7)
    if fix:
        tr["spotted"] = False
        lcs = light_curves_alpha(tr, np.random.default_rng(seed + 7), fix[0])
    else:
        lcs = light_curves(tr, rng, devb)
    with contextlib.redirect_stdout(io.StringIO()):
        cl = pl.clean_all(lcs, period=tr["P"], t0=tr["t0"], duration=tr["T14"])
    try:
        beta, M = beta2h(cl.time.value, cl.flux.value, tr["t0"], tr["P"], tr["T14"])
    except (IndexError, ValueError):
        beta, M = np.nan, 0
    return (fix[0] if fix else frac), tier_of(beta, M), beta


def calibrate(workers, n=300):
    """Pre-declared: for each spotted fraction in SPOT_GRID, n planet hosts on calibration seeds (996,000,000+,
    the same seeds for every fraction); pick the fraction whose tier mix is closest to the dev mix (sum of
    |sim share − dev share| over normal / strict / tier 3)."""
    from multiprocessing import Pool
    devb = pd.read_csv("results/rednoise_dev_2026-11-27/dev_rednoise.csv").beta_2h.dropna().values
    J = [(SEED_CAL + i, f, devb) for f in SPOT_GRID for i in range(n)]
    with Pool(workers) as p:
        res = p.map(tier_only, J, chunksize=8)
    d = pd.DataFrame(res, columns=["frac", "tier", "beta"])
    tab = pd.crosstab(d.frac, d.tier, normalize="index").reindex(columns=list(DEV_TIERS), fill_value=0)
    tab["distance"] = sum((tab[k] - v).abs() for k, v in DEV_TIERS.items())
    best = float(tab.distance.idxmin())
    out = "\n".join([f"# Spot calibration for sims/verdict_v3_sim.py ({DATE})" + (" — whole-spread α weights" if USE_ALPHA_W else ""), "",
                      f"Dev tier mix: " + ", ".join(f"{k} {v:.1%}" for k, v in DEV_TIERS.items()),
                      f"{n} planet hosts per spotted fraction, calibration seeds {SEED_CAL:,}+.", "", "```",
                      tab.round(3).to_string(), "```", "", f"Closest: SPOT_FRAC = {best}"])
    open(f"sims/verdict_v3_sim_spotcal{'_spread' if USE_ALPHA_W else ''}_{DATE}.md", "w").write(out + "\n")
    print(out)


def light_curves_alpha(tr, rng, alpha):
    """light_curves with a fixed red-noise α (α-table calibration only)."""
    global alpha_for_beta
    keep = alpha_for_beta
    try:
        alpha_for_beta = lambda b: alpha
        return light_curves(tr, rng, np.array([1.0]))
    finally:
        alpha_for_beta = keep


def calibrate_alpha(workers, n=150):
    """Pre-declared (committed before running): quiet planet hosts on seeds 997,000,000+ (the same seeds at every
    α), α on ALPHA_GRID, n per α; beta_2h measured as tier_only. Saves ALPHA_CAL."""
    from multiprocessing import Pool
    J = [(SEED_ACAL + i, 0.0, None, a) for a in ALPHA_GRID for i in range(n)]
    with Pool(workers) as p:
        res = p.map(tier_only, J, chunksize=8)
    d = pd.DataFrame(res, columns=["alpha", "tier", "beta"])
    d.to_csv(ALPHA_CAL, index=False)
    print(d.groupby("alpha").beta.median().round(3).to_string())


def _beta_bins(beta):
    b = np.asarray(beta, float)
    idx = np.digitize(b, BETA_EDGES)
    return np.where(np.isfinite(b), idx, len(BETA_EDGES) + 1)          # last bin = unmeasured


def fit_alpha_weights():
    """Pre-declared (header, step 4): α weights so the measured beta_2h spread matches the dev stars'. No
    simulation is run: uses the α table already built on calibration seeds 997,000,000+."""
    from scipy.optimize import nnls
    nb = len(BETA_EDGES) + 2
    c = pd.read_csv(ALPHA_CAL)
    grid = np.array(sorted(c.alpha.unique()))
    K = np.array([np.bincount(_beta_bins(c[c.alpha == a].beta), minlength=nb) / (c.alpha == a).sum() for a in grid]).T
    dev = pd.read_csv("results/v3_dev_verdict_2026-11-30_e3/verdicts.csv")
    dev = dev[dev.tier.notna()].beta_2h          # the 448 scored stars (NOT_TESTABLE rows have no tier)
    h = np.bincount(_beta_bins(dev), minlength=nb) / len(dev)
    big = 1e3
    w, _ = nnls(np.vstack([K, big * np.ones(grid.size)]), np.concatenate([h, [big]]))
    w = w / w.sum()
    pd.DataFrame(dict(alpha=grid, weight=w)).to_csv(ALPHA_W, index=False)
    lab = ["< 0.90"] + [f"{a:.2f}–{b:.2f}" for a, b in zip(BETA_EDGES[:-1], BETA_EDGES[1:])] + [f"≥ {BETA_EDGES[-1]:.2f}", "unmeasured"]
    T = pd.DataFrame(dict(beta_bin=lab, dev=h, fitted=K @ w, old_median_method=np.nan))
    L = [f"# α weights, 'match the whole spread' ({DATE})", "", f"Dev stars: {len(dev)} (dev rerun, version 3).",
         "Kernel: α table on calibration seeds 997,000,000+ (150 quiet hosts per α).", "",
         "| α | weight |", "|---|---|"] + [f"| {a} | {x:.3f} |" for a, x in zip(grid, w)] + [
         "", "Measured beta_2h share per bin, dev vs fitted:", "```",
         T.drop(columns="old_median_method").round(3).to_string(index=False), "```",
         f"Sum of |fitted − dev| over bins: {np.abs(K @ w - h).sum():.3f}"]
    open(f"sims/verdict_v3_sim_alphaweights_{DATE}.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def jobs(seed0, counts):
    devb = pd.read_csv("results/rednoise_dev_2026-11-27/dev_rednoise.csv").beta_2h.dropna().values
    return [(seed0 + 1_000_000 * CLASSES.index(c) + i, c, devb) for c, n in counts.items() for i in range(n)]


def run(workers, seed0=SEED0, counts=COUNTS, out=OUT):
    """Resumable from out + '.partial' (saved atomically every 50 stars; same seeds, finished stars kept).
    Pauses at once at a clean checkpoint if results/PAUSE_SIMS exists (exit 3; Julien 2026-11-30)."""
    from multiprocessing import Pool
    PAUSE_FILE, PAUSE_LOG = "results/PAUSE_SIMS", "results/sim_pause_status.csv"

    def save(rows):
        pd.DataFrame(rows).to_csv(out + ".partial.tmp", index=False)
        os.replace(out + ".partial.tmp", out + ".partial")

    def note_pause(done, total):
        new = not os.path.exists(PAUSE_LOG)
        with open(PAUSE_LOG, "a") as f:
            f.write(("time,simulation,done,total\n" if new else "") + f"{time.strftime('%Y-%m-%d %H:%M:%S')},(e)/(f) simulation,{done},{total}\n")

    J = jobs(seed0, counts)
    rows = []
    if os.path.exists(out + ".partial"):          # resume after a crash or restart (same seeds, finished stars kept)
        rows = pd.read_csv(out + ".partial").to_dict("records")
        done = {int(r["seed"]) for r in rows}
        J = [j for j in J if j[0] not in done]
        print(f"resuming: {len(done)} stars already done, {len(J)} to go", flush=True)
    total = len(rows) + len(J)
    if os.path.exists(PAUSE_FILE):
        note_pause(len(rows), total); print("pause requested — not starting", flush=True); sys.exit(3)
    with Pool(workers) as p:
        for i, rec in enumerate(p.imap_unordered(run_one, J, chunksize=2)):
            rows.append(rec)
            if os.path.exists(PAUSE_FILE):
                save(rows); note_pause(len(rows), total)
                print(time.strftime("%H:%M"), f"PAUSED at a clean checkpoint: {len(rows)}/{total} saved", flush=True)
                p.terminate(); sys.exit(3)
            if (i + 1) % 50 == 0:
                save(rows)
                if (i + 1) % 250 == 0:
                    print(time.strftime("%H:%M"), f"{i + 1}/{len(J)}", flush=True)
    pd.DataFrame(rows).to_csv(out + ".tmp", index=False)
    os.replace(out + ".tmp", out)
    print("saved", out)


def _ci(k, n, z=1.96):
    if n == 0:
        return "0/0"
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n); h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return f"{k}/{n} = {p:.1%} (95% {max(c - h, 0):.1%}–{min(c + h, 1):.1%})"


def strong_signature(d):
    q = (d.cls == "EB")
    i = (d.ecc == 0) & (d.sec_ppm_true >= 2 * d.limit_ppm_true) & (d.sec_wsig >= 10)
    ii = ~d.spotted.astype(bool) & (d.oe_wsig >= 6)
    iii = (d.k >= 0.3) & (d.b <= 0.5)
    return q & (i | ii | iii)


def summary(csv=OUT, md=MD):
    d = pd.read_csv(csv)
    ok = d[d.v3_class.notna()] if "v3_class" in d else d.iloc[:0]
    L = [f"# v3 (e) verdict and (f) labels — combined validation simulation, {DATE}\n",
         "Rules: sims/verdict_v3_sim.py header (committed before running). Dev-only simulation, new seeds.\n",
         f"Stars: {len(d)}; errors {int(d.error.notna().sum()) if 'error' in d else 0}.\n",
         "## Classes by simulated population\n```\n" + pd.crosstab(ok.cls, ok.v3_class).to_string() + "\n```\n"]
    pl_ = ok[ok.cls == "planet"]
    n1 = int((pl_.v3_class == "likely false positive").sum()); n2 = int((pl_.v3_class == "planet candidate").sum())
    ss = ok[strong_signature(ok)]; n3 = int((ss.v3_class == "likely false positive").sum())
    r1, r2, r3 = n1 <= 0.02 * len(pl_), n2 >= 0.80 * len(pl_), (n3 >= 0.85 * len(ss)) if len(ss) else False
    L += ["## (e) rules", f"1. planets → likely FP ≤ 2%: {_ci(n1, len(pl_))} → {'PASS' if r1 else 'FAIL'}",
          f"2. planets → planet candidate ≥ 80%: {_ci(n2, len(pl_))} → {'PASS' if r2 else 'FAIL'}",
          f"3. EBs with strong signatures → likely FP ≥ 85%: {_ci(n3, len(ss))} → {'PASS' if r3 else 'FAIL'}",
          f"(e) simulation rules 1–3: {'PASS' if r1 and r2 and r3 else 'FAIL'}\n"]
    neb = ok[(ok.cls == "NEB") & (ok.sep >= 0.4)]
    L.append(f"(reported) NEBs ≥ 0.4 px → likely FP: {_ci(int((neb.v3_class == 'likely false positive').sum()), len(neb))}")
    fl = pl_[pl_.v3_class == "planet candidate"]["flags"].dropna()
    from collections import Counter
    L.append("(reported) flags on planet candidates (planets): " +
             ", ".join(f"{k} {v}" for k, v in Counter(x.split(' (')[0] for f in fl for x in f.split('; ')).most_common(6)) + "\n")
    L.append("## (f) labels\n```\n" + pd.crosstab(ok.cls, ok.label.fillna("(candidate)")).to_string() + "\n```")
    res = {}
    for c, lab in TRUE_LABEL.items():
        x = ok[(ok.cls == c) & ok.label.notna()]
        res[c] = (int((x.label == lab).sum()), len(x))
    f1 = all(res[c][1] and res[c][0] >= 0.8 * res[c][1] for c in ("NEB", "EB"))
    f2 = all(res[c][1] and res[c][0] >= 0.6 * res[c][1] for c in ("BEB", "variable", "systematic"))
    eb = ok[(ok.cls == "EB") & (ok.ecc == 0) & (ok.sec_wsig >= 5)]
    good = (np.abs(eb.T2_meas / eb.T2 - 1) <= 0.2)
    f3 = len(eb) and good.sum() >= 0.7 * len(eb)
    L += ["", "## (f) rules"] + [f"- {c}: correct label {_ci(*res[c])}" for c in TRUE_LABEL] + [
        f"1. NEB and EB ≥ 80% → {'PASS' if f1 else 'FAIL'}", f"2. BEB, variable, systematic ≥ 60% → {'PASS' if f2 else 'FAIL'}",
        f"3. companion T within 20% (EBs, secondary ≥ 5σ white): {_ci(int(good.sum()), len(eb))} → {'PASS' if f3 else 'FAIL'}",
        f"(f) simulation rules 1–3: {'PASS' if f1 and f2 and f3 else 'FAIL'}"]
    L.append("\n(reported) share left as planet candidate: " + ", ".join(
        f"{c} {_ci(int(((ok.cls == c) & (ok.v3_class == 'planet candidate')).sum()), int((ok.cls == c).sum()))}" for c in TRUE_LABEL))
    open(md, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "smoke":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 2
        J = jobs(SEED_SMOKE, {c: n for c in CLASSES})
        for j in J:
            r = run_one(j)
            print(r["cls"], r.get("v3_class"), r.get("label"), r.get("error", ""), f"{r['runtime_s']:.0f}s", flush=True)
    elif cmd == "run":
        if "--approved" not in sys.argv:
            sys.exit("Refusing to run: the (e)/(f) simulation run needs Julien's OK. Add --approved.")
        run(int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 4)
    elif cmd == "evtest":
        # Evidence-score TEST simulation (docs/design_evidence_score.md §6, final in 40021e8): same star model and
        # counts, NEW seeds 250,000,000+. Run once (Julien 2026-12-03).
        if "--approved" not in sys.argv:
            sys.exit("Refusing to run: add --approved (design §6, Julien 2026-12-03).")
        run(int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 4, seed0=SEED_EVTEST, out=OUT_EVTEST)
    elif cmd == "summary":
        summary()
    elif cmd == "calibrate_alpha":
        calibrate_alpha(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
    elif cmd == "fit_alpha_weights":
        fit_alpha_weights()
    elif cmd == "calibrate":
        calibrate(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
