"""Fix c (TWIN_ONE) test, decision rule fixed by Julien 2026-12-24 before running:
include c only if it changes 0 correct periods AND fixes most benefit cases that F-b misses.
Runs the real code path after a detection (corrected F-b loop → classify with F-c), c off vs on, same data.
Noise: white + red (60-cadence smoothed), 2-min cadence. A case is used only if the handed period would itself
qualify as a detection (≥ 3 eclipses, F-a halves/timing test, SNR ≥ 13.2), as the search requires."""
import sys, os, json, numpy as np
from multiprocessing import Pool
sys.path.insert(0, os.path.expanduser("~/code/exoplanet-search/scripts"))
import eb_search as E

def trap(dt, d, T, Tf):
    a = np.abs(dt); return d * np.where(a <= Tf / 2, 1, np.clip((T / 2 - a) / (T / 2 - Tf / 2), 0, 1))

def make(seed, P, ecl, nsec, sig):
    rng = np.random.default_rng(seed)
    T, F, SEC = [], [], []
    for s in range(nsec):
        t = np.arange(1500 + s * 730.0, 1500 + s * 730 + 27, 2 / 1440); t = t[(t - t[0] < 13) | (t - t[0] > 14)]
        f = 1 + rng.normal(0, sig, t.size) + np.convolve(rng.normal(0, sig * 0.4, t.size), np.ones(60) / 60, "same")
        for phi, d, Tw in ecl:
            dt = ((t - 1500.3 - phi * P) / P + 0.5) % 1 - 0.5; f -= trap(dt * P, d, Tw, 0.4 * Tw)
        T.append(t); F.append(f); SEC.append(np.full(t.size, s + 1))
    return np.concatenate(T), np.concatenate(F), np.concatenate(SEC)

def process(t, f, sec, P, t0, D, twin_one):
    E.SPLIT_SINGLE = E.FLAT_MASK = True; E.FIX_R2 = E.FB_LEE = E.FB_REPEAT = E.SCAN_CLEAR = True; E.TWIN_ONE = twin_one
    m = E.measure(t, f, sec, P, t0, D)
    hv = E.halves_eb(t, f, sec, P, t0, D)
    if not m or m["n_transits"] < 3 or not hv["ok"] or m["snr"] < E.T_NORMAL:
        return None
    d = dict(m, T=E.T_NORMAL, longest_box=False)
    fb_used = False
    for _ in range(10):
        r = E.empty_slot(t, f, d["P"], d["t0"], d["D"])
        if not r: break
        d.update(P=r[0] * d["P"], t0=r[1]); fb_used = True
    c = E.classify(t, f, sec, d, dict(R=np.nan, logg=np.nan))
    return c["P_adopt"], fb_used, c["cls"]

def case(args):
    kind, seed, Ptrue, nsec, depth, ratio = args
    sig = 1.5e-3
    D = min(0.04 + 0.025 * Ptrue ** 0.5, 0.2 * Ptrue)
    if kind == "benefit":                 # one eclipse per orbit; the search handed Ptrue/2
        ecl, Ph = [(0, depth, D)], Ptrue / 2
    elif kind == "safe_single":           # correct period, one eclipse
        ecl, Ph = [(0, depth, D)], Ptrue
    else:                                 # correct period, two unequal eclipses at phase 0.5
        ecl, Ph = [(0, depth, D), (0.5, depth * ratio, D)], Ptrue
    t, f, sec = make(seed, Ptrue, ecl, nsec, sig)
    out = {}
    for mode in (False, True):
        r = process(t, f, sec, Ph, 1500.3, D * 0.9, mode)
        out[mode] = None if r is None else (bool(abs(r[0] / Ptrue - 1) < 1e-3), r[1], r[2])
    return kind, nsec, Ptrue, depth, out

if __name__ == "__main__":
    cases, s = [], 0
    for nsec in (1, 2):
        for Ptrue in (1.2, 2.5, 4.0, 6.0, 9.0, 12.0):
            for depth in (0.004, 0.01, 0.03):
                for rep in range(4):
                    s += 1; cases.append(("benefit", s, Ptrue, nsec, depth, None))
    for nsec in (1, 2):
        for Ptrue in (0.6, 1.2, 2.5, 4.0, 6.0, 9.0, 12.0):
            for depth in (0.003, 0.01, 0.03):
                for rep in range(5):
                    s += 1; cases.append(("safe_single", s, Ptrue, nsec, depth, None))
                for ratio in (0.2, 0.5, 0.8):
                    for rep in range(2):
                        s += 1; cases.append(("safe_two", s, Ptrue, nsec, depth, ratio))
    with Pool(4) as p:
        res = p.map(case, cases, chunksize=4)
    summ = {}
    for kind, nsec, P, d, out in res:
        if out[False] is None:
            summ.setdefault(kind, {}).setdefault("not a detection at the handed period", 0)
            summ[kind]["not a detection at the handed period"] += 1; continue
        k = summ.setdefault(kind, dict(used=0, right_off=0, right_on=0, broken_by_c=0, fixed_by_c=0,
                                        fb_missed=0, fb_missed_fixed_by_c=0))
        k["used"] += 1
        ro, fbo, _ = out[False]; rn, _, _ = out[True]
        k["right_off"] += ro; k["right_on"] += rn
        k["broken_by_c"] += (ro and not rn); k["fixed_by_c"] += (rn and not ro)
        if kind == "benefit" and not ro:
            k["fb_missed"] += 1; k["fb_missed_fixed_by_c"] += rn
    print(json.dumps(summ, indent=1))
    safe = [summ.get(k, {}) for k in ("safe_single", "safe_two")]
    nsafe = sum(x.get("used", 0) for x in safe); broken = sum(x.get("broken_by_c", 0) for x in safe)
    b = summ.get("benefit", {}); miss, fixed = b.get("fb_missed", 0), b.get("fb_missed_fixed_by_c", 0)
    include = broken == 0 and miss > 0 and fixed > miss / 2
    print(f"safety cases used {nsafe}, correct periods changed by c: {broken}; benefit cases F-b missed {miss}, "
          f"fixed by c {fixed} → decision: {'INCLUDE c' if include else 'LEAVE c OFF (future fix)'}")
