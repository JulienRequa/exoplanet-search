"""Rule B3 for the sibling search (docs/design_sibling_B3_2026-12-19.md, LOCKED 2026-12-19; lock
docs/sibling_injection_test_1b.lock). Applied after frozen v3 has given its class; edits no frozen file and never
makes a signal a planet candidate.

Stage 1 (B2, period guard): each vetting fit a strong failure comes from must line up with the reference ephemeris
(the search's own detection, or the true / catalogue one in the EB checks) within τ = D_ref + 0.05/6 d (+ an optional
widening for a catalogue reference): smear ≤ τ, |offset| ≤ τ, fit depth > 0. A failing fit's strong failures are set
aside; none left → needs follow-up.
Stage 2 (B1, density profile): still likely false positive with density as the only strong failure, on a density fit
that passed stage 1 → profile over ln ρ★ (61 values, ln ρ_cat ± 1.5); √T < 3 → needs follow-up.
"""
import numpy as np

TAU_GRID = 0.05 / 6.0                 # d: half the search grid step's whole-span drift (0.05 d / (3·span) / 2)
SIG_CAT = 0.30                        # frozen catalogue density error (pipeline.density_check)
PROFILE_HALF, PROFILE_STEP = 1.5, 0.05
SQRT_T_MAX = 3.0
LFP, FU = "likely false positive", "needs follow-up"

# §5.1: which fit each strong failure comes from ("dens" becomes "two" when v3 fell back to the 2-sector density)
SOURCE = {"secondary eclipse FAIL": "sec", "odd/even FAIL": "oe", "density FAIL": "dens", "size FAIL": "two",
          "grazing (v2) FAIL": "two", "pixel check FAIL": "two", "neighbour depth (v2) FAIL": "two",
          "Gaia orbit at the period FAIL": None}


def fit_depth(popt):
    import pipeline as pl
    t0, P = float(popt[0]), float(popt[1])
    g = np.linspace(t0 - 0.25 * min(P, 1.0), t0 + 0.25 * min(P, 1.0), 4001)
    return float(1.0 - np.min(pl.transit_model(g, *popt)))


def _wrap(d, P):
    return (d + 0.5 * P) % P - 0.5 * P


def guard(ref, fit, edges, widen=0.0):
    """Period guard for one fit. ref = dict(P, t0, D) (days, BTJD); fit = dict(P, t0, depth); edges = [(t_start,
    t_end)] of the sectors the fit used. → dict(pass, smear, offset, tau, n_edges)."""
    tau = float(ref["D"]) + TAU_GRID + float(widen)
    Pf, tf = float(fit["P"]), float(fit["t0"])
    d = []
    for a, b in edges:
        for T in (a, b):
            ts = ref["t0"] + np.round((T - ref["t0"]) / ref["P"]) * ref["P"]
            tp = tf + np.round((ts - tf) / Pf) * Pf
            d.append(_wrap(ts - tp, Pf))
    d = np.asarray(d, float)
    if d.size == 0 or not np.isfinite(d).all():
        return dict(passed=None, smear=None, offset=None, tau=tau, n_edges=int(d.size))
    ang = np.sort((d / Pf) % 1.0)
    gaps = np.diff(np.r_[ang, ang[0] + 1.0])
    smear = float((1.0 - gaps.max()) * Pf) if ang.size > 1 else 0.0
    mean = np.angle(np.mean(np.exp(2j * np.pi * d / Pf))) / (2 * np.pi) * Pf
    ok = bool(smear <= tau and abs(mean) <= tau and float(fit.get("depth", 0.0)) > 0.0)
    return dict(passed=ok, smear=smear, offset=float(mean), tau=tau, n_edges=int(d.size))


def stage1(frozen_cls, strong, guards, dens_role="dens"):
    """frozen_cls, strong (list of v3 strong-failure strings), guards {role: guard dict or None}.
    → (class after stage 1, remaining strong, set-aside strong)."""
    if frozen_cls != LFP:
        return frozen_cls, list(strong), []
    keep, aside = [], []
    for s in strong:
        role = SOURCE.get(s)
        if role == "dens":
            role = dens_role
        g = guards.get(role) if role else None
        if g is not None and g.get("passed") is False:
            aside.append(s)
        else:                         # passed, not measurable (§5.2) or not from a fit: kept
            keep.append(s)
    return (LFP if keep else FU), keep, aside


def needs_stage2(cls1, keep, guards, dens_role):
    g = guards.get("dens")
    return (cls1 == LFP and keep == ["density FAIL"] and dens_role == "dens" and g is not None
            and g.get("passed") is True)


def rho_cat_of(logg, R):
    from gaia_v3 import G_CGS, RSUN
    return 3 * 10 ** float(logg) / (4 * np.pi * G_CGS * float(R) * RSUN)


