"""Eclipsing-binary search, one star: detection, twin rule, classes, variability guard.
docs/design_eb_search_2026-12-23.md §2–4 (LOCKED 2026-12-23, with §10). pipeline.py and the frozen v3 code are
imported and never changed. The sibling search's functions are reused unchanged (load, measure, stitch, binned,
star_tier, transit_mask); its cleaning is copied here only to make the flattening window a parameter (§2.4).

Interpretations, fixed in the code before any test (written in the lock note):
  * Detection (§2.3): a peak qualifies as in the sibling search (≥ 3 eclipses with data, halves test). Threshold
    by noise tier: normal 13.2, strict 30.1, tier 3 = strict and "low confidence". A qualifying peak with depth
    ≥ 1 % is a detection when SNR ≥ 13.2 whatever the tier, and is not "low confidence".
  * EB-T (§3) needs the twin rule's "P or 2P" case **and** binary evidence by size or shape (depth ≥ 5 %, or V-shape
    with depth ≥ 1 %) **and** ≥ 4 eclipses; EB-1 has the same evidence (or odd/even ≥ 3σ) with no secondary, when
    EB-T does not apply. Without binary evidence an eclipse is "eclipse-like, not confirmed".
  * Secondary (§3): v3's local-baseline depth (v3_lc_checks._phase_depth) scanned over phases 0.05–0.95 in steps
    of D1/(4P); σ = 1.4826·MAD of the scan's depths away from the primary and the candidate (the empirical
    red-noise null of secondary_v3, applied to the scan).
  * Duty cycle (§3 EW-like) = fraction of 50 phase bins at P whose flux sits below the out-of-eclipse level
    (median of the brightest 30 % of bins) by more than max(3σ_bin, 0.1·δ1).
  * Shape test (§4.1): χ² on all points (σ = 1.4826·MAD of the sinusoid residuals), BIC = χ² + k ln n; trapezoid
    model = baseline + primary trapezoid (+ a secondary trapezoid of the same shape at φ2 when the secondary is
    ≥ 3σ); sinusoid model = constant + 3 harmonics (fundamental + 2).
  * EW test (§4.2 b): at the adopted P with phase 0 at the minimum, the cos(2·2πφ) coefficient has the same sign
    as the fundamental's (sharper minima than maxima) at ≥ 3σ (σ from the fit, × β, the 30-min binned-residual
    red-noise factor).
  * Duration bound (§4.4): T_max = P/π · arcsin(min(1, (R* + 1 R☉)/a)), a from P and M* + 1 M☉; R* and M* from
    the light-curve header (RADIUS, LOGG: M = 10^(logg − 4.438) R²). Missing → bound "not run", class kept.
"""
import os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE, os.path.join(ROOT, "sims")]
import sibling_search as S

PMIN, PMAX = 0.2, 27.0
QMIN, QMAX = 0.005, 0.25
DURS = np.array([0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10, 0.13, 0.16, 0.20, 0.25, 0.30, 0.40, 0.50, 0.60])
SEG_EDGES = PMIN * 1.5 ** np.arange(0, 20)
SEG_EDGES = np.r_[SEG_EDGES[SEG_EDGES < PMAX], PMAX]
T_NORMAL, T_STRICT, DEEP = 13.2, 30.1, 0.01
K_PEAKS, N_ITER, MAX_SEC = 5, 3, 6
WIN, WIN_LONG = 721, 3 * 721
SIG2, OE_SIG, DUR_SIG, BIC_CUT = 3.0, 3.0, 3.0, -10.0
DEEP_EB, V_FLAT, V_DEPTH, DUTY_EW, DUR_MARGIN = 0.05, 0.10, 0.01, 0.4, 1.30
SHORT_P_EDGE = PMIN * 1.1          # §4.3 "shortest period bin": P < 0.22 d


