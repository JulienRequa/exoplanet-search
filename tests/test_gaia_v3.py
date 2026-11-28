"""Offline tests of the v3 Gaia check logic (scripts/gaia_v3.py); no internet."""
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, "scripts")
import gaia_v3 as gv


def test_ruwe_statuses():
    assert gv.check_ruwe(None)[0] == "CANNOT_RUN"
    assert gv.check_ruwe(pd.Series({"RUWE": 1.0}))[0] == "PASS"
    assert gv.check_ruwe(pd.Series({"RUWE": 2.0}))[0] == "WEAK"
    assert gv.check_ruwe(pd.Series({"RUWE": np.nan}))[0] == "CANNOT_RUN"


def test_binary_eb_at_period_and_harmonic():
    g = pd.Series({"Source": 1})
    veb = pd.DataFrame({"Source": [1], "Freq": [1 / 4.0]})
    assert gv.check_binary(g, 2.0, {"veb": veb})[0] == "FAIL"           # P_EB = 2P
    assert gv.check_binary(g, 3.0, {"veb": veb})[0] == "WEAK"           # unrelated period
    assert gv.check_binary(g, 3.0, {})[0] == "PASS"
    assert gv.check_binary(None, 3.0, {})[0] == "CANNOT_RUN"


def test_binary_sb_needs_large_k1():
    g = pd.Series({"Source": 1})
    small = pd.DataFrame({"Source": [1], "Per": [3.0], "K1": [0.2]})
    big = pd.DataFrame({"Source": [1], "Per": [3.0], "K1": [20.0]})
    assert gv.check_binary(g, 3.0, {"tbosb1": small})[0] == "WEAK"
    assert gv.check_binary(g, 3.0, {"tbosb1": big})[0] == "FAIL"


def test_density_matches_v2_rule():
    # Sun: log g 4.438, R 1 → rho ≈ 1.41 g/cm³
    assert gv.density_status(1.41, 0.1, 4.438, 1.0)[0] == "PASS"
    assert gv.density_status(0.1, 0.01, 4.438, 1.0)[0] == "FAIL"
    assert gv.density_status(1.41, 1.0, 4.438, 1.0)[0] == "WEAK"


def test_gaia_star_fallbacks():
    g = pd.Series({"Source": 1, "RPlx": 20.0})
    flame = pd.DataFrame({"Source": [1], "Rad-Flame": [1.0], "Mass-Flame": [1.0], "Flags-Flame": [0],
                          "Rad": [1.1], "logg": [4.4]})
    assert gv.gaia_star(g, flame)[2] == "Gaia FLAME"
    gsp = flame.assign(**{"Flags-Flame": [20]})                         # A = 2: no FLAME mass
    assert gv.gaia_star(g, gsp)[2] == "Gaia GSP-Phot + MS mass"
    giant = gsp.assign(logg=[3.0])
    assert gv.gaia_star(g, giant)[0] is None


def test_m2_min_wasp18_like():
    rng = np.random.default_rng(0)
    m2 = gv.m2_min_draws(0.9415, 1.82, 0.0, 0.0, 0.0, 1.22, 0.0, rng)
    assert 9.0 < np.median(m2) < 11.5                       # published WASP-18 b ≈ 10.4 M_Jup


def test_binary_v2_mass_rule():
    g = pd.Series({"Source": 1})
    tic = pd.Series({"mass": 1.0, "e_mass": 0.05})
    ap = pd.DataFrame(columns=["Source"])
    rng = np.random.default_rng(0)
    planet = {"tbosb1": pd.DataFrame({"Source": [1], "Per": [3.0], "K1": [1.9], "e_K1": [0.1]})}
    star = {"tbosb1": pd.DataFrame({"Source": [1], "Per": [3.0], "K1": [40.0], "e_K1": [1.0]})}
    bd = {"tbosb1": pd.DataFrame({"Source": [1], "Per": [3.0], "K1": [5.0], "e_K1": [0.2]})}
    sb2 = {"tbosb2": pd.DataFrame({"Source": [1], "Per": [3.0], "K1": [1.0], "K2": [5.0]})}
    assert gv.check_binary_v2(g, 3.0, planet, tic, ap, rng, [], "x")[0] == "PASS"
    assert gv.check_binary_v2(g, 3.0, star, tic, ap, rng, [], "x")[0] == "FAIL"
    st, _, lab = gv.check_binary_v2(g, 3.0, bd, tic, ap, rng, [], "x")
    assert st == "WEAK" and "brown dwarf" in lab
    assert gv.check_binary_v2(g, 3.0, sb2, tic, ap, rng, [], "x")[0] == "FAIL"
