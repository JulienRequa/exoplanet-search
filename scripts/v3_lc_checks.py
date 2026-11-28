"""v3 light-curve checks (design notes in docs/design_v3_vetting.md). v2 (pipeline.py) is unchanged.

(b) secondary_v3: secondary eclipse robust to stellar variability. The binding rules are in the
    header of sims/secondary_v3_sim.py (committed before any result).
"""
import numpy as np
import pipeline as pl

STATUSES = ("PASS", "WEAK", "FAIL", "CANNOT_RUN")
N_NULL, NULL_SEED = 200, 0
Z_STRONG = 3.0          # D3: one-sided ~0.1% → depth − 3σ must exceed the planet limit to FAIL


def planet_limit(k, a, teff):
    """Largest secondary-eclipse depth (ppm) a planet can have: reflection with albedo 1, (k/a)²,
    plus dayside thermal emission with no heat redistribution, k² · B(T_day)/B(T_eff) over the TESS
    band. Same as scripts/caveat_checks.planet_limit."""
    hP, kB, c = 6.626e-34, 1.381e-23, 3e8
    lam = np.linspace(600e-9, 1000e-9, 200)
    B = lambda T: 1 / (np.exp(hP * c / (lam * kB * T)) - 1) / lam ** 5
    tday = teff * np.sqrt(1 / a) * (2 / 3) ** 0.25
    return ((k / a) ** 2 + k ** 2 * np.trapz(B(tday), lam) / np.trapz(B(teff), lam)) * 1e6


def t14_of(popt):
    P = popt[1]
    grid = np.linspace(popt[0] - 0.5 * P, popt[0] + 0.5 * P, 20001)
    return float(np.mean(pl.transit_model(grid, *popt) < 1) * P)


def _event_depths(t, f, centres, T14, cad):
    """Per-event depth: mean of a local linear baseline (fit to flanks T14 ≤ |dt| ≤ 3·T14) minus
    the mean flux inside |dt| ≤ T14/2. Event used if the window is ≥ 50% filled and each flank is
    ≥ 30% filled. Returns arrays (depth, n_window)."""
    dep, nw = [], []
    n_win_exp = T14 / cad
    n_fl_exp = 2 * T14 / cad
    for tc in centres:
        lo, hi = np.searchsorted(t, [tc - 3 * T14, tc + 3 * T14])
        if hi - lo < 5:
            continue
        tt, ff = t[lo:hi] - tc, f[lo:hi]
        w = np.abs(tt) <= T14 / 2
        left = (tt <= -T14) & (tt >= -3 * T14)
        right = (tt >= T14) & (tt <= 3 * T14)
        if w.sum() < 0.5 * n_win_exp or left.sum() < 0.3 * n_fl_exp or right.sum() < 0.3 * n_fl_exp:
            continue
        fl = left | right
        A = np.vstack([np.ones(fl.sum()), tt[fl]]).T
        c0, c1 = np.linalg.lstsq(A, ff[fl], rcond=None)[0]
        dep.append(np.mean(c0 + c1 * tt[w]) - np.mean(ff[w]))
        nw.append(w.sum())
    return np.array(dep), np.array(nw)


def _phase_depth(t, f, t0, P, phase, T14, cad):
    n = np.arange(np.floor((t[0] - t0) / P) - 1, np.ceil((t[-1] - t0) / P) + 2)
    d, w = _event_depths(t, f, t0 + (n + phase) * P, T14, cad)
    if len(d) == 0:
        return np.nan, 0
    return float(np.sum(d * w) / np.sum(w)), len(d)


def secondary_v3(t, f, popt, teff, phase=0.5, seed=NULL_SEED):
    """Returns dict(status, detail, depth_ppm, sigma_ppm, z, limit_ppm, n_events, ellip_ppm)."""
    t = np.asarray(t, float); f = np.asarray(f, float)
    ok = np.isfinite(t) & np.isfinite(f)
    order = np.argsort(t[ok]); t, f = t[ok][order], f[ok][order]
    out = dict(depth_ppm=np.nan, sigma_ppm=np.nan, z=np.nan, limit_ppm=np.nan, n_events=0, ellip_ppm=np.nan)
    t0, P, k, a = popt[0], popt[1], popt[2], popt[3]
    T14 = t14_of(popt)
    if not T14 > 0:
        return dict(out, status="CANNOT_RUN", detail="no transit duration from the fit")
    cad = float(np.median(np.diff(t)))
    depth, nev = _phase_depth(t, f, t0, P, phase, T14, cad)
    out["n_events"] = nev
    if nev == 0:
        return dict(out, status="CANNOT_RUN", detail="no usable secondary window (gaps)")
    # empirical null: same statistic at fake phases away from the transit and from phase 0.5
    m = 4 * T14 / P
    rng = np.random.default_rng(seed)
    cand = rng.uniform(0, 1, 20 * N_NULL)
    dist0 = np.minimum(cand, 1 - cand)
    cand = cand[(dist0 > m) & (np.abs(cand - phase) > m)][:N_NULL]
    null = np.array([_phase_depth(t, f, t0, P, ph, T14, cad)[0] for ph in cand])
    null = null[np.isfinite(null)]
    if len(null) < 50:
        return dict(out, status="CANNOT_RUN", detail=f"null too small ({len(null)} fake windows; duration too long for the orbit)")
    sig = 1.4826 * np.median(np.abs(null - np.median(null)))
    teff_used = teff if np.isfinite(teff) else 10000.0      # missing Teff → generous (high) limit
    lim = planet_limit(k, a, teff_used)
    z = depth / sig if sig > 0 else np.nan
    out.update(depth_ppm=depth * 1e6, sigma_ppm=sig * 1e6, z=z, limit_ppm=lim)
    # ellipsoidal amplitude (reported): out of transit and eclipse
    ph = ((t - t0) / P) % 1
    away = (np.minimum(ph, 1 - ph) > T14 / P) & (np.abs(ph - phase) > T14 / P)
    if away.sum() > 100:
        A = np.vstack([np.ones(away.sum()), np.cos(2 * np.pi * ph[away]), np.sin(2 * np.pi * ph[away]),
                       np.cos(4 * np.pi * ph[away])]).T
        out["ellip_ppm"] = float(-np.linalg.lstsq(A, f[away], rcond=None)[0][3] * 1e6)
    txt = (f"{depth * 1e6:.0f} ± {sig * 1e6:.0f} ppm ({z:.1f}σ, {nev} events, local baseline); "
           f"planet limit {lim:.0f} ppm" + ("" if np.isfinite(teff) else " (Teff missing: 10,000 K used)"))
    if (depth - Z_STRONG * sig) * 1e6 > lim:
        return dict(out, status="FAIL", detail=txt + " → too deep for a planet")
    return dict(out, status="PASS", detail=txt + (" → detected, within the planet limit" if z >= 3 else ""))