# ------------------------------------------------------------------------------------------------ data
def clean_sector(s, masks, window=WIN, keep_masked=False):
    """sibling_search.clean_sector with the flatten window as a parameter; masked points are removed
    (keep_masked: masked only in the flatten trend, kept in the data — PROPOSAL P2, off unless approved)."""
    import lightkurve as lk
    lc = lk.LightCurve(time=s["t"], flux=s["f"], flux_err=s["e"])
    t = s["t"]
    restarts = np.r_[t[0], t[1:][np.diff(t) > 0.5]]
    stops = np.r_[t[:-1][np.diff(t) > 0.5], t[-1]]
    keep = np.ones(t.size, bool)
    for a in restarts:
        keep &= ~((t >= a) & (t < a + 0.25))
    for b in stops:
        keep &= ~((t <= b) & (t > b - 0.25))
    lc = lc[keep].remove_outliers(sigma_upper=4, sigma_lower=float("inf"))
    tt = np.asarray(lc.time.value, float)
    m = S.transit_mask(tt, masks)
    if (~m).sum() < 100 or tt.size <= window:
        return None
    fl = lc.flatten(window_length=window, mask=m)
    k = np.ones(tt.size, bool) if keep_masked else ~m
    return dict(sector=s["sector"], t=tt[k], f=np.asarray(fl.flux.value, float)[k],
                e=np.asarray(fl.flux_err.value, float)[k])


def prepare(raw, masks, flip=False, window=WIN, keep_masked=False):
    out = []
    for s in raw:
        c = clean_sector(s, masks, window, keep_masked)
        if c is None:
            continue
        if flip:                                  # T3: flux → 2 − flux (as the sibling 'invert' transform)
            c["f"] = 2.0 - c["f"]
        out.append(c)
    return out


def mask_of(det):
    """§2.5: the found eclipses masked over 1.5 × D (half-width 0.75 D), the secondary too when it was found."""
    m = [dict(P=det["P"], t0=det["t0"], T14=0.75 * det["D"])]
    c = det.get("cls") or {}
    if c.get("sec_found"):
        m.append(dict(P=c["P_adopt"], t0=c["t0"] + c["phi2"] * c["P_adopt"], T14=0.75 * c["D1"]))
    if c.get("P_adopt") and abs(c["P_adopt"] / det["P"] - 2) < 1e-6:
        m.append(dict(P=c["P_adopt"], t0=det["t0"] + det["P"], T14=0.75 * det["D"]))
    return m


# ------------------------------------------------------------------------------------------------ BLS
def segments():
    out = []
    for a, b in zip(SEG_EDGES[:-1], SEG_EDGES[1:]):
        d = DURS[(DURS <= QMAX * a) & (DURS >= QMIN * b)]
        if d.size == 0:
            d = DURS[np.argmin(np.abs(DURS - np.sqrt(QMAX * a * QMIN * b)))][None]
        out.append((a, b, d))
    return out


def grid(a, b, span, dmin):
    """Uniform in log frequency with the sibling search's drift rule: step dmin / (3 · span)."""
    n = max(int(np.ceil(np.log(b / a) / (dmin / (3.0 * span)))), 10)
    return 1.0 / np.exp(np.linspace(np.log(1 / b), np.log(1 / a), n))[::-1]


SPLIT_SINGLE = False      # PROPOSAL P1 (off unless approved): one sector → halves = its two orbits
FLAT_MASK = False         # PROPOSAL P2 (off unless approved): classify on data flattened with the eclipses masked


def halves_labels(t, sec):
    if not SPLIT_SINGLE or np.unique(sec).size > 1:
        return sec
    g = int(np.argmax(np.diff(t)))
    return np.where(np.arange(t.size) > g, sec * 10 + 1, sec * 10)


def measure(t, f, sec, P, t0, D):
    return S.measure(t, f, halves_labels(t, sec), P, t0, D)


