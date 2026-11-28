"""v3 design (a): odd/even depth test for variable stars — VALIDATION SIMULATION.
DEVELOPMENT ONLY. Rules below are committed before any (a) result (Julien 2026-11-28).

    python sims/oddeven_v3_sim.py run [WORKERS]   → results/oddeven_v3_sim_2026-11-28.csv
    python sims/oddeven_v3_sim.py summary         → sims/oddeven_v3_sim_results_2026-11-28.md
    python scripts/v3_dev_checks.py oddeven PREPDIR (dev check, rule 4)

=== PRE-REGISTERED RULES ===
Method under test: scripts/v3_lc_checks.oddeven_v3 (as committed with this file).
  Per fully covered transit (≥ 80% of in-transit cadences, each flank T14/2–3·T14 ≥ 30% filled):
  joint least-squares fit over |dt| ≤ 3·T14 of a local polynomial baseline (order 1, or 2 if χ²
  improves by > 10) minus s × the global-fit transit shape (s = event depth / global depth), on the
  fitted ephemeris. D = odd − even mean of s within each sector, combined over sectors (weighted by
  number of events). Empirical null: D at 200 fake event sets shifted to phases ≥ 4·T14/P away from
  the transit and from phase 0.5 (seed 0); z = (D − median(null)) / (1.4826·MAD(null)).
  FAIL if |z| ≥ 3.29 (D3: ~0.1% two-sided). CANNOT_RUN if no sector has both parities or < 50 null
  values. Variability flag (reported): Lomb–Scargle peak within 3% of P, 2P or P/2 with
  semi-amplitude ≥ 0.3 × transit depth, on the cleaned light curve out of transit.
Reference: v2 pipeline.odd_even (red-noise factor from fake transits, within-sector, FAIL ≥ 3σ) on the
  same cleaned light curves.

Stars (seeds 120,000,000 + i, new; planets i < 1,000,000, EBs + 1,000,000): 2 sectors, 2-min cadence,
  as sims/secondary_v3_sim.py: white noise log-uniform 0.5–5 ppt, AR(1) red noise (τ 1 h, α from a
  random dev star's beta_2h), M = 1, a/Rs = 4.2·P^(2/3), P U(0.5, 10) d, b U(0, 0.7), u = (0.4, 0.2).
  Three equal groups: quiet; spotted (rotation log-uniform 0.5–20 d, semi-amplitude log-uniform
  0.1–3%, evolving spots as in the (b) simulation); resonance (spotted, rotation = 2P × U(0.95, 1.05)).
Planets (2,000): k U(0.05, 0.15), equal depths.
EBs (2,000) at 2P, catalogued at P: same shape at every event, odd events (n odd) shallower by
  Δ U(5%, 30%) of the depth; k U(0.05, 0.15) for the even events.
Processing (identical for v2 and v3): pipeline.clean_all with the true P, t0, T14; checks with the
  true parameters (no fit).

Pass/fail (PASS requires 1–4):
  1. Planets falsely FAIL ≤ 1% overall; ≤ 3% in every rotation-period bin (0.5–2, 2–5, 5–10, 10–20 d,
     spotted + resonance groups) and ≤ 3% in the resonance group.
  2. Quiet stars: EBs with Δ ≥ 10% caught at a rate within 5 percentage points of v2's (or higher).
  3. Spotted stars (spotted + resonance groups): EBs with Δ ≥ 20% caught ≥ 50%.
  4. Dev set: no dev known planet newly FAILed by v3 odd/even (vs its v2 odd/even status). Change in
     dev FP catches, planets lost and FPs caught at the verdict level, and the 8 blind_v2 planet
     losses (counts, no names) reported — also with (b) applied together.
Also reported: v2 rates on the same stars; planets' false FAILs with the v2 method by group.
FAIL of a rule → not adopted as is; any change is a new committed version on new seeds.
"""
import os, sys, io, contextlib, time, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "."); sys.path.insert(0, "scripts"); sys.path.insert(0, "sims")
import numpy as np
import pandas as pd
from multiprocessing import Pool

OUT = "results/oddeven_v3_sim_2026-11-28.csv"
MD = "sims/oddeven_v3_sim_results_2026-11-28.md"
SEED0, N_PL, N_EB = 120_000_000, 2000, 2000
GROUPS = ("quiet", "spotted", "resonance")


def make(i, kind, devb):
    import lightkurve as lk
    import pipeline as pl
    from secondary_v3_sim import sector, STARTS, beta_to_alpha, ar1, spots
    seed = SEED0 + (0 if kind == "planet" else 1_000_000) + i
    rng = np.random.default_rng(seed)
    group = GROUPS[i % 3]
    P = rng.uniform(0.5, 10); t0 = rng.uniform(0.3, 1.5); a = 4.2 * P ** (2 / 3)
    b = rng.uniform(0, 0.7); k = rng.uniform(0.05, 0.15)
    sw = np.exp(rng.uniform(np.log(5e-4), np.log(5e-3)))
    alpha = beta_to_alpha(devb[rng.integers(devb.size)])
    if group == "quiet":
        prot, samp = np.nan, 0.0
    else:
        prot = 2 * P * rng.uniform(0.95, 1.05) if group == "resonance" else np.exp(rng.uniform(np.log(0.5), np.log(20)))
        samp = np.exp(rng.uniform(np.log(1e-3), np.log(3e-2)))
    delta = rng.uniform(0.05, 0.30) if kind == "eb" else 0.0
    popt = np.array([t0, P, k, a, b, 0.4, 0.2])
    lcs = []
    for s0 in STARTS:
        T = sector(s0)
        n = np.round((T - t0) / P)
        dip = 1 - pl.transit_model(T, *popt)
        flux = 1 - dip * np.where(n % 2 == 1, 1 - delta, 1.0)
        if group != "quiet":
            flux = flux * (1 + spots(rng, T, prot, samp))
        flux = flux + rng.normal(0, sw, T.size) + ar1(rng, T.size, alpha * sw)
        lc = lk.LightCurve(time=T, flux=flux, flux_err=np.full(T.size, sw))
        lc.meta["SECTOR"] = len(lcs) + 1
        lcs.append(lc)
    rec = dict(kind=kind, seed=seed, group=group, P=P, k=k, b=b, sigma_w=sw, alpha=alpha, prot=prot,
               spot_amp=samp, delta=delta)
    return rec, lcs, popt


