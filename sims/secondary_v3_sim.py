"""v3 design (b): secondary-eclipse check robust to stellar variability — VALIDATION SIMULATION.
DEVELOPMENT ONLY. Rules below are committed before any result (Julien 2026-11-28: "rules committed
before results, dev data only (incl. blind_v2), never blind_v3").

    python sims/secondary_v3_sim.py run [WORKERS]   → results/secondary_v3_sim_2026-11-28.csv
    python sims/secondary_v3_sim.py summary         → sims/secondary_v3_sim_results_2026-11-28.md

=== PRE-REGISTERED RULES ===
Method under test: scripts/v3_lc_checks.secondary_v3 (as committed with this file).
  Depth at phase 0.5: per event, mean of a local linear baseline fitted to flanks T14 ≤ |dt| ≤ 3·T14
  minus the mean inside |dt| ≤ T14/2; events averaged (weighted by window points). σ = 1.4826·MAD of
  the same statistic at 200 fake phases ≥ 4·T14/P away from the transit and from phase 0.5 (seed 0).
  FAIL if depth − 3σ > planet_limit(k, a/Rs, Teff) (D3: strong failure ~0.1%, one-sided 3σ; the
  design note's "depth − 2σ" is replaced by 3σ to follow D3 — the 2σ version is reported only).
  "Detected" = depth ≥ 3σ (reported). Eccentric scan: not used (no FAIL from other phases);
  eccentric EBs reported (rule 3). Ellipsoidal amplitude reported.
Reference: v2 pipeline.secondary_eclipse on the same cleaned light curves (FAIL if > 3σ and > 10% of
  the transit depth).

Stars (seeds 110,000,000 + i, new): 2 sectors (sector template as earlier sims: 2 × 12.5 d with a 1 d
  gap, sectors 700 d apart), 2-min cadence.
  - White noise σ_w log-uniform 0.5–5 ppt (wider than the shared 3–5 ppt: secondaries and phase
    curves matter on bright stars; the shared range alone would leave every phase curve below the
    noise). AR(1) red noise, τ = 1 h, amplitude α·σ_w with α from a random dev star's beta_2h via the
    calibration (as sims/two_tier_threshold_sim.py).
  - Half the stars quiet, half spotted: rotation period log-uniform 0.5–20 d, semi-amplitude
    log-uniform 0.1–3%, spots that evolve: sum of the 1st and 2nd harmonic (weights 1 and U(0, 0.5)),
    each with a phase random walk of coherence time U(1, 3) rotation periods and an amplitude that
    varies by ±30% on the same time scale.
  - Teff U(4500, 7000) K, M = 1 → a/Rs = 4.2·P^(2/3); P U(0.5, 10) d; b U(0, 0.7); limb darkening
    u = (0.4, 0.2).
Planets (2,000): k U(0.05, 0.15). True secondary depth U(0, 1) × planet_limit (uniform-disc shape at
  phase 0.5). Phase curve: reflection A_r U(0, 300) ppm (A_r (1 − cos 2πφ)/2), ellipsoidal
  A_e U(0, 200) ppm (−A_e cos 4πφ), beaming A_b U(0, 20) ppm (A_b sin 2πφ). "Phase curve amplitude"
  = A_r + A_e + A_b.
EBs (2,000): primary k U(0.1, 0.4); secondary depth log-uniform 300–20,000 ppm; ellipsoidal
  U(0, 1000) ppm; 30% eccentric with e U(0, 0.3), ω U(0, 2π), secondary at phase
  0.5 + (2/π)·e·cos ω; the rest circular.
Processing (identical for v2 and v3): pipeline.clean_all with the true period, t0 and the true T14
  (transits masked as in v2), then both checks with the true parameters (t0, P, k, a/Rs, b, u1, u2)
  and the true Teff. No fit (same input to both methods; fit scatter is not what is tested).
White-noise significance of the true secondary (rule 2): d_sec / (σ_w / √N), N = points within
  ±T14/2 of the true secondary centres.

Pass/fail (pre-registered; PASS requires 1, 2 and 4):
  1. Planets FAIL ≤ 1% overall, and ≤ 2% for planets with phase-curve amplitude 200–500 ppm
     (point estimates; binomial 95% intervals reported).
  2. Circular EBs with d_sec ≥ 2 × planet_limit and white-noise significance ≥ 5: caught ≥ 90%.
  3. Eccentric EBs: catch rate reported, not a gate.
  4. Dev set (scripts/v3_dev_checks.py, same commit): no dev known planet newly FAILed by v3
     (vs its v2 secondary status), and WASP-18 b, KELT-9 b, WASP-33 b PASS. Change in dev FP catches
     reported; planets lost and FPs caught vs v2 at the verdict level (v2 secondary status replaced by
     v3's); the 8 blind_v2 planet losses listed by v2 failing check and v3 outcome (counts, no names).
Also reported: the same rates for the v2 method; spotted vs quiet; by rotation-period bin.
FAIL of a rule → not adopted as is; any change is a new committed version on new seeds.
"""
import os, sys, io, contextlib, time, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "."); sys.path.insert(0, "scripts"); sys.path.insert(0, "sims")
import numpy as np
import pandas as pd
from multiprocessing import Pool

