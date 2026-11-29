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


# ---------------------------------------------------------------------------------------------
# (a) odd/even for variable stars. Binding rules: header of sims/oddeven_v3_sim.py.
Z_OE = 3.29             # D3: two-sided 0.1% → |z| ≥ 3.29 FAILs


def _transit_scales(t, f, sec, t0, P, popt, T14, cad, shift=0.0):
    """Per fully covered event at t0 + shift + n·P: joint least-squares fit, over |dt| ≤ 3·T14, of
    a local polynomial baseline (order 1, or 2 if χ² improves by > 10) minus s·shape, where shape =
    1 − transit_model (the global fit, centred on the event). s = event depth / global depth.
    Fully covered: ≥ 80% of the expected in-transit cadences, and each flank (T14/2 ≤ |dt| ≤ 3·T14)
    ≥ 30% filled. Returns rows (n, sector, s)."""
    depth = 1 - pl.transit_model(np.array([popt[0]]), *popt)[0]
    if not depth > 0:
        return np.zeros((0, 3))
    rows = []
    n_all = np.arange(np.floor((t[0] - t0 - shift) / P) - 1, np.ceil((t[-1] - t0 - shift) / P) + 2)
    for n in n_all:
        tc = t0 + shift + n * P
        lo, hi = np.searchsorted(t, [tc - 3 * T14, tc + 3 * T14])
        if hi - lo < 10:
            continue
        dt, ff, ss = t[lo:hi] - tc, f[lo:hi], sec[lo:hi]
        intr = np.abs(dt) <= T14 / 2
        left = (dt < -T14 / 2) & (dt >= -3 * T14)
        right = (dt > T14 / 2) & (dt <= 3 * T14)
        if intr.sum() < 0.8 * T14 / cad or left.sum() < 0.3 * 2.5 * T14 / cad or right.sum() < 0.3 * 2.5 * T14 / cad:
            continue
        shape = (1 - pl.transit_model(popt[0] + dt, *popt)) / depth
        best = None
        for order in (1, 2):
            A = np.vstack([dt ** j for j in range(order + 1)] + [-shape]).T
            coef, res, *_ = np.linalg.lstsq(A, ff, rcond=None)
            chi = float(np.sum((ff - A @ coef) ** 2))
            if best is None:
                best = (chi, coef[-1])
            else:
                s1 = np.var(ff - A @ coef)
                if s1 > 0 and (best[0] - chi) / s1 > 10:
                    best = (chi, coef[-1])
        rows.append((n, np.bincount(ss.astype(int)).argmax() if ss.size else 0, best[1]))
    return np.array(rows, float).reshape(-1, 3)


def _oe_stat(rows):
    """Within-sector odd − even mean of s, combined over sectors weighted by events. None if no
    sector has both parities."""
    num = den = 0.0
    for s in np.unique(rows[:, 1]) if len(rows) else []:
        g = rows[rows[:, 1] == s]
        odd, even = g[g[:, 0] % 2 == 1, 2], g[g[:, 0] % 2 == 0, 2]
        if len(odd) and len(even):
            w = len(g)
            num += w * (odd.mean() - even.mean()); den += w
    return num / den if den else None


