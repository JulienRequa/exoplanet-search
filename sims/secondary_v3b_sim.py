"""v3 design (b), VERSION 2: secondary-eclipse check robust to stellar variability — VALIDATION SIM.
DEVELOPMENT ONLY. Rules below are committed before any version-2 result (Julien 2026-11-28: "write
version-2 rules for (b) and (a), committed before any re-run, tested on new simulated stars (new
seeds)"). Version 1 (sims/secondary_v3_sim.py) failed rules 2 and 4 and is not adopted.

    python sims/secondary_v3b_sim.py run [WORKERS]   → results/secondary_v3b_sim_2026-11-28.csv
    python sims/secondary_v3b_sim.py summary         → sims/secondary_v3b_sim_results_2026-11-28.md
    python scripts/v3_dev_checks.py secondary2 PREPDIR   (dev check, rule 5)

=== WHY VERSION 2 (logged plainly) ===
- v1 rule 2 was UNREACHABLE as written: it asked for ≥ 90% catches of EBs whose secondary is ≥ 2 ×
  the planet limit at ≥ 5σ (white noise), but v1 FAILs only when depth − 3σ > limit. At depth = 2 ×
  limit that needs depth ≥ 6σ even with no noise in the measurement, so a 5σ eclipse can never be
  caught. The target, not just the method, was wrong.
- v1 could not run on short orbits (fake windows had to stay 4·T14 from the transit and phase 0.5).
- v1's window mean read ~10% under the full eclipse depth (ingress/egress inside the window).

=== PRE-REGISTERED RULES (version 2) ===
Method under test: scripts/v3_lc_checks.secondary_v3b (as committed with this file). Summary:
  per event at phase 0.5, joint least-squares fit over |dt| ≤ W of a linear baseline + s × the
  uniform-disc eclipse shape (from k, a/Rs, b); W = 3·T14, or 2·T14 (report-card window) when
  T14 > P/20 ("short orbit", ≈ P < 2 d for a Sun-like star). Points within 0.75·T14 of a transit are
  dropped from the fit. Event used if ≥ 50% of its in-eclipse cadences and ≥ 30% of each flank.
  Depth = mean of s weighted by in-eclipse points. σ = 1.4826·MAD of the same depth at 200 fake
  phases ≥ 1.25·T14 from the transit and from phase 0.5 (points within 0.75·T14 of either dropped;
  seed 0); on short orbits, σ = max(that, event-to-event scatter of s / √N_eff) when ≥ 8 events.
  FAIL if depth − 3.09σ > planet_limit(k, a/Rs, Teff) (D3 as corrected 2026-11-28: 0.1% one-sided).
  CANNOT_RUN if no usable secondary window or < 50 fake windows.
Reference: v2 pipeline.secondary_eclipse on the same cleaned light curves.

Stars (NEW seeds 130,000,000 + i; planets i < 1,000,000, EBs + 1,000,000): exactly the v1 star model
  (sims/secondary_v3_sim.py `make`: 2 sectors, white noise log-uniform 0.5–5 ppt, AR(1) red noise
  τ 1 h with α from dev beta_2h, half spotted with evolving spots P_rot 0.5–20 d, phase curves, 30%
  eccentric EBs). 5,000 planets (v1: 2,000 — needed to measure a 0.1% rate), 2,000 EBs.
Processing: as v1 (pipeline.clean_all with the true P, t0, T14; checks with the true parameters).
True noise σ_true (rule 2): the exact standard error of the method's depth estimate for the injected
  white + AR(1) noise (generalised least-squares variance of s for each used event's own window,
  combined with the same weights). Spots are NOT in σ_true.

Pass/fail (PASS requires 1, 2, 3 and 5):
  1. False failures (D3: 0.1% per check, measured in simulation). Planets FAIL ≤ 0.2% overall
     (≤ 10 of 5,000: a method at exactly 0.1% passes this 98.6% of the time, one at 0.3% passes 12%),
     and ≤ 0.5% in each subgroup: quiet; spotted; P_rot 0.5–2, 2–5, 5–10, 10–20 d; phase-curve
     amplitude 200–500 ppm; short orbit (T14 > P/20).
  2. Catches, target from physics. Quiet stars, circular EBs with secondary ≥ 2 × planet limit and
     ≥ 10 σ_true: caught ≥ 90%.
     Why 10σ: FAIL needs d̂ − 3.09σ̂ > limit ≤ d/2. Development runs on old seeds show σ̂ within
     0.8–1.2 σ_true; at σ̂ = 1.2σ_true this is d̂ > d/2 + 3.71σ_true, and with d̂ ~ N(d, σ_true)
     a ≥ 90% catch needs d/2 ≥ (3.71 + 1.28)σ_true, i.e. d ≥ 10σ_true.
     Spotted stars: same cut, reported by P_rot bin, not a gate (spot residuals are not in σ_true,
     so the 90% derivation does not apply to them).
  3. Runs: CANNOT_RUN ≤ 5% of all simulated stars, and ≤ 5% of short-orbit stars.
  4. Eccentric EBs: catch rate reported, not a gate (as v1).
  5. Dev set (scripts/v3_dev_checks.py secondary2, same commit): no dev known planet newly FAILed
     (vs its v2 secondary status), and WASP-18 b, KELT-9 b, WASP-33 b PASS (not CANNOT_RUN).
     Planets lost / FPs caught at the verdict level vs v2 and the 8 blind_v2 planet losses (counts,
     no names) reported. Period-mismatch rows excluded, as in dev_set.summary.
Also reported: v2 rates on the same stars; the 2σ-margin variant (not a gate).
FAIL of a rule → not adopted as is; any change is a new committed version on new seeds.
"""
import os, sys, io, contextlib, time, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "."); sys.path.insert(0, "scripts"); sys.path.insert(0, "sims")
import numpy as np
import pandas as pd
from multiprocessing import Pool
import secondary_v3_sim as V1

