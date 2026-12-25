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
FIX_R2 = False            # §12 (Julien 2026-12-24): F-a timing halves, F-b empty slots, F-c twin, F-d look-elsewhere
ALPHA_1S = 0.00135        # one-sided 3σ: the false-alarm level the locked 3σ tests stand for (F-d, F-b)
FB_KMAX = None            # F-b: largest multiple tried (None = up to PMAX / P, as drafted)
FB_LEE = False            # F-b corrected (needs Julien's OK): empty = shallower than the deepest slot at the look-elsewhere z
FB_REPEAT = False         # F-b corrected (needs Julien's OK): repeat the check until no slot is empty
SCAN_CLEAR = False        # build finding (needs Julien's OK): secondary scan skips phases whose box overlaps the primary
TWIN_ONE = False          # build finding (needs Julien's OK): F-c also doubles when only one parity is detected
FIX_R3 = False            # round 3 (§14, Julien 2026-12-24): period clean-up (a), period-edge flag (b), box-edge test
R3_HARM = tuple(range(2, 11))      # (a) the harmonic family the locked refine step already uses: ×2…×10 and ÷2…÷10
R3_ALPHA = 0.00135                 # (a) one-sided 3σ, Šidák-corrected over the harmonics tried
EDGE_F = 1.1                       # (b) the locked §4.3 "shortest period bin" width (P < 1.1 · PMIN), used at both ends
R3_BINARY = ("EB-2", "EB-T", "EB-1")
PERIOD_CLEANUP = True     # round 4 (§15 a): off — round 3's harmonic clean-up, its Rule B and its fine grid
FIX_R4B = False           # round 4 (§15 b): distinct eclipses on a smooth wave are not EW-like / variable
FIX_R4C1 = False          # round 4 (§15 c1): one extra second-eclipse test at phase 0.5 exactly (circular orbit)
FIX_R4C2 = False          # round 4 (§15 c2): eclipsing body too large to be a planet = size evidence
RP_MAX_RSUN = 2.5 * 0.10276        # (c2) 2.5 R_Jup in R☉: largest known transiting planets ≈ 2.1 R_Jup, + ~20 % margin
R4_NWAVE, R4_NWAVE_ALT = 3, 6      # (b) wave harmonics under the eclipses; wave-only model of equal freedom (13 vs 12)


def halves_labels(t, sec):
    if not SPLIT_SINGLE or np.unique(sec).size > 1:
        return sec
    g = int(np.argmax(np.diff(t)))
    return np.where(np.arange(t.size) > g, sec * 10 + 1, sec * 10)


def measure(t, f, sec, P, t0, D):
    return S.measure(t, f, halves_labels(t, sec), P, t0, D)


def zcrit(n_eff):
    """F-d: Šidák threshold so that the chance of ≥ 1 false hit among n_eff independent tries is ALPHA_1S."""
    from scipy.stats import norm
    n = max(float(n_eff), 1.0)
    return float(max(SIG2, norm.ppf((1.0 - ALPHA_1S) ** (1.0 / n))))


