"""Density check v3b — simulation re-validation (docs/design_density_v3b.md §3; rules FINAL, approved by Julien
2026-12-04 and committed in bdbe7a1 before any run). Simulated stars only: no real data, nothing on the drive.

    python sims/density_v3b_sim.py run [WORKERS]   → results/density_v3b_sim_2026-12-04.csv (resumable; PAUSE_SIMS)
    python sims/density_v3b_sim.py smoke           → 2 planets + 2 EBs at N = 2 (smoke seeds, not results)
    python sims/density_v3b_sim.py summary         → results/density_v3b_sim_results_2026-12-04.md

Star model: sims/secondary_v3_sim.make's star (as allsectors_lc_revalidation_sim's secondary/density part), same
draws and sector layout (allsectors_lc_revalidation_sim.starts), with these additions from the design:
  - Eccentricity (Q2, approved): e ~ Beta(0.867, 3.03) (Kipping 2013), ω uniform, for P ≥ 3 d; e = 0 below 3 d.
    Planets AND EBs. The transit is injected with the eccentric duration (circular-shaped transit with
    a_eff = a·(1 + e sin ω)/√(1 − e²), the standard photo-eccentric approximation); the fit stays circular, as in the
    pipeline. The secondary eclipse phase follows e, ω (as secondary_v3_sim does for EBs).
  - Catalogue density = true × exp(N(0, σ_cat)). Source FLAME with probability = the dev share
    (results/density_v3b_calib_2026-12-04.json flame_share.all_dev); σ_cat: FLAME √(stat² + σ_FLAME²) with stat drawn
    from the dev FLAME percentile σ's, TIC σ_TIC.
  - Size part (S1): the simulated light curve has R = 1, so the host radius is drawn from the dev catalogue radii
    (results/density_v3b_calib_R_2026-12-04.json), and for planets only among radii with k·R ≤ 2 R_Jup (a planet is
    at most 2 R_Jup). Catalogue R = true × exp(N(0, σ_R)), σ_R by the same source. Density does not depend on R
    (only ρ enters), so the light curve is unchanged.
  - Extra draws use a second generator default_rng([seed, 7]), so the base star is the same as make() would give.
Seeds: 260,000,000 + N·1,000,000 + i (EBs + 1,000,000). N = 2, 4, 8, 16; 1,000 planets + 1,000 EBs per N.

Checks scored on every star:
  current density  gaia_v3.density_status (±30%, no eccentricity), catalogue log g from the catalogue density, R = 1
  v3b density      WEAK if σ_fit > 50% (first); FAIL if ln(ρ_fit/ρ_cat) is outside the central 99.73% of the
                   predicted distribution 3 ln((1 + e sin ω)/√(1 − e²)) + N(0, σ) [σ² = (σ_fit/ρ_fit)² + σ_cat²;
                   e, ω from the prior, e = 0 for P < 3 d; 20,000 Monte Carlo draws, fixed seed] AND the ratio is
                   outside 0.5–2; else PASS
  current size     gaia_v3.size_status on the catalogue R
  v3b size         Rp = k·R_cat; FAIL if Rp ≥ 2.5 R_Jup at 3σ (Rp·exp(−3σ) ≥ 2.5, σ² = (σ_k/k)² + σ_R²);
                   Rp/Rs at its cap → lower limit: FAIL if that holds for the lower limit, else WEAK

RULES (design §3, FINAL):
  R1. Planets with v3b density FAIL ≤ 0.2% overall and ≤ 0.5% in each subgroup (quiet; spotted; short orbit;
      e > 0.2) at every N.
  R2. Density cannot be computed ≤ 5%.
  R3. (honesty check) the current rule on the same stars is reported; if it ALSO passes R1, v3b has no simulation case
      and is not adopted.
  R4. (Julien 2026-12-04) On simulated EBs, v3b's density FAIL rate is no more than 5 percentage points below the
      current rule's (same stars), at every N up to N_max.
  S1. Planets with v3b size FAIL ≤ 0.2% overall and ≤ 0.5% for hosts with R > 1.5 R_sun.
  N_max = the largest N with R1, R2 and R4 passing at it and every smaller N.
No rule, limit or threshold is changed after seeing results; a failed rule is recorded as is.
"""
import contextlib
import io
import json
import os
import sys
import time
import warnings

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
warnings.filterwarnings("ignore")
sys.path[:0] = [".", "scripts", "sims"]
import numpy as np
import pandas as pd