def refine(t, f, sec, m0):
    """As sibling_search.refine with this search's period range."""
    best = m0
    trials = [(m0["P"] * m, m0["t0"] + j * m0["P"]) for m in range(2, 11) if m0["P"] * m <= PMAX for j in range(m)]
    trials += [(m0["P"] / n, m0["t0"]) for n in range(2, 11) if m0["P"] / n >= PMIN]
    for P, t0 in trials:
        if not (QMIN * P <= m0["D"] <= QMAX * P):
            continue
        r = measure(t, f, sec, P, t0, m0["D"])
        if r and r["snr"] > best["snr"]:
            best = r
    return best


def one_pass(secs, timing):
    from astropy.timeseries import BoxLeastSquares
    t, f, e, sec = S.stitch(secs)
    tb, fb, cnt = S.binned(t, f)
    span = t.max() - t.min()
    dy = np.full(tb.size, np.std(fb)) / np.sqrt(cnt / cnt.mean())
    bls = BoxLeastSquares(tb, fb, dy=dy)
    P_all, pw_all, dep_all, t0_all, d_all, dmax_all = [], [], [], [], [], []
    t1 = time.time()
    for a, b, d in segments():
        if span < 2 * a:
            continue
        per = grid(a, b, span, d.min())
        r = bls.power(per, d, objective="likelihood")
        P_all.append(per); pw_all.append(np.asarray(r.power)); dep_all.append(np.asarray(r.depth))
        t0_all.append(np.asarray(r.transit_time)); d_all.append(np.asarray(r.duration))
        dmax_all.append(np.full(per.size, d.max()))
    timing.setdefault("bls_s", []).append(time.time() - t1)
    if not P_all:
        return [], None, t, f, sec
    P_all, pw_all, dep_all, t0_all, d_all, dmax_all = map(np.concatenate, (P_all, pw_all, dep_all, t0_all, d_all, dmax_all))
    timing.update(n_periods=int(P_all.size), n_binned=int(tb.size), n_points=int(t.size), span_d=float(span),
                  n_sectors=len(secs))
    peaks = []
    for i in S.top_peaks(P_all, pw_all, dep_all, K_PEAKS):
        m = measure(t, f, sec, P_all[i], float(t0_all[i]), float(d_all[i]))
        if m:
            m = refine(t, f, sec, m)
            m["longest_box"] = bool(abs(m["D"] - dmax_all[i]) < 1e-9 and abs(m["P"] / P_all[i] - 1) < 1e-9)
            peaks.append(m)
    qual = [p for p in peaks if p["n_transits"] >= S.MIN_TRANSITS and p["halves_ok"]]
    return peaks, (max(qual, key=lambda p: p["snr"]) if qual else None), t, f, sec


def is_detection(p, T):
    if p is None:
        return False, False
    if p["snr"] >= T:
        return True, False
    if p["depth"] >= DEEP and p["snr"] >= T_NORMAL:
        return True, True
    return False, False


# ------------------------------------------------------------------------------------------------ measurements
def fold(t, t0, P):
    return ((t - t0) / P + 0.5) % 1 - 0.5          # phase in [-0.5, 0.5), eclipse at 0


def trapezoid(dt, depth, T, Tf):
    a = np.abs(dt)
    Tf = min(max(Tf, 0.0), T)
    g = np.where(a <= Tf / 2, 1.0, np.clip((T / 2 - a) / max(T / 2 - Tf / 2, 1e-6), 0, 1))
    return depth * g


def fit_trap(t, f, P, t0, D, depth0, phi2=None):
    """Least squares: baseline c, depth, T, Tf, shift; optional secondary depth d2 at phi2 (same T, Tf)."""
    from scipy.optimize import least_squares
    ph = fold(t, t0, P)

    def model(p):
        c, dep, T, Tf, sh = p[:5]
        dt = (ph - sh) * P
        m = c - trapezoid(dt, dep, T, Tf)
        if phi2 is not None:
            dt2 = (((ph - sh - phi2) + 0.5) % 1 - 0.5) * P
            m = m - trapezoid(dt2, p[5], T, Tf)
        return m

    p0 = [1.0, max(depth0, 1e-5), D, 0.5 * D, 0.0] + ([0.3 * max(depth0, 1e-5)] if phi2 is not None else [])
    lo = [0.9, 0.0, 0.2 * D, 0.0, -0.5 * D / P] + ([0.0] if phi2 is not None else [])
    hi = [1.1, 1.0, min(4 * D, 0.5 * P), min(4 * D, 0.5 * P), 0.5 * D / P] + ([1.0] if phi2 is not None else [])
    p0 = np.clip(p0, np.array(lo) + 1e-9, np.array(hi) - 1e-9)
    r = least_squares(lambda p: model(p) - f, p0, bounds=(lo, hi), x_scale="jac", max_nfev=400)
    c, dep, T, Tf, sh = r.x[:5]
    Tf = min(Tf, T)
    return dict(c=float(c), depth=float(dep), T=float(T), Tf=float(Tf), shift=float(sh),
                d2=float(r.x[5]) if phi2 is not None else None, resid=r.fun, k=len(p0))


