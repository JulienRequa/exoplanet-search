"""Validation of the v3 hot-Jupiter noise fix (scripts/v3_noise_fix.py) — PRE-REGISTERED RULES, committed
before any run (Julien 2026-11-30: "Commit its rules first, including the test that it doesn't hide real red
noise on simulated noise stars. Then run that test and re-measure the dev stars' tiers overnight").

    python sims/noise_fix_sim.py run [WORKERS]     → results/noise_fix_sim_2026-11-30.csv
    python sims/noise_fix_sim.py summary           → sims/noise_fix_sim_results_2026-11-30.md
    python scripts/v3_noise_fix_dev.py PREPDIR     → results/noise_fix_dev_2026-11-30/ (dev tiers, report only)

Stars: the noise-star model the tier thresholds were calibrated on (sims/rednoise_snr_sim.make, kind
"noise": white noise U(3, 5) ppt, AR(1) τ = 1 h), 2 sectors, NEW seeds 190,000,000+. The light curve is
cleaned with pipeline.clean_all at a test ephemeris drawn per star: P log-U(0.5, 10) d, t0 U(0, P), T14 = 2 h.
beta_2h is measured on the same cleaned light curve without the fix (two_tier_threshold_sim.beta2h) and with
it (v3_noise_fix.beta2h_pc); tiers by tier_of (A1).

Test A — the fix does not hide real red noise (noise stars, no phase curve):
  red-noise levels α = 0 (white), 0.091 (typical dev), 0.153 (normal-tier edge), 0.402 (strict-tier edge),
  1,000 stars each (seeds 190,000,000 + 1,000,000·level + i).
  A1. At every level, median(beta_fix / beta_old) ≥ 0.98.
  A2. Stars moved to a LESS strict tier by the fix ≤ 2% at every level.
Test B — the fix removes a phase curve (does its job):
  1,000 noise stars at α = 0.091 (seeds 191,000,000 + i) with a phase curve added before cleaning:
  P log-U(0.5, 3) d, total amplitude log-U(100, 1000) ppm split U(0, 1) between reflection
  A_r (1 − cos 2πφ)/2 and ellipsoidal −A_e cos 4πφ; beta measured at that P.
  B1. median(beta_fix(with phase curve) / beta_fix(same star, no phase curve)) ≤ 1.05.
  Reported: the same ratio without the fix; tier changes.
PASS requires A1, A2 and B1. Dev stars (report only, no gate): which change tier with the fix; whether
WASP-18, WASP-19, KELT-9 and WASP-33 leave tier 3. The baseline verdict is not changed by this run.
"""
import os, sys, io, contextlib, time, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "."); sys.path.insert(0, "scripts"); sys.path.insert(0, "sims")
import numpy as np
import pandas as pd

DATE = "2026-11-30"
OUT = f"results/noise_fix_sim_{DATE}.csv"
MD = f"sims/noise_fix_sim_results_{DATE}.md"
LEVELS = (0.0, 0.091, 0.153, 0.402)
N_A, N_B = 1000, 1000
SEED_A, SEED_B = 190_000_000, 191_000_000
T14 = 2 / 24
RANK = {"normal": 0, "strict": 1, "tier3": 2}


