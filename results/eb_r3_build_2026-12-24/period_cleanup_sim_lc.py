import sys, time, numpy as np
sys.path.insert(0, "/Users/julienrequa/code/exoplanet-search/results/eb_r3_build_2026-12-24")
import period_cleanup_proto as R, eb_search as E
E.FIX_R2 = E.SCAN_CLEAR = True
def trap(dt, d, T, Tf):
    a = np.abs(dt); return d * np.where(a <= Tf / 2, 1, np.clip((T / 2 - a) / (T / 2 - Tf / 2), 0, 1))
def lc(rng, P, ecl, nsec=3, sig=1e-3, red=0.3):
    t = np.concatenate([np.arange(1500 + s * 350.0, 1500 + s * 350 + 27, 2 / 1440) for s in range(nsec)])
    gap = ((t - 1500) % 350 > 13) & ((t - 1500) % 350 < 14); t = t[~gap]
    f = 1 + rng.normal(0, sig, t.size) + np.convolve(rng.normal(0, sig * red, t.size), np.ones(60) / 60, "same")
    for phi, d, T in ecl:
        dt = ((t - 1500.3 - phi * P) / P + 0.5) % 1 - 0.5; f -= trap(dt * P, d, T, 0.4 * T)
    sec = np.floor((t - 1500) / 350).astype(int)
    return t, f, sec
def depth_for(snr, P, T, sig=1e-3):
    n_in = 3 * 26 / P * (0.7 * T) / (2 / 1440)          # points in eclipse (trapezoid ≈ 0.7 T)
    return snr * sig / np.sqrt(n_in)
if __name__ == "__main__":
    rng = np.random.default_rng(1)
    t, f, sec = lc(rng, 3.0, [(0, depth_for(20, 3.0, 0.1), 0.1)])
    t1 = time.time(); o = R.cleanup(t, f, sec, 6.0, 1500.3, 0.1, depth_for(20, 3.0, 0.1)); print(time.time() - t1, o)
    t1 = time.time(); o = R.cleanup(t, f, sec, 3.0, 1500.3, 0.1, depth_for(20, 3.0, 0.1)); print(time.time() - t1, o)
