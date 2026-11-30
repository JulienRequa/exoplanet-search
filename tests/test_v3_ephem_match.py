"""Tests for scripts/v3_ephem_match.py matching logic (synthetic sources only)."""
import sys
sys.path.insert(0, "."); sys.path.insert(0, "scripts")
import numpy as np
import v3_ephem_match as E

T = dict(P=3.0, eP=1e-5, t0=1500.0)


def src(**kw):
    s = dict(cat="J/ApJS/258/16", name="x", P=3.0, eP=1e-6, T0=1500.0 - 300 * 3.0, sep_arcsec=60, needed_depth=0.3)
    s.update(kw); return s


def test_same_ephemeris_neighbour_fails():
    assert E.status(T, [src()])[0] == "FAIL"


def test_epoch_off_is_no_match():
    assert E.status(T, [src(T0=1500.0 - 300 * 3.0 + 0.3 * 3.0)])[0] == "PASS"


def test_double_period_matches_primary_or_secondary():
    assert E.status(T, [src(P=6.0, T0=1500.0 - 3.0 - 100 * 6.0)])[0] == "FAIL"     # target event at source phase 0.5
    assert E.status(T, [src(P=6.0, T0=1500.0 - 1.2 - 100 * 6.0)])[0] == "PASS"


def test_half_period_and_other_ratio():
    assert E.status(T, [src(P=1.5, T0=1500.0 - 600 * 1.5)])[0] == "FAIL"
    assert E.status(T, [src(P=4.5, T0=1500.0)])[0] == "PASS"                         # 3:2 not a tested ratio


def test_not_bright_enough_or_no_epoch_is_weak():
    assert E.status(T, [src(needed_depth=3.0)])[0] == "WEAK"
    assert E.status(T, [src(needed_depth=np.nan)])[0] == "WEAK"
    assert E.status(T, [src(T0=np.nan)])[0] == "WEAK"
    assert E.status(T, [src(eP=1e-3)])[0] == "WEAK"                                  # drift > 0.02 in phase → period-only


def test_self_position():
    assert E.status(T, [src(sep_arcsec=1.0)])[0] == "FAIL"                            # catalogued EB at the target itself
    assert E.status(T, [src(cat="TOI", sep_arcsec=1.0)])[0] == "WEAK"                 # a TOI at the target: never FAIL


def test_no_sources():
    assert E.status(T, [])[0] == "PASS"