def run_one(job):
    import pipeline as pl
    from v3_lc_checks import oddeven_v3, t14_of
    i, kind, devb = job
    rec, lcs, popt = make(i, kind, devb)
    t1 = time.time()
    try:
        T14 = t14_of(popt)
        with contextlib.redirect_stdout(io.StringIO()):
            cl = pl.clean_all(lcs, period=popt[1], t0=popt[0], duration=T14)
            _, _, s2 = pl.odd_even(cl, popt)
        rec.update(v2_sigma=s2, v2_status="CANNOT_RUN" if s2 is None else ("FAIL" if s2 >= 3 else "PASS"))
        t = np.asarray(cl.time.value, float); f = np.asarray(cl.flux.value, float)
        sec = np.asarray(cl["sector"]) if "sector" in cl.colnames else np.zeros(t.size, int)
        r = oddeven_v3(t, f, sec, popt)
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
        for n, r in enumerate(p.imap_unordered(run_one, jobs, chunksize=4)):
            rows.append(r)
            if (n + 1) % 500 == 0:
                print(f"{n + 1}/{len(jobs)}", flush=True)
                pd.DataFrame(rows).to_csv(OUT, index=False)
    pd.DataFrame(rows).to_csv(OUT, index=False)
    print("saved", OUT)


def summary():
    from secondary_v3_sim import rate
    d = pd.read_csv(OUT)
    err = d["error"].notna() if "error" in d else pd.Series(False, index=d.index)
    L = ["# (a) Odd/even check v3 — validation simulation, 2026-11-28", "",
         "Rules: sims/oddeven_v3_sim.py header (committed before running). Dev-only simulation.",
         f"Stars: {len(d)} ({int(err.sum())} errors). v3 CANNOT_RUN: {int((d.v3_status == 'CANNOT_RUN').sum())}; "
         f"v2 CANNOT_RUN: {int((d.v2_status == 'CANNOT_RUN').sum())}.", ""]
    d = d[~err]
    pl_, eb = d[d.kind == "planet"], d[d.kind == "eb"]
    F = lambda g, m: g[m + "_status"] == "FAIL"
    ok1 = [F(pl_, "v3").mean() <= 0.01]
    L += ["## Rule 1: planets falsely failed", "| group | v3 | v2 |", "|---|---|---|",
          f"| all | {rate(F(pl_, 'v3'))} | {rate(F(pl_, 'v2'))} |"]
    for g in GROUPS:
        s = pl_[pl_.group == g]
        L.append(f"| {g} | {rate(F(s, 'v3'))} | {rate(F(s, 'v2'))} |")
    ok1.append(F(pl_[pl_.group == "resonance"], "v3").mean() <= 0.03)
    sp = pl_[pl_.group != "quiet"]
    for lo, hi in ((0.5, 2), (2, 5), (5, 10), (10, 20)):
        s = sp[(sp.prot >= lo) & (sp.prot < hi)]
        ok1.append(len(s) == 0 or F(s, "v3").mean() <= 0.03)
        L.append(f"| P_rot {lo}–{hi} d | {rate(F(s, 'v3'))} | {rate(F(s, 'v2'))} |")
    r1 = all(ok1)
    L += [f"Rule 1: {'PASS' if r1 else 'FAIL'}", ""]
    q = eb[(eb.group == "quiet") & (eb.delta >= 0.10)]
    c3, c2 = F(q, "v3").mean(), F(q, "v2").mean()
    r2 = c3 >= c2 - 0.05
    s20 = eb[(eb.group != "quiet") & (eb.delta >= 0.20)]
    r3 = F(s20, "v3").mean() >= 0.50
    L += ["## Rule 2: quiet stars, EBs with Δ ≥ 10%", f"v3 {rate(F(q, 'v3'))}; v2 {rate(F(q, 'v2'))} → "
          f"{'PASS' if r2 else 'FAIL'} (within 5 pp of v2 or higher)", "",
          "## Rule 3: spotted stars, EBs with Δ ≥ 20%", f"v3 {rate(F(s20, 'v3'))}; v2 {rate(F(s20, 'v2'))} → "
          f"{'PASS' if r3 else 'FAIL'} (≥ 50%)", "",
          "## EB catch rate by group (reported)", "| group | v3 | v2 |", "|---|---|---|"]
    for g in GROUPS:
        s = eb[eb.group == g]
        L.append(f"| {g} | {rate(F(s, 'v3'))} | {rate(F(s, 'v2'))} |")
    L += ["", f"Variability flag on planets: {rate(pl_.v3_var_flag.astype(bool))}; on EBs: {rate(eb.v3_var_flag.astype(bool))}.",
          f"Runtime per star (after cleaning): median {d.runtime_s.median():.1f} s.", "",
          f"## Simulation rules 1–3: {'PASS' if (r1 and r2 and r3) else 'FAIL'} (rule 4 = dev check, separate file)"]
    open(MD, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(int(sys.argv[2]) if len(sys.argv) > 2 else 4)
    else:
        summary()
