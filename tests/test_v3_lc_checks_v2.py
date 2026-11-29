"""Offline tests for the version-2 (b)/(a) helpers in scripts/v3_lc_checks.py."""
import sys, io, contextlib
sys.path[:0] = [".", "scripts"]
import numpy as np
import lightkurve as lk
import pipeline as pl
from v3_lc_checks import preclean, reclean, occ_shape, window_half, _fake_phases, t14_of


def _lcs(seed=1):
    rng = np.random.default_rng(seed)
    popt = np.array([0.7, 1.3, 0.1, 5.0, 0.3, 0.4, 0.2])
    out = []
    for j, s0 in enumerate((0.0, 700.0)):
        T = np.r_[np.arange(s0, s0 + 12.5, 2 / 1440), np.arange(s0 + 13.5, s0 + 26, 2 / 1440)]
        f = pl.transit_model(T, *popt) * (1 + 0.003 * np.sin(2 * np.pi * T / 3.1)) + rng.normal(0, 1e-3, T.size)
        lc = lk.LightCurve(time=T, flux=f, flux_err=np.full(T.size, 1e-3)); lc.meta["SECTOR"] = j + 1
        out.append(lc)
    return out, popt


def test_reclean_reproduces_clean_all():
    lcs, popt = _lcs()
    T14 = t14_of(popt)
    with contextlib.redirect_stdout(io.StringIO()):
        cl = pl.clean_all(lcs, period=popt[1], t0=popt[0], duration=T14)
    pres = [preclean(l.time.value, l.flux.value, l.flux_err.value) for l in lcs]
    t, f, s = reclean(pres, [1, 2], popt[1], popt[0], T14)
    assert np.array_equal(t, cl.time.value) and np.array_equal(f, cl.flux.value)
    assert np.array_equal(s, np.asarray(cl["sector"]))


def test_occ_shape_and_windows():
    popt = np.array([0.0, 3.0, 0.1, 8.0, 0.2, 0.4, 0.2])
    sh = occ_shape(popt)
    assert abs(sh(np.array([0.0]))[0] - 1) < 1e-9 and sh(np.array([1.0]))[0] == 0
    T14 = t14_of(popt)
    assert window_half(T14, 3.0) == 3 * T14
    assert window_half(0.1, 1.0) == 0.2


def test_fake_phases_avoid_events():
    ph = _fake_phases(0.1, 1.0, (0.0, 0.5), 0)
    assert len(ph) == 200
    d0 = np.minimum(ph, 1 - ph); d5 = np.abs(ph - 0.5)
    assert d0.min() >= 0.125 and d5.min() >= 0.125


def test_oddeven_v3c_only_changes_the_cut():
    import inspect
    import v3_lc_checks as L
    assert L.Z_A3 == 4.47 and L.Z_A2 == 3.29
    assert inspect.signature(L.oddeven_v3b).parameters["z_cut"].default == L.Z_A2
    assert "z_cut=Z_A3" in inspect.getsource(L.oddeven_v3c)
