"""Tests for scripts/v3_pixel_check.py (v3 design (c)). Synthetic stamps only; no pixel files."""
import sys
sys.path.insert(0, "."); sys.path.insert(0, "scripts"); sys.path.insert(0, "sims")
import numpy as np
import v3_pixel_check as pc
import pixel_v3_sim as sim


def sec(off, z, snr=20, sector=1):
    return dict(off_px=off, off_sigma=z, diff_snr=snr, sector=sector, crowded=False)


def test_combine_rules():
    assert pc.combine([])[0] == "CANNOT_RUN"
    assert pc.combine([None, None])[0] == "CANNOT_RUN"
    assert pc.combine([sec(0.1, 1), sec(0.15, 2)])[0] == "PASS"
    assert pc.combine([sec(0.4, 8), sec(0.4, 8)])[0] == "FAIL"           # off in 2 sectors
    assert pc.combine([sec(0.4, 8), sec(0.1, 1)])[0] == "WEAK"           # off in 1 of 2
    assert pc.combine([sec(0.6, 8), None])[0] == "FAIL"                  # 1 of 1 usable, ≥ 0.5 px
    assert pc.combine([sec(0.3, 8), None])[0] == "WEAK"                  # 1 of 1 usable, < 0.5 px
    assert pc.combine([sec(0.3, 1), sec(0.1, 1)])[0] == "WEAK"           # unclear sector
    assert pc.combine([sec(0.6, 8, snr=3), sec(0.6, 8, snr=4)])[0] == "CANNOT_RUN"
    c = sec(0.1, 1); c["crowded"] = True
    assert pc.combine([c])[0] == "CANNOT_RUN" and "crowded" in pc.combine([c])[1]


def test_crowded_and_match():
    nb = [dict(tic=1, tmag=10.0, px=(5.0, 5.0)), dict(tic=2, tmag=9.8, px=(5.1, 5.05)),
          dict(tic=3, tmag=13.0, px=(6.5, 5.0))]
    assert pc.is_crowded(nb, 1, (5.0, 5.0))
    assert not pc.is_crowded(nb[::2], 1, (5.0, 5.0))
    ap = pc.pix_frac(5.0, 5.0, (11, 11)) >= 0.01
    # shallow dip: the target can make it and is nearest a source at the target position
    assert pc.source_match((5.0, 5.0), nb[::2], ap, 0.001)["tic"] == 1
    # source at the faint neighbour, depth it can still make → that neighbour
    m = pc.source_match((6.5, 5.0), nb[::2], ap, 0.005)
    assert m["tic"] == 3 and m["depth_needed"] <= 1
    # depth too large for the faint neighbour → it is not allowed
    assert pc.source_match((6.5, 5.0), nb[::2], ap, 0.5)["tic"] == 1


def _star(neb, sep=1.2):
    s = dict(T=10.0, P=2.0, T14=0.12, d_obs=0.01, t0=0.3, sep=sep, dT=1.0 if neb else np.nan)
    st = [dict(tic=1, x=5.2, y=4.9, tmag=10.0, depth=0.0)]
    if neb:
        st.append(dict(tic=2, x=5.2 + sep, y=4.9, tmag=11.0, depth=0.0))
    ap = pc.pix_frac(5.2, 4.9, (11, 11)) >= 0.01
    share = np.array([pc.flux_of(x["tmag"]) * pc.pix_frac(x["x"], x["y"], (11, 11))[ap].sum() for x in st])
    f = share / share.sum()
    st[-1]["depth"] = s["d_obs"] / f[-1]
    s.update(stars=st, ap=ap)
    return s


def _check(s):
    rng = np.random.default_rng(5)
    w = sim.make_wcs(150.0, 20.0)
    nb = [dict(tic=x["tic"], ra=float(w.pixel_to_world_values(x["x"], x["y"])[0]),
               dec=float(w.pixel_to_world_values(x["x"], x["y"])[1]), tmag=x["tmag"]) for x in s["stars"]]
    fx = dict(j=0.01, werr=(0.0, 0.0))          # mild, fixed: tests the code, not a random draw
    return pc.pixel_v3([sim.sector(rng, s, k, fx) for k in range(2)], 1, s["t0"], s["P"], s["T14"], s["d_obs"], nb)


def test_end_to_end_planet_passes():
    r = _check(_star(False))
    assert r["status"] == "PASS", r["detail"]


def test_end_to_end_neb_fails_and_matches():
    r = _check(_star(True))
    assert r["status"] == "FAIL", r["detail"]
    assert r["match"]["tic"] == 2


def test_version2_single_sector_is_at_most_weak():
    one = [sec(0.8, 9), None]
    assert pc.combine(one)[0] == "FAIL"                       # version 1
    assert pc.combine(one, single_fail=False)[0] == "WEAK"    # version 2
    assert pc.combine([sec(0.4, 8), sec(0.4, 8)], single_fail=False)[0] == "FAIL"
    assert pc.combine([sec(0.1, 1), sec(0.15, 2)], single_fail=False)[0] == "PASS"