def fit_sin(t, f, P, t0, nh=3):
    ph = 2 * np.pi * fold(t, t0, P)
    cols = [np.ones_like(ph)]
    for k in range(1, nh + 1):
        cols += [np.cos(k * ph), np.sin(k * ph)]
    A = np.vstack(cols).T
    coef, *_ = np.linalg.lstsq(A, f, rcond=None)
    res = f - A @ coef
    return coef, res, A


def beta_30min(t, res):
    w = 30 / 1440
    idx = np.floor((t - t.min()) / w).astype(np.int64)
    u, inv, cnt = np.unique(idx, return_inverse=True, return_counts=True)
    ok = cnt >= 5
    if ok.sum() < 20:
        return 1.0
    mb = np.bincount(inv, weights=res) / cnt
    sw = np.std(res) / np.sqrt(np.median(cnt[ok]))
    return float(max(1.0, np.std(mb[ok]) / sw))


def secondary_scan(t, f, P, t0, D):
    """§3 secondary over phases 0.05–0.95 with v3's local-baseline depth and an empirical scan null."""
    from v3_lc_checks import _phase_depth
    cad = float(np.median(np.diff(t)))
    step = max(D / (4 * P), 0.002)
    phases = np.arange(0.05, 0.95 + 1e-9, step)
    dep, nev = [], []
    for p in phases:
        d, n = _phase_depth(t, f, t0, P, p, D, cad)
        dep.append(d); nev.append(n)
    dep, nev = np.array(dep, float), np.array(nev)
    ok = np.isfinite(dep) & (nev > 0)
    if ok.sum() < 20:
        return dict(found=False, z=np.nan, phi2=np.nan, depth=np.nan, n_events=0, note="scan too short")
    i = int(np.nanargmax(np.where(ok, dep, -np.inf)))
    away = ok & (np.abs(phases - phases[i]) > 2 * D / P)
    if away.sum() < 10:
        return dict(found=False, z=np.nan, phi2=float(phases[i]), depth=float(dep[i]), n_events=int(nev[i]),
                    note="null too small")
    sig = 1.4826 * np.median(np.abs(dep[away] - np.median(dep[away])))
    z = float((dep[i] - np.median(dep[away])) / sig) if sig > 0 else np.nan
    return dict(found=bool(np.isfinite(z) and z >= SIG2 and nev[i] >= 2), z=z, phi2=float(phases[i]),
                depth=float(dep[i]), n_events=int(nev[i]), sigma=float(sig))


def odd_even(t, f, P, t0, D):
    ep = np.round((t - t0) / P)
    vals = {0: [], 1: []}
    for e in np.unique(ep):
        tc = t0 + e * P
        inn = np.abs(t - tc) < D / 2
        ring = (np.abs(t - tc) > D) & (np.abs(t - tc) < 3 * D)
        if inn.sum() >= 3 and ring.sum() >= 10:
            vals[int(e) % 2].append(np.median(f[ring]) - np.mean(f[inn]))
    o, e = np.array(vals[1]), np.array(vals[0])
    if o.size < 2 or e.size < 2:
        return dict(z=np.nan, n_odd=int(o.size), n_even=int(e.size), d_odd=np.nan, d_even=np.nan)
    so, se = np.std(o, ddof=1) / np.sqrt(o.size), np.std(e, ddof=1) / np.sqrt(e.size)
    s = np.hypot(so, se)
    z = float(abs(o.mean() - e.mean()) / s) if s > 0 else np.nan
    return dict(z=z, n_odd=int(o.size), n_even=int(e.size), d_odd=float(o.mean()), d_even=float(e.mean()))


