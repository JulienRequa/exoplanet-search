"""Sibling search (paper 2), phase 1: blind multi-sector BLS search at 0.5–10 d with every known TOI masked, plus
the injection-test wrappers (noise-only runs and injections). NOT frozen; nothing here is a result yet.

docs/design_sibling_search.md (the search), docs/design_sibling_injection_test.md (the test and its rules).
pipeline.py is imported and never changed: each sector is cleaned with the same steps as pipeline.clean (trim
0.25 d at gaps, remove high outliers > 4σ, flatten with a 721-point (~24 h) window), except that the flatten mask
covers every known TOI instead of one planet, and the masked points are then removed.

One search:
  1. load each sector's SPOC 2-min light curve (one file per sector, lightkurve's default quality mask);
  2. [injection] multiply the raw PDCSAP flux by a batman transit model (pipeline.transit_model);
  3. clean each sector; remove points within T14 (+3σ of the ephemeris, capped at P/4) of every known TOI transit;
  4. [noise-only] inverted: flux → 2 − flux; scrambled: each sector's times shifted by its own random offset,
     uniform 0–10 d (NOT whole days: whole-day shifts would keep 0.5, 1 and 2 d signals in phase);
  5. stitch; BLS (astropy) on data binned to BIN_MIN minutes, periods PMIN–PMAX on a grid uniform in log frequency
     with step DMIN / (3 · span) (transit-time drift across the whole span ≤ DMIN / 3), durations DURS;
  6. the K_PEAKS highest distinct peaks with a dip (depth > 0) are measured on the unbinned data:
     SNR = depth / (σ_out / √n_in) (σ_out: scatter away from transit), transits with data (≥ 3 in-transit points per
     epoch), and the two-halves test (sectors split in time order into two equal groups: each half's depth ≥ 3σ, and
     the two depths agree within 3σ or within 25% of their mean — the 25% floor because TESS depths of a real signal
     differ by a few % between sectors (crowding correction), which strong signals resolve at > 3σ);
  7. a peak qualifies if it has ≥ 3 transits with data and passes the halves test; the run's statistic S* is the
     largest SNR of a qualifying peak (0 if none). With a threshold: S* ≥ threshold is a detection, its transits are
     removed and the search repeats (up to N_ITER detections).
Noise tier: v3's beta_2h on the real (untransformed, uninjected) cleaned data of the star, tiered as in v3
(two_tier_threshold_sim.tier_of).
"""
import os, sys, glob, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE, os.path.join(ROOT, "sims")]

PMIN, PMAX = 0.5, 10.0
DURS = np.array([0.05, 0.08, 0.10, 0.15, 0.20])     # days, as pipeline.search
DMIN = DURS.min()
BIN_MIN = 10.0                                      # minutes, BLS input only
K_PEAKS, N_ITER = 5, 3
HALF_SIG, AGREE_SIG, AGREE_FRAC, MIN_TRANSITS = 3.0, 3.0, 0.25, 3
LK_ROOTS = ["/Volumes/Extreme SSD/ExoData/lightkurve_cache/mastDownload/TESS",
            os.path.expanduser("~/.lightkurve/cache/mastDownload/TESS")]


# ------------------------------------------------------------------------------------------------ data
def star_files(tic, roots=LK_ROOTS):
    """→ [(sector, path)], one file per sector (first in name order), sector order."""
    seen = {}
    for r in roots:
        for p in sorted(glob.glob(os.path.join(r, f"*-{int(tic):016d}-*", f"*-{int(tic):016d}-*_lc.fits"))):
            sec = int(os.path.basename(p).split("-")[1][1:])
            seen.setdefault(sec, p)
    return sorted(seen.items())


def load(files):
    import lightkurve as lk
    out = []
    for sec, p in files:
        lc = lk.read(p).remove_nans()
        t = np.asarray(lc.time.value, float)
        f = np.asarray(lc.flux.value, float)
        e = np.asarray(lc.flux_err.value, float)
        med = np.nanmedian(f)
        out.append(dict(sector=sec, t=t, f=f / med, e=e / med))
    return out


