"""Phase-1c vetting of a found injection (docs/design_sibling_B3b_2026-12-20.md §2, §4; LOCKED 2026-12-20).

The same frozen v3 calls as scripts/sibling_vet.py (imported unchanged, with its neutral settings). In this process
only, every frozen-chain fit is recorded with its cleaned light curve (scripts/b3b_eb.py's Spy, the code used for
B-E1/B-E2), then rule B3b is applied (scripts/b3b_eb.py's b3b_of → scripts/sibling_class_b3b.py). B3b needs no
reference ephemeris. A B3b error keeps frozen v3's class (as in B-E2). No frozen file is edited.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE, os.path.join(ROOT, "sims")]


def _restore(spy):
    import pipeline as pl
    import v3_blind_run as B
    import allsectors_dev_rerun as A
    import gaia_v3 as G
    (pl.analyze_star, B.v2_step, A.detect_one, A.lc_one, A.oe_one, A.lc_density, G.density_status,
     B.star_one) = spy.orig


def vet(tic, files, inj, det, out, tmp):
    """→ frozen v3 fields (as sibling_vet.vet) + B3b fields; vet["b3"] has the keys the 1b scorer reads."""
    import sibling_vet as SV
    import b3b_eb as E
    spy = E.Spy()
    spy.install()
    try:
        rec = SV.vet(tic, files, inj, det, out, tmp)
    finally:
        _restore(spy)
    spy.finish()
    full = dict(spy.full or {})
    full.update(rec)
    b = E.b3b_of(full, spy)
    del spy
    return rec | dict(b3=dict(b3_class=b["b3b_class"], b3_stage1_aside=b["b3b_aside"], b3_sqrtT=b["b3b_sqrtT"],
                              b3_error=b["b3b_error"]),
                      b3b_guards=b["guards"], b3b_dens_role=b["dens_role"], beta_2h=rec.get("beta_2h"))