DATE = "2026-12-04"
OUT = f"results/density_v3b_sim_{DATE}.csv"
MD = f"results/density_v3b_sim_results_{DATE}.md"
CAL = f"results/density_v3b_calib_{DATE}.json"
CAL_R = f"results/density_v3b_calib_R_{DATE}.json"
NS = (2, 4, 8, 16)
N_PL, N_EB = 1000, 1000
SEED, SEED_SMOKE = 260_000_000, 995_000_000
E_A, E_B, P_CIRC = 0.867, 3.03, 3.0
N_MC, SEED_MC = 20_000, 261_000_000
Q_LO, Q_HI = 0.00135, 0.99865                      # central 99.73%
R_JUP_PER_RSUN = 6.957e10 / 7.1492e9               # ≈ 9.73
RP_MAX_PLANET = 2.0                                # R_Jup


def _cal():
    c, r = json.load(open(CAL)), json.load(open(CAL_R))
    return dict(share=c["flame_share"]["all_dev"], s_tic=c["TIC"]["sigma_used"], s_fl=c["FLAME"]["sigma_used"],
                sR_tic=r["TIC"]["sigma_used"], sR_fl=r["FLAME"]["sigma_used"],
                stat_rho=np.array(r["flame_stat_rho_dev"]), stat_R=np.array(r["flame_stat_R_dev"]),
                radii=np.array(r["R_cat_dev_all"]))


_MC = None


def mc_shift():
    """Fixed Monte Carlo draws: (u = 3 ln((1 + e sin ω)/√(1 − e²)) for the eccentricity prior, z ~ N(0, 1))."""
    global _MC
    if _MC is None:
        g = np.random.default_rng(SEED_MC)
        e = g.beta(E_A, E_B, N_MC)
        w = g.uniform(0, 2 * np.pi, N_MC)
        u = 3 * np.log((1 + e * np.sin(w)) / np.sqrt(1 - e ** 2))
        _MC = (u, g.standard_normal(N_MC))
    return _MC


def v3b_density(rho_fit, rho_err, rho_cat, s_cat, P):
    """→ (status, lo, hi): v3b rule (design §2b)."""
    ratio = rho_fit / rho_cat
    if rho_err > 0.5 * rho_fit:
        return "WEAK", np.nan, np.nan
    s = np.sqrt((rho_err / rho_fit) ** 2 + s_cat ** 2)
    u, z = mc_shift()
    y = (u if P >= P_CIRC else 0.0) + s * z
    lo, hi = np.quantile(y, [Q_LO, Q_HI])
    x = np.log(ratio)
    if (x < lo or x > hi) and (ratio < 0.5 or ratio > 2):
        return "FAIL", lo, hi
    return "PASS", lo, hi


def v3b_size(rprs, rprs_err, flags, R, sR):
    rp = rprs * R * R_JUP_PER_RSUN
    capped = "Rp/Rs" in str(flags) and rprs > 0.5
    sk = (rprs_err / rprs) if (np.isfinite(rprs_err) and rprs > 0 and not capped) else 0.0
    s = np.sqrt(sk ** 2 + sR ** 2)
    low = rp * np.exp(-3 * s)
    if capped:
        return ("FAIL" if low >= 2.5 else "WEAK"), rp
    return ("FAIL" if low >= 2.5 else "PASS"), rp