def oddeven_v3(t, f, sector, popt, seed=NULL_SEED):
    """Returns dict(status, detail, D, sigma, z, n_events, var_flag)."""
    t = np.asarray(t, float); f = np.asarray(f, float)
    sector = np.asarray(sector) if sector is not None else np.zeros(t.size, int)
    ok = np.isfinite(t) & np.isfinite(f)
    o = np.argsort(t[ok]); t, f, sector = t[ok][o], f[ok][o], sector[ok][o]
    out = dict(D=np.nan, sigma=np.nan, z=np.nan, n_events=0, var_flag=False)
    t0, P = popt[0], popt[1]
    T14 = t14_of(popt)
    if not T14 > 0:
        return dict(out, status="CANNOT_RUN", detail="no transit duration from the fit")
    cad = float(np.median(np.diff(t)))
    rows = _transit_scales(t, f, sector, t0, P, popt, T14, cad)
    D = _oe_stat(rows)
    out["n_events"] = len(rows)
    if D is None:
        return dict(out, status="CANNOT_RUN", detail="no sector with fully covered odd AND even transits")
    m = 4 * T14 / P
    rng = np.random.default_rng(seed)
    cand = rng.uniform(0, 1, 20 * N_NULL)
    cand = cand[(np.minimum(cand, 1 - cand) > m) & (np.abs(cand - 0.5) > m)][:N_NULL]
    null = []
    for ph in cand:
        d = _oe_stat(_transit_scales(t, f, sector, t0, P, popt, T14, cad, shift=ph * P))
        if d is not None:
            null.append(d)
    null = np.array(null)
    if len(null) < 50:
        return dict(out, status="CANNOT_RUN", detail=f"null too small ({len(null)} fake event pairs)")
    sig = 1.4826 * np.median(np.abs(null - np.median(null)))
    z = (D - np.median(null)) / sig if sig > 0 else np.nan
    out.update(D=D, sigma=sig, z=z)
    # variability flag (reported): Lomb–Scargle peak at P, 2P or P/2 with amplitude ≥ 0.3 × depth
    try:
        from astropy.timeseries import LombScargle
        ph = ((t - t0) / P + 0.5) % 1 - 0.5
        away = np.abs(ph) * P > T14
        depth = 1 - pl.transit_model(np.array([t0]), *popt)[0]
        for Pt in (P, 2 * P, P / 2):
            ls = LombScargle(t[away], f[away])
            fr = np.linspace(0.97 / Pt, 1.03 / Pt, 50)
            pw = ls.power(fr)
            amp = np.sqrt(np.max(pw) * 2 * np.var(f[away]))       # approx. semi-amplitude
            if amp >= 0.3 * depth:
                out["var_flag"] = True
    except Exception:
        pass
    txt = (f"odd − even = {D * 100:.1f}% of depth ± {sig * 100:.1f}% ({z:.1f}σ, {len(rows)} transits, "
           f"local baselines)" + ("; variability near orbital period" if out["var_flag"] else ""))
    if abs(z) >= Z_OE:
        return dict(out, status="FAIL", detail=txt + " → odd/even depths differ")
    return dict(out, status="PASS", detail=txt)


# =============================================================================================
# VERSION 2 of (b) and (a) — 2026-11-28, after both v1 versions failed validation (Julien: "Yes,
# write version-2 rules for (b) and (a), committed before any re-run, tested on new simulated
# stars"). Binding rules: headers of sims/secondary_v3b_sim.py and sims/oddeven_v3b_sim.py.
# The v1 functions above are kept unchanged for the record.
#
# Changes, both checks:
#  - Short orbits (T14 > P/20, about P < 2 d for a Sun-like star) use the report-card comparison
#    window (scripts/report_cards.py): fit window |dt| ≤ 2·T14 instead of 3·T14.
#  - Points within 0.75·T14 of a real transit (and, for fake secondary windows, of phase 0.5) are
#    dropped from every fit, so fake windows may sit close to the events; fake centres need only
#    stay ≥ 1.25·T14 from them (their in-event part never touches an event). v1 needed 4·T14, which
#    left no room on short orbits.
#  - σ = spread of the statistic at 200 fake positions. On short orbits only: the larger of that and
#    the event-to-event scatter, because neighbouring fake positions there share most of their data.
# (b) only: per-event depth from a joint fit of a linear baseline + s × the uniform-disc eclipse
#    shape (unbiased full depth; v1's window mean under-read it by ~10%); FAIL at depth − 3.09σ
#    above the planet limit (D3: 0.1% one-sided).
# (a) only: every fake event set is measured on a light curve re-cleaned with the fake events masked
#    exactly like the real transits (v2 cleaning: ±0.75 × the cleaning duration), so real and fake
#    events are treated the same; the phase-0.5 exclusion is dropped (anything repeating every P
#    cancels in odd − even).
# =============================================================================================
SHORT_FRAC = 1 / 20
ZONE = 0.75
FAKE_MIN = 1.25
MIN_EV_SCATTER = 8
Z_B2 = 3.09             # D3 (corrected): 0.1% one-sided
Z_A2 = 3.29             # D3: 0.1% two-sided
# (a) version 3 (2026-11-29, final attempt): the only change from version 2 is the cut. D3 defines the
# strong-failure level as a 0.1% false-failure rate MEASURED IN SIMULATION; 3.29 assumed Gaussian z,
# but the version-2 simulation (old seeds 140,000,000+, now development data) showed heavier tails
# (0.5% of 5,000 planets beyond 3.29; core calibrated, 1.4826·MAD(z) = 0.98). Cut = 95% upper bound
# (bootstrap, 2,000 resamples, seed 0) of the 99.9th percentile of |z| over those 5,000 planets:
# point estimate 4.04, 95% range 3.68–4.47. The upper bound keeps the 0.1% target with margin.
Z_A3 = 4.47