def known_from_toi(tic, toi):
    """Every TOI on the star (any disposition) → [dict(P, t0, T14, sP, st0)] in BTJD."""
    rows = toi[toi["TIC ID"] == int(tic)]
    out = []
    for _, r in rows.iterrows():
        P, t0, d = r["Period (days)"], r["Epoch (BJD)"], r["Duration (hours)"]
        if not (np.isfinite(P) and np.isfinite(t0) and P > 0):
            continue
        out.append(dict(P=float(P), t0=float(t0) - 2457000.0, T14=float(d) / 24 if np.isfinite(d) else 0.2,
                        sP=float(np.nan_to_num(r["Period (days) err"])), st0=float(np.nan_to_num(r["Epoch (BJD) err"]))))
    return out


def transit_mask(t, sigs):
    """True within T14 (+3σ ephemeris, capped at P/4) of any transit of `sigs`."""
    m = np.zeros(t.size, bool)
    for k in sigs:
        n = np.round((t - k["t0"]) / k["P"])
        sig = np.sqrt(k.get("st0", 0) ** 2 + (n * k.get("sP", 0)) ** 2)
        half = np.minimum(k["T14"] + 3 * sig, k["P"] / 4)
        m |= np.abs(t - (k["t0"] + n * k["P"])) < half
    return m


# ------------------------------------------------------------------------------------------------ cleaning
def clean_sector(s, known):
    """pipeline.clean's steps with a multi-planet mask; masked (known-transit) points removed."""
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
    m = transit_mask(tt, known)
    if (~m).sum() < 100:
        return None
    fl = lc.flatten(window_length=721, mask=m)
    return dict(sector=s["sector"], t=tt[~m], f=np.asarray(fl.flux.value, float)[~m],
                e=np.asarray(fl.flux_err.value, float)[~m])


def prepare(raw, known, inject=None, transform=None, offsets=None):
    """raw sectors → cleaned sectors (list of dicts), with optional injection and noise-only transform."""
    import pipeline as pl
    out = []
    for s in raw:
        s = dict(s)
        if inject is not None:
            s["f"] = s["f"] * pl.transit_model(s["t"], inject["t0"], inject["P"], inject["k"], inject["aRs"],
                                               inject["b"], inject["u1"], inject["u2"])
        c = clean_sector(s, known)
        if c is None:
            continue
        if transform == "invert":
            c["f"] = 2.0 - c["f"]
        elif transform == "scramble":
            c["t"] = c["t"] + offsets[c["sector"]]
        out.append(c)
    return out


def stitch(secs):
    t = np.concatenate([s["t"] for s in secs]); f = np.concatenate([s["f"] for s in secs])
    e = np.concatenate([s["e"] for s in secs]); sec = np.concatenate([np.full(s["t"].size, s["sector"]) for s in secs])
    o = np.argsort(t)
    return t[o], f[o], e[o], sec[o]


def binned(t, f, minutes=BIN_MIN):
    w = minutes / 1440.0
    idx = np.floor((t - t.min()) / w).astype(np.int64)
    u, inv, cnt = np.unique(idx, return_inverse=True, return_counts=True)
    tb = np.bincount(inv, weights=t) / cnt
    fb = np.bincount(inv, weights=f) / cnt
    return tb, fb, cnt


# ------------------------------------------------------------------------------------------------ search
def period_grid(span):
    fmin, fmax = 1.0 / PMAX, 1.0 / PMIN
    dlnf = DMIN / (3.0 * span)
    n = int(np.ceil(np.log(fmax / fmin) / dlnf))
    return 1.0 / np.exp(np.linspace(np.log(fmin), np.log(fmax), n))[::-1]


