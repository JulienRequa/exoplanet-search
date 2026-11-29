"""v3 design (a), VERSION 2: odd/even depth test for variable stars — VALIDATION SIMULATION.
DEVELOPMENT ONLY. Rules below are committed before any version-2 result (Julien 2026-11-28: "write
version-2 rules for (b) and (a), committed before any re-run, tested on new simulated stars (new
seeds) … (a): fix the error bars by cleaning the fake test positions the same way as the real
transits"). Version 1 (sims/oddeven_v3_sim.py) failed rules 1 and 2 and is not adopted.

    python sims/oddeven_v3b_sim.py run [WORKERS]   → results/oddeven_v3b_sim_2026-11-28.csv
    python sims/oddeven_v3b_sim.py summary         → sims/oddeven_v3b_sim_results_2026-11-28.md
    python scripts/v3_dev_checks.py oddeven2 PREPDIR   (dev check, rule 5)

=== WHY VERSION 2 ===
- v1's error bar was ~1.5× too small on planets: the v2 cleaning masks the real transits while
  flattening but not the fake test positions, so the fake positions were smoothed and looked quieter.
- v1 could not run on short orbits (fake events had to stay 4·T14 from the transit and phase 0.5).
- v1 rule 2 compared with the v2 pipeline's catch rate, which is inflated by v2's own 5% false-fail
  rate; version 2 uses a physics target instead (v2 rate still reported).

=== PRE-REGISTERED RULES (version 2) ===
Method under test: scripts/v3_lc_checks.oddeven_v3b (as committed with this file). Summary:
  input = the UNCLEANED light curve per sector and the v2 cleaning ephemeris/duration. The real
  transits are measured on the v2-cleaned light curve (reproduced exactly: same steps as
  pipeline.clean / clean_all). Each of 200 fake event sets (phases ≥ 1.25·T14 from the transit;
  seed 0) is measured on a light curve re-cleaned with the real transits AND the fake events masked
  (±0.75 × cleaning duration, as v2 masks transits). Per fully covered event (≥ 80% in-transit
  cadences, each flank ≥ 30%): joint fit over |dt| ≤ W of a polynomial baseline (order 1, or 2 if
  χ² improves by > 10) minus s × the global-fit transit dip, s = event depth / global depth;
  W = 3·T14, or 2·T14 when T14 > P/20 (short orbit, report-card window). Points within 0.75·T14 of a
  real transit dropped from fake fits. D = within-sector odd − even mean of s, combined over sectors
  by number of events. σ = 1.4826·MAD(null); on short orbits σ = max(that, event-scatter error of D)
  when ≥ 8 events. z = (D − median(null)) / σ. FAIL if |z| ≥ 3.29 (D3: 0.1% two-sided).
  CANNOT_RUN if no sector has both parities or < 50 null values. Variability flag as v1 (reported).
Reference: v2 pipeline.odd_even on the same v2-cleaned light curves.

Stars (NEW seeds 140,000,000 + i; planets i < 1,000,000, EBs + 1,000,000): exactly the v1 star model
  (sims/oddeven_v3_sim.py `make`: 2 sectors, white log-uniform 0.5–5 ppt, AR(1) τ 1 h, three equal
  groups quiet / spotted (P_rot 0.5–20 d) / resonance (P_rot ≈ 2P); EBs at 2P with odd events
  shallower by Δ U(5%, 30%)). 5,000 planets (v1: 2,000 — needed to measure a 0.1% rate), 2,000 EBs.
True noise σ_true (rule 2): exact standard error of D for the injected white + AR(1) noise
  (generalised least-squares variance of s for each used event's own window and baseline, combined
  as D is). Spots are NOT in σ_true. True |D| = Δ.

Pass/fail (PASS requires 1, 2, 3, 4 and 5):
  1. False failures (D3: 0.1% per check, measured in simulation). Planets FAIL ≤ 0.2% overall
     (≤ 10 of 5,000: a method at exactly 0.1% passes 98.6% of the time, one at 0.3% passes 12%),
     and ≤ 0.5% in each subgroup: quiet; spotted; resonance; P_rot 0.5–2, 2–5, 5–10, 10–20 d (spotted
     + resonance); short orbit (T14 > P/20).
  2. Catches, target from physics. Quiet stars, EBs with Δ ≥ 6 σ_true: caught ≥ 90%.
     Why 6σ: FAIL needs |D̂| ≥ 3.29σ̂. Development runs on old seeds show σ̂ within 0.8–1.4 σ_true
     (the cleaning's trend interpolation under the masks adds noise σ_true leaves out). At σ̂ =
     1.4σ_true a FAIL needs |D̂| ≥ 4.6σ_true; with D̂ ~ N(Δ, σ_true), Δ = 6σ_true is caught 92%.
  3. Spotted stars (spotted + resonance): EBs with Δ ≥ 20% caught ≥ 50% (as v1).
  4. Runs: CANNOT_RUN ≤ 5% of all simulated stars, and ≤ 5% of short-orbit stars.
  5. Dev set (scripts/v3_dev_checks.py oddeven2, same commit; uncleaned dev light curves from
     scripts/v3_dev_prep.py --raw): no dev known planet newly FAILed (vs its v2 odd/even status).
     Planets lost / FPs caught at the verdict level vs v2, also with (b) version 2 applied
     together, and the 8 blind_v2 planet losses (counts, no names) reported. Period-mismatch rows
     excluded, as in dev_set.summary.
Also reported: v2 rates on the same stars; measured σ / σ_true; whether the re-implemented cleaning
  reproduced pipeline.clean_all exactly on every star.
FAIL of a rule → not adopted as is; any change is a new committed version on new seeds.
"""
import os, sys, io, contextlib, time, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "."); sys.path.insert(0, "scripts"); sys.path.insert(0, "sims")
import numpy as np
import pandas as pd
from multiprocessing import Pool
import oddeven_v3_sim as V1

