"""Phase-1b vetting of a found injection (docs/design_sibling_B3_2026-12-19.md §1 "Code"; LOCKED 2026-12-19).

The same frozen v3 calls as scripts/sibling_vet.py (that file is imported and its neutral settings are kept: no pixel
files → pixel CANNOT_RUN; centroid, neighbour depth, RUWE, G2, G3 → PASS). In addition, in this process only, every
pipeline.analyze_star call made by the frozen chain is recorded (which stage made it, its sectors and their time
ranges, t0, P, depth), and the catalogue values the density check used. Then rule B3 (scripts/sibling_class_b3.py) is
applied with the search's own detection as the reference ephemeris. No frozen file is edited.
"""
import os, sys, io, contextlib, shutil
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE, os.path.join(ROOT, "sims")]


def _edges(r):
    out = []
    for l in r.get("raw_lcs") or []:
        t = np.asarray(l.time.value, float)
        t = t[np.isfinite(t)]
        if t.size:
            out.append((float(t.min()), float(t.max())))
    return out


def _secs(r):
    return [int(l.meta.get("SECTOR") or -1) for l in (r.get("raw_lcs") or [])]


class Spy:
    """Records frozen-chain fits by stage: two (2-sector v2), det (detection), sec / dens (lc stage), oe."""

    def __init__(self):
        self.role = None
        self.fits = {}
        self.keep = {}
        self.dens_args = None
        self.lc_calls = 0
        self.full = {}

    def install(self):
        import pipeline as pl
        import v3_blind_run as B
        import allsectors_dev_rerun as A
        import gaia_v3 as G
        from sibling_class_b3 import fit_depth
        self.orig = (pl.analyze_star, B.v2_step, A.detect_one, A.lc_one, A.oe_one, A.lc_density, G.density_status,
                     B.star_one)
        o_an, o_v2, o_det, o_lc, o_oe, o_ld, o_ds, o_so = self.orig
        spy = self

        def analyze_star(*a, **k):
            r = o_an(*a, **k)
            role = spy.role
            if role == "lc":
                role = "sec" if spy.lc_calls == 0 else "dens"
                spy.lc_calls += 1
            if role:
                popt = np.array([r[n][0] for n in pl.PARAM_NAMES], float)
                spy.fits[role] = dict(t0=float(popt[0]), P=float(popt[1]), depth=fit_depth(popt), sectors=_secs(r),
                                      edges=_edges(r), popt=[float(x) for x in popt])
                if role in ("dens", "sec"):
                    spy.keep[role] = r
            return r

        def wrap(fn, role):
            def g(*a, **k):
                spy.role = role
                try:
                    return fn(*a, **k)
                finally:
                    spy.role = None
            return g

        def lc_density(*a, **k):
            spy.role = "lcdens"
            try:
                return o_ld(*a, **k)
            finally:
                spy.role = None

        def density_status(rho, err, logg, R):
            if spy.role == "lcdens":
                spy.dens_args = (float(rho), float(err), float(logg), float(R))
            return o_ds(rho, err, logg, R)

        def star_one(*a, **k):
            r = o_so(*a, **k)
            spy.full = r
            return r

        pl.analyze_star = analyze_star
        B.star_one = star_one
        B.v2_step = wrap(o_v2, "two")
        A.detect_one = wrap(o_det, "det")
        A.lc_one = wrap(o_lc, "lc")
        A.oe_one = wrap(o_oe, "oe")
        A.lc_density = lc_density
        G.density_status = density_status

    def remove(self):
        import pipeline as pl
        import v3_blind_run as B
        import allsectors_dev_rerun as A
        import gaia_v3 as G
        (pl.analyze_star, B.v2_step, A.detect_one, A.lc_one, A.oe_one, A.lc_density, G.density_status,
         B.star_one) = self.orig

    def finish_lc(self):
        """The lc stage fits secondary and density on the same sectors only once (one call): both roles share it."""
        if "sec" in self.fits and "dens" not in self.fits:
            self.fits["dens"] = self.fits["sec"]
            self.keep["dens"] = self.keep.get("sec")


def vet(tic, files, inj, det, out, tmp):
    """→ frozen v3 fields (as sibling_vet.vet) + B3 fields. det: the search detection (P, t0, D) = B3 reference."""
    import sibling_vet as SV
    import sibling_class_b3 as C3
    spy = Spy()
    spy.install()
    try:
        rec = SV.vet(tic, files, inj, det, out, tmp)
    finally:
        spy.remove()
    spy.finish_lc()
    full = dict(spy.full or {})
    full.update(rec)
    return rec | b3_fields(full, spy, dict(P=float(det["P"]), t0=float(det["t0"]), D=float(det["D"])))


def b3_fields(rec, spy, ref, widen=0.0):
    import sibling_class_b3 as C3
    guards = {}
    for role in ("two", "det", "sec", "dens", "oe"):
        f = spy.fits.get(role)
        guards[role] = C3.guard(ref, f, f["edges"], widen) if f else None
    dens_role = "dens" if spy.dens_args is not None else "two"   # v3 fell back to the 2-sector density
    strong = [s for s in str(rec.get("strong") or "").split("; ") if s]

    def stage2():
        r = spy.keep.get("dens")
        if r is None or spy.dens_args is None:
            return dict(sqrtT=None, why="no density fit kept")
        popt = np.array(spy.fits["dens"]["popt"], float)
        _, _, logg, R = spy.dens_args
        return C3.profile(r["lc"], popt, r.get("ld_prior"), C3.rho_cat_of(logg, R), rec.get("beta_2h"))
    try:
        b = C3.classify(rec.get("v3_class"), strong, guards, dens_role, stage2)
    except Exception as e:
        b = dict(b3_class="ERROR", b3_why=f"{type(e).__name__}: {e}"[:200])
    fits = {k: {x: v[x] for x in ("t0", "P", "depth", "sectors")} for k, v in spy.fits.items()}
    return dict(b3=b, b3_guards=guards, b3_fits=fits, b3_dens_role=dens_role, b3_ref=ref,
                beta_2h=rec.get("beta_2h"))