def measure(t, f, sec, P, t0, D):
    """Box depth, SNR, transits with data, halves test on unbinned data."""
    ph = (t - t0 + 0.5 * P) % P - 0.5 * P
    inn = np.abs(ph) < D / 2
    out = np.abs(ph) > D
    if inn.sum() < 3 or out.sum() < 100:
        return None
    sig = np.std(f[out])
    depth = np.mean(f[out]) - np.mean(f[inn])
    snr = depth / (sig / np.sqrt(inn.sum()))
    ep = np.round((t[inn] - t0) / P)
    u, c = np.unique(ep, return_counts=True)
    ntr = int((c >= 3).sum())
    secs = np.unique(sec)
    order = secs[np.argsort([t[sec == s].min() for s in secs])]
    h1 = np.isin(sec, order[: len(order) // 2])
    halves = []
    for h in (h1, ~h1):
        i, o = inn & h, out & h
        if i.sum() < 3 or o.sum() < 50:
            halves.append((np.nan, np.nan)); continue
        sh = np.std(f[o])
        halves.append((np.mean(f[o]) - np.mean(f[i]), sh / np.sqrt(i.sum())))
    (d1, e1), (d2, e2) = halves
    ok_h = bool(np.isfinite(d1) and np.isfinite(d2) and d1 >= HALF_SIG * e1 and d2 >= HALF_SIG * e2
                and abs(d1 - d2) <= max(AGREE_SIG * np.hypot(e1, e2), AGREE_FRAC * 0.5 * (d1 + d2)))
    return dict(P=float(P), t0=float(t0), D=float(D), depth=float(depth), snr=float(snr), n_transits=ntr,
                halves_ok=ok_h, d1=float(d1), d2=float(d2))


def top_peaks(periods, power, depth, k=K_PEAKS):
    pw = np.where(depth > 0, power, 0.0).copy()
    idx = []
    for _ in range(k):
        i = int(np.argmax(pw))
        if pw[i] <= 0:
            break
        idx.append(i)
        P = periods[i]
        for m in (0.5, 1.0, 2.0, 1 / 3, 3.0):
            pw[np.abs(periods / (m * P) - 1) < 0.01] = 0
    return idx


def refine(t, f, sec, m0):
    """The peak, or the same transits at m·P (m = 2..10, every one of the m possible t0) or at P/n (n = 2..10, same
    t0) if that gives a higher SNR: BLS can rank a sub-multiple (P/n folds every true transit in too) or a multiple of
    the true period above the true one."""
    best = m0
    trials = [(m0["P"] * m, m0["t0"] + j * m0["P"]) for m in range(2, 11) if m0["P"] * m <= PMAX for j in range(m)]
    trials += [(m0["P"] / n, m0["t0"]) for n in range(2, 11) if m0["P"] / n >= PMIN]
    for P, t0 in trials:
        r = measure(t, f, sec, P, t0, m0["D"])
        if r and r["snr"] > best["snr"]:
            best = r
    return best


def one_pass(secs, timing):
    from astropy.timeseries import BoxLeastSquares
    t, f, e, sec = stitch(secs)
    tb, fb, cnt = binned(t, f)
    span = t.max() - t.min()
    periods = period_grid(span)
    t1 = time.time()
    bls = BoxLeastSquares(tb, fb, dy=np.full(tb.size, np.std(fb)) / np.sqrt(cnt / cnt.mean()))
    r = bls.power(periods, DURS, objective="likelihood")
    timing.setdefault("bls_s", []).append(time.time() - t1)
    timing.update(n_periods=len(periods), n_binned=int(tb.size), n_points=int(t.size), span_d=float(span),
                  n_sectors=len(secs))
    peaks = []
    for i in top_peaks(periods, np.asarray(r.power), np.asarray(r.depth)):
        m = measure(t, f, sec, periods[i], float(r.transit_time[i]), float(r.duration[i]))
        if m:
            peaks.append(refine(t, f, sec, m))
    qual = [p for p in peaks if p["n_transits"] >= MIN_TRANSITS and p["halves_ok"]]
    return peaks, (max(qual, key=lambda p: p["snr"]) if qual else None)


def run(raw, known, threshold=None, inject=None, transform=None, seed=None, timing=None):
    """One search. Noise-only runs (transform 'invert' / 'scramble') stop after the first pass: their statistic is
    S*. Real and injected runs repeat after each detection (S* ≥ threshold), up to N_ITER, re-cleaning with the
    detected signal masked as well (so the flattening doesn't leave its edges behind).
    → dict(S=first pass S*, detections=[...], peaks=[first pass peaks], t_mid)."""
    timing = timing if timing is not None else {}
    offsets = None
    if transform == "scramble":
        rng = np.random.default_rng(seed)
        offsets = {s["sector"]: float(rng.uniform(0, 10)) for s in raw}
    found, first, S, t_mid = [], None, 0.0, None
    for it in range(N_ITER if transform is None else 1):
        t1 = time.time()
        secs = prepare(raw, known + [dict(P=d["P"], t0=d["t0"], T14=d["D"]) for d in found], inject, transform, offsets)
        timing.setdefault("prep_s", []).append(time.time() - t1)
        if not secs:
            break
        if t_mid is None:
            t_mid = float(np.median(np.concatenate([x["t"] for x in secs])))
        peaks, best = one_pass(secs, timing)
        if it == 0:
            first, S = peaks, (best["snr"] if best else 0.0)
        if threshold is None or best is None or best["snr"] < threshold:
            break
        found.append(best)
    return dict(S=float(S), detections=found, peaks=first, t_mid=t_mid)


# ------------------------------------------------------------------------------------------------ tier, injection
def star_tier(secs):
    from two_tier_threshold_sim import beta2h, tier_of
    t, f, _, _ = stitch(secs)
    beta, M = beta2h(t, f, t[0] - 1.0, 1e9, 0.01)
    return tier_of(beta, M), float(beta), int(M)


def draw_injection(rng, star, t_first):
    """One planet: P log-uniform PMIN–PMAX, depth log-uniform 150–3000 ppm, b U(0, 0.9), epoch U(one period)."""
    import pipeline as pl
    P = float(np.exp(rng.uniform(np.log(PMIN), np.log(PMAX))))
    depth = float(np.exp(rng.uniform(np.log(150e-6), np.log(3000e-6))))
    b = float(rng.uniform(0, 0.9))
    t0 = float(t_first + rng.uniform(0, P))
    R = star.get("R") if np.isfinite(star.get("R", np.nan)) else 1.0
    M = star.get("M") if np.isfinite(star.get("M", np.nan)) else 1.0
    aRs = 215.032 * (M * (P / 365.25) ** 2) ** (1 / 3) / R
    pr, _ = pl.ld_prior_for(dict(TEFF=star.get("Teff"), LOGG=star.get("logg")))
    u1, u2 = (pr[0], pr[1]) if pr else (0.40, 0.20)
    mu = np.sqrt(1 - b ** 2)
    ldf = (1 - u1 * (1 - mu) - u2 * (1 - mu) ** 2) / (1 - u1 / 3 - u2 / 6)
    k = float(np.sqrt(depth / ldf))
    T14 = P / np.pi * np.arcsin(min(1.0, np.sqrt(max((1 + k) ** 2 - b ** 2, 0)) / aRs))
    return dict(P=P, t0=t0, k=k, aRs=float(aRs), b=b, u1=float(u1), u2=float(u2), depth_target=depth, T14=float(T14))


def recovered(inj, dets, t_mid):
    """'yes' (P within 1%, mid-transit within T14/2 at mid-data), 'alias' (2×, 3×, or P/n for n = 2..10), or 'no'."""
    best = "no"
    for d in dets:
        for m, lab in [(1.0, "yes")] + [(x, "alias") for x in (2.0, 3.0)] + [(1 / n, "alias") for n in range(2, 11)]:
            if abs(d["P"] / (m * inj["P"]) - 1) < 0.01:
                if lab == "yes":
                    n = np.round((t_mid - inj["t0"]) / inj["P"])
                    tc_i = inj["t0"] + n * inj["P"]
                    nd = np.round((tc_i - d["t0"]) / d["P"])
                    if abs(d["t0"] + nd * d["P"] - tc_i) <= inj["T14"] / 2:
                        return "yes"
                else:
                    best = "alias"
    return best
