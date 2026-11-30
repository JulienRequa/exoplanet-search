"""Tests for scripts/v3_verdict.py ((e) three-way verdict, (f) labels and the new-EB list). Synthetic inputs only."""
import sys
sys.path.insert(0, "."); sys.path.insert(0, "scripts")
import itertools
import numpy as np
import v3_verdict as V

vd2 = lambda s: V.verdict(s, version=2)          # (e) version 2 (results of 2026-11-29)
lb2 = lambda s: V.fp_label(s, version=2)
vd3 = lambda s: V.verdict(s, version=3)          # (e) version 3 (default)


def clean(**kw):
    s = dict(sec_status="PASS", sec_z=0.5, sec_depth_ppm=10, sec_sigma_ppm=20, oe_status="PASS", oe_z=0.3,
             pix_status="PASS", tic=1, ruwe_status="PASS", g2_status="PASS", g3_status="PASS",
             dens_status="PASS", dens_sigma=0.5, stellar_source="v2 (header/TIC)", size_status="PASS",
             rp_jup=1.0, b_upper=0.5, grazing="PASS", centroid="PASS", neighbor="PASS", tier="normal",
             snr=50, P=3.0, depth=0.01, teff=5800, R_star=1.0, cat_rows=[], ls_ratio=0.1)
    s.update(kw)
    return s


def test_clean_star_is_candidate():
    assert vd2(clean())[0] == "planet candidate"
    assert lb2(clean())[0] is None


def test_pixel_weak_never_fp_and_never_turns_pass_into_fail():
    # (e) version 2 (Julien 2026-11-29): pixel WEAK is a flag only: never likely FP, never blocks a candidate
    c, strong, fu = vd2(clean(pix_status="WEAK"))
    assert c == "planet candidate" and not strong and not fu
    assert any("pixel check WEAK" in x for x in V.flags(clean(pix_status="WEAK")))
    # exhaustive: with every other status combination, switching pixel PASS → WEAK or CANNOT_RUN never changes the class
    st = ["PASS", "WEAK", "FAIL", "CANNOT_RUN"]
    for sec, oe, g2, dens, size, ruwe in itertools.product(st, st, st, st, st, st):
        base = clean(sec_status=sec, oe_status=oe, g2_status=g2, dens_status=dens, dens_sigma=5,
                     size_status=size, rp_jup=3, b_upper=0.3, ruwe_status=ruwe)
        a = vd2(dict(base, pix_status="PASS"))[0]
        for px in ("WEAK", "CANNOT_RUN"):
            b = vd2(dict(base, pix_status=px))[0]
            assert b == a, (base, px)
            assert not (b == "likely false positive" and a != "likely false positive")


def test_gaia_orbits():
    bd = dict(g2_status="WEAK", g2_label="likely brown dwarf: needs follow-up")
    c, strong, fu = vd2(clean(**bd))
    assert c == "needs follow-up" and not strong and any("brown dwarf" in x for x in fu)
    assert not any("Gaia orbit" in x for x in V.flags(clean(**bd)))           # a reason, not also a flag
    assert vd2(clean(g2_status="FAIL", g2_label="stellar companion (Gaia SB1)"))[0] == "likely false positive"
    assert vd2(clean(g2_status="WEAK", g2_label=None))[0] == "planet candidate"   # period unrelated: flag
    assert vd2(clean(pix_status="WEAK", **bd))[0] == "needs follow-up"


def test_strong_failures():
    for kw in (dict(sec_status="FAIL"), dict(oe_status="FAIL"), dict(pix_status="FAIL"), dict(g2_status="FAIL"),
               dict(size_status="FAIL", rp_jup=3.0, b_upper=0.5),
               dict(dens_status="FAIL", dens_sigma=4.0, stellar_source="Gaia FLAME")):
        assert vd2(clean(**kw))[0] == "likely false positive", kw