V1.SEED0 = 140_000_000          # NEW seeds; the v1 star model `make` is reused unchanged
OUT = "results/oddeven_v3b_sim_2026-11-28.csv"
MD = "sims/oddeven_v3b_sim_results_2026-11-28.md"
N_PL, N_EB = 5000, 2000


def run_one(job):
    import pipeline as pl
    from v3_lc_checks import oddeven_v3b, t14_of, SHORT_FRAC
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
        from v3_lc_checks import preclean, reclean
        tt, ff, _ = reclean([preclean(*r[:3]) for r in raw], [r[3] for r in raw], popt[1], popt[0], T14)
        rec["clean_match"] = bool(np.array_equal(tt, cl.time.value) and np.array_equal(ff, cl.flux.value))
        nz = (rec["sigma_w"], rec["alpha"] * rec["sigma_w"], 1 / 24)
        r = oddeven_v3b(raw, (popt[1], popt[0], T14), popt, noise=nz)
        rec.update({"v3_" + k: v for k, v in r.items()})
    except Exception as e:
        rec.update(error=f"{type(e).__name__}: {e}"[:150])
    rec["runtime_s"] = time.time() - t1
    return rec


def run(workers):
    from secondary_v3_sim import DEVTAB
    devb = pd.read_csv(DEVTAB).beta_2h.dropna().values
    jobs = [(i, "planet", devb) for i in range(N_PL)] + [(i, "eb", devb) for i in range(N_EB)]
    rows = []
    with Pool(workers) as p:
        for n, r in enumerate(p.imap_unordered(run_one, jobs, chunksize=2)):
            rows.append(r)
            if (n + 1) % 250 == 0:
                print(f"{time.strftime('%H:%M')} {n + 1}/{len(jobs)}", flush=True)
                pd.DataFrame(rows).to_csv(OUT, index=False)
    pd.DataFrame(rows).to_csv(OUT, index=False)
    print("saved", OUT)