def window_half(T14, P):
    return 2 * T14 if T14 > SHORT_FRAC * P else 3 * T14


def _zone(t, t0, P, phase, half):
    d = ((t - t0) / P - phase + 0.5) % 1 - 0.5
    return np.abs(d) * P < half


def occ_shape(popt):
    """Uniform-disc eclipse template centred at dt = 0, 1 at full depth (u = 0)."""
    p0 = np.array(popt, float).copy(); p0[5] = p0[6] = 0.0
    full = 1 - pl.transit_model(np.array([p0[0]]), *p0)[0]
    return lambda dt: (1 - pl.transit_model(p0[0] + dt, *p0)) / full if full > 0 else np.zeros(np.size(dt))


def tr_shape(popt):
    """Transit dip of the global fit centred at dt = 0 (not normalised): the fitted scale s is then
    event depth / global depth (1 for a nominal transit). (v1 normalised the shape, so its s and D
    were in flux units, which its detail text mislabelled as "% of depth"; z was unaffected.)"""
    return lambda dt: 1 - pl.transit_model(popt[0] + dt, *popt)


def _gls_var(A, dt, noise):
    """Variance of the last least-squares coefficient for white + AR(1) noise (σ_w, σ_ar, τ in d)."""
    sw, sar, tau = noise
    C = sar ** 2 * np.exp(-np.abs(dt[:, None] - dt[None, :]) / tau) + np.eye(dt.size) * sw ** 2
    M = np.linalg.pinv(A.T @ A) @ A.T
    return float((M @ C @ M.T)[-1, -1])


def _scales2(t, f, sec, t0, P, phase, T14, W, cad, shape, drop, orders, min_in, noise=None):
    """Per event centred at t0 + (n + phase)·P: joint least-squares fit over |dt| ≤ W (points in
    `drop` removed) of a polynomial baseline (orders tried in turn; a higher order is kept only if
    χ² improves by > 10 in units of the residual variance) minus s × shape(dt). Used if the in-event
    part (|dt| ≤ T14/2) has ≥ min_in of its expected cadences and each flank (T14/2 < |dt| ≤ W) ≥ 30%.
    Returns array rows (n, sector, s, n_in, var_true) — var_true only if `noise` is given."""
    rows = []
    nfl = (W - T14 / 2) / cad
    n_all = np.arange(np.floor((t[0] - t0) / P - phase) - 1, np.ceil((t[-1] - t0) / P - phase) + 2)
    for n in n_all:
        tc = t0 + (n + phase) * P
        lo, hi = np.searchsorted(t, [tc - W, tc + W])
        if hi - lo < 10:
            continue
        k = ~drop[lo:hi]
        dt, ff, ss = t[lo:hi][k] - tc, f[lo:hi][k], sec[lo:hi][k]
        intr = np.abs(dt) <= T14 / 2
        if intr.sum() < min_in * T14 / cad or (dt < -T14 / 2).sum() < 0.3 * nfl or (dt > T14 / 2).sum() < 0.3 * nfl:
            continue
        sh = -shape(dt)
        best = None
        for order in orders:
            A = np.vstack([dt ** j for j in range(order + 1)] + [sh]).T
            coef = np.linalg.lstsq(A, ff, rcond=None)[0]
            chi = float(np.sum((ff - A @ coef) ** 2))
            if best is None:
                best = (chi, coef[-1], A)
            else:
                s1 = np.var(ff - A @ coef)
                if s1 > 0 and (best[0] - chi) / s1 > 10:
                    best = (chi, coef[-1], A)
        v = _gls_var(best[2], dt, noise) if noise is not None else np.nan
        rows.append((n, np.bincount(ss.astype(int)).argmax() if ss.size else 0, best[1], intr.sum(), v))
    return np.array(rows, float).reshape(-1, 5)