def test_followup_reasons_only():
    for kw in (dict(sec_status="CANNOT_RUN"), dict(oe_status="CANNOT_RUN"),
               dict(neighbor="FAIL"), dict(grazing="FAIL"),
               dict(g2_status="WEAK", g2_label="likely brown dwarf: needs follow-up"),
               dict(tier="tier3"), dict(tier="strict", snr=20), dict(tier="normal", snr=10.5), dict(tier=None)):
        assert vd2(clean(**kw))[0] == "needs follow-up", kw
    assert vd2(clean(tier="strict", snr=26))[0] == "planet candidate"


def test_soft_warnings_are_flags_not_blocks():
    for kw in (dict(size_status="FAIL", rp_jup=3.0, b_upper=0.95),                     # b not well measured
               dict(dens_status="FAIL", dens_sigma=3.1),                                 # below 0.1% level
               dict(dens_status="FAIL", dens_sigma=5, stellar_source="Gaia GSP-Phot + MS mass"),
               dict(oe_z=3.5), dict(oe_z=-3.0),                                          # 3σ ≤ |z| < 4.47
               dict(pix_status="WEAK"), dict(pix_status="CANNOT_RUN"),
               dict(ruwe_status="WEAK"), dict(g2_status="WEAK"), dict(g2_status="WEAK", g2_label=""),
               dict(g3_status="WEAK"), dict(dens_status="WEAK"),
               dict(size_status="WEAK"), dict(centroid="FAIL"), dict(neighbor="WEAK"), dict(grazing="WEAK")):
        assert vd2(clean(**kw))[0] == "planet candidate", kw
        assert V.flags(clean(**kw)), kw
    assert not V.flags(clean())
    assert vd2(clean(ruwe_status="CANNOT_RUN", dens_status="CANNOT_RUN", size_status="CANNOT_RUN"))[0] == "planet candidate"


FU = dict(tier="normal", snr=10.5)       # a neutral follow-up reason, so the star gets a label


def test_labels_in_order():
    assert lb2(clean(pix_status="FAIL", pix_match_tic=99))[0] == "neighbour EB"
    cat = [dict(cat="B/vsx/vsx", name="X", type="EA", period=6.0, sep_arcsec=40, needed_depth=0.3)]
    assert lb2(clean(oe_status="FAIL", cat_rows=cat))[0] == "neighbour EB"
    faint = [dict(cat="B/vsx/vsx", name="X", type="EA", period=6.0, sep_arcsec=40, needed_depth=3)]
    assert lb2(clean(oe_status="FAIL", cat_rows=faint))[0] == "EB on target"
    assert lb2(clean(sec_status="FAIL"))[0] == "EB on target"
    assert lb2(clean(dens_status="FAIL", dens_sigma=3.1, **FU))[0] == "blended EB"
    assert lb2(clean(ls_ratio=2.0, **FU))[0] == "variability"
    assert lb2(clean(v2_oe="FAIL", **FU))[0] == "variability"
    assert lb2(clean(single_sector=True, **FU))[0] == "systematic"
    assert lb2(clean(P=13.75, **FU))[0] == "systematic"
    assert lb2(clean(**FU))[0] == "unclassified"
    assert lb2(clean(ruwe_status="WEAK"))[0] is None                  # candidate: not labelled
    # pixel WEAK alone is never labelled neighbour EB
    assert lb2(clean(pix_status="WEAK", pix_match_tic=99, **FU))[0] != "neighbour EB"


def test_companion_temperature_roundtrip():
    for T2 in (3000, 4500, 6000):
        r = V.sb_ratio(T2, 5800)
        assert abs(V.temp_from_ratio(r, 5800) / T2 - 1) < 0.01
    c = V.companion(clean(depth=0.01, sec_depth_ppm=1e4 * V.sb_ratio(4000, 5800)))
    assert abs(c["T2"] / 4000 - 1) < 0.01 and abs(c["R_transit"] - 0.1) < 1e-9


def test_blended_by_secondary_brightness():
    # 0.1% transit (R ≈ 0.03 R_sun) with a secondary implying a ~5000 K star: too bright → blended EB
    s = clean(tier="normal", snr=10.5, depth=0.001, sec_depth_ppm=1e3 * V.sb_ratio(5000, 5800), sec_z=5)
    assert lb2(s)[0] == "blended EB"


