"""v3 design (a), VERSION 3 (FINAL ATTEMPT): odd/even depth test — VALIDATION SIMULATION.
DEVELOPMENT ONLY. Committed before any version-3 result (Julien 2026-11-29: "Make one final version 3
aimed only at the rare large outliers. Before running anything, commit: the fix, the reason for it,
the same 5 rules with the same limits (no loosening), new simulation seeds, and this line").

    if v3 fails any rule, v3 freezes with v2's odd/even check and there are no further attempts.

    python sims/oddeven_v3c_sim.py run [WORKERS]   → results/oddeven_v3c_sim_2026-11-29.csv
    python sims/oddeven_v3c_sim.py summary         → sims/oddeven_v3c_sim_results_2026-11-29.md
    python scripts/v3_dev_checks.py oddeven3 PREPDIR   (dev check, rule 5)

=== THE FIX (the only change from version 2) ===
Method: scripts/v3_lc_checks.oddeven_v3c = oddeven_v3b (version 2, unchanged) with the FAIL cut
|z| ≥ Z_A3 = 4.47 instead of 3.29.

=== WHY ===
Version 2 failed rule 1 (6fd1c70): 25/5,000 planets falsely failed (0.5%; limit 0.2%). Its error bars
are right for typical stars (1.4826·MAD(z) = 0.98 on quiet planets), but the z distribution has
heavier tails than a Gaussian, so the Gaussian cut 3.29 gives ~0.5% instead of 0.1%. Checked on the
version-2 stars (old seeds, now development data), before writing this:
  - not single bad transits: the largest one-event influence on D is the same for the failed planets
    as for passing ones;
  - not only an under-estimated σ: even a perfect noise floor (σ ≥ σ_true) leaves 0.26%, because the
    spotted stars' tails are real;
  - a Student-t cut from the number of independent fake windows removed the false failures but also
    most catches (EBs 67% → 5–35%); rejected.
D3 defines the strong-failure level as a 0.1% false-failure rate measured in simulation, not as a
Gaussian 3.29. So the cut is set from the measured tail: the 99.9th percentile of |z| over the 5,000
version-2 planets is 4.04 (bootstrap 95% range 3.68–4.47); the 95% upper bound, 4.47, is used so the
0.1% target holds despite the calibration sample's own noise. This only affects the rare large |z|.

=== PRE-REGISTERED RULES: the same 5 as version 2, same limits (sims/oddeven_v3b_sim.py header) ===
  1. Planets FAIL ≤ 0.2% overall, and ≤ 0.5% in each subgroup: quiet; spotted; resonance; P_rot
     0.5–2, 2–5, 5–10, 10–20 d (spotted + resonance); short orbit (T14 > P/20).
  2. Quiet stars, EBs with Δ ≥ 6 σ_true: caught ≥ 90%.
  3. Spotted stars (spotted + resonance): EBs with Δ ≥ 20% caught ≥ 50%.
  4. CANNOT_RUN ≤ 5% of all simulated stars, and ≤ 5% of short-orbit stars.
  5. Dev set (scripts/v3_dev_checks.py oddeven3): no dev known planet newly FAILed vs its v2
     odd/even status; verdict-level counts vs v2 and with (b) version 2, and the 8 blind_v2 planet
     losses (counts, no names) reported.
PASS requires 1–5.

Stars: NEW seeds 160,000,000 + i (planets i < 1,000,000; EBs + 1,000,000); the same star model as
versions 1 and 2 (sims/oddeven_v3_sim.py `make`), 5,000 planets and 2,000 EBs.
"""
import os, sys, io, contextlib, time
sys.path.insert(0, "."); sys.path.insert(0, "scripts"); sys.path.insert(0, "sims")
import numpy as np
import pandas as pd
import oddeven_v3b_sim as B
import oddeven_v3_sim as V1

V1.SEED0 = 160_000_000          # NEW seeds (version 1: 120M, version 2: 140M; (b): 110M, 130M; pixel: 150M)
B.OUT = "results/oddeven_v3c_sim_2026-11-29.csv"
B.MD = "sims/oddeven_v3c_sim_results_2026-11-29.md"


def run_one(job):
    import pipeline as pl
    from v3_lc_checks import oddeven_v3c, t14_of, SHORT_FRAC, preclean, reclean
    i, kind, devb = job
    rec, lcs, popt = V1.make(i, kind, devb)
    t1 = time.time()
    try:
        T14 = t14_of(popt)
        rec["short_orbit"] = bool(T14 > SHORT_FRAC * popt[1])
        with contextlib.redirect_stdout(io.StringIO()):
            cl = pl.clean_all(lcs, period=popt[1], t0=popt[0], duration=T14)
            _, _, s2 = pl.odd_even(cl, popt)
        rec.update(v2_sigma=s2, v2_status="CANNOT_RUN" if s2 is None else ("FAIL" if s2 >= 3 else "PASS"))
        raw = [(np.asarray(l.time.value), np.asarray(l.flux.value), np.asarray(l.flux_err.value), l.meta["SECTOR"])
               for l in lcs]
        tt, ff, _ = reclean([preclean(*r[:3]) for r in raw], [r[3] for r in raw], popt[1], popt[0], T14)
        rec["clean_match"] = bool(np.array_equal(tt, cl.time.value) and np.array_equal(ff, cl.flux.value))
        nz = (rec["sigma_w"], rec["alpha"] * rec["sigma_w"], 1 / 24)
        r = oddeven_v3c(raw, (popt[1], popt[0], T14), popt, noise=nz)
        rec.update({"v3_" + k: v for k, v in r.items()})
    except Exception as e:
        rec.update(error=f"{type(e).__name__}: {e}"[:150])
    rec["runtime_s"] = time.time() - t1
    return rec


B.run_one = run_one


def summary():
    B.summary()
    s = open(B.MD).read()
    s = (s.replace("VERSION 2 — validation simulation, 2026-11-28", "VERSION 3 (final) — validation simulation, 2026-11-29")
          .replace("sims/oddeven_v3b_sim.py header", "sims/oddeven_v3c_sim.py header (same rules as version 2)")
          .replace("v3 v2-rules", "v3 version 3"))
    s += ("\nCut |z| ≥ 4.47 (Z_A3). If any rule fails, v3 freezes with v2's odd/even check and there are no "
          "further attempts.\n")
    open(B.MD, "w").write(s)
    print(s)


if __name__ == "__main__":
    if sys.argv[1] == "run":
        B.run(int(sys.argv[2]) if len(sys.argv) > 2 else 5)
    elif sys.argv[1] == "summary":
        summary()