def profile(lc, popt, ld_prior, rho_cat, beta):
    """§1 stage 2 / §5.4. lc: the density fit's cleaned light curve; popt: its best fit. → dict(sqrtT, ...)"""
    import pipeline as pl
    from v3_lc_checks import t14_of
    t = np.asarray(lc.time.value, float)
    f = np.asarray(lc.flux.value, float)
    ok = np.isfinite(t) & np.isfinite(f)
    t, f = t[ok], f[ok]
    P, T0 = float(popt[1]), float(popt[0])
    T14 = t14_of(popt)
    near = np.abs(_wrap(t - T0, P)) < max(2 * T14, 0.1)
    t, f = t[near], f[near]
    m0 = pl.transit_model(t, *popt)
    oot = m0 >= 1.0
    sigma = float(np.std((f - m0)[oot])) if oot.sum() > 10 else float(np.std(f - m0))
    lo = [T0 - 0.01, P - 0.0001, 0.01, 0.0, 0.0, 0.0]
    hi = [T0 + 0.01, P + 0.0001, 1.00, 1.2, 1.0, 1.0]
    q = pl.u_to_q(popt[5], popt[6])

    def a_of(rho, per):
        return (rho * 1000.0 * pl.G * (per * 86400.0) ** 2 / (3 * np.pi)) ** (1.0 / 3.0)

    # free refit (same data, σ, prior): χ²(best free)
    def free(tt, t0_, per, rp, a, b, q1, q2):
        return pl.transit_model(tt, t0_, per, rp, a, b, *pl.q_to_u(q1, q2))
    lof = [T0 - 0.01, P - 0.0001, 0.01, 1.5, 0.0, 0.0, 0.0]
    hif = [T0 + 0.01, P + 0.0001, 1.00, 100.0, 1.2, 1.0, 1.0]
    s0 = np.clip([T0, P, popt[2], popt[3], popt[4], *q], lof, hif)
    try:
        _, _, chi2_free = pl._ld_fit(free, t, f, s0, (lof, hif), ld_prior, sigma)
    except (RuntimeError, ValueError):
        chi2_free = np.inf

    lnc = np.log(rho_cat)
    grid = lnc + np.arange(-PROFILE_HALF, PROFILE_HALF + 1e-9, PROFILE_STEP)
    chi2 = np.full(grid.size, np.inf)
    start_free = np.clip([T0, P, popt[2], popt[4], *q], lo, hi)
    rho_fit = 3 * np.pi / (pl.G * (P * 86400) ** 2) * popt[3] ** 3 / 1000
    i0 = int(np.argmin(np.abs(grid - np.log(max(rho_fit, 1e-6)))))
    sols = {}
    order = [i0] + [i for k in range(1, grid.size) for i in (i0 + k, i0 - k) if 0 <= i < grid.size]
    for i in order:
        rho = float(np.exp(grid[i]))

        def model(tt, t0_, per, rp, b, q1, q2, _r=rho):
            return pl.transit_model(tt, t0_, per, rp, a_of(_r, per), b, *pl.q_to_u(q1, q2))
        starts = [start_free]
        nb = [j for j in (i - 1, i + 1) if j in sols]
        if nb:
            starts.append(np.clip(sols[nb[0]], lo, hi))
        best = None
        for st in starts:
            try:
                x, _, c2 = pl._ld_fit(model, t, f, st, (lo, hi), ld_prior, sigma)
            except (RuntimeError, ValueError):
                continue
            if best is None or c2 < best[1]:
                best = (x, c2)
        if best is not None:
            sols[i] = best[0]
            chi2[i] = best[1]
    if not np.isfinite(chi2).any():
        return dict(sqrtT=None, why="profile fits failed")
    cmin = min(chi2_free, np.nanmin(chi2[np.isfinite(chi2)]))
    b2 = float(beta) ** 2 if (beta is not None and np.isfinite(beta) and beta > 0) else 1.0
    T = (chi2 - cmin) / b2 + ((grid - lnc) / SIG_CAT) ** 2
    j = int(np.nanargmin(T))
    return dict(sqrtT=float(np.sqrt(max(T[j], 0.0))), ln_rho_best=float(grid[j]), ln_rho_cat=float(lnc),
                rho_fit=float(rho_fit), beta=float(np.sqrt(b2)), n_points=int(t.size), n_grid_ok=int(np.isfinite(chi2).sum()))


def classify(frozen_cls, strong, guards, dens_role, stage2_fn):
    """Full B3. stage2_fn() → profile dict (called only when stage 2 can change the class)."""
    cls1, keep, aside = stage1(frozen_cls, strong, guards, dens_role)
    out = dict(b3_class=cls1, b3_stage1_aside="; ".join(aside), b3_stage2=None, b3_sqrtT=None)
    if needs_stage2(cls1, keep, guards, dens_role):
        p = stage2_fn()
        out["b3_stage2"] = p
        if p and p.get("sqrtT") is not None:
            out["b3_sqrtT"] = p["sqrtT"]
            if p["sqrtT"] < SQRT_T_MAX:
                out["b3_class"] = FU
    return out