def one(job):
    import pipeline as pl
    from rednoise_snr_sim import make
    from two_tier_threshold_sim import beta2h, tier_of
    from v3_noise_fix import beta2h_pc
    test, alpha, seed = job
    rng = np.random.default_rng([seed, 11])
    lcs, _, _ = make(seed, "noise", 2, alpha > 0, alpha, 1.0)
    rec = dict(test=test, alpha=alpha, seed=seed)
    try:
        if test == "A":
            P = float(np.exp(rng.uniform(np.log(0.5), np.log(10))))
        else:
            P = float(np.exp(rng.uniform(np.log(0.5), np.log(3))))
        t0 = rng.uniform(0, P)
        rec.update(P=P)
        variants = [("", None)]
        if test == "B":
            A = float(np.exp(rng.uniform(np.log(100e-6), np.log(1000e-6)))); w = rng.uniform()
            rec.update(A_ppm=A * 1e6, refl_share=w)
            variants.append(("pc_", (A * w, A * (1 - w))))
        for pre, pc in variants:
            L = []
            for lc in lcs:
                lc2 = lc.copy()
                if pc:
                    ph = ((lc2.time.value - t0) / P) % 1
                    lc2.flux = lc2.flux + (pc[0] * (1 - np.cos(2 * np.pi * ph)) / 2 - pc[1] * np.cos(4 * np.pi * ph))
                L.append(lc2)
            with contextlib.redirect_stdout(io.StringIO()):
                cl = pl.clean_all(L, period=P, t0=t0, duration=T14)
            t = np.asarray(cl.time.value, float); f = np.asarray(cl.flux.value, float)
            bo, Mo = beta2h(t, f, t0, P, T14)
            bf, Mf, amp = beta2h_pc(t, f, t0, P, T14)
            rec.update({pre + "beta_old": bo, pre + "beta_fix": bf, pre + "tier_old": tier_of(bo, Mo),
                        pre + "tier_fix": tier_of(bf, Mf)})
    except Exception as e:
        rec["error"] = f"{type(e).__name__}: {e}"[:150]
    return rec


def run(workers):
    from multiprocessing import Pool
    J = [("A", a, SEED_A + 1_000_000 * li + i) for li, a in enumerate(LEVELS) for i in range(N_A)]
    J += [("B", 0.091, SEED_B + i) for i in range(N_B)]
    rows = []
    with Pool(workers) as p:
        for i, r in enumerate(p.imap_unordered(one, J, chunksize=8)):
            rows.append(r)
            if (i + 1) % 500 == 0:
                print(time.strftime("%H:%M"), f"{i + 1}/{len(J)}", flush=True)
    pd.DataFrame(rows).to_csv(OUT, index=False)
    print("saved", OUT)


def summary():
    d = pd.read_csv(OUT)
    L = [f"# Hot-Jupiter noise fix — validation, {DATE}", "", "Rules: sims/noise_fix_sim.py header (committed before running).",
         f"Stars: {len(d)}; errors {int(d.error.notna().sum()) if 'error' in d else 0}.", "", "## Test A (noise stars, no phase curve)",
         "| α | n | median beta_fix/beta_old | moved to a less strict tier | moved stricter |", "|---|---|---|---|---|"]
    ok = True
    A = d[(d.test == "A") & d.beta_old.notna() & d.beta_fix.notna()]
    for a, g in A.groupby("alpha"):
        r = (g.beta_fix / g.beta_old).median()
        less = (g.tier_fix.map(RANK) < g.tier_old.map(RANK)).mean()
        more = (g.tier_fix.map(RANK) > g.tier_old.map(RANK)).mean()
        ok &= (r >= 0.98) and (less <= 0.02)
        L.append(f"| {a} | {len(g)} | {r:.4f} {'PASS' if r >= 0.98 else 'FAIL'} | {less:.1%} {'PASS' if less <= 0.02 else 'FAIL'} | {more:.1%} |")
    B = d[(d.test == "B") & d.pc_beta_fix.notna() & d.beta_fix.notna()]
    rb = (B.pc_beta_fix / B.beta_fix).median()
    ro = (B.pc_beta_old / B.beta_old).median()
    ok &= rb <= 1.05
    L += ["", "## Test B (phase curve added, α = 0.091)",
          f"B1. median beta_fix(with phase curve)/beta_fix(without) = {rb:.3f} (≤ 1.05) → {'PASS' if rb <= 1.05 else 'FAIL'}",
          f"(reported) without the fix: median beta_old(with)/beta_old(without) = {ro:.3f}",
          "(reported) tier with phase curve, old → fixed:", "```", pd.crosstab(B.pc_tier_old, B.pc_tier_fix).to_string(), "```",
          "", f"## Overall: {'PASS' if ok else 'FAIL'} (A1, A2, B1)"]
    open(MD, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
    elif sys.argv[1] == "summary":
        summary()