def test_known_eb_never_listed_possibly_new():
    rng = np.random.default_rng(1)
    for _ in range(500):
        P = rng.uniform(0.3, 30)
        m = rng.choice([0.5, 1, 2])
        row = dict(cat="I/358/veb", name="g", type="EB (Gaia DR3)", period=m * P * (1 + rng.uniform(-0.009, 0.009)),
                   sep_arcsec=rng.uniform(0, 120))
        other = dict(cat="B/vsx/vsx", name="o", type="EA", period=P * 1.37, sep_arcsec=30)
        for lab in ("neighbour EB", "EB on target", "blended EB"):
            assert V.eb_list_status(lab, P, [other, row]) == "known EB"
    assert V.eb_list_status("EB on target", 3.0, [dict(type="EA", period=4.1, sep_arcsec=10)]) == "possibly new EB"
    assert V.eb_list_status("variability", 3.0, []) is None


def test_lc_measures_single_sector_and_ls():
    rng = np.random.default_rng(0)
    t = np.arange(0, 54, 2 / 1440); sec = np.where(t < 27, 1, 2)
    P, t0, T14, dep = 3.0, 1.0, 0.1, 0.005
    f = 1 + rng.normal(0, 1e-3, t.size)
    ph = ((t - t0) / P + 0.5) % 1 - 0.5
    intr = np.abs(ph) * P < T14 / 2
    f1 = f.copy(); f1[intr & (sec == 1)] -= dep
    m = V.lc_measures(t, f1, sec, t, f1, t0, P, T14, dep)
    assert m["single_sector"] and m["ls_ratio"] < 1
    f2 = f.copy(); f2[intr] -= dep
    assert not V.lc_measures(t, f2, sec, t, f2, t0, P, T14, dep)["single_sector"]
    raw = f2 + 0.01 * np.sin(2 * np.pi * t / P)
    assert V.lc_measures(t, f2, sec, t, raw, t0, P, T14, dep)["ls_ratio"] > 1


def test_dev_rerun_assemble_and_summary():
    import pandas as pd
    import v3_dev_rerun as R
    rng = np.random.default_rng(3)
    import pipeline as pl
    p = np.array([1.0, 3.0, 0.1, 10.0, 0.3, 0.4, 0.2])
    t = np.arange(0, 54, 2 / 1440)
    f = pl.transit_model(t, *p) + rng.normal(0, 1e-3, t.size)
    z = dict(popt=p, t=t, f=f, sector=np.where(t < 27, 1, 2), raw_t=t, raw_f=f * 1000, teff=5800.0, rad=1.0)
    v2 = {"b_upper": 0.5, "snr": 80, "period": 3.0, "check: Grazing": "PASS", "check: Centroid": "PASS",
          "check: Neighbor depth": "N/A", "check: Secondary eclipse": "PASS", "check: Odd/even depths": "PASS"}
    sec = dict(v3="PASS", z=0.4, depth_ppm=20, sigma_ppm=50, limit_ppm=900)
    oe = dict(v3="PASS", z=0.2, D=0.01, sigma=0.02, var_flag="False")
    pix = dict(status_v2="PASS", match="")
    gaia = {"G1 RUWE": "PASS", "G2 binary": "PASS", "G2 label": float("nan"), "G3 radius": "PASS", "v3 density": "PASS",
            "v3 density detail": "transit / catalog = 1.10 (0.4σ)", "stellar_source": "v2 (header/TIC)",
            "v3 size": "PASS", "v3 size detail": "Rp = 1.00 R_Jup"}
    s = R.assemble(v2, sec, oe, pix, gaia, z=z)
    assert s["tier"] == "normal" and abs(s["depth"] - 0.0105) < 0.003 and not s["single_sector"]
    assert vd2(s)[0] == "planet candidate"
    s2 = R.assemble(v2, sec, oe, dict(status_v2="WEAK", match="TIC 5 (0.40 px)"), gaia, z=z)
    assert vd2(s2)[0] == "planet candidate" and V.flags(s2) and s2["pix_match_tic"] == 5
    assert R.comment_label("likely NEB on TIC 123") == "neighbour EB" and R.comment_label("SB2") == "EB on target"
    assert R.comment_label("V-shaped, possible BEB") == "blended EB" and R.comment_label("nothing") is None
    d = pd.DataFrame([dict(kind="known planet", star="A", is_planet=True, v2_verdict="PLANET CANDIDATE", v2_testable=True,
                           v3_class="planet candidate", label=None, comment_label=None, eb_list=None),
                      dict(kind="dev FP", star="TIC 1", is_planet=False, v2_verdict="FALSE POSITIVE", v2_testable=True,
                           v3_class="likely false positive", label="EB on target", comment_label="EB on target",
                           eb_list="possibly new EB")])
    out = R.summary(d)
    assert "4. Known planets" in out and "PASS" in out and "possibly new EB 1" in out