def make_v3b(i, kind, devb, seed0):
    """secondary_v3_sim.make's star with the v3b additions (module docstring)."""
    import lightkurve as lk
    import pipeline as pl
    import secondary_v3_sim as SV
    from v3_lc_checks import planet_limit, t14_of
    seed = seed0 + (0 if kind == "planet" else 1_000_000) + i
    rng = np.random.default_rng(seed)
    P = rng.uniform(0.5, 10); t0 = rng.uniform(0.3, 1.5); a = 4.2 * P ** (2 / 3)
    b = rng.uniform(0, 0.7); teff = rng.uniform(4500, 7000)
    sw = np.exp(rng.uniform(np.log(5e-4), np.log(5e-3)))
    alpha = SV.beta_to_alpha(devb[rng.integers(devb.size)])
    spotted = rng.uniform() < 0.5
    prot = np.exp(rng.uniform(np.log(0.5), np.log(20))) if spotted else np.nan
    samp = np.exp(rng.uniform(np.log(1e-3), np.log(3e-2))) if spotted else 0.0
    rec = dict(kind=kind, seed=seed, P=P, a=a, b=b, teff=teff, sigma_w=sw, alpha=alpha,
               spotted=spotted, prot=prot, spot_amp=samp)
    if kind == "planet":
        k = rng.uniform(0.05, 0.15)
        lim = planet_limit(k, a, teff)
        dsec = rng.uniform(0, 1) * lim * 1e-6
        Ar, Ae, Ab = rng.uniform(0, 300e-6), rng.uniform(0, 200e-6), rng.uniform(0, 20e-6)
    else:
        k = rng.uniform(0.1, 0.4)
        dsec = np.exp(rng.uniform(np.log(300e-6), np.log(20000e-6)))
        Ar, Ab = 0.0, 0.0
        Ae = rng.uniform(0, 1000e-6)
    # v3b additions (second generator)
    C = _cal()
    g2 = np.random.default_rng([seed, 7])
    e, om = (g2.beta(E_A, E_B), g2.uniform(0, 2 * np.pi)) if P >= P_CIRC else (0.0, 0.0)
    fac = (1 + e * np.sin(om)) / np.sqrt(1 - e ** 2)
    a_eff = a * fac
    phsec = 0.5 + (2 / np.pi) * e * np.cos(om)
    flame = g2.uniform() < C["share"]
    s_cat = np.sqrt(g2.choice(C["stat_rho"]) ** 2 + C["s_fl"] ** 2) if flame else C["s_tic"]
    sR = np.sqrt(g2.choice(C["stat_R"]) ** 2 + C["sR_fl"] ** 2) if flame else C["sR_tic"]
    radii = C["radii"] if kind != "planet" else C["radii"][k * C["radii"] * R_JUP_PER_RSUN <= RP_MAX_PLANET]
    R_true = float(g2.choice(radii))
    rho_true = 3 * np.pi * a ** 3 / (pl.G * (P * 86400) ** 2) / 1000      # g/cm³, same formula as the fit side
    eps_rho, eps_R = g2.standard_normal(), g2.standard_normal()
    rec.update(k=k, dsec_ppm=dsec * 1e6, ecc=e, omega=om, ecc_factor=fac ** 3, a_eff=a_eff,
               cat_source="FLAME" if flame else "TIC", s_cat=s_cat, rho_true=rho_true,
               rho_cat=rho_true * np.exp(s_cat * eps_rho), R_true=R_true, sR=sR,
               R_cat=R_true * np.exp(sR * eps_R))
    popt_true = np.array([t0, P, k, a_eff, b, 0.4, 0.2])
    lcs = []
    for s0 in SV.STARTS:
        T = SV.sector(s0)
        ph = ((T - t0) / P) % 1
        flux = pl.transit_model(T, *popt_true)
        flux = flux + Ar * (1 - np.cos(2 * np.pi * ph)) / 2 - Ae * np.cos(4 * np.pi * ph) + Ab * np.sin(2 * np.pi * ph)
        flux = flux - dsec * SV.occultation(T, t0 + phsec * P, P, k, a_eff, b)
        if spotted:
            flux = flux * (1 + SV.spots(rng, T, prot, samp))
        flux = flux + rng.normal(0, sw, T.size) + SV.ar1(rng, T.size, alpha * sw)
        lc = lk.LightCurve(time=T, flux=flux, flux_err=np.full(T.size, sw))
        lc.meta["SECTOR"] = len(lcs) + 1
        lcs.append(lc)
    rec["short_orbit"] = None
    return rec, lcs, popt_true


