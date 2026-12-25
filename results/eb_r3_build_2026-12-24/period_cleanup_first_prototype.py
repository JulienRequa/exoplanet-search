"""Round-3 (a) period clean-up prototype. Changes only the reported period of a binary-class detection."""
import sys, numpy as np
sys.path.insert(0, "/Users/julienrequa/code/exoplanet-search/scripts")
import eb_search as E
from scipy.stats import norm

HARM = [2, 3, 4, 5, 6, 7, 8, 9, 10]          # the locked refine step's harmonic family (×2…×10, ÷2…÷10)
ALPHA = 0.00135                               # one-sided 3σ, as everywhere in this search

def n_events(t, P, t0, D):
    ph = (t - t0 + 0.5 * P) % P - 0.5 * P
    inn = np.abs(ph) < D / 2
    _, c = np.unique(np.round((t[inn] - t0) / P), return_counts=True)
    return int((c >= 3).sum())

def chi2_model(t, f, P, t0, D, depth, phi2="scan"):
    """Primary + one secondary (phase from the secondary scan at this period, or fixed / None)."""
    if phi2 == "scan":
        sc = E.secondary_scan(t, f, P, t0, D)
        phi2 = sc["phi2"] if np.isfinite(sc.get("phi2", np.nan)) else 0.5
    tr = E.fit_trap(t, f, P, t0, D, depth, phi2=phi2)
    return float(np.sum(tr["resid"] ** 2)), tr, phi2

def best_t0(t, f, sec, Pc, t0, P, m, D):
    if m <= 1:
        return t0
    best, bt = -np.inf, t0
    for j in range(m):
        r = E.measure(t, f, sec, Pc, t0 + j * P, D)
        if r and r["depth"] > best:
            best, bt = r["depth"], t0 + j * P
    return bt

def cleanup(t, f, sec, P, t0, D, depth):
    """→ dict(P, t0, changed, rule, z_crit, chi2 …). Rule A: a harmonic fits significantly better (Δχ² ≥ z²);
    Rule B: P/2 nested in P (secondary fixed at 0.5) and P's extra depth freedom is not significant."""
    c0, tr0, phi0 = chi2_model(t, f, P, t0, D, depth)
    s = 1.4826 * np.median(np.abs(tr0["resid"] - np.median(tr0["resid"])))
    s2 = (s * E.beta_30min(t, tr0["resid"])) ** 2
    cands = [(m, P * m) for m in HARM if P * m <= 2 * E.PMAX] + [(1 / k, P / k) for k in HARM if P / k >= E.PMIN]
    cands = [(m, Pc) for m, Pc in cands if E.QMIN * Pc <= D <= 0.5 * Pc]
    N = len(cands) + 1
    zc = float(norm.isf(ALPHA / N)); dcrit = zc ** 2
    res = []
    for m, Pc in cands:
        t0c = best_t0(t, f, sec, Pc, t0, P, int(round(m)) if m >= 2 else 1, D)
        if n_events(t, Pc, t0c, D) < 2:
            continue
        cc, trc, _ = chi2_model(t, f, Pc, t0c, D, depth)
        res.append((m, Pc, t0c + trc["shift"] * Pc, (c0 - cc) / s2))
    out = dict(P=P, t0=t0, changed=False, rule=None, z_crit=zc, n_tries=N, gains={round(m, 4): round(g, 1) for m, _, _, g in res})
    better = [r for r in res if r[3] >= dcrit]
    if better:
        m, Pc, t0c, g = max(better, key=lambda r: r[3])
        out.update(P=Pc, t0=t0c, changed=True, rule="A", m=m, gain=g)
        return out
    if P / 2 >= E.PMIN and n_events(t, P / 2, t0, D) >= 2:
        cP, _, _ = chi2_model(t, f, P, t0, D, depth, phi2=0.5)
        cH, trH, _ = chi2_model(t, f, P / 2, t0, D, depth, phi2=None)
        lr = (cH - cP) / s2
        out["lr_half"] = lr
        if lr < dcrit:
            out.update(P=P / 2, t0=t0 + trH["shift"] * P / 2, changed=True, rule="B", m=0.5, gain=-lr)
    return out

def refine_fine(t, f, sec, P, t0, D):
    span = t.max() - t.min()
    du = D / span
    best = (E.measure(t, f, sec, P, t0, D) or {}).get("snr", -np.inf), P
    for u in np.linspace(-3 * du, 3 * du, 121):
        r = E.measure(t, f, sec, P * (1 + u), t0, D)
        if r and r["snr"] > best[0]:
            best = r["snr"], P * (1 + u)
    return best[1]
