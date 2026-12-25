import sys, numpy as np, collections as C
from multiprocessing import Pool
sys.path.insert(0, "/Users/julienrequa/code/exoplanet-search/results/eb_r3_build_2026-12-24")
from period_cleanup_sim_lc import lc, depth_for
import period_cleanup_proto as R, eb_search as E
E.FIX_R2 = E.SCAN_CLEAR = True
def case(a):
    grp, sub, Ptrue, ecl_spec, Prep, seed = a
    rng = np.random.default_rng(seed)
    T = ecl_spec[0][2]; d0 = ecl_spec[0][1]
    t, f, sec = lc(rng, Ptrue, ecl_spec)
    o = R.cleanup(t, f, sec, Prep, 1500.3, T, d0)
    Pf = R.refine_fine(t, f, sec, o["P"], o["t0"], T)
    return grp, sub, Ptrue, Prep, o["P"], Pf, o["rule"]
jobs = []; s = 0
for P, D in ((0.3, 0.03), (0.5, 0.05), (1.5, 0.08), (3, 0.1), (8, 0.15)):
    for snr in (13, 20, 40):
        for _ in range(25):
            s += 1; jobs.append(("S1 single eclipse, correct P", f"P{P} snr{snr}", P, [(0, depth_for(snr, P, D), D)], P, s))
for P, D in ((1.2, 0.06), (3.3, 0.12), (7.1, 0.18)):
    for name, phi in (("circular", 0.5), ("ecc 0.35", 0.35), ("ecc 0.62", 0.62)):
        for snr in (20, 40):
            for _ in range(8):
                s += 1; d = depth_for(snr, P, D)
                jobs.append(("S2 EB-2 ratio 0.5, correct P", f"{name} P{P}", P, [(0, d, D), (phi, 0.5 * d, D)], P, s))
for P, D in ((2.4, 0.1), (6.6, 0.15)):
    for r in (0.9, 0.8, 0.6):
        for _ in range(10):
            s += 1; d = depth_for(40, P, D)
            jobs.append(("S3 twin-like, correct P (c)", f"ratio {r}", P, [(0, d, D), (0.5, r * d, D)], P, s))
for P, D in ((0.5, 0.05), (1.5, 0.08), (3, 0.1), (8, 0.15)):
    for snr in (20, 40):
        for m in (2, 3, 0.5, 1 / 3):
            if P * m > 2 * E.PMAX or P * m < E.PMIN: continue
            for _ in range(10):
                s += 1; jobs.append((f"B wrong P ×{round(m,3)}", f"P{P}", P, [(0, depth_for(snr, P, D), D)], P * m, s))
for P, D in ((1.2, 0.06), (3.3, 0.12)):
    for _ in range(10):
        s += 1; d = depth_for(40, P, D); jobs.append(("B EB-2 ecc reported ×2", f"P{P}", P, [(0, d, D), (0.35, 0.5 * d, D)], 2 * P, s))
if __name__ == "__main__":
    with Pool(6) as p:
        out = p.map(case, jobs, chunksize=4)
    by = C.defaultdict(lambda: [0, 0, 0, 0.0]); sub = C.defaultdict(lambda: [0, 0])
    for grp, sb, Pt, Pr, Po, Pf, rule in out:
        okh = abs(Po / Pt - 1) < 0.005; okf = abs(Pf / Pt - 1) < 0.005
        b = by[grp]; b[0] += 1; b[1] += okh; b[2] += okf; b[3] = max(b[3], abs(Pf / Po - 1))
        if grp.startswith("S3"): sub[sb][0] += 1; sub[sb][1] += okh
    for g, (n, okh, okf, dmax) in sorted(by.items()):
        print(f"{g:34s} n={n:4d}  true P after clean-up {okh:4d}  after fine refine {okf:4d}  largest refine shift {100*dmax:.3f} %")
    for k, (n, ok) in sorted(sub.items()): print("   S3", k, f"kept {ok}/{n}")
