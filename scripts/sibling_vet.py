"""v3 light-curve vetting of a found injection (docs/design_sibling_injection_test.md §4, "Vetting of recovered
injections"). Runs the frozen v3 per-star chain (v3_blind_run.star_one: v2 fit on 2 sectors, detection SNR and noise
tier on up to 16 sectors, secondary eclipse, density, odd/even, size, grazing; v3_verdict) UNCHANGED on copies of
the star's light-curve files with the injected transit multiplied into PDCSAP_FLUX, with the detected period as the
period hint. Frozen files are md5-checked against results/v3_freeze/MANIFEST.md5 by the caller.

Checks an injection cannot test are held neutral, in this process only (the frozen files are not edited):
- pixel check: no pixel files are given → CANNOT_RUN (never a FAIL);
- centroid and neighbour depth (v2 checks inside the v2 row) → set to PASS;
- RUWE, Gaia orbit (G2) and Gaia radius (G3) → set to PASS.
So "likely false positive" can only come from the light-curve checks (secondary eclipse, odd/even, density, size,
grazing, SNR tier), which is what S3 measures. Density and size use the star's stellar values (Gaia/TIC snapshot,
fetched once per star and saved).
"""
import os, sys, shutil
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE, os.path.join(ROOT, "sims")]


def write_injected(files, inj, tmp):
    """Copies of the light-curve files with PDCSAP_FLUX × transit model (and its error unchanged). → [(sector, path)]."""
    from astropy.io import fits
    import pipeline as pl
    os.makedirs(tmp, exist_ok=True)
    out = []
    for sec, p in files:
        q = os.path.join(tmp, os.path.basename(p))
        with fits.open(p) as h:
            d = h[1].data
            t = np.asarray(d["TIME"], float)
            ok = np.isfinite(t)
            m = np.ones(t.size)
            m[ok] = pl.transit_model(t[ok], inj["t0"], inj["P"], inj["k"], inj["aRs"], inj["b"], inj["u1"], inj["u2"])
            d["PDCSAP_FLUX"] = d["PDCSAP_FLUX"] * m
            h.writeto(q, overwrite=True)
        out.append((sec, q))
    return out


def vet(tic, files, inj, det, out, tmp):
    """→ dict(v3_class, strong, followup, flags, label, sec/oe/dens/size/grazing statuses, snr, tier) for one found
    injection. `det`: the detection (P used as the period hint). `out`: folder for the per-star Gaia / EB snapshots."""
    import v3_blind_run as B
    import v3_dev_rerun as DR
    import io, contextlib
    inj_files = write_injected(files, inj, tmp)
    orig = (B.fetch, B.gaia_row, DR.assemble)

    def fetch(star, data):
        return dict(lc=inj_files, tp=[])

    def gaia_row(*a, **k):
        grow, grm = orig[1](*a, **k)
        grow = dict(grow)
        grow.update({"G1 RUWE": "PASS", "G2 binary": "PASS", "G3 radius": "PASS"})
        return grow, grm

    def assemble(*a, **k):
        s = orig[2](*a, **k)
        s.update(centroid="PASS", neighbor="PASS")
        return s

    B.fetch, B.gaia_row, DR.assemble = fetch, gaia_row, assemble
    try:
        st = dict(star=f"TIC {int(tic)}", kind="sibling injection", TOI=None, disposition=None, P=float(det["P"]))
        with contextlib.redirect_stdout(io.StringIO()):
            rec = B.star_one(st, tmp, out)
    finally:
        B.fetch, B.gaia_row, DR.assemble = orig
        shutil.rmtree(tmp, ignore_errors=True)
    keep = ("v3_class", "strong", "followup", "flags", "label", "sec_status", "oe_status", "dens_status", "size_status",
            "grazing", "pix_status", "snr", "tier", "P", "depth", "why")
    return {k: (rec.get(k) if not isinstance(rec.get(k), (np.floating,)) else float(rec.get(k))) for k in keep}
