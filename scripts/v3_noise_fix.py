"""v3 hot-Jupiter noise fix: remove the phase curve before measuring red noise (beta_2h).
Rules and validation: sims/noise_fix_sim.py (committed before any run). NOT part of the baseline verdict
until Julien adopts it (2026-11-30: "Don't change the baseline verdict").

Why: a hot Jupiter's phase curve (reflection/thermal at P, ellipsoidal at P/2) is a real, periodic signal.
Out of transit it varies smoothly on hours-to-days time scales, so the 2-hour-bin red-noise measurement
(two_tier_threshold_sim.beta2h) counts it as correlated noise and can push bright hot Jupiters into tier 3
(dev 2026-11-30: WASP-18, WASP-19, KELT-9, WASP-33 with beta_2h 2.0–3.4).

Method: on the same cleaned light curve, fit (least squares) out of transit and out of the phase-0.5 window
(|dt| > T14 from both, as beta2h already masks) the model
    c0 + a1 cos 2πφ + b1 sin 2πφ + a2 cos 4πφ + b2 sin 4πφ          (φ = orbital phase at the fitted P, t0)
subtract it from every point, then measure beta2h exactly as before. Four harmonic terms at the known period
use 4 degrees of freedom out of thousands of points, so they cannot absorb noise at other time scales.
"""
import numpy as np


def phase_curve_fit(t, f, t0, P, T14):
    t = np.asarray(t, float); f = np.asarray(f, float)
    ok = np.isfinite(t) & np.isfinite(f)
    ph = ((t - t0) / P) % 1
    dist = np.minimum.reduce([ph, 1 - ph, np.abs(ph - 0.5)]) * P
    use = ok & (dist > T14)
    A = lambda p: np.vstack([np.ones_like(p), np.cos(2 * np.pi * p), np.sin(2 * np.pi * p),
                             np.cos(4 * np.pi * p), np.sin(4 * np.pi * p)]).T
    if use.sum() < 50:
        return None, np.zeros(t.size)
    c, *_ = np.linalg.lstsq(A(ph[use]), f[use], rcond=None)
    model = A(ph) @ c
    return c, model - c[0]


def beta2h_pc(t, f, t0, P, T14):
    """beta_2h after removing the phase curve. Returns (beta, M, amplitudes dict in ppm)."""
    from two_tier_threshold_sim import beta2h
    c, m = phase_curve_fit(t, f, t0, P, T14)
    f2 = np.asarray(f, float) - m
    beta, M = beta2h(t, f2, t0, P, T14)
    amp = dict(A1_ppm=float(np.hypot(c[1], c[2]) * 1e6), A2_ppm=float(np.hypot(c[3], c[4]) * 1e6)) if c is not None else {}
    return beta, M, amp