def one(job):
    import pipeline as pl
    import secondary_v3_sim as SV
    from allsectors_lc_revalidation_sim import starts
    from v3_lc_checks import t14_of, SHORT_FRAC
    from gaia_v3 import density_status, size_status, G_CGS, RSUN
    i, kind, devb, n, seed0 = job
    SV.STARTS = starts(n)
    rec, lcs, popt = make_v3b(i, kind, devb, seed0)
    rec["n_sec"] = n
    t1 = time.time()
    try:
        T14 = t14_of(popt)
        rec["short_orbit"] = bool(T14 > SHORT_FRAC * popt[1])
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
        st3, lo, hi = v3b_density(rho, rho_err, rec["rho_cat"], rec["s_cat"], fp[1])
        s_cur, _ = size_status(fp[2], ", ".join(flags), rec["R_cat"])
        s_v3b, rp = v3b_size(fp[2], errs[2], ", ".join(flags), rec["R_cat"], rec["sR"])
        rec.update(rho_fit=rho, rho_fit_err=rho_err, ratio=rho / rec["rho_cat"], dens_cur=st, dens_v3b=st3,
                   mc_lo=lo, mc_hi=hi, rprs_fit=fp[2], rprs_err=errs[2], fit_flags=", ".join(flags),
                   rp_cat=rp, size_cur=s_cur, size_v3b=s_v3b)
    except Exception as e:
        rec.update(dens_cur="CANNOT_RUN", dens_v3b="CANNOT_RUN", size_cur="CANNOT_RUN", size_v3b="CANNOT_RUN",
                   error=f"{type(e).__name__}: {e}"[:150])
    rec["runtime_s"] = time.time() - t1
    return rec


def jobs(base, smoke=False):
    import secondary_v3_sim as SV
    devb = pd.read_csv(SV.DEVTAB).beta_2h.dropna().values
    J = []
    for n in ((2,) if smoke else NS):
        s0 = (SEED_SMOKE if smoke else base) + n * 1_000_000
        npl, neb = (2, 2) if smoke else (N_PL, N_EB)
        J += [(i, "planet", devb, n, s0) for i in range(npl)] + [(i, "eb", devb, n, s0) for i in range(neb)]
    return J


def seed_of(j):
    i, kind, _, n, s0 = j
    return (n, s0 + (0 if kind == "planet" else 1_000_000) + i)


# ------------------------------------------------------------------ summary
def rate(x):
    x = pd.Series(x).astype(bool)
    return f"{int(x.sum())}/{len(x)} = {100 * x.mean():.2f}%" if len(x) else "0/0"


def subgroups(p):
    return (("quiet", p[~p.spotted.astype(bool)]), ("spotted", p[p.spotted.astype(bool)]),
            ("short orbit", p[p.short_orbit.fillna(False).astype(bool)]), ("e > 0.2", p[p.ecc > 0.2]))


def r1(p, col):
    F = lambda x: x[col] == "FAIL"
    ok, worst = F(p).mean() <= 0.002, ""
    for lab, s in subgroups(p):
        if len(s) and F(s).mean() > 0.005:
            ok = False
            worst += f" ✗ {lab} {rate(F(s))}"
    return ok, rate(F(p)) + worst


