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
