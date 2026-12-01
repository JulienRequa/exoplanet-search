"""Re-validation of the light-curve checks for MORE THAN 2 SECTORS — PRE-REGISTERED RULES, committed before any run
(Julien 2026-12-01: "write a re-validation for odd/even, secondary eclipse and density at 4, 8 and 16 sectors, on
simulated stars only. Commit the rules first, same pass/fail limits as their original validation. Run it after the
pixel re-validation finishes ... If they pass, a second dev re-run uses their approved sector counts.")
Simulated stars only. No real data, no dev stars, nothing on the drive.

    python sims/allsectors_lc_revalidation_sim.py secondary [WORKERS]  → results/allsectors_secdens_sim_2026-12-01.csv
    python sims/allsectors_lc_revalidation_sim.py oddeven   [WORKERS]  → results/allsectors_oddeven_sim_2026-12-01.csv
    python sims/allsectors_lc_revalidation_sim.py smoke                → 2 stars per check at N = 4 (smoke seeds, not results)
    python sims/allsectors_lc_revalidation_sim.py summary              → sims/allsectors_lc_revalidation_results_2026-12-01.md
Both runs are resumable and pause on results/PAUSE_SIMS (sims/allsectors_revalidation_sim.run, unchanged).

Methods under test, UNCHANGED: (b) secondary  scripts/v3_lc_checks.secondary_v3b
                               (a) odd/even   scripts/v3_lc_checks.oddeven_v3c (|z| ≥ 4.47)
                               density        gaia_v3.density_status on pipeline.fit_transit (as sims/verdict_v3_sim.py)
Star models, UNCHANGED except the number of sectors:
  secondary + density: sims/secondary_v3_sim.make (as sims/secondary_v3b_sim.py), run_one as secondary_v3b_sim
  odd/even:            sims/oddeven_v3_sim.make (as sims/oddeven_v3c_sim.py), run_one as oddeven_v3c_sim
Sectors: N = 4, 8, 16 with the same layout as the pixel/tier re-validation (sims/allsectors_revalidation_sim.starts:
pairs of consecutive sectors 27 d apart, pairs 350 d apart); each sector is the original 2 × 12.5 d template.
Counts per N as the original validations: 5,000 planets + 2,000 EBs per check.
NEW seeds: secondary/density 220,000,000 + N·1,000,000 + i (EBs + 1,000,000 more, i.e. the next million);
odd/even 240,000,000 + N·1,000,000 + i (EBs likewise). No overlap with any earlier seed range.

=== PRE-REGISTERED RULES (same limits as the original validations) ===
(b) secondary — sims/secondary_v3b_sim.py rules 1–3 (rule 4 reported; rule 5 is the dev check = the dev re-run):
  S1. Planets FAIL ≤ 0.2% overall and ≤ 0.5% in each subgroup (quiet; spotted; P_rot 0.5–2, 2–5, 5–10, 10–20 d;
      phase curve 200–500 ppm; short orbit T14 > P/20).
  S2. Quiet stars, circular EBs with secondary ≥ 2 × planet limit and ≥ 10 σ_true: caught ≥ 90%.
  S3. CANNOT_RUN ≤ 5% of all simulated stars and ≤ 5% of short-orbit stars.
(a) odd/even — sims/oddeven_v3c_sim.py rules 1–4 (rule 5 is the dev check = the dev re-run):
  O1. Planets FAIL ≤ 0.2% overall and ≤ 0.5% in each subgroup (quiet; spotted; resonance; P_rot 0.5–2, 2–5, 5–10,
      10–20 d among spotted + resonance; short orbit).
  O2. Quiet stars, EBs with Δ ≥ 6 σ_true: caught ≥ 90%.
  O3. Spotted stars (spotted + resonance): EBs with Δ ≥ 20% caught ≥ 50%.
  O4. CANNOT_RUN ≤ 5% of all simulated stars and ≤ 5% of short-orbit stars.
Density — its original validation (design (d), docs/design_v3_vetting.md) was a catalogue/dev validation with no
simulation limits, so no limit can be copied. Used instead (stated here before any run): the SAME limits the other
light-curve checks use for false failures and runs (D3, 0.1% per check), on the planets and EBs of the secondary run
(true host M = R = 1, catalogue log g 4.438, R 1; circular planets):
  D1. Planets with density FAIL ≤ 0.2% overall and ≤ 0.5% in each subgroup (quiet; spotted; short orbit).
  D2. Density cannot be computed (fit error, non-finite density or error) ≤ 5% of all simulated stars.
  Reported (no gate): density WEAK ("too uncertain") share of planets by N, and EB FAIL share.

=== DECISION RULE (fixed now; as the pixel/tier re-validation) ===
Each check separately: the largest tested N at which ALL its rules pass, and they pass at every smaller tested N,
becomes that check's N_max. If a check fails at N = 4 it stays at its validated 2 sectors. Stars with more sectors
than N_max use N_max of them, chosen by coverage only (most transits; ties: lower sector number), never by results.
No rule, limit or threshold is changed after seeing results; a failed rule is recorded as is.
"""
import os, sys, io, contextlib, time, warnings
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
warnings.filterwarnings("ignore")
sys.path[:0] = [".", "scripts", "sims"]
import numpy as np
import pandas as pd