# ---------------- (e) version 3 -----------------------------------------------------------------------
def test_v3_default_and_clean():
    assert V.DEFAULT_VERSION == 3
    assert V.verdict(clean())[0] == "planet candidate" == vd3(clean())[0]


def test_v3_any_fail_is_likely_fp():
    for kw in (dict(sec_status="FAIL"), dict(oe_status="FAIL"), dict(pix_status="FAIL"), dict(g2_status="FAIL"),
               dict(dens_status="FAIL", dens_sigma=3.1), dict(dens_status="FAIL", dens_sigma=5, stellar_source="Gaia GSP-Phot + MS mass"),
               dict(size_status="FAIL", rp_jup=3.0, b_upper=0.95), dict(grazing="FAIL"), dict(neighbor="FAIL")):
        assert vd3(clean(**kw))[0] == "likely false positive", kw
    # detection SNR is not a check here: low SNR → follow-up, never likely FP
    assert vd3(clean(tier="normal", snr=5))[0] == "needs follow-up"
    assert vd3(clean(centroid="FAIL"))[0] == "planet candidate"        # v2 centroid: a flag only


def test_v3_followup_reasons():
    for kw in (dict(sec_status="CANNOT_RUN"), dict(oe_status="CANNOT_RUN"),
               dict(g2_status="WEAK", g2_label="likely brown dwarf: needs follow-up"),
               dict(tier="tier3"), dict(tier="strict", snr=20), dict(tier="normal", snr=10.5), dict(tier=None),
               dict(pix_status="WEAK", dens_status="WEAK"), dict(ruwe_status="WEAK", pix_status="CANNOT_RUN")):
        assert vd3(clean(**kw))[0] == "needs follow-up", kw
    for kw in (dict(pix_status="WEAK"), dict(pix_status="CANNOT_RUN"), dict(dens_status="WEAK"), dict(ruwe_status="WEAK"),
               dict(oe_z=3.5), dict(g2_status="WEAK", g2_label=None), dict(tier="strict", snr=26)):
        assert vd3(clean(**kw))[0] == "planet candidate", kw          # one flag only


def test_v3_pixel_weak_never_likely_fp():
    st = ["PASS", "WEAK", "FAIL", "CANNOT_RUN"]
    for sec, oe, g2, dens, size, ruwe in itertools.product(st, st, st, st, st, st):
        base = clean(sec_status=sec, oe_status=oe, g2_status=g2, dens_status=dens, size_status=size, ruwe_status=ruwe)
        a = vd3(dict(base, pix_status="PASS"))[0]
        for px in ("WEAK", "CANNOT_RUN"):
            b = vd3(dict(base, pix_status=px))[0]
            assert not (b == "likely false positive" and a != "likely false positive"), (base, px)


def test_v3_labels_use_v3_verdict():
    assert V.fp_label(clean(size_status="FAIL", rp_jup=3.0, b_upper=0.95))[0] == "EB on target"
    assert V.fp_label(clean(pix_status="WEAK"))[0] is None
