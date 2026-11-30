"""Tests for scripts/v3_noise_fix.py (synthetic light curves only)."""
import sys
sys.path.insert(0, "."); sys.path.insert(0, "scripts"); sys.path.insert(0, "sims")
import numpy as np
from v3_noise_fix import phase_curve_fit, beta2h_pc
from two_tier_threshold_sim import beta2h


def lc(seed=0, amp=0.0, P=1.0):
    rng = np.random.default_rng(seed)
    t = np.r_[np.arange(0, 12.5, 2 / 1440), np.arange(13.5, 26, 2 / 1440)]
    ph = (t / P) % 1
    return t, 1 + rng.normal(0, 1e-3, t.size) + amp * (1 - np.cos(2 * np.pi * ph)) / 2 - 0.3 * amp * np.cos(4 * np.pi * ph)


def test_removes_phase_curve():
    t, f = lc(amp=2e-3)
    c, m = phase_curve_fit(t, f, 0.0, 1.0, 2 / 24)
    assert abs(np.hypot(c[1], c[2]) - 1e-3) < 1e-4            # reflection term A/2 = 1 ppt
    b_pc, _, _ = beta2h_pc(t, f, 0.0, 1.0, 2 / 24)
    b_old, _ = beta2h(t, f, 0.0, 1.0, 2 / 24)
    t2, f2 = lc(amp=0.0)
    b_none, _ = beta2h(t2, f2, 0.0, 1.0, 2 / 24)
    assert b_old > 2 * b_none and abs(b_pc / b_none - 1) < 0.05


def test_white_noise_unchanged():
    t, f = lc(seed=3)
    b_old, _ = beta2h(t, f, 0.3, 4.2, 2 / 24)
    b_pc, _, _ = beta2h_pc(t, f, 0.3, 4.2, 2 / 24)
    assert abs(b_pc / b_old - 1) < 0.03