def dur_compare(t, f, P2, t0, D, depth):
    """Rule 2.6: durations of the two eclipses at 2P (trapezoid fits, errors from the Jacobian)."""
    from scipy.optimize import least_squares
    out = []
    for off in (0.0, 0.5):
        tt0 = t0 + off * P2
        ph = fold(t, tt0, P2)
        sel = np.abs(ph * P2) < 2.5 * D
        if sel.sum() < 30:
            return np.nan
        x, y = ph[sel] * P2, f[sel]
        fun = lambda p: (p[0] - trapezoid(x - p[4], p[1], p[2], p[3])) - y
        p0 = [1.0, max(depth, 1e-5), D, 0.5 * D, 0.0]
        lo, hi = [0.9, 0, 0.2 * D, 0, -0.5 * D], [1.1, 1, 4 * D, 4 * D, 0.5 * D]
        p0 = np.clip(p0, np.array(lo) + 1e-9, np.array(hi) - 1e-9)
        r = least_squares(fun, p0, bounds=(lo, hi), x_scale="jac", max_nfev=300)
        J = r.jac
        s2 = np.sum(r.fun ** 2) / max(len(y) - 5, 1)
        try:
            cov = np.linalg.pinv(J.T @ J) * s2
            out.append((r.x[2], np.sqrt(max(cov[2, 2], 0))))
        except Exception:
            return np.nan
    (T1, e1), (T2, e2) = out
    s = np.hypot(e1, e2)
    return float(abs(T1 - T2) / s) if s > 0 else np.nan


def duty_cycle(t, f, P, t0, depth):
    ph = fold(t, t0, P)
    b = np.floor((ph + 0.5) * 50).astype(int).clip(0, 49)
    cnt = np.bincount(b, minlength=50)
    if (cnt < 5).sum() > 10:
        return np.nan
    m = np.array([np.median(f[b == k]) if cnt[k] >= 5 else np.nan for k in range(50)])
    s = np.array([1.4826 * np.median(np.abs(f[b == k] - np.median(f[b == k]))) / np.sqrt(cnt[k]) if cnt[k] >= 5
                  else np.nan for k in range(50)])
    ok = np.isfinite(m)
    top = np.sort(m[ok])[-max(int(0.3 * ok.sum()), 1):]
    level = np.median(top)
    low = (level - m) > np.maximum(3 * s, 0.1 * depth)
    return float(low[ok].mean())


def ew_shape(t, f, P, tmin):
    """§4.2 (b): phase 0 at the minimum; cos(2φ) coefficient with the fundamental's sign at ≥ 3σ."""
    coef, res, A = fit_sin(t, f, P, tmin, nh=3)
    beta = beta_30min(t, res)
    s2 = np.sum(res ** 2) / max(res.size - A.shape[1], 1)
    cov = np.linalg.pinv(A.T @ A) * s2
    a1, a2 = coef[1], coef[3]
    e2 = np.sqrt(max(cov[3, 3], 0)) * beta
    z2 = float(abs(a2) / e2) if e2 > 0 else np.nan
    return dict(a1=float(a1), a2=float(a2), z2=z2, beta=beta,
                sharp_minima=bool(np.sign(a2) == np.sign(a1) and a1 < 0 and np.isfinite(z2) and z2 >= OE_SIG))