def _fake_phases(T14, P, avoid, seed):
    rng = np.random.default_rng(seed)
    c = rng.uniform(0, 1, 50 * N_NULL)
    m = FAKE_MIN * T14 / P
    ok = np.ones(c.size, bool)
    for a in avoid:
        d = np.abs((c - a + 0.5) % 1 - 0.5)
        ok &= d >= m
    return c[ok][:N_NULL]


def _mad(x):
    return 1.4826 * np.median(np.abs(x - np.median(x)))


def secondary_v3b(t, f, popt, teff, seed=NULL_SEED, noise=None):
    """(b) version 2. Returns dict(status, detail, depth_ppm, sigma_ppm, sigma_null_ppm,
    sigma_ev_ppm, z, limit_ppm, n_events, short, ellip_ppm, sigma_true_ppm)."""
    t = np.asarray(t, float); f = np.asarray(f, float)
    ok = np.isfinite(t) & np.isfinite(f)
    o = np.argsort(t[ok]); t, f = t[ok][o], f[ok][o]
    sec = np.zeros(t.size, int)
    out = dict(depth_ppm=np.nan, sigma_ppm=np.nan, sigma_null_ppm=np.nan, sigma_ev_ppm=np.nan, z=np.nan,
               limit_ppm=np.nan, n_events=0, short=False, ellip_ppm=np.nan, sigma_true_ppm=np.nan)
    t0, P, k, a = popt[0], popt[1], popt[2], popt[3]
    T14 = t14_of(popt)
    if not T14 > 0:
        return dict(out, status="CANNOT_RUN", detail="no transit duration from the fit")
    cad = float(np.median(np.diff(t)))
    W = window_half(T14, P); out["short"] = bool(W < 3 * T14)
    shape = occ_shape(popt)
    z0 = _zone(t, t0, P, 0.0, ZONE * T14)
    z5 = _zone(t, t0, P, 0.5, ZONE * T14)
    rows = _scales2(t, f, sec, t0, P, 0.5, T14, W, cad, shape, z0, (1,), 0.5, noise)
    out["n_events"] = len(rows)
    if len(rows) == 0:
        return dict(out, status="CANNOT_RUN", detail="no usable secondary window (gaps)")
    w = rows[:, 3]
    depth = float(np.sum(w * rows[:, 2]) / np.sum(w))
    if noise is not None:
        out["sigma_true_ppm"] = float(np.sqrt(np.sum(w ** 2 * rows[:, 4])) / np.sum(w) * 1e6)
    null = []
    for ph in _fake_phases(T14, P, (0.0, 0.5), seed):
        r = _scales2(t, f, sec, t0, P, ph, T14, W, cad, shape, z0 | z5, (1,), 0.5)
        if len(r):
            null.append(np.sum(r[:, 3] * r[:, 2]) / np.sum(r[:, 3]))
    null = np.array(null)
    if len(null) < 50:
        return dict(out, status="CANNOT_RUN", detail=f"null too small ({len(null)} fake windows)")
    s_null = _mad(null)
    s_ev = (_mad(rows[:, 2]) * np.sqrt(np.sum(w ** 2)) / np.sum(w)
            if (out["short"] and len(rows) >= MIN_EV_SCATTER) else np.nan)
    sig = float(np.nanmax([s_null, s_ev]))
    teff_used = teff if np.isfinite(teff) else 10000.0
    lim = planet_limit(k, a, teff_used)
    z = depth / sig if sig > 0 else np.nan
    out.update(depth_ppm=depth * 1e6, sigma_ppm=sig * 1e6, sigma_null_ppm=s_null * 1e6,
               sigma_ev_ppm=s_ev * 1e6, z=z, limit_ppm=lim)
    ph = ((t - t0) / P) % 1
    away = ~(z0 | z5)
    if away.sum() > 100:
        A = np.vstack([np.ones(away.sum()), np.cos(2 * np.pi * ph[away]), np.sin(2 * np.pi * ph[away]),
                       np.cos(4 * np.pi * ph[away])]).T
        out["ellip_ppm"] = float(-np.linalg.lstsq(A, f[away], rcond=None)[0][3] * 1e6)
    txt = (f"{depth * 1e6:.0f} ± {sig * 1e6:.0f} ppm ({z:.1f}σ, {len(rows)} events, local fit"
           f"{', short-orbit window' if out['short'] else ''}); planet limit {lim:.0f} ppm"
           + ("" if np.isfinite(teff) else " (Teff missing: 10,000 K used)"))
    if (depth - Z_B2 * sig) * 1e6 > lim:
        return dict(out, status="FAIL", detail=txt + " → too deep for a planet")
    return dict(out, status="PASS", detail=txt + (" → detected, within the planet limit" if z >= 3 else ""))