OUT = "results/secondary_v3_sim_2026-11-28.csv"
MD = "sims/secondary_v3_sim_results_2026-11-28.md"
SEED0, N_PL, N_EB = 110_000_000, 2000, 2000
CAD = 2 / 1440
STARTS = [0.0, 700.0]
DEVTAB = "results/rednoise_dev_2026-11-27/dev_rednoise.csv"
CALTAB = "results/rednoise_dev_2026-11-27/sim_alpha_calibration.csv"


def sector(t0):
    return np.r_[np.arange(t0, t0 + 12.5, CAD), np.arange(t0 + 13.5, t0 + 26, CAD)]


def beta_to_alpha(b):
    c = pd.read_csv(CALTAB).groupby("alpha").beta_2h.median()
    return float(np.interp(b, c.values, c.index.values, left=0.0, right=1.0))


def ar1(rng, n, sd, tau_d=1 / 24):
    from scipy.signal import lfilter
    phi = np.exp(-CAD / tau_d)
    e = rng.normal(0, sd * np.sqrt(1 - phi ** 2), n)
    return lfilter([1.0], [1.0, -phi], e)


def spots(rng, T, prot, amp):
    """Evolving spot modulation (fractional flux)."""
    tau = rng.uniform(1, 3) * prot
    step = 0.1
    grid = np.arange(T.min() - 1, T.max() + 1, step)
    out = np.zeros(T.size)
    for h, w in ((1, 1.0), (2, rng.uniform(0, 0.5))):
        ph = np.cumsum(rng.normal(0, np.sqrt(step / tau), grid.size)) + rng.uniform(0, 2 * np.pi)
        am = 1 + 0.3 * np.tanh(np.cumsum(rng.normal(0, np.sqrt(step / tau), grid.size)))
        out += w * np.interp(T, grid, am) * np.cos(2 * np.pi * h * T / prot + np.interp(T, grid, ph))
    return amp * out / (1 + 0.5 * 0.25)


def occultation(T, tc, P, k, a, b):
    """Uniform-disc eclipse shape, 0 out of eclipse, 1 at full depth."""
    import pipeline as pl
    m = pl.transit_model(T, tc, P, k, a, b, 0.0, 0.0)
    return (1 - m) / max(1 - m.min(), 1e-12) if m.min() < 1 else np.zeros(T.size)