V1.SEED0 = 130_000_000          # NEW seeds; the v1 star model `make` is reused unchanged
OUT = "results/secondary_v3b_sim_2026-11-28.csv"
MD = "sims/secondary_v3b_sim_results_2026-11-28.md"
N_PL, N_EB = 5000, 2000


def run_one(job):
    import pipeline as pl
    from v3_lc_checks import secondary_v3b, t14_of, SHORT_FRAC
    i, kind, devb = job
    rec, lcs, popt = V1.make(i, kind, devb)
    t1 = time.time()
    try:
        T14 = t14_of(popt)
        rec["short_orbit"] = bool(T14 > SHORT_FRAC * popt[1])
        with contextlib.redirect_stdout(io.StringIO()):
            cl = pl.clean_all(lcs, period=popt[1], t0=popt[0], duration=T14)
            d2, e2, s2, r2 = pl.secondary_eclipse(cl, popt)
        rec.update(v2_status="FAIL" if (s2 > 3 and r2 > 0.1) else "PASS")
        t = np.asarray(cl.time.value, float); f = np.asarray(cl.flux.value, float)
        nz = (rec["sigma_w"], rec["alpha"] * rec["sigma_w"], 1 / 24)
        v = secondary_v3b(t, f, popt, rec["teff"], noise=nz)
        rec.update({"v3_" + k: x for k, x in v.items()})
        rec["v3_fail_2sigma"] = bool((v["depth_ppm"] - 2 * v["sigma_ppm"]) > v["limit_ppm"]) if np.isfinite(v["z"]) else False
    except Exception as e:
        rec.update(error=f"{type(e).__name__}: {e}"[:150])
    rec["runtime_s"] = time.time() - t1
    return rec


def run(workers):
    devb = pd.read_csv(V1.DEVTAB).beta_2h.dropna().values
    jobs = [(i, "planet", devb) for i in range(N_PL)] + [(i, "eb", devb) for i in range(N_EB)]
    rows = []
    with Pool(workers) as p:
        for n, r in enumerate(p.imap_unordered(run_one, jobs, chunksize=4)):
            rows.append(r)
            if (n + 1) % 500 == 0:
                print(f"{n + 1}/{len(jobs)}", flush=True)
                pd.DataFrame(rows).to_csv(OUT, index=False)
    pd.DataFrame(rows).to_csv(OUT, index=False)
    print("saved", OUT)