# ---- re-cleaning (a v2): exact copy of pipeline.clean's steps, with extra masked positions ----
def preclean(time, flux, flux_err, fmt=None):
    """pipeline.clean up to (not including) the flatten: NaNs, ramp trim, upper outliers.
    fmt: astropy time format of the original light curve ("btjd" for TESS files; None = what
    lightkurve picks for plain numbers, as in the simulations) — needed for bit-identical results."""
    import lightkurve as lk
    from astropy.time import Time
    tm = np.asarray(time, float) if fmt is None else Time(np.asarray(time, float), format=fmt, scale="tdb")
    # flux kept in its stored precision (TESS files: 32-bit), as pipeline.clean does
    lc = lk.LightCurve(time=tm, flux=np.asarray(flux), flux_err=np.asarray(flux_err)).remove_nans()
    lc = lk.LightCurve(time=lc.time, flux=np.asarray(lc.flux.value), flux_err=np.asarray(lc.flux_err.value))
    t = np.asarray(lc.time.value, dtype=float)
    restarts = np.r_[t[0], t[1:][np.diff(t) > 0.5]]
    stops = np.r_[t[:-1][np.diff(t) > 0.5], t[-1]]
    keep = np.ones(len(t), dtype=bool)
    for start in restarts:
        keep &= ~((t >= start) & (t < start + 0.25))
    for stop in stops:
        keep &= ~((t <= stop) & (t > stop - 0.25))
    lc = lc[keep]
    return lc.remove_outliers(sigma_upper=4, sigma_lower=float("inf"))


def reclean(pres, sectors, P, T0, D, extra_phase=None, stitch=True):
    """Flatten each pre-cleaned sector with the v2 transit mask (|phase| < 0.75·D) plus, if given,
    the same mask around T0 + extra_phase·P; join as pipeline.clean_all (stitch) or, for a single
    sector analysed alone, as pipeline.clean (stitch=False). Returns (t, f, sector)."""
    import lightkurve as lk
    out = []
    for lc, s in zip(pres, sectors):
        t = np.asarray(lc.time.value, dtype=float)
        mask = np.abs((t - T0 + 0.5 * P) % P - 0.5 * P) < 0.75 * D
        if extra_phase is not None:
            mask |= np.abs((t - T0 - extra_phase * P + 0.5 * P) % P - 0.5 * P) < 0.75 * D
        c = lc.flatten(window_length=721, mask=mask)
        c["sector"] = np.full(len(c), int(s))
        out.append(c)
    c = lk.LightCurveCollection(out).stitch() if stitch else out[0]
    return (np.asarray(c.time.value, float), np.asarray(c.flux.value, float),
            np.asarray(c["sector"]).astype(int))


def _oe_stat2(rows):
    """Within-sector odd − even mean of s, combined over sectors weighted by events; also the
    event-scatter variance (residuals about the parity means) and the true variance if present.
    Returns (D, var_scatter_or_nan, var_true_or_nan) or None."""
    num = den = 0.0
    res, vt, parts = [], 0.0, []
    for s in np.unique(rows[:, 1]) if len(rows) else []:
        g = rows[rows[:, 1] == s]
        od, ev = g[g[:, 0] % 2 == 1], g[g[:, 0] % 2 == 0]
        if len(od) and len(ev):
            w = len(g)
            num += w * (od[:, 2].mean() - ev[:, 2].mean()); den += w
            res += list(od[:, 2] - od[:, 2].mean()) + list(ev[:, 2] - ev[:, 2].mean())
            parts.append((w, len(od), len(ev)))
            vt += w ** 2 * (od[:, 4].sum() / len(od) ** 2 + ev[:, 4].sum() / len(ev) ** 2)
    if not den:
        return None
    vs = np.nan
    if len(res) >= MIN_EV_SCATTER:
        ss = 1.4826 * np.median(np.abs(np.array(res)))
        vs = sum(w ** 2 * ss ** 2 * (1 / no + 1 / ne) for w, no, ne in parts) / den ** 2
    return num / den, vs, vt / den ** 2