def make(i, kind, devb):
    import lightkurve as lk
    import pipeline as pl
    from v3_lc_checks import planet_limit
    seed = SEED0 + (0 if kind == "planet" else 1_000_000) + i
    rng = np.random.default_rng(seed)
    P = rng.uniform(0.5, 10); t0 = rng.uniform(0.3, 1.5); a = 4.2 * P ** (2 / 3)
    b = rng.uniform(0, 0.7); teff = rng.uniform(4500, 7000)
    sw = np.exp(rng.uniform(np.log(5e-4), np.log(5e-3)))
    alpha = beta_to_alpha(devb[rng.integers(devb.size)])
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
        ecc, om, phsec = 0.0, 0.0, 0.5
        rec.update(k=k, limit_ppm=lim, dsec_ppm=dsec * 1e6, A_r=Ar * 1e6, A_e=Ae * 1e6, A_b=Ab * 1e6,
                   phase_curve_ppm=(Ar + Ae + Ab) * 1e6, ecc=0.0)
    else:
        k = rng.uniform(0.1, 0.4)
        lim = planet_limit(k, a, teff)
        dsec = np.exp(rng.uniform(np.log(300e-6), np.log(20000e-6)))
        Ar, Ab = 0.0, 0.0
        Ae = rng.uniform(0, 1000e-6)
        if rng.uniform() < 0.3:
            ecc, om = rng.uniform(0, 0.3), rng.uniform(0, 2 * np.pi)
        else:
            ecc, om = 0.0, 0.0
        phsec = 0.5 + (2 / np.pi) * ecc * np.cos(om)
        rec.update(k=k, limit_ppm=lim, dsec_ppm=dsec * 1e6, A_e=Ae * 1e6, ecc=ecc, phase_sec=phsec)
    popt = np.array([t0, P, k, a, b, 0.4, 0.2])
    lcs, nsec_pts = [], 0
    for s0 in STARTS:
        T = sector(s0)
        ph = ((T - t0) / P) % 1
        flux = pl.transit_model(T, *popt)
        flux = flux + Ar * (1 - np.cos(2 * np.pi * ph)) / 2 - Ae * np.cos(4 * np.pi * ph) + Ab * np.sin(2 * np.pi * ph)
        flux = flux - dsec * occultation(T, t0 + phsec * P, P, k, a, b)
        if spotted:
            flux = flux * (1 + spots(rng, T, prot, samp))
        flux = flux + rng.normal(0, sw, T.size) + ar1(rng, T.size, alpha * sw)
        lc = lk.LightCurve(time=T, flux=flux, flux_err=np.full(T.size, sw))
        lc.meta["SECTOR"] = len(lcs) + 1
        lcs.append(lc)
        dph = (ph - phsec + 0.5) % 1 - 0.5
        nsec_pts += int((np.abs(dph) * P <= 0.5 * __import__("v3_lc_checks").t14_of(popt)).sum())
    rec["sec_white_snr"] = dsec / (sw / np.sqrt(max(nsec_pts, 1)))
    return rec, lcs, popt


def run_one(job):
    import pipeline as pl
    from v3_lc_checks import secondary_v3, t14_of
    i, kind, devb = job
    rec, lcs, popt = make(i, kind, devb)
    t1 = time.time()
    try:
        T14 = t14_of(popt)
        with contextlib.redirect_stdout(io.StringIO()):
            cl = pl.clean_all(lcs, period=popt[1], t0=popt[0], duration=T14)
            d2, e2, s2, r2 = pl.secondary_eclipse(cl, popt)
        rec.update(v2_depth_ppm=d2 * 1e6, v2_sigma=s2, v2_ratio=r2,
                   v2_status="FAIL" if (s2 > 3 and r2 > 0.1) else "PASS")
        t = np.asarray(cl.time.value, float); f = np.asarray(cl.flux.value, float)
        v3 = secondary_v3(t, f, popt, rec["teff"])
        rec.update({"v3_" + k: v for k, v in v3.items()})
        rec["v3_fail_2sigma"] = (v3["depth_ppm"] - 2 * v3["sigma_ppm"]) > v3["limit_ppm"] if np.isfinite(v3["z"]) else False
    except Exception as e:
        rec.update(error=f"{type(e).__name__}: {e}"[:150])
    rec["runtime_s"] = time.time() - t1
    return rec


def run(workers):
    devb = pd.read_csv(DEVTAB).beta_2h.dropna().values
    jobs = [(i, "planet", devb) for i in range(N_PL)] + [(i, "eb", devb) for i in range(N_EB)]
    rows = []
    with Pool(workers) as p:
        for n, r in enumerate(p.imap_unordered(run_one, jobs, chunksize=4)):
            rows.append(r)
            if (n + 1) % 500 == 0:
                print(f"{n + 1}/{len(jobs)}", flush=True)
                pd.DataFrame(rows).to_csv(OUT, index=False)
    pd.DataFrame(rows).to_csv(OUT, index=False)
    print("saved", OUT)


def ci(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))


def rate(s):
    k, n = int(s.sum()), int(len(s))
    lo, hi = ci(k, n)
    return f"{k}/{n} = {k / n:.1%} (95% {lo:.1%}–{hi:.1%})" if n else "n = 0"