def summary():
    rate = V1.rate
    d = pd.read_csv(OUT)
    err = d["error"].notna() if "error" in d else pd.Series(False, index=d.index)
    L = ["# (b) Secondary-eclipse check v3, VERSION 2 — validation simulation, 2026-11-28", "",
         "Rules: sims/secondary_v3b_sim.py header (committed before running). Dev-only simulation, new seeds.",
         f"Stars: {len(d)} ({int(err.sum())} errors).", ""]
    d = d[~err]
    pl_, eb = d[d.kind == "planet"], d[d.kind == "eb"]
    F = lambda g, m="v3": g[m + "_status"] == "FAIL"
    groups = [("quiet", pl_[~pl_.spotted]), ("spotted", pl_[pl_.spotted])]
    for lo, hi in ((0.5, 2), (2, 5), (5, 10), (10, 20)):
        groups.append((f"spotted, P_rot {lo}–{hi} d", pl_[pl_.spotted & (pl_.prot >= lo) & (pl_.prot < hi)]))
    groups += [("phase curve 200–500 ppm", pl_[(pl_.phase_curve_ppm >= 200) & (pl_.phase_curve_ppm <= 500)]),
               ("short orbit (T14 > P/20)", pl_[pl_.short_orbit])]
    r1 = F(pl_).mean() <= 0.002
    L += ["## Rule 1: planets falsely failed (≤ 0.2% overall, ≤ 0.5% per subgroup)", "| group | v3 v2-rules | v2 pipeline |", "|---|---|---|",
          f"| all planets | {rate(F(pl_))} | {rate(F(pl_, 'v2'))} |"]
    for lab, g in groups:
        ok = len(g) == 0 or F(g).mean() <= 0.005
        r1 = r1 and ok
        L.append(f"| {lab} | {rate(F(g))}{'' if ok else ' ✗'} | {rate(F(g, 'v2'))} |")
    L += [f"| (reported) 2σ-margin variant | {rate(pl_.v3_fail_2sigma.astype(bool))} | |",
          f"Rule 1: {'PASS' if r1 else 'FAIL'}", ""]
    circ = eb[eb.ecc == 0]
    strong = circ[(circ.dsec_ppm >= 2 * circ.limit_ppm) & (circ.dsec_ppm >= 10 * circ.v3_sigma_true_ppm)]
    q = strong[~strong.spotted]
    r2 = len(q) > 0 and F(q).mean() >= 0.90
    L += ["## Rule 2: circular EBs, secondary ≥ 2 × planet limit and ≥ 10 σ_true", "| | v3 v2-rules | v2 pipeline |", "|---|---|---|",
          f"| quiet (gate ≥ 90%) | {rate(F(q))} | {rate(F(q, 'v2'))} |",
          f"| spotted (reported) | {rate(F(strong[strong.spotted]))} | {rate(F(strong[strong.spotted], 'v2'))} |"]
    for lo, hi in ((0.5, 2), (2, 5), (5, 10), (10, 20)):
        s = strong[strong.spotted & (strong.prot >= lo) & (strong.prot < hi)]
        L.append(f"| spotted, P_rot {lo}–{hi} d | {rate(F(s))} | {rate(F(s, 'v2'))} |")
    L += [f"Rule 2: {'PASS' if r2 else 'FAIL'}", ""]
    cr = d.v3_status == "CANNOT_RUN"
    crs = cr[d.short_orbit]
    r3 = cr.mean() <= 0.05 and (len(crs) == 0 or crs.mean() <= 0.05)
    L += ["## Rule 3: CANNOT_RUN ≤ 5% (all) and ≤ 5% (short orbits)",
          f"all {rate(cr)}; short orbits {rate(crs)} → {'PASS' if r3 else 'FAIL'}", ""]
    ecc = eb[eb.ecc > 0]
    es = ecc[(ecc.dsec_ppm >= 2 * ecc.limit_ppm) & (ecc.dsec_ppm >= 10 * ecc.v3_sigma_true_ppm)]
    ratio = (d.v3_sigma_ppm / d.v3_sigma_true_ppm)[~d.spotted & d.v3_sigma_true_ppm.gt(0)]
    L += ["## Rule 4 (reported): eccentric EBs, same strength cut",
          f"v3 {rate(F(es))}; v2 {rate(F(es, 'v2'))}. All EBs (any strength): v3 {rate(F(eb))}; v2 {rate(F(eb, 'v2'))}.", "",
          f"Quiet stars, measured σ / σ_true: median {ratio.median():.2f}, 5–95% {ratio.quantile(.05):.2f}–{ratio.quantile(.95):.2f}.",
          f"Runtime per star (v2 + v3, after cleaning): median {d.runtime_s.median():.1f} s.", "",
          f"## Simulation rules 1–3: {'PASS' if (r1 and r2 and r3) else 'FAIL'} (rule 5 = dev check, separate file)"]
    open(MD, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(int(sys.argv[2]) if len(sys.argv) > 2 else 6)
    else:
        summary()