def bic_shape(t, f, P, t0, D, depth, sec):
    """§4.1: ΔBIC(trapezoid − sinusoid)."""
    tr = fit_trap(t, f, P, t0, D, depth, phi2=sec["phi2"] if sec.get("found") else None)
    coef, res_s, A = fit_sin(t, f, P, t0 + tr["shift"] * P, nh=3)
    sig = 1.4826 * np.median(np.abs(res_s - np.median(res_s)))
    if not sig > 0:
        return tr, np.nan
    n = f.size
    bic_t = np.sum(tr["resid"] ** 2) / sig ** 2 + tr["k"] * np.log(n)
    bic_s = np.sum(res_s ** 2) / sig ** 2 + A.shape[1] * np.log(n)
    return tr, float(bic_t - bic_s)


def duration_bound(P, R, logg):
    if not (np.isfinite(R) and np.isfinite(logg) and R > 0):
        return np.nan
    M = 10 ** (logg - 4.438) * R ** 2
    a = 215.032 * ((M + 1.0) * (P / 365.25) ** 2) ** (1 / 3)        # R☉
    return float(P / np.pi * np.arcsin(min(1.0, (R + 1.0) / a)))


# ------------------------------------------------------------------------------------------------ classes
def classify(t, f, sec, det, star):
    """§2.6 twin rule, §3 classes, §4 guards → dict (all numbers kept)."""
    P, t0, D = det["P"], det["t0"], det["D"]
    oe = odd_even(t, f, P, t0, D)
    P2 = 2 * P
    sec2 = secondary_scan(t, f, P2, t0, D) if P2 <= 2 * PMAX else dict(found=False)
    off_half = bool(sec2.get("found") and abs(sec2["phi2"] - 0.5) > 2 * D / P2)
    dz = dur_compare(t, f, P2, t0, D, det["depth"]) if P2 <= 2 * PMAX else np.nan
    twin_resolved = bool((np.isfinite(oe["z"]) and oe["z"] >= OE_SIG) or (np.isfinite(dz) and dz >= DUR_SIG) or off_half)
    P_adopt = P2 if twin_resolved else P
    ambiguous = not twin_resolved
    sc = secondary_scan(t, f, P_adopt, t0, D)
    tr, dbic = bic_shape(t, f, P_adopt, t0, D, det["depth"], sc)
    t0a = t0 + tr["shift"] * P_adopt
    m = measure(t, f, sec, P_adopt, t0a, max(tr["T"], 0.02)) or dict(n_transits=0)
    n_prim = int(m.get("n_transits", 0))
    d1, T1, Tf = tr["depth"], tr["T"], tr["Tf"]
    v_shape = bool(T1 > 0 and Tf / T1 < V_FLAT)
    duty = duty_cycle(t, f, P_adopt, t0a, d1)
    big = bool(d1 >= DEEP_EB)
    v_deep = bool(v_shape and d1 >= V_DEPTH)
    oe_a = odd_even(t, f, P_adopt, t0a, T1)
    oe_sig = bool(np.isfinite(oe_a["z"]) and oe_a["z"] >= OE_SIG)
    eclipse_better = bool(np.isfinite(dbic) and dbic <= BIC_CUT)
    tmax = duration_bound(P_adopt, star.get("R", np.nan), star.get("logg", np.nan))
    ew = {}
    cls, why = "eclipse-like, not confirmed", ""
    if np.isfinite(duty) and duty >= DUTY_EW:
        tmin = t0a
        ew = ew_shape(t, f, P_adopt, tmin)
        unequal = bool(np.isfinite(oe["z"]) and oe["z"] >= OE_SIG)
        if unequal or ew["sharp_minima"]:
            cls, why = "EW-like", ("unequal minima" if unequal else "sharp minima")
        else:
            cls, why = "variable, not a binary", "EW test failed (§4.2)"
    elif not eclipse_better:
        cls, why = "variable, not a binary", f"shape test ΔBIC {dbic:.1f} > {BIC_CUT}"
    elif sc["found"] and n_prim >= 2 and sc["n_events"] >= 2:
        cls, why = "EB-2", "secondary"
    elif ambiguous and (big or v_deep) and n_prim >= 4:
        cls, why = "EB-T", "twin or P/2: P or 2P"
    elif big or v_deep or oe_sig:
        cls = "EB-1"
        why = ", ".join(w for w, ok in (("deep", big), ("V-shape", v_deep), ("odd/even", oe_sig)) if ok)
        if np.isfinite(tmax) and T1 > DUR_MARGIN * tmax:
            cls, why = "variable, not a binary", f"eclipse {T1:.3f} d > 1.3 × {tmax:.3f} d (§4.4)"
    return dict(cls=cls, why=why, P_adopt=float(P_adopt), P_bls=float(P), t0=float(t0a), twin_ambiguous=ambiguous,
                twin_oe_z=oe["z"], twin_dur_z=dz, twin_off_half=off_half, depth1=d1, D1=T1, Tflat=Tf, v_shape=v_shape,
                n_prim=n_prim, sec_found=bool(sc["found"]), sec_z=sc.get("z"), phi2=sc.get("phi2"),
                depth2=sc.get("depth"), n_sec=sc.get("n_events"), ecosw=(float(np.pi / 2 * (sc["phi2"] - 0.5))
                                                                          if sc.get("found") else None),
                ratio21=(float(sc["depth"] / d1) if sc.get("found") and d1 > 0 else None), oe_z=oe_a["z"],
                dbic=dbic, duty=duty, ew=ew, tmax=tmax, edge_short=bool(P_adopt < SHORT_P_EDGE or P < SHORT_P_EDGE),
                edge_long=bool(det.get("longest_box")))


