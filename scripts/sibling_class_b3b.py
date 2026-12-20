"""Rule B3b for the sibling search (docs/design_sibling_B3b_2026-12-20.md §1 and §7; LOCKED 2026-12-20, lock
docs/sibling_injection_test_1c.lock). Applied after frozen v3 has given its class; edits no frozen file and never
makes a signal a planet candidate.

Stage 1 (self-consistency guard): each vetting fit is timed block by block (its own sectors) with its own model; it
has lost the signal if its depth ≤ 0, or if the block shifts spread by more than T14 (self-smear) AND a single
ephemeris is rejected at 3σ (χ² with n_b − 1 degrees of freedom). No outside reference. Lost fits' strong failures
are set aside (fit map and the rest of stage 1 as B3: sibling_class_b3.stage1).
Stage 2 (density profile): unchanged from B3 (sibling_class_b3.profile), when the 16-sector fit passed this guard.
"""
import numpy as np
import sibling_class_b3 as C3

LFP, FU = C3.LFP, C3.FU
DET_MIN = 9.0                          # a block is measured if its best Δχ²/β² ≥ 9 (3σ on its own)
P_3SIG = 0.00135                       # one-sided 3σ


def _wrap(d, P):
    return (d + 0.5 * P) % P - 0.5 * P


def _circ_range(s, P):
    ang = np.sort((np.asarray(s, float) / P) % 1.0)
    if ang.size < 2:
        return 0.0
    gaps = np.diff(np.r_[ang, ang[0] + 1.0])
    return float((1.0 - gaps.max()) * P)


class _Timer:
    """Times one fit's model in a set of points (phase-folded on the fit's own ephemeris)."""

    def __init__(self, popt, T14):
        import pipeline as pl
        self.P, self.t0, self.T14 = float(popt[1]), float(popt[0]), float(T14)
        self.hw = self.T14                                  # half-window: points within T14 of the centre
        x = np.linspace(-self.hw, self.hw, 4001)
        self.tx = x
        self.ty = pl.transit_model(self.t0 + x, *popt) - 1.0   # template (≤ 0 in transit, 0 outside)

    def dchi2(self, ph, y, w, s):
        """Δχ² = χ²(flat) − χ²(model shifted by s), points with phase ph (sorted), y = f − 1, w = 1/σ²."""
        P = self.P
        c = _wrap(s, P)
        tot = 0.0
        for cc in (c - P, c, c + P):                      # windows that wrap around ±P/2
            lo, hi = np.searchsorted(ph, [cc - self.hw, cc + self.hw])
            if hi <= lo:
                continue
            m = np.interp(ph[lo:hi] - cc, self.tx, self.ty, left=0.0, right=0.0)
            yy = y[lo:hi]
            tot += float(np.sum(w * (yy ** 2 - (yy - m) ** 2)))
        return tot

    def scan(self, t, f, sigma):
        """→ (best shift, best Δχ², Δχ² at shift 0) for points t, f."""
        ph = _wrap(np.asarray(t, float) - self.t0, self.P)
        o = np.argsort(ph)
        ph, y = ph[o], np.asarray(f, float)[o] - 1.0
        w = 1.0 / sigma ** 2
        step = self.T14 / 5.0
        grid = np.arange(-0.5 * self.P, 0.5 * self.P, step)
        v = np.array([self.dchi2(ph, y, w, s) for s in grid])
        j = int(np.argmax(v))
        fine = grid[j] + np.arange(-self.T14 / 5.0, self.T14 / 5.0 + 1e-12, self.T14 / 50.0)
        vf = np.array([self.dchi2(ph, y, w, s) for s in fine])
        k = int(np.argmax(vf))
        best_s, best_v = (float(fine[k]), float(vf[k])) if vf[k] >= v[j] else (float(grid[j]), float(v[j]))
        v0 = self.dchi2(ph, y, w, 0.0)
        if v0 >= best_v:                                  # shift 0 is always a candidate
            best_s, best_v = 0.0, v0
        return _wrap(best_s, self.P), best_v, v0


def _half_covered(t, t0, P, T14):
    if t.size < 3:
        return False
    cad = float(np.median(np.diff(np.sort(t))))
    if not np.isfinite(cad) or cad <= 0:
        return False
    need = 0.5 * T14 / cad
    n0, n1 = int(np.ceil((t.min() - t0) / P)), int(np.floor((t.max() - t0) / P))
    ts = np.sort(t)
    for n in range(n0, n1 + 1):
        c = t0 + n * P
        lo, hi = np.searchsorted(ts, [c - T14 / 2, c + T14 / 2])
        if hi - lo >= need:
            return True
    return False


def self_guard(t, f, edges, popt, beta):
    """§1 stage 1 for one fit. t, f: its cleaned light curve; edges: [(start, end)] of its sectors; popt: its best fit;
    beta: v3's beta_2h (1 if missing). → dict(passed True/False/None, ...)."""
    from v3_lc_checks import t14_of
    popt = np.asarray(popt, float)
    depth = C3.fit_depth(popt)
    if not depth > 0:
        return dict(passed=False, why="no transit in the model", depth=depth)
    t = np.asarray(t, float)
    f = np.asarray(f, float)
    ok = np.isfinite(t) & np.isfinite(f)
    t, f = t[ok], f[ok]
    T14 = float(t14_of(popt))
    if not (np.isfinite(T14) and T14 > 0):
        return dict(passed=None, why="no duration")
    import pipeline as pl
    m = pl.transit_model(t, *popt)
    oot = m >= 1.0
    sigma = float(np.std((f - m)[oot])) if oot.sum() > 10 else float(np.std(f - m))
    if not (np.isfinite(sigma) and sigma > 0):
        return dict(passed=None, why="no scatter")
    b2 = float(beta) ** 2 if (beta is not None and np.isfinite(beta) and beta > 0) else 1.0
    P, t0 = float(popt[1]), float(popt[0])
    blocks = []
    for a, b in sorted(edges):
        sel = (t >= a) & (t <= b)
        if sel.sum() and _half_covered(t[sel], t0, P, T14):
            blocks.append(sel)
    tm = _Timer(popt, T14)

    def timed(sel):
        s, v, v0 = tm.scan(t[sel], f[sel], sigma)
        return dict(sel=sel, s=s, v=v / b2, v0=v0 / b2)

    meas, cur = [], None
    for sel in blocks:
        cur = sel if cur is None else (cur | sel)
        r = timed(cur)
        if r["v"] >= DET_MIN:
            meas.append(r)
            cur = None
    if cur is not None and meas:                          # leftover unmeasured: joined to the previous block
        meas[-1] = timed(meas[-1]["sel"] | cur)
    nb = len(meas)
    out = dict(n_blocks=len(blocks), n_measured=nb, tau=T14, beta=float(np.sqrt(b2)))
    if nb < 2:
        return out | dict(passed=None, why="fewer than 2 measured blocks")
    from scipy.stats import chi2
    shifts = [r["s"] for r in meas]
    smear = _circ_range(shifts, P)
    d1p = float(sum(r["v"] - r["v0"] for r in meas))
    thr = float(chi2.isf(P_3SIG, max(nb - 1, 1)))
    lost = smear > T14 and d1p > thr
    return out | dict(passed=not lost, smear=smear, d1p=d1p, d1p_thr=thr,
                      shifts=[float(x) for x in shifts])


def classify(frozen_cls, strong, guards, dens_role, stage2_fn):
    """Full B3b: stage 1 with the self-consistency guards, stage 2 as B3 (same functions)."""
    return C3.classify(frozen_cls, strong, guards, dens_role, stage2_fn)
