"""Tests for scripts/evidence_score.py (design docs/design_evidence_score.md). Synthetic inputs only."""
import sys
sys.path.insert(0, "."); sys.path.insert(0, "scripts")
import numpy as np
import evidence_score as E


def row(**kw):
    r = dict(pix_status="PASS", dens_status="PASS", oe_status="PASS", snr=100.0, strong="", followup="", flags="",
             v3_class="planet candidate")
    r.update(kw)
    return r


def flat_table(v=0.0):
    return {b: {it: {s: v for s in st} for it, st in E.ITEMS.items()} for b in E.BINS}


def test_snr_bins():
    assert E.snr_bin(10) == "<25" and E.snr_bin(25) == "25-75" and E.snr_bin(80) == "75-250"
    assert E.snr_bin(250) == ">=250" and E.snr_bin(np.nan) is None and E.snr_bin(None) is None


def test_record_parsing():
    r = E.record_from_row(row(flags="pixel check could not run; transit density too uncertain; RUWE > 1.4 (possible unresolved companion)",
                              followup="2 flags; tier 3 (too noisy): low confidence, never claimed",
                              pix_status="CANNOT_RUN", dens_status="WEAK"))
    assert r["pixel"] == "CANNOT_RUN" and r["density"] == "WEAK" and r["oddeven"] == "below 3σ"
    assert r["unsim"] == ["RUWE > 1.4 (possible unresolved companion)"]
    assert r["base_fu"] == ["tier 3 (too noisy): low confidence, never claimed"]      # "2 flags" is dropped
    r2 = E.record_from_row(row(flags="odd/even +3.4σ: between v2's 3σ and the 0.1% level"))
    assert r2["oddeven"] == "3σ to 4.47σ" and r2["unsim"] == []


def test_strong_and_baseline_followup_never_changed():
    tab = flat_table(5.0)                               # evidence strongly for "planet"
    r = E.record_from_row(row(strong="secondary eclipse FAIL", v3_class="likely false positive"))
    assert E.decide(r, tab, -1e9)[0] == "likely false positive"
    r = E.record_from_row(row(followup="secondary eclipse could not run"))
    assert E.decide(r, tab, -1e9)[0] == "needs follow-up"


def test_correlated_flags_do_not_double_count_when_uninformative():
    # the lesson: if, at this SNR, planets carry the pixel and density flags as often as false positives,
    # having both flags gives S = 0, so the star is not sent to follow-up by the flags alone
    recs, ip = [], []
    for p in (True, False):
        for _ in range(100):
            recs.append(E.record_from_row(row(snr=10, pix_status="CANNOT_RUN", dens_status="WEAK"))); ip.append(p)
            recs.append(E.record_from_row(row(snr=10))); ip.append(p)
    tab = E.fit_table(recs, ip)
    both = E.record_from_row(row(snr=10, pix_status="CANNOT_RUN", dens_status="WEAK"))
    assert abs(E.score(both, tab)) < 1e-9
    assert E.decide(both, tab, 0.0)[0] == "planet candidate"


def test_fit_sign_and_small_bins():
    recs, ip = [], []
    for _ in range(60):
        recs.append(E.record_from_row(row(snr=100, dens_status="PASS"))); ip.append(True)
        recs.append(E.record_from_row(row(snr=100, dens_status="WEAK"))); ip.append(False)
    for _ in range(5):                                  # too few stars in this bin → no evidence
        recs.append(E.record_from_row(row(snr=500, dens_status="WEAK"))); ip.append(False)
        recs.append(E.record_from_row(row(snr=500, dens_status="PASS"))); ip.append(True)
    tab = E.fit_table(recs, ip)
    assert tab["75-250"]["density"]["WEAK"] < 0 < tab["75-250"]["density"]["PASS"]
    assert tab[">=250"]["density"] == {"PASS": 0.0, "WEAK": 0.0}


def test_unmeasured_flag_rules():
    tab = flat_table(0.0)
    one = E.record_from_row(row(flags="RUWE > 1.4 (possible unresolved companion)"))
    two = E.record_from_row(row(flags="RUWE > 1.4 (possible unresolved companion); TIC and Gaia radii disagree"))
    assert E.decide(one, tab, -1.0)[0] == "planet candidate"          # S = 0, not < 0
    assert E.decide(two, tab, -1.0)[0] == "needs follow-up"
    neg = flat_table(-0.5)
    assert E.decide(one, neg, -5.0)[0] == "needs follow-up"            # 1 unmeasured flag + S < 0


def test_choose_cut_respects_baseline_fp_count():
    recs, ip = [], []
    for i in range(40):                                 # planets: density PASS; FPs: density WEAK
        recs.append(E.record_from_row(row(snr=100))); ip.append(True)
        recs.append(E.record_from_row(row(snr=100, dens_status="WEAK", v3_class="needs follow-up",
                                          followup="2 flags", flags="transit density too uncertain; pixel check WEAK (one off-target or unclear sector)",
                                          pix_status="WEAK"))); ip.append(False)
    tab = E.fit_table(recs, ip)
    c = E.choose_cut(recs, ip, tab)
    assert c["baseline_fp_cand"] == 0 and c["train_fp_cand"] == 0 and c["train_planets_cand"] == 40


def test_mcnemar():
    b, c, p = E.mcnemar_one_sided([1, 1, 1, 1, 1, 1, 0], [0, 0, 0, 0, 0, 0, 0])
    assert (b, c) == (6, 0) and p < 0.05
    assert E.mcnemar_one_sided([1, 0], [1, 0])[2] == 1.0