DATE = "2026-12-01"
OUT_S = f"results/allsectors_secdens_sim_{DATE}.csv"
OUT_O = f"results/allsectors_oddeven_sim_{DATE}.csv"
MD = f"sims/allsectors_lc_revalidation_results_{DATE}.md"
NS = (4, 8, 16)
N_PL, N_EB = 5000, 2000
SEED_S, SEED_O, SEED_SMOKE = 220_000_000, 240_000_000, 994_000_000


def starts(n):
    return [350.0 * (i // 2) + 27.0 * (i % 2) for i in range(n)]


def _setup(n, seed0):
    import secondary_v3_sim as SV
    import oddeven_v3_sim as OV
    SV.STARTS = starts(n)            # oddeven_v3_sim.make imports STARTS from secondary_v3_sim at call time
    SV.SEED0 = seed0
    OV.SEED0 = seed0
    return SV, OV


def sec_one(job):
    """secondary_v3b_sim.run_one, unchanged, plus density as sims/verdict_v3_sim.py (fit_transit, two starts)."""
    import pipeline as pl
    from v3_lc_checks import secondary_v3b, t14_of, SHORT_FRAC
    from gaia_v3 import density_status
    i, kind, devb, n, seed0 = job
    SV, _ = _setup(n, seed0)
    rec, lcs, popt = SV.make(i, kind, devb)
    rec["n_sec"] = n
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
    except Exception as e:
        rec.update(error=f"{type(e).__name__}: {e}"[:150])
        rec["runtime_s"] = time.time() - t1
        return rec
    try:
        depth = float(popt[2]) ** 2
        with contextlib.redirect_stdout(io.StringIO()):
            fp, errs, inc, inc_err, flags = pl.fit_transit(cl, popt[1], popt[0], T14, max(depth, 1e-4))
        rho = 3 * np.pi / (pl.G * (fp[1] * 86400) ** 2) * fp[3] ** 3 / 1000
        rho_err = rho * 3 * errs[3] / fp[3]
        if not (np.isfinite(rho) and np.isfinite(rho_err)):
            raise ValueError("non-finite density")
        st, det = density_status(rho, rho_err, 4.438, 1.0)
        rec.update(dens_status=st, dens_ratio=rho / 1.41, dens_detail=det)
    except Exception as e:
        rec.update(dens_status="CANNOT_RUN", dens_error=f"{type(e).__name__}: {e}"[:120])
    rec["runtime_s"] = time.time() - t1
    return rec


def oe_one(job):
    """oddeven_v3c_sim.run_one, unchanged."""
    import pipeline as pl
    from v3_lc_checks import oddeven_v3c, t14_of, SHORT_FRAC, preclean, reclean
    i, kind, devb, n, seed0 = job
    _, OV = _setup(n, seed0)
    rec, lcs, popt = OV.make(i, kind, devb)
    rec["n_sec"] = n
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
        nz = (rec["sigma_w"], rec["alpha"] * rec["sigma_w"], 1 / 24)
        r = oddeven_v3c(raw, (popt[1], popt[0], T14), popt, noise=nz)
        rec.update({"v3_" + k: v for k, v in r.items()})
    except Exception as e:
        rec.update(error=f"{type(e).__name__}: {e}"[:150])
    rec["runtime_s"] = time.time() - t1
    return rec


def jobs(base, smoke=False):
    import secondary_v3_sim as SV
    devb = pd.read_csv(SV.DEVTAB).beta_2h.dropna().values
    J = []
    for n in ((4,) if smoke else NS):
        s0 = (SEED_SMOKE if smoke else base) + n * 1_000_000
        npl, neb = (2, 2) if smoke else (N_PL, N_EB)
        J += [(i, "planet", devb, n, s0) for i in range(npl)] + [(i, "eb", devb, n, s0) for i in range(neb)]
    return J


def seed_of(j):
    i, kind, _, n, s0 = j
    return (n, s0 + (0 if kind == "planet" else 1_000_000) + i)


# ------------------------------------------------------------------ summary
def rate(x):
    x = pd.Series(x).astype(bool)
    return f"{int(x.sum())}/{len(x)} = {100 * x.mean():.2f}%" if len(x) else "0/0"


def sec_rules(g):
    g = g[g.get("error", pd.Series(index=g.index, dtype=object)).isna()]
    pl_, eb = g[g.kind == "planet"], g[g.kind == "eb"]
    F = lambda x: x.v3_status == "FAIL"
    R = []
    subs = [("quiet", pl_[~pl_.spotted.astype(bool)]), ("spotted", pl_[pl_.spotted.astype(bool)])]
    for lo, hi in ((0.5, 2), (2, 5), (5, 10), (10, 20)):
        subs.append((f"spotted P_rot {lo}–{hi} d", pl_[pl_.spotted.astype(bool) & (pl_.prot >= lo) & (pl_.prot < hi)]))
    subs += [("phase curve 200–500 ppm", pl_[(pl_.phase_curve_ppm >= 200) & (pl_.phase_curve_ppm <= 500)]),
             ("short orbit", pl_[pl_.short_orbit.astype(bool)])]
    ok1 = F(pl_).mean() <= 0.002
    worst = ""
    for lab, s in subs:
        if len(s) and F(s).mean() > 0.005:
            ok1 = False; worst += f" ✗ {lab} {rate(F(s))}"
    R.append(("S1 planets FAIL ≤ 0.2% (≤ 0.5% per subgroup)", rate(F(pl_)) + worst, ok1))
    circ = eb[eb.ecc == 0]
    q = circ[(circ.dsec_ppm >= 2 * circ.limit_ppm) & (circ.dsec_ppm >= 10 * circ.v3_sigma_true_ppm) & ~circ.spotted.astype(bool)]
    R.append(("S2 quiet strong circular EBs caught ≥ 90%", rate(F(q)), len(q) > 0 and F(q).mean() >= 0.90))
    cr = g.v3_status == "CANNOT_RUN"; crs = cr[g.short_orbit.astype(bool)]
    R.append(("S3 CANNOT_RUN ≤ 5% (all, short orbits)", f"{rate(cr)}; short {rate(crs)}",
              cr.mean() <= 0.05 and (len(crs) == 0 or crs.mean() <= 0.05)))
    return R


def dens_rules(g):
    pl_ = g[g.kind == "planet"]; eb = g[g.kind == "eb"]
    ds = g.get("dens_status", pd.Series("CANNOT_RUN", index=g.index)).fillna("CANNOT_RUN")
    F = lambda x: ds.loc[x.index] == "FAIL"
    ok1 = F(pl_).mean() <= 0.002; worst = ""
    for lab, s in (("quiet", pl_[~pl_.spotted.astype(bool)]), ("spotted", pl_[pl_.spotted.astype(bool)]),
                   ("short orbit", pl_[pl_.short_orbit.fillna(False).astype(bool)])):
        if len(s) and F(s).mean() > 0.005:
            ok1 = False; worst += f" ✗ {lab} {rate(F(s))}"
    cr = ds == "CANNOT_RUN"
    return [("D1 planets density FAIL ≤ 0.2% (≤ 0.5% per subgroup)", rate(F(pl_)) + worst, ok1),
            ("D2 density cannot be computed ≤ 5%", rate(cr), cr.mean() <= 0.05),
            ("(reported) planets density WEAK", rate(ds.loc[pl_.index] == "WEAK"), None),
            ("(reported) EBs density FAIL", rate(F(eb)), None)]


def oe_rules(g):
    import oddeven_v3_sim as OV
    g = g[g.get("error", pd.Series(index=g.index, dtype=object)).isna()]
    pl_, eb = g[g.kind == "planet"], g[g.kind == "eb"]
    F = lambda x: x.v3_status == "FAIL"
    sp = pl_[pl_.group != "quiet"]
    subs = [(x, pl_[pl_.group == x]) for x in OV.GROUPS]
    for lo, hi in ((0.5, 2), (2, 5), (5, 10), (10, 20)):
        subs.append((f"P_rot {lo}–{hi} d", sp[(sp.prot >= lo) & (sp.prot < hi)]))
    subs.append(("short orbit", pl_[pl_.short_orbit.astype(bool)]))
    ok1 = F(pl_).mean() <= 0.002; worst = ""
    for lab, s in subs:
        if len(s) and F(s).mean() > 0.005:
            ok1 = False; worst += f" ✗ {lab} {rate(F(s))}"
    q = eb[(eb.group == "quiet") & (eb.delta >= 6 * eb.v3_sigma_true)]
    s20 = eb[(eb.group != "quiet") & (eb.delta >= 0.20)]
    cr = g.v3_status == "CANNOT_RUN"; crs = cr[g.short_orbit.astype(bool)]
    return [("O1 planets FAIL ≤ 0.2% (≤ 0.5% per subgroup)", rate(F(pl_)) + worst, ok1),
            ("O2 quiet EBs Δ ≥ 6 σ_true caught ≥ 90%", rate(F(q)), len(q) > 0 and F(q).mean() >= 0.90),
            ("O3 spotted EBs Δ ≥ 20% caught ≥ 50%", rate(F(s20)), F(s20).mean() >= 0.50),
            ("O4 CANNOT_RUN ≤ 5% (all, short orbits)", f"{rate(cr)}; short {rate(crs)}",
             cr.mean() <= 0.05 and (len(crs) == 0 or crs.mean() <= 0.05))]


def summary():
    L = [f"# Light-curve checks, more-sector re-validation — {DATE}", "",
         "Rules: sims/allsectors_lc_revalidation_sim.py header (committed before any run).", ""]
    NMAX = {}
    for name, out, fn in (("secondary (b)", OUT_S, sec_rules), ("density", OUT_S, dens_rules), ("odd/even (a)", OUT_O, oe_rules)):
        L += [f"## {name}", ""]
        if not os.path.exists(out):
            L += ["Not run yet.", ""]; NMAX[name] = None; continue
        d = pd.read_csv(out)
        complete = os.path.exists(out + ".complete")
        L += [f"Stars: {len(d)}{'' if complete else ' (NOT complete)'}; errors {int(d.get('error', pd.Series(dtype=str)).notna().sum())}.", "",
              "| N | rule | measured | result |", "|---|---|---|---|"]
        nmax, ok_so_far = 2, True
        for n in NS:
            g = d[d.n_sec == n]
            if not len(g):
                L.append(f"| {n} | — | not run | — |"); ok_so_far = False; continue
            R = fn(g)
            allp = all(r[2] for r in R if r[2] is not None)
            for lab, meas, ok in R:
                L.append(f"| {n} | {lab} | {meas} | {'' if ok is None else ('PASS' if ok else 'FAIL')} |")
            if ok_so_far and allp and complete:
                nmax = n
            else:
                ok_so_far = False
        NMAX[name] = nmax
        L += ["", f"**{name}: N_max = {nmax}**" + (" (stays at its validated 2 sectors)" if nmax == 2 else ""), ""]
    open(MD, "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    return NMAX


if __name__ == "__main__":
    from allsectors_revalidation_sim import run
    what = sys.argv[1]
    w = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    if what == "secondary":
        run(sec_one, jobs(SEED_S), OUT_S, w, seed_of, "secondary/density re-validation")
    elif what == "oddeven":
        run(oe_one, jobs(SEED_O), OUT_O, w, seed_of, "odd/even re-validation")
    elif what == "smoke":
        for j in jobs(SEED_S, smoke=True):
            r = sec_one(j); print("sec", j[1], r.get("v3_status"), r.get("dens_status"), r.get("error"), f"{r['runtime_s']:.1f}s")
        for j in jobs(SEED_O, smoke=True):
            r = oe_one(j); print("oe ", j[1], r.get("v3_status"), r.get("error"), f"{r['runtime_s']:.1f}s")
    elif what == "summary":
        summary()