def summary():
    d = pd.read_csv(OUT)
    complete = os.path.exists(OUT + ".complete")
    L = [f"# Density v3b simulation — results ({DATE})", "",
         "Rules: sims/density_v3b_sim.py header and docs/design_density_v3b.md §3 (FINAL, committed in bdbe7a1 before "
         "any run). Nothing changed after seeing results.", "",
         f"Stars: {len(d)}{'' if complete else ' (run NOT complete)'}; errors {int(d.get('error', pd.Series(dtype=str)).notna().sum())}.",
         "", "| N | rule | measured | result |", "|---|---|---|---|"]
    nmax, ok_so_far, r3_any_case, s1_all = None, True, False, True
    for n in NS:
        g = d[d.n_sec == n]
        p, eb = g[g.kind == "planet"], g[g.kind == "eb"]
        ok1, m1 = r1(p, "dens_v3b")
        cr = g.dens_v3b == "CANNOT_RUN"
        ok2 = cr.mean() <= 0.05
        cur_ok, mcur = r1(p, "dens_cur")
        r3_any_case |= not cur_ok
        f_cur, f_v3b = (eb.dens_cur == "FAIL").mean(), (eb.dens_v3b == "FAIL").mean()
        ok4 = (f_cur - f_v3b) <= 0.05
        Fs = p.size_v3b == "FAIL"
        big = p[p.R_true > 1.5]
        ok_s1 = Fs.mean() <= 0.002 and (not len(big) or (big.size_v3b == "FAIL").mean() <= 0.005)
        s1_all &= ok_s1
        P_ = lambda ok: "PASS" if ok else "FAIL"
        L += [f"| {n} | R1 planets v3b density FAIL ≤ 0.2% (≤ 0.5% per subgroup) | {m1} | {P_(ok1)} |",
              f"| {n} | R2 density cannot be computed ≤ 5% | {rate(cr)} | {P_(ok2)} |",
              f"| {n} | R3 (honesty) current rule, same planets, R1 test | {mcur} | {'current also passes' if cur_ok else 'current FAILS R1'} |",
              f"| {n} | R4 EB density FAIL: current {100 * f_cur:.1f}% vs v3b {100 * f_v3b:.1f}% (drop ≤ 5 points) | "
              f"{100 * (f_cur - f_v3b):+.1f} points | {P_(ok4)} |",
              f"| {n} | S1 planets v3b size FAIL ≤ 0.2% (≤ 0.5% for R > 1.5) | {rate(Fs)}; R>1.5: {rate(big.size_v3b == 'FAIL')} | {P_(ok_s1)} |",
              f"| {n} | (reported) planets WEAK v3b / current | {rate(p.dens_v3b == 'WEAK')} / {rate(p.dens_cur == 'WEAK')} | |",
              f"| {n} | (reported) EB size FAIL v3b / current | {rate(eb.size_v3b == 'FAIL')} / {rate(eb.size_cur == 'FAIL')} | |"]
        if ok_so_far and ok1 and ok2 and ok4 and complete and len(g):
            nmax = n
        else:
            ok_so_far = False
    L += ["", f"**N_max (R1, R2, R4) = {nmax}**",
          f"**R3:** {'the current rule fails R1 at some N — v3b has a simulation case' if r3_any_case else 'the current rule also passes R1 at every N — v3b has NO simulation case (not adopted)'}",
          f"**S1:** {'PASS at every N' if s1_all else 'FAIL at some N'}",
          f"**A1 (R1, R2, R4 and S1 pass at the N_max used):** {'PASS' if (nmax and s1_all) else 'FAIL'}",
          f"**Simulation verdict:** {'v3b may go to the dev re-score (A2, A3)' if (nmax and s1_all and r3_any_case) else 'v3b NOT adopted (A1 or R3)'}",
          "", "A2 and A3 (dev scorecard) are decided by the dev re-score, not here."]
    open(MD, "w").write("\n".join(L) + "\n")
    json.dump({"complete": complete, "n_max": nmax, "S1_all": bool(s1_all), "R3_case": bool(r3_any_case),
               "A1": bool(nmax and s1_all)}, open(MD.replace(".md", ".json"), "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    from allsectors_revalidation_sim import run
    what = sys.argv[1]
    w = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    if what == "run":
        run(one, jobs(SEED), OUT, w, seed_of, "density v3b simulation")
    elif what == "smoke":
        for j in jobs(SEED, smoke=True):
            r = one(j)
            print(j[1], f"e={r['ecc']:.2f} fac={r['ecc_factor']:.2f} {r['cat_source']} ratio={r.get('ratio', np.nan):.2f}",
                  r.get("dens_cur"), r.get("dens_v3b"), r.get("size_cur"), r.get("size_v3b"), r.get("error"),
                  f"{r['runtime_s']:.1f}s")
    elif what == "summary":
        summary()