def summary():
    d = pd.read_csv(OUT)
    err = d["error"].notna() if "error" in d else pd.Series(False, index=d.index)
    L = ["# (b) Secondary-eclipse check v3 — validation simulation, 2026-11-28", "",
         "Rules: sims/secondary_v3_sim.py header (committed before running). Dev-only simulation.",
         f"Stars: {len(d)} ({int(err.sum())} errors). v3 CANNOT_RUN: {int((d.v3_status == 'CANNOT_RUN').sum())}.", ""]
    d = d[~err]
    pl_, eb = d[d.kind == "planet"], d[d.kind == "eb"]
    f3, f2 = pl_.v3_status == "FAIL", pl_.v2_status == "FAIL"
    pc = pl_[(pl_.phase_curve_ppm >= 200) & (pl_.phase_curve_ppm <= 500)]
    r1a, r1b = f3.mean() <= 0.01, (pc.v3_status == "FAIL").mean() <= 0.02
    L += ["## Rule 1: planets falsely failed", "| | v3 | v2 |", "|---|---|---|",
          f"| all planets | {rate(f3)} | {rate(f2)} |",
          f"| phase curve 200–500 ppm | {rate(pc.v3_status == 'FAIL')} | {rate(pc.v2_status == 'FAIL')} |",
          f"| quiet | {rate(pl_[~pl_.spotted].v3_status == 'FAIL')} | {rate(pl_[~pl_.spotted].v2_status == 'FAIL')} |",
          f"| spotted | {rate(pl_[pl_.spotted].v3_status == 'FAIL')} | {rate(pl_[pl_.spotted].v2_status == 'FAIL')} |"]
    for lo, hi in ((0.5, 2), (2, 5), (5, 10), (10, 20)):
        s = pl_[pl_.spotted & (pl_.prot >= lo) & (pl_.prot < hi)]
        L.append(f"| spotted, P_rot {lo}–{hi} d | {rate(s.v3_status == 'FAIL')} | {rate(s.v2_status == 'FAIL')} |")
    L += [f"| (reported) v3 with depth − 2σ | {rate(pl_.v3_fail_2sigma.astype(bool))} | |",
          f"Rule 1: {'PASS' if (r1a and r1b) else 'FAIL'} (overall ≤ 1%: {'yes' if r1a else 'no'}; phase-curve ≤ 2%: {'yes' if r1b else 'no'})", ""]
    circ = eb[eb.ecc == 0]
    strong = circ[(circ.dsec_ppm >= 2 * circ.limit_ppm) & (circ.sec_white_snr >= 5)]
    r2 = (strong.v3_status == "FAIL").mean() >= 0.90
    L += ["## Rule 2: circular EBs, secondary ≥ 2 × planet limit and ≥ 5σ (white)", "| | v3 | v2 |", "|---|---|---|",
          f"| all | {rate(strong.v3_status == 'FAIL')} | {rate(strong.v2_status == 'FAIL')} |",
          f"| quiet | {rate(strong[~strong.spotted].v3_status == 'FAIL')} | {rate(strong[~strong.spotted].v2_status == 'FAIL')} |",
          f"| spotted | {rate(strong[strong.spotted].v3_status == 'FAIL')} | {rate(strong[strong.spotted].v2_status == 'FAIL')} |",
          f"Rule 2: {'PASS' if r2 else 'FAIL'} (≥ 90%)", ""]
    ecc = eb[eb.ecc > 0]
    es = ecc[(ecc.dsec_ppm >= 2 * ecc.limit_ppm) & (ecc.sec_white_snr >= 5)]
    L += ["## Rule 3 (reported): eccentric EBs, same strength cut",
          f"v3 {rate(es.v3_status == 'FAIL')}; v2 {rate(es.v2_status == 'FAIL')}.",
          f"All EBs (any strength): v3 {rate(eb.v3_status == 'FAIL')}; v2 {rate(eb.v2_status == 'FAIL')}.", "",
          f"Runtime per star (v2 + v3, after cleaning): median {d.runtime_s.median():.1f} s.", "",
          f"## Simulation rules 1–2: {'PASS' if (r1a and r1b and r2) else 'FAIL'} (rule 4 = dev check, separate file)"]
    open(MD, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(int(sys.argv[2]) if len(sys.argv) > 2 else 5)
    else:
        summary()