def summary():
    from secondary_v3_sim import rate
    d = pd.read_csv(OUT)
    err = d["error"].notna() if "error" in d else pd.Series(False, index=d.index)
    L = ["# (a) Odd/even check v3, VERSION 2 — validation simulation, 2026-11-28", "",
         "Rules: sims/oddeven_v3b_sim.py header (committed before running). Dev-only simulation, new seeds.",
         f"Stars: {len(d)} ({int(err.sum())} errors). Re-implemented cleaning identical to pipeline.clean_all on "
         f"{int(d.clean_match.fillna(False).astype(bool).sum())}/{int((~err).sum())} stars.", ""]
    d = d[~err]
    pl_, eb = d[d.kind == "planet"], d[d.kind == "eb"]
    F = lambda g, m="v3": g[m + "_status"] == "FAIL"
    sp = pl_[pl_.group != "quiet"]
    groups = [(g, pl_[pl_.group == g]) for g in V1.GROUPS]
    for lo, hi in ((0.5, 2), (2, 5), (5, 10), (10, 20)):
        groups.append((f"P_rot {lo}–{hi} d", sp[(sp.prot >= lo) & (sp.prot < hi)]))
    groups.append(("short orbit (T14 > P/20)", pl_[pl_.short_orbit]))
    r1 = F(pl_).mean() <= 0.002
    L += ["## Rule 1: planets falsely failed (≤ 0.2% overall, ≤ 0.5% per subgroup)", "| group | v3 v2-rules | v2 pipeline |", "|---|---|---|",
          f"| all | {rate(F(pl_))} | {rate(F(pl_, 'v2'))} |"]
    for lab, g in groups:
        ok = len(g) == 0 or F(g).mean() <= 0.005
        r1 = r1 and ok
        L.append(f"| {lab} | {rate(F(g))}{'' if ok else ' ✗'} | {rate(F(g, 'v2'))} |")
    L += [f"Rule 1: {'PASS' if r1 else 'FAIL'}", ""]
    q = eb[(eb.group == "quiet") & (eb.delta >= 6 * eb.v3_sigma_true)]
    r2 = len(q) > 0 and F(q).mean() >= 0.90
    s20 = eb[(eb.group != "quiet") & (eb.delta >= 0.20)]
    r3 = F(s20).mean() >= 0.50
    cr = d.v3_status == "CANNOT_RUN"
    crs = cr[d.short_orbit]
    r4 = cr.mean() <= 0.05 and (len(crs) == 0 or crs.mean() <= 0.05)
    ratio = (d.v3_sigma / d.v3_sigma_true)[(d.group == "quiet") & d.v3_sigma_true.gt(0)]
    L += ["## Rule 2: quiet stars, EBs with Δ ≥ 6 σ_true (gate ≥ 90%)", f"v3 {rate(F(q))}; v2 {rate(F(q, 'v2'))} → {'PASS' if r2 else 'FAIL'}",
          f"(reported) quiet EBs with Δ ≥ 10%: v3 {rate(F(eb[(eb.group == 'quiet') & (eb.delta >= 0.10)]))}; "
          f"v2 {rate(F(eb[(eb.group == 'quiet') & (eb.delta >= 0.10)], 'v2'))}", "",
          "## Rule 3: spotted stars, EBs with Δ ≥ 20% (gate ≥ 50%)", f"v3 {rate(F(s20))}; v2 {rate(F(s20, 'v2'))} → {'PASS' if r3 else 'FAIL'}", "",
          "## Rule 4: CANNOT_RUN ≤ 5% (all) and ≤ 5% (short orbits)", f"all {rate(cr)}; short orbits {rate(crs)} → {'PASS' if r4 else 'FAIL'}", "",
          "## EB catch rate by group (reported)", "| group | v3 v2-rules | v2 pipeline |", "|---|---|---|"]
    for g in V1.GROUPS:
        s = eb[eb.group == g]
        L.append(f"| {g} | {rate(F(s))} | {rate(F(s, 'v2'))} |")
    zq = pl_[(pl_.group == "quiet") & np.isfinite(pl_.v3_z)].v3_z
    L += ["", f"Quiet planets: z spread 1.4826·MAD = {1.4826 * np.median(np.abs(zq - zq.median())):.2f} (1 = calibrated); "
          f"measured σ / σ_true median {ratio.median():.2f}, 5–95% {ratio.quantile(.05):.2f}–{ratio.quantile(.95):.2f}.",
          f"Variability flag on planets: {rate(pl_.v3_var_flag.astype(bool))}; on EBs: {rate(eb.v3_var_flag.astype(bool))}.",
          f"Runtime per star: median {d.runtime_s.median():.1f} s.", "",
          f"## Simulation rules 1–4: {'PASS' if (r1 and r2 and r3 and r4) else 'FAIL'} (rule 5 = dev check, separate file)"]
    open(MD, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(int(sys.argv[2]) if len(sys.argv) > 2 else 6)
    else:
        summary()