def oddeven_v3b(raw, clean_par, popt, seed=NULL_SEED, stitch=True, noise=None, fmt=None, z_cut=Z_A2):
    """(a) version 2. raw: list of (time, flux, flux_err, sector) per sector, uncleaned;
    clean_par: (P, T0, D) used by the v2 cleaning mask. Returns dict(status, detail, D, sigma,
    sigma_null, sigma_ev, z, n_events, short, var_flag, sigma_true)."""
    pres = [preclean(*r[:3], fmt=fmt) for r in raw]
    secs = [r[3] for r in raw]
    Pc, T0c, Dc = clean_par
    t, f, sec = reclean(pres, secs, Pc, T0c, Dc, stitch=stitch)
    out = dict(D=np.nan, sigma=np.nan, sigma_null=np.nan, sigma_ev=np.nan, z=np.nan, n_events=0,
               short=False, var_flag=False, sigma_true=np.nan)
    t0, P = popt[0], popt[1]
    T14 = t14_of(popt)
    if not T14 > 0:
        return dict(out, status="CANNOT_RUN", detail="no transit duration from the fit")
    cad = float(np.median(np.diff(t)))
    W = window_half(T14, P); out["short"] = bool(W < 3 * T14)
    shape = tr_shape(popt)
    rows = _scales2(t, f, sec, t0, P, 0.0, T14, W, cad, shape, np.zeros(t.size, bool), (1, 2), 0.8, noise)
    st = _oe_stat2(rows)
    out["n_events"] = len(rows)
    if st is None:
        return dict(out, status="CANNOT_RUN", detail="no sector with fully covered odd AND even transits")
    D, vs, vt = st
    if noise is not None:
        out["sigma_true"] = float(np.sqrt(vt))
    null = []
    for ph in _fake_phases(T14, P, (0.0,), seed):
        tt, ff, ss = reclean(pres, secs, Pc, T0c, Dc, extra_phase=ph, stitch=stitch)
        z0 = _zone(tt, t0, P, 0.0, ZONE * T14)
        r = _scales2(tt, ff, ss, t0, P, ph, T14, W, cad, shape, z0, (1, 2), 0.8)
        x = _oe_stat2(r)
        if x is not None:
            null.append(x[0])
    null = np.array(null)
    if len(null) < 50:
        return dict(out, status="CANNOT_RUN", detail=f"null too small ({len(null)} fake event sets)")
    s_null = _mad(null)
    s_ev = np.sqrt(vs) if (out["short"] and np.isfinite(vs)) else np.nan
    sig = float(np.nanmax([s_null, s_ev]))
    z = (D - np.median(null)) / sig if sig > 0 else np.nan
    out.update(D=D, sigma=sig, sigma_null=s_null, sigma_ev=s_ev, z=z)
    try:
        from astropy.timeseries import LombScargle
        away = ~_zone(t, t0, P, 0.0, T14)
        depth = 1 - pl.transit_model(np.array([t0]), *popt)[0]
        ls = LombScargle(t[away], f[away])
        for Pt in (P, 2 * P, P / 2):
            pw = ls.power(np.linspace(0.97 / Pt, 1.03 / Pt, 50))
            if np.sqrt(np.max(pw) * 2 * np.var(f[away])) >= 0.3 * depth:
                out["var_flag"] = True
    except Exception:
        pass
    txt = (f"odd − even = {D * 100:+.2f}% of depth ± {sig * 100:.2f}% ({z:+.1f}σ, {len(rows)} transits, "
           f"local fits, fake events re-cleaned{', short-orbit window' if out['short'] else ''})"
           + ("; variability near orbital period" if out["var_flag"] else ""))
    if abs(z) >= z_cut:
        return dict(out, status="FAIL", detail=txt + " → odd/even depths differ")
    return dict(out, status="PASS", detail=txt)


def oddeven_v3c(raw, clean_par, popt, seed=NULL_SEED, stitch=True, noise=None, fmt=None):
    """(a) version 3 = version 2 with the simulation-measured cut Z_A3 (see Z_A3). Nothing else changes."""
    return oddeven_v3b(raw, clean_par, popt, seed=seed, stitch=stitch, noise=noise, fmt=fmt, z_cut=Z_A3)
