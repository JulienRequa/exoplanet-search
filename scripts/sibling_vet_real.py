"""Vetting of one REAL sibling-search detection (docs/design_sibling_search_run_2026-12-20.md §2, LOCKED 2026-12-21).

Frozen v3's per-star chain (v3_blind_run.star_one) UNCHANGED, with every check on (pixel, centroid, neighbour depth,
G1 RUWE, G2 Gaia orbit, G3 Gaia radius, catalogue EB cross-match), on the star's own SPOC light-curve files (the
known planets stay in, as in the injection test) with the detection's period as the period hint.
Only the data source is replaced, in this process only (as scripts/sibling_vet.py does; no frozen file is edited):
  - light curves: the files the search used (sibling_search.star_files, read only);
  - target-pixel files: frozen v3's own `fetch` logic (first F.N_PIX distinct SPOC sectors, MAST order), with
    download_dir = TP_DIR (ExoData/sibling_search_tp in the real run).
The 2-sector fit's ephemeris is recorded (v3_blind_run.planet_inputs, wrapped to record only) for the §2 match check:
period within 1% of the detection, mid-transit within half the detection's duration at mid-data.
B3b (only when the locked order allows it): scripts/b3b_eb.py's Spy and b3b_of, exactly as in B-E2 and the re-test.
"""
import os, sys, io, shutil, contextlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE, os.path.join(ROOT, "sims")]
LFP = "likely false positive"


def tp_fetch(tic, tp_dir):
    """Frozen v3's fetch, target-pixel part only (same search, same dedupe, same F.N_PIX, same retries)."""
    import lightkurve as lk
    import v3_blind_run as B
    import v3_frozen as F
    star = f"TIC {int(tic)}"
    sr = B._retry(lambda: lk.search_targetpixelfile(star, mission="TESS", author="SPOC", exptime=120))
    keep = (B._first_per_sector(sr) if len(sr) else [])[:F.N_PIX]
    got = []
    for sec, i in keep:
        p = B._local(sr[i], tp_dir)
        if not (os.path.exists(p) and os.path.getsize(p) > 0):
            B._retry(lambda: sr[i].download(download_dir=tp_dir))
        if os.path.exists(p):
            got.append((sec, p))
    return got


def match(fit, det, t_mid):
    """§2: the vetting fit matches the detection: P within 1%, and the fit's mid-transit within D/2 of the
    detection's ephemeris (the reference, as the injection is in the recovered rule) carried to the fit's own epoch.
    The 2-sector fit's period is too loose to carry to mid-data (dev test 2026-12-21: 0.004% off moved it > D/2)."""
    if not fit or not np.isfinite(fit.get("P", np.nan)) or not np.isfinite(fit.get("t0", np.nan)):
        return False
    if abs(fit["P"] / det["P"] - 1) >= 0.01:
        return False
    tc_d = det["t0"] + np.round((fit["t0"] - det["t0"]) / det["P"]) * det["P"]
    return bool(abs(fit["t0"] - tc_d) <= det["D"] / 2)


def vet(tic, files, det, t_mid, out, tp_dir, use_b3b):
    """→ dict: frozen v3 record fields, fit ephemeris, matched flag, density-only tag, B3b fields (if use_b3b)."""
    import v3_blind_run as B
    tp = tp_fetch(tic, tp_dir)
    fit = {}
    orig = (B.fetch, B.planet_inputs)

    def fetch(star, data):
        return dict(lc=list(files), tp=tp)

    def planet_inputs(popt):
        r = orig[1](popt)
        fit.update(r)
        return r

    spy = None
    if use_b3b:
        import b3b_eb as E
        spy = E.Spy()
        spy.install()
    B.fetch, B.planet_inputs = fetch, planet_inputs
    tmp = os.path.join(out, "tmp_unused")
    try:
        st = dict(star=f"TIC {int(tic)}", kind="sibling search", TOI=None, disposition=None, P=float(det["P"]))
        with contextlib.redirect_stdout(io.StringIO()):
            rec = B.star_one(st, tmp, out)
    finally:
        B.fetch, B.planet_inputs = orig
        if spy is not None:
            import sibling_vet_1c as V1
            V1._restore(spy)
        shutil.rmtree(tmp, ignore_errors=True)
    rec = B._js(dict(rec))
    rec["fit"] = B._js(dict(fit))
    rec["matched"] = match(fit, det, t_mid)
    rec["tp_files"] = len(tp)
    strong = [s for s in str(rec.get("strong") or "").split("; ") if s]
    rec["density_only_tag"] = bool(rec.get("v3_class") == LFP and strong == ["density FAIL"])
    if use_b3b:
        spy.finish()
        if rec.get("v3_class") in ("planet candidate", "needs follow-up", LFP):
            import b3b_eb as E
            full = dict(spy.full or {})
            full.update(rec)
            b = E.b3b_of(full, spy)
            rec["b3b"] = B._js(dict(b3b_class=b["b3b_class"], b3b_aside=b["b3b_aside"], b3b_sqrtT=b["b3b_sqrtT"],
                                    b3b_error=b["b3b_error"], guards=b["guards"], dens_role=b["dens_role"]))
        else:
            rec["b3b"] = dict(b3b_class=rec.get("v3_class"), b3b_aside=None, b3b_sqrtT=None, b3b_error=None)
    return rec