def half_masks(t, sec):
    """First half of the data, in time order of the halves labels (as sibling_search.measure)."""
    lab = halves_labels(t, sec)
    u = np.unique(lab)
    order = u[np.argsort([t[lab == x].min() for x in u])]
    return np.isin(lab, order[: len(order) // 2])


def half_timing(t, f, P, t0, D, h, P_out=None):
    """F-a for one half h: detected (≥ HALF_SIG σ, ≥ 2 eclipses with data) and on time (local centre, P fixed,
    within max(3σ_t, D/4) of the global ephemeris; σ_t = half-width of the shifts whose box depth is within 1σ of
    the best). Out-of-eclipse points are those away from every epoch of P_out (default P)."""
    nan = float("nan")
    Po = P_out or P
    ph = (t - t0 + 0.5 * P) % P - 0.5 * P
    pho = (t - t0 + 0.5 * Po) % Po - 0.5 * Po
    inn = (np.abs(ph) < D / 2) & h
    out = (np.abs(pho) > D) & h
    bad = dict(ok=False, detected=False, on_time=False, depth=nan, err=nan, n_ecl=0, shift=nan, sig_t=nan)
    if inn.sum() < 3 or out.sum() < 50:
        return bad
    ep = np.round((t[inn] - t0) / P)
    _, c = np.unique(ep, return_counts=True)
    n_ecl = int((c >= 3).sum())
    base, sd = float(np.mean(f[out])), float(np.std(f[out]))
    dep = base - float(np.mean(f[inn]))
    err = sd / np.sqrt(inn.sum())
    detected = bool(dep >= S.HALF_SIG * err and n_ecl >= 2)
    sel = (np.abs(ph) < 1.5 * D) & h
    tp, fp = ph[sel], f[sel]
    shifts = np.linspace(-D, D, 41)
    prof = np.full(shifts.size, np.nan)
    for i, x in enumerate(shifts):
        w = np.abs(tp - x) < D / 2
        if w.sum() >= 3:
            prof[i] = base - np.mean(fp[w])
    if not np.isfinite(prof).any():
        return dict(bad, depth=dep, err=err, n_ecl=n_ecl, detected=detected)
    i = int(np.nanargmax(prof))
    near = shifts[np.isfinite(prof) & (prof >= prof[i] - err)]
    sig_t = float(max((near.max() - near.min()) / 2, shifts[1] - shifts[0]))
    on_time = bool(abs(shifts[i]) <= max(3 * sig_t, D / 4))
    return dict(ok=bool(detected and on_time), detected=detected, on_time=on_time, depth=float(dep), err=float(err),
                n_ecl=n_ecl, shift=float(shifts[i]), sig_t=sig_t)


def halves_eb(t, f, sec, P, t0, D, P_out=None):
    """F-a: both halves detected and on time; depth difference recorded and flagged, never a reason to reject."""
    h1 = half_masks(t, sec)
    a = half_timing(t, f, P, t0, D, h1, P_out)
    b = half_timing(t, f, P, t0, D, ~h1, P_out)
    s = np.hypot(a["err"], b["err"])
    dz = float(abs(a["depth"] - b["depth"]) / s) if np.isfinite(s) and s > 0 else float("nan")
    return dict(ok=bool(a["ok"] and b["ok"]), h1=a, h2=b, depth_z=dz, depth_changes=bool(np.isfinite(dz) and dz > 3))


def slot_depths(t, f, P, t0, D, k):
    """F-b: depth, error and eclipses-with-data in each of the k slots of k·P (slot j = epochs ≡ j mod k).
    Baseline from points away from every epoch of P."""
    ph = (t - t0 + 0.5 * P) % P - 0.5 * P
    inn = np.abs(ph) < D / 2
    out = np.abs(ph) > D
    base, sd = np.mean(f[out]), np.std(f[out])
    ep = np.round((t[inn] - t0) / P).astype(np.int64)
    j = np.mod(ep, k)
    n = np.bincount(j, minlength=k).astype(float)
    sm = np.bincount(j, weights=f[inn], minlength=k)
    u, c = np.unique(ep, return_counts=True)
    ne = np.bincount(np.mod(u[c >= 3], k), minlength=k)
    with np.errstate(invalid="ignore", divide="ignore"):
        dep = base - sm / n
        err = sd / np.sqrt(n)
    return dep, err, ne


def empty_slot(t, f, P, t0, D):
    """F-b: smallest k (2 … PMAX/P) for which one slot is detected (≥ 3σ) and one is empty (< 1σ and below a
    third of the deepest slot) → (k, t0 of the deepest slot, details) or None."""
    kmax = int(PMAX // P) if FB_KMAX is None else min(FB_KMAX, int(PMAX // P))
    ntried = 0
    for k in range(2, kmax + 1):
        dep, err, ne = slot_depths(t, f, P, t0, D, k)
        ntried += k
        if (ne < (S.MIN_TRANSITS if FB_LEE else 2)).any() or not np.isfinite(dep).all():
            continue
        jm = int(np.argmax(dep))
        detected = bool(dep[jm] >= 3 * err[jm])
        zd = (dep[jm] - dep) / np.hypot(err, err[jm])
        if FB_LEE:      # corrected rule: not detected (< 3σ), significantly shallower than the deepest slot
                        # (look-elsewhere z over every pair of slots tried, Σ k(k−1)/2) and < 1/3 of it; every slot
                        # has ≥ 3 eclipses with data
            empty = (dep < 3 * err) & (zd >= zcrit(sum(q * (q - 1) // 2 for q in range(2, kmax + 1)))) \
                & (dep < dep[jm] / 3)
        else:           # as drafted 2026-12-24
            empty = (dep < err) & (dep < dep[jm] / 3)
        if detected and empty.any():
            return k, float(t0 + jm * P), dict(k=k, slot=jm, d_max=float(dep[jm]), d_empty=float(dep[empty].min()))
    return None


def odd_even_sector(t, f, sec, P, t0, D):
    """F-c: odd − even eclipse depth measured within each sector (dilution is constant there), combined over
    sectors with inverse-variance weights; each sector's error from its own event scatter (or photometric error
    when it has a single event of a parity, whichever is larger)."""
    ep = np.round((t - t0) / P)
    per = {}
    for e in np.unique(ep):
        tc = t0 + e * P
        inn = np.abs(t - tc) < D / 2
        ring = (np.abs(t - tc) > D) & (np.abs(t - tc) < 3 * D)
        if inn.sum() >= 3 and ring.sum() >= 10:
            s_ = int(np.bincount(sec[inn].astype(np.int64)).argmax()) if sec[inn].min() >= 0 else int(sec[inn][0])
            d = np.median(f[ring]) - np.mean(f[inn])
            pe = np.std(f[ring]) * np.sqrt(1 / inn.sum() + 1 / ring.sum())
            per.setdefault(s_, {0: [], 1: []})[int(e) % 2].append((d, pe))
    num = den = 0.0
    n_odd = n_even = 0
    for s_, v in per.items():
        o, e = v[1], v[0]
        if not o or not e:
            continue
        n_odd += len(o); n_even += len(e)

        def mv(x):
            d = np.array([a for a, _ in x]); pe = np.array([b for _, b in x])
            ph2 = np.mean(pe ** 2) / d.size
            sc2 = (np.var(d, ddof=1) / d.size) if d.size >= 2 else 0.0
            return d.mean(), max(ph2, sc2)
        mo, vo = mv(o); me, ve = mv(e)
        w = 1.0 / (vo + ve) if vo + ve > 0 else 0.0
        num += w * (mo - me); den += w
    if den <= 0:
        return dict(z=np.nan, n_odd=n_odd, n_even=n_even, diff=np.nan)
    diff = num / den
    return dict(z=float(abs(diff) * np.sqrt(den)), n_odd=n_odd, n_even=n_even, diff=float(diff))


def set_detected(t, f, sec, P2, t0x, D, P, T):
    """F-c: the eclipses of one parity (period P2 = 2P, centre t0x) pass the detection rule on their own:
    SNR ≥ T (or depth ≥ 1 % with SNR ≥ 13.2), ≥ 3 eclipses with data, and the F-a halves/timing test."""
    ph = (t - t0x + 0.5 * P2) % P2 - 0.5 * P2
    pho = (t - t0x + 0.5 * P) % P - 0.5 * P
    inn, out = np.abs(ph) < D / 2, np.abs(pho) > D
    if inn.sum() < 3 or out.sum() < 100:
        return dict(ok=False, snr=np.nan, depth=np.nan, n=0)
    dep = np.mean(f[out]) - np.mean(f[inn])
    snr = dep / (np.std(f[out]) / np.sqrt(inn.sum()))
    _, c = np.unique(np.round((t[inn] - t0x) / P2), return_counts=True)
    n = int((c >= 3).sum())
    hv = halves_eb(t, f, sec, P2, t0x, D, P_out=P)
    det = bool(snr >= T or (dep >= DEEP and snr >= T_NORMAL))
    return dict(ok=bool(det and n >= S.MIN_TRANSITS and hv["ok"]), snr=float(snr), depth=float(dep), n=n,
                halves=bool(hv["ok"]))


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
            if FIX_R2:                              # F-a replaces the depth-equality halves test
                hv = halves_eb(t, f, sec, m["P"], m["t0"], m["D"])
                m.update(halves_ok=hv["ok"], d1=hv["h1"]["depth"], d2=hv["h2"]["depth"],
                         halves_depth_z=hv["depth_z"], depth_changes=hv["depth_changes"],
                         halves_detail=dict(h1=hv["h1"], h2=hv["h2"]))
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
    if SCAN_CLEAR:          # build finding (needs Julien's OK): the scan box must not overlap the primary's box
        phases = phases[np.minimum(phases, 1 - phases) >= D / P]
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
    zc = zcrit(0.9 * P / D) if FIX_R2 else SIG2          # F-d: look-elsewhere over the independent positions
    return dict(found=bool(np.isfinite(z) and z >= zc and nev[i] >= 2), z=z, phi2=float(phases[i]),
                depth=float(dep[i]), n_events=int(nev[i]), sigma=float(sig), z_crit=float(zc),
                null_med=float(np.median(dep[away])))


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


# ------------------------------------------------------------------------------------------------ round 3 (§14)
def n_events_at(t, P, t0, D):
    ph = (t - t0 + 0.5 * P) % P - 0.5 * P
    inn = np.abs(ph) < D / 2
    _, c = np.unique(np.round((t[inn] - t0) / P), return_counts=True)
    return int((c >= 3).sum())


def chi2_model(t, f, P, t0, D, depth, phi2="scan"):
    """(a) primary + one secondary (phase from the secondary scan at this period, or fixed, or none)."""
    if phi2 == "scan":
        sc = secondary_scan(t, f, P, t0, D)
        phi2 = sc["phi2"] if np.isfinite(sc.get("phi2", np.nan)) else 0.5
    tr = fit_trap(t, f, P, t0, D, depth, phi2=phi2)
    return float(np.sum(tr["resid"] ** 2)), tr


def period_cleanup(t, f, sec, P, t0, D, depth):
    """(a) Changes only the reported period. Rule A: a harmonic m·P (m in ×2…×10, ÷2…÷10, in range, ≥ 2 eclipses
    with data) fits the two-eclipse model significantly better: Δχ² ≥ z², z = Φ⁻¹(1 − 0.00135 / N), N = tries; χ²
    scaled by the robust residual variance × β(30 min)². Rule B (nested): P/2 with one eclipse shape against P with the
    second eclipse fixed at phase 0.5 — P is kept only if its extra depth freedom is significant (Δχ² ≥ z²);
    otherwise P/2, flagged "P or 2P" (twin_ambiguous)."""
    from scipy.stats import norm
    c0, tr0 = chi2_model(t, f, P, t0, D, depth)
    r0 = tr0["resid"]
    s2 = (1.4826 * np.median(np.abs(r0 - np.median(r0))) * beta_30min(t, r0)) ** 2
    cands = [(m, P * m) for m in R3_HARM if P * m <= 2 * PMAX] + [(1 / k, P / k) for k in R3_HARM if P / k >= PMIN]
    cands = [(m, Pc) for m, Pc in cands if QMIN * Pc <= D <= 0.5 * Pc]
    N = len(cands) + 1
    zc = float(norm.isf(R3_ALPHA / N)); dcrit = zc ** 2
    out = dict(P=float(P), t0=float(t0), changed=False, rule=None, z_crit=zc, n_tries=N, gains={})
    if not s2 > 0:
        return out
    res = []
    for m, Pc in cands:
        t0c = t0
        if m >= 2:
            best = -np.inf
            for j in range(int(round(m))):
                r = measure(t, f, sec, Pc, t0 + j * P, D)
                if r and r["depth"] > best:
                    best, t0c = r["depth"], t0 + j * P
        if n_events_at(t, Pc, t0c, D) < 2:
            continue
        cc, trc = chi2_model(t, f, Pc, t0c, D, depth)
        res.append((m, Pc, t0c + trc["shift"] * Pc, (c0 - cc) / s2))
    out["gains"] = {f"{m:.4g}": round(float(g), 1) for m, _, _, g in res}
    better = [r for r in res if r[3] >= dcrit]
    if better:
        m, Pc, t0c, g = max(better, key=lambda r: r[3])
        out.update(P=float(Pc), t0=float(t0c), changed=True, rule="A", m=float(m), gain=float(g))
        return out
    if P / 2 >= PMIN and n_events_at(t, P / 2, t0, D) >= 2 and D <= 0.5 * P / 2:
        cP, _ = chi2_model(t, f, P, t0, D, depth, phi2=0.5)
        cH, trH = chi2_model(t, f, P / 2, t0, D, depth, phi2=None)
        lr = float((cH - cP) / s2)
        out["lr_half"] = lr
        if lr < dcrit:
            out.update(P=float(P / 2), t0=float(t0 + trH["shift"] * P / 2), changed=True, rule="B", m=0.5, gain=-lr)
    return out


def refine_fine(t, f, sec, P, t0, D):
    """(a) fine grid ±3 period-resolution steps (step D / span) in 121 trials; box SNR as in measure()."""
    du = D / (t.max() - t.min())
    best_s, best_P = (measure(t, f, sec, P, t0, D) or {}).get("snr", -np.inf), P
    for u in np.linspace(-3 * du, 3 * du, 121):
        r = measure(t, f, sec, P * (1 + u), t0, D)
        if r and r["snr"] > best_s:
            best_s, best_P = r["snr"], P * (1 + u)
    return float(best_P)


def box_cut(det, cls):
    """Box-edge test (§14, a change made after seeing the round-2 tests): a longest-box detection is a grid edge only
    if the eclipse's equivalent width (T + T_flat)/2 exceeds the box by more than one duration-grid step."""
    if not det.get("longest_box"):
        return False
    D = det["D"]
    i = int(np.argmin(np.abs(DURS - D)))
    r = DURS[i] / DURS[i - 1] if i > 0 else DURS[1] / DURS[0]
    return bool((cls["D1"] + cls["Tflat"]) / 2 > r * D)


def round3(t, f, sec, d):
    """(b) period-edge flag, box-edge test, then (a) on binary-class detections. Mutates d["cls"]."""
    c = d["cls"]
    c["box_cut"] = box_cut(d, c)
    if c["cls"] not in R3_BINARY:
        return
    P_peak = d.get("P_before_fb", d["P"])
    if P_peak < EDGE_F * PMIN or P_peak > PMAX / EDGE_F:
        c.update(cls_before_edge=c["cls"], cls="edge, not confirmed",
                 why=f"BLS peak {P_peak:.3f} d in the period-range edge bin (§14 b)")
        return
    if not PERIOD_CLEANUP:                          # §15 (a): off after it changed correct periods on real stars
        return
    o = period_cleanup(t, f, sec, c["P_adopt"], c["t0"], d["D"], c["depth1"])
    Pf = refine_fine(t, f, sec, o["P"], o["t0"], d["D"])
    c.update(P_before_r3=c["P_adopt"], r3=o, P_adopt=Pf, t0=o["t0"])
    if o["rule"] == "B":
        c["twin_ambiguous"] = True


# ------------------------------------------------------------------------------------------------ round 4 (§15)
def distinct_eclipses(t, f, P, t0, D, depth):
    """(b) Eclipses of fixed duration on top of a smooth wave, or only a wave? Model E = constant + 3 harmonics +
    primary trapezoid + second trapezoid at phase 0.5 (same shape), 12 parameters; model W = constant + 6 harmonics,
    13 parameters. χ² with the robust variance of W's residuals × β(30 min)². Distinct = BIC_E − BIC_W ≤ −10 (the
    locked cut), eclipse duration ≤ 0.25 P (locked QMAX; two Roche-lobe-filling stars give 0.27), and the eclipse
    deeper than the wave's full range and at most 100 %. The caller also requires that, once the wave is removed, only
    the eclipses are left: duty cycle ≤ 2T/P + 4 of the 50 bins. Returns the wave to subtract."""
    from scipy.optimize import least_squares
    ph = fold(t, t0, P)
    ang = 2 * np.pi * ph
    A = np.vstack([np.ones_like(ph)] + [g(k * ang) for k in range(1, R4_NWAVE + 1) for g in (np.cos, np.sin)]).T

    def shapes(q):
        T, Tf, sh = q
        d1 = (((ph - sh) + 0.5) % 1 - 0.5) * P
        d2 = (((ph - sh - 0.5) + 0.5) % 1 - 0.5) * P
        return np.column_stack([A, -trapezoid(d1, 1.0, T, Tf), -trapezoid(d2, 1.0, T, Tf)])

    def solve(q):                                   # linear in wave and depths: solved exactly for each shape
        M = shapes(q)                               # normal equations (9 columns of order 1): same answer, faster
        x, *_ = np.linalg.lstsq(M.T @ M, M.T @ f, rcond=None)
        return x, f - M @ x
    lo, hi = np.array([0.2 * D, 0.0, -0.5 * D / P]), np.array([min(4 * D, 0.5 * P), min(4 * D, 0.5 * P), 0.5 * D / P])
    q0 = np.clip([D, 0.5 * D, 0.0], lo + 1e-9, hi - 1e-9)
    r = least_squares(lambda q: solve(q)[1], q0, bounds=(lo, hi), x_scale=np.maximum(hi - lo, 1e-9), diff_step=1e-3,
                      max_nfev=60)
    x, res_e = solve(r.x)
    _, res_w, Aw = fit_sin(t, f, P, t0, nh=R4_NWAVE_ALT)
    s2 = (1.4826 * np.median(np.abs(res_w - np.median(res_w))) * beta_30min(t, res_w)) ** 2
    T, Tf, sh = r.x
    g = 2 * np.pi * np.linspace(0, 1, 400, endpoint=False)
    w = sum(x[2 * k - 1] * np.cos(k * g) + x[2 * k] * np.sin(k * g) for k in range(1, R4_NWAVE + 1))
    p2p = float(w.max() - w.min())
    n = f.size
    dbic = float((np.sum(res_e ** 2) - np.sum(res_w ** 2)) / s2 + (12 - Aw.shape[1]) * np.log(n)) if s2 > 0 else np.nan
    d1, d2 = float(x[-2]), float(x[-1])
    ok = bool(np.isfinite(dbic) and dbic <= BIC_CUT and T <= QMAX * P and 0 < d1 <= 1 and d1 > p2p)
    wave = A[:, 1:] @ x[1:A.shape[1]]
    return dict(ok=ok, dbic=dbic, T=float(T), Tf=float(min(Tf, T)), shift=float(sh), d1=d1, d2=d2, wave_p2p=p2p), wave


def second_at_half(t, f, P, t0, D, sc, d1, star):
    """(c1) The second eclipse at phase 0.5 exactly — where a circular orbit puts it, so one position is tested, not
    the whole orbit. Depth, noise and zero level as in the scan; cut = one-sided 3σ corrected for the two tests now
    made (this one and the scan). A hot planet also has a faint second eclipse there, so the depth less 3σ must
    exceed the deepest one a planet can have (the frozen v3 planet_limit and its D3 margin; a/R* from the header R
    and log g; Teff missing → 10,000 K, as in v3). No R or log g → not run, class kept."""
    from v3_lc_checks import _phase_depth, planet_limit, Z_STRONG
    R, logg, teff = star.get("R", np.nan), star.get("logg", np.nan), star.get("teff", np.nan)
    if not (np.isfinite(R) and np.isfinite(logg) and R > 0 and d1 > 0):
        return dict(found=False, note="no R or log g")
    aR = max(215.032 * (10 ** (logg - 4.438) * R ** 2 * (P / 365.25) ** 2) ** (1 / 3) / R, 1.0)
    lim = planet_limit(np.sqrt(d1), aR, teff if np.isfinite(teff) else 10000.0) / 1e6
    if not (sc.get("sigma") or 0) > 0 or 0.5 < 1.5 * D / P:
        return dict(found=False)
    d, n = _phase_depth(t, f, t0, P, 0.5, D, float(np.median(np.diff(t))))
    z = float((d - sc["null_med"]) / sc["sigma"]) if np.isfinite(d) else np.nan
    zc = zcrit(2)
    big_ = bool(np.isfinite(d) and d - Z_STRONG * sc["sigma"] > lim)
    return dict(found=bool(np.isfinite(z) and z >= zc and n >= 2 and big_), z=z, z_crit=zc, planet_limit=float(lim), depth=float(d), n_events=int(n))


def too_big_for_planet(depth, T, tmax, star):
    """(c2) Smallest radius of the eclipsing body = R* √(depth / 1.2) (1.2: largest limb-darkening boost of a central
    transit; extra light in the aperture only makes the true body larger). Needs depth ≥ 1 % (locked V_DEPTH), a
    catalogue radius, and a duration within the locked §4.4 bound."""
    R = star.get("R", np.nan)
    if not (np.isfinite(R) and R > 0 and depth > 0):
        return dict(ok=False, r2=None)
    r2 = float(R * np.sqrt(depth / 1.2))
    return dict(ok=bool(r2 > RP_MAX_RSUN and depth >= V_DEPTH and np.isfinite(tmax) and T <= DUR_MARGIN * tmax), r2=r2)


# ------------------------------------------------------------------------------------------------ classes
def classify(t, f, sec, det, star):
    """§2.6 twin rule, §3 classes, §4 guards → dict (all numbers kept)."""
    P, t0, D = det["P"], det["t0"], det["D"]
    oe = odd_even_sector(t, f, sec, P, t0, D) if FIX_R2 else odd_even(t, f, P, t0, D)
    P2 = 2 * P
    sec2 = secondary_scan(t, f, P2, t0, D) if P2 <= 2 * PMAX else dict(found=False)
    off_half = bool(sec2.get("found") and abs(sec2["phi2"] - 0.5) > 2 * D / P2)
    dz = dur_compare(t, f, P2, t0, D, det["depth"]) if P2 <= 2 * PMAX else np.nan
    sets = None
    if FIX_R2:      # F-c: both parities independently detected AND unequal within sectors; duration / off-0.5 recorded only
        T = det.get("T", T_NORMAL)
        sets = dict(odd=set_detected(t, f, sec, P2, t0, D, P, T), even=set_detected(t, f, sec, P2, t0 + P, D, P, T))
        unequal_ = bool(np.isfinite(oe["z"]) and oe["z"] >= OE_SIG)
        twin_resolved = bool(P2 <= 2 * PMAX and sets["odd"]["ok"] and sets["even"]["ok"] and unequal_)
        if TWIN_ONE and not twin_resolved and P2 <= 2 * PMAX and unequal_ and (sets["odd"]["ok"] != sets["even"]["ok"]):
            twin_resolved = True                    # one eclipse per 2P: the detected parity carries it
            if sets["even"]["ok"]:
                t0 = t0 + P
    else:
        twin_resolved = bool((np.isfinite(oe["z"]) and oe["z"] >= OE_SIG) or (np.isfinite(dz) and dz >= DUR_SIG)
                             or off_half)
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
    oe_a = odd_even_sector(t, f, sec, P_adopt, t0a, T1) if FIX_R2 else odd_even(t, f, P_adopt, t0a, T1)
    oe_sig = bool(np.isfinite(oe_a["z"]) and oe_a["z"] >= OE_SIG)
    eclipse_better = bool(np.isfinite(dbic) and dbic <= BIC_CUT)
    tmax = duration_bound(P_adopt, star.get("R", np.nan), star.get("logg", np.nan))
    ew = {}
    r4 = {}
    if FIX_R4B and np.isfinite(duty) and duty >= DUTY_EW and D <= QMAX * P_adopt:
        de, wave = distinct_eclipses(t, f, P_adopt, t0a, D, d1)
        r4["b"] = dict(de, duty_before=duty)
        if de["ok"]:                                # §15 (b): wave removed, then every locked class rule as before
            fw = f - wave
            t0w = t0a + de["shift"] * P_adopt
            duty_w = duty_cycle(t, fw, P_adopt, t0w, de["d1"])
            r4["b"]["duty_after"] = duty_w
            left = 2 * de["T"] / P_adopt + 4 / 50   # what two eclipses can cover, + one partly covered bin per edge
            r4["b"]["duty_eclipses"] = left
            if np.isfinite(duty_w) and duty_w < DUTY_EW and duty_w <= left + 1e-9:
                r4["b"]["used"] = True
                f, t0a, duty = fw, t0w, duty_w
                d1, T1, Tf = de["d1"], de["T"], de["Tf"]
                sc = secondary_scan(t, f, P_adopt, t0a, max(min(D, T1), 0.02))
                v_shape = bool(T1 > 0 and Tf / T1 < V_FLAT)
                big, v_deep = bool(d1 >= DEEP_EB), bool(v_shape and d1 >= V_DEPTH)
                m = measure(t, f, sec, P_adopt, t0a, max(T1, 0.02)) or dict(n_transits=0)
                n_prim = int(m.get("n_transits", 0))
                eclipse_better = True               # model E beat the wave-only model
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
    if cls == "eclipse-like, not confirmed" and FIX_R4C1:
        h = second_at_half(t, f, P_adopt, t0a, D, sc, d1, star)
        r4["c1"] = h
        if h["found"] and n_prim >= 2:
            cls, why = "EB-2", "secondary at phase 0.5 (§15 c1)"
            sc = dict(sc, found=True, phi2=0.5, z=h["z"], z_crit=h["z_crit"], depth=h["depth"], n_events=h["n_events"])
    if cls == "eclipse-like, not confirmed" and FIX_R4C2:
        b_ = too_big_for_planet(d1, T1, tmax, star)
        r4["c2"] = b_
        if b_["ok"]:
            cls = "EB-T" if ambiguous and n_prim >= 4 else "EB-1"
            why = f"eclipsing body ≥ {b_['r2']:.2f} R☉, too large for a planet (§15 c2)"
    return dict(r4=r4, cls=cls, why=why, P_adopt=float(P_adopt), P_bls=float(P), t0=float(t0a), twin_ambiguous=ambiguous,
                twin_oe_z=oe["z"], twin_dur_z=dz, twin_off_half=off_half, depth1=d1, D1=T1, Tflat=Tf, v_shape=v_shape,
                n_prim=n_prim, sec_found=bool(sc["found"]), sec_z=sc.get("z"), phi2=sc.get("phi2"),
                depth2=sc.get("depth"), n_sec=sc.get("n_events"), ecosw=(float(np.pi / 2 * (sc["phi2"] - 0.5))
                                                                          if sc.get("found") else None),
                ratio21=(float(sc["depth"] / d1) if sc.get("found") and d1 > 0 else None), oe_z=oe_a["z"],
                dbic=dbic, duty=duty, ew=ew, tmax=tmax, edge_short=bool(P_adopt < SHORT_P_EDGE or P < SHORT_P_EDGE),
                edge_long=bool(det.get("longest_box")), twin_sets=sets,
                sec_z_crit=sc.get("z_crit"))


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
                                                                    and best["depth"] < DEEP), iteration=it, T=T)
        if d["longest_box"]:                       # §2.4 long-duration refit with a 3× window
            sl = prepare(raw, masks, flip, window=WIN_LONG)
            if sl:
                t3, f3, _, s3 = S.stitch(sl)
                r3 = measure(t3, f3, s3, d["P"], d["t0"], d["D"])
                d["flattening_limited"] = bool(not r3 or abs(r3["depth"] / d["depth"] - 1) > 0.20)
                d["depth_3x"] = r3["depth"] if r3 else None
        if FIX_R2:                                  # F-b: an empty slot at k·P means P is a sub-multiple
            P_in, steps = d["P"], []
            while True:                              # repeat until no slot is empty (P/8 → P/4 → P/2 → P)
                fb = empty_slot(t, f, d["P"], d["t0"], d["D"])
                if not fb or not FB_REPEAT or len(steps) >= 10:
                    if fb and not steps:
                        k, t0k, info = fb
                        d.update(P=k * d["P"], t0=t0k); steps.append(info)
                    break
                k, t0k, info = fb
                d.update(P=k * d["P"], t0=t0k); steps.append(info)
            if steps:
                d.update(P_before_fb=P_in, fb=steps)
        if FLAT_MASK:
            sm = prepare(raw, masks + mask_of(dict(d, cls=None)), flip, keep_masked=True)
            tc, fc, _, sc_ = S.stitch(sm)
            c1 = classify(tc, fc, sc_, d, star)
            sm = prepare(raw, masks + mask_of(dict(d, cls=c1)), flip, keep_masked=True)
            tc, fc, _, sc_ = S.stitch(sm)
            d["cls"] = classify(tc, fc, sc_, d, star)
            if FIX_R3:
                round3(tc, fc, sc_, d)
        else:
            d["cls"] = classify(t, f, sec, d, star)
            if FIX_R3:
                round3(t, f, sec, d)
        same = [k for k, x in enumerate(found) if any(abs(d["cls"]["P_adopt"] / (m_ * x["cls"]["P_adopt"]) - 1) < 0.005
                                                       for m_ in (1, 0.5, 2, 1 / 3, 3))]
        d["same_system_as"] = same[0] if same else None
        found.append(d)
        masks += mask_of(d)
    return dict(status="ok", tier=tier, beta_2h=float(beta), M=int(M), T=T, S_first=float(first_S or 0.0),
                n_sectors=len(secs0), detections=found)