def search(raw, star, flip=False, timing=None):
    """§2: up to N_ITER detections; each classified; found eclipses masked before the next pass."""
    timing = timing if timing is not None else {}
    secs0 = prepare(raw, [], flip)
    if not secs0:
        return dict(status="no usable data", detections=[], tier=None)
    tier, beta, M = S.star_tier(secs0)
    T = T_STRICT if tier in ("strict", "tier3") else T_NORMAL
    found, masks, first_S = [], [], None
    for it in range(N_ITER):
        secs = secs0 if it == 0 else prepare(raw, masks, flip)
        if not secs:
            break
        peaks, best, t, f, sec = one_pass(secs, timing)
        if it == 0:
            first_S = best["snr"] if best else 0.0
        det, deep_rule = is_detection(best, T)
        if not det:
            break
        d = dict(best, deep_rule=deep_rule, low_confidence=bool(tier == "tier3" and not deep_rule
                                                                    and best["depth"] < DEEP), iteration=it)
        if d["longest_box"]:                       # §2.4 long-duration refit with a 3× window
            sl = prepare(raw, masks, flip, window=WIN_LONG)
            if sl:
                t3, f3, _, s3 = S.stitch(sl)
                r3 = measure(t3, f3, s3, d["P"], d["t0"], d["D"])
                d["flattening_limited"] = bool(not r3 or abs(r3["depth"] / d["depth"] - 1) > 0.20)
                d["depth_3x"] = r3["depth"] if r3 else None
        if FLAT_MASK:
            sm = prepare(raw, masks + mask_of(dict(d, cls=None)), flip, keep_masked=True)
            tc, fc, _, sc_ = S.stitch(sm)
            c1 = classify(tc, fc, sc_, d, star)
            sm = prepare(raw, masks + mask_of(dict(d, cls=c1)), flip, keep_masked=True)
            tc, fc, _, sc_ = S.stitch(sm)
            d["cls"] = classify(tc, fc, sc_, d, star)
        else:
            d["cls"] = classify(t, f, sec, d, star)
        same = [k for k, x in enumerate(found) if any(abs(d["cls"]["P_adopt"] / (m_ * x["cls"]["P_adopt"]) - 1) < 0.005
                                                       for m_ in (1, 0.5, 2, 1 / 3, 3))]
        d["same_system_as"] = same[0] if same else None
        found.append(d)
        masks += mask_of(d)
    return dict(status="ok", tier=tier, beta_2h=float(beta), M=int(M), T=T, S_first=float(first_S or 0.0),
                n_sectors=len(secs0), detections=found)
