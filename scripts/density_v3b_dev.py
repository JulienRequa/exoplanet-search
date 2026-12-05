"""Density v3b — dev re-score and adoption decision (docs/design_density_v3b.md §4–§5, rules FINAL in bdbe7a1).

    python scripts/density_v3b_dev.py run     → results/density_v3b_dev_2026-12-04/ (verdicts.csv, SUMMARY.md,
                                                ADOPTION.md, adoption.json). Runs once; refuses if ADOPTION.md exists
                                                or the simulation summary is missing.

What it does (§4): the 2026-12-02 dev re-run scored again with ONLY density and size changed to v3b. Everything else
(detection, tiers, pixel, secondary, odd/even, labels, v3_verdict version 3) is the same code path:
allsectors_dev_rerun.verdict(16, 2, lc=True, n_sec=4, n_dens=16), the call that made the 2026-12-02 scorecard, with
  - lc_density replaced by the v3b density on the same transit fit (lc.csv ρ_fit, σ_fit; ≤ 16 sectors);
  - size_status replaced by the v3b size on the same Rp/Rs (v2 fit, as before) and its error.
v3b stellar values (§2a): Gaia DR3 FLAME (flag ≤ 1, gaia_v3.gaia_star) → TIC header log g / R (v2's values) →
CANNOT_RUN. Errors from results/density_v3b_calib*_2026-12-04.json. Eccentricity prior and FAIL rule exactly as
sims/density_v3b_sim.v3b_density / v3b_size (one implementation for both). Period for the e = 0 cut: the catalogue
period (dev_set). Published values are not used.

Adoption (§5): A1 from results/density_v3b_sim_results_2026-12-04.json (R1, R2, R4, S1 at the N_max used; the dev
fits use up to 16 sectors, so A1 needs N_max ≥ the largest density sector count used on dev, else it fails as run),
plus R3 (the simulation must give v3b a case); A2 planets → likely FP ≤ 8/230; A3 planets as candidate ≥ 190 and
fakes caught ≥ 123, at least one strictly better. Nothing is changed after seeing results.
Reads the drive read-only (the 2-sector prepared light curves, as the 2026-12-02 verdict did). Never opens
data/blind_v3*.
"""
import json
import os
import shutil
import sys
import time

import numpy as np
import pandas as pd

sys.path[:0] = [os.path.dirname(__file__), os.path.join(os.path.dirname(__file__), "..", "sims")]
import allsectors_dev_rerun as A
import density_v3b as D
import density_v3b_sim as S

OUTDIR = os.environ.get("V3B_DEV_OUT", "results/density_v3b_dev_2026-12-04")
SIMJSON = "results/density_v3b_sim_results_2026-12-04.json"
A2_MAX, A3_PL, A3_FP = 8, 190, 123


def stellar_table():
    """{star: dict(src, rho_cat, s_cat, R_cat, sR)} — FLAME → TIC → none."""
    c, cr = json.load(open(D.CALIB)), json.load(open(D.CALIB_R))
    f = pd.read_csv(f"{D.SNAP}/flame_percentiles.csv")
    stat_rho = D.flame_stat_sigma(f)
    stat_R = dict(zip(f["Source"].astype("int64"), 0.5 * (np.log(f["B_Rad-Flame"]) - np.log(f["b_Rad-Flame"]))))
    d = D.dev_stars()
    out = {}
    for _, r in d.iterrows():
        if np.isfinite(r["R_flame"]) and np.isfinite(r["M_flame"]) and not pd.isna(r["gaia_source"]):
            sid = int(r["gaia_source"])
            st_r, st_R = stat_rho.get(sid, np.nan), stat_R.get(sid, np.nan)
            if np.isfinite(st_r) and np.isfinite(st_R):
                out[r["star"]] = dict(src="Gaia FLAME", rho_cat=r["M_flame"] / r["R_flame"] ** 3 * D.RHO_SUN,
                                      s_cat=float(np.hypot(st_r, c["FLAME"]["sigma_used"])), R_cat=float(r["R_flame"]),
                                      sR=float(np.hypot(st_R, cr["FLAME"]["sigma_used"])))
                continue
        lg, R = pd.to_numeric(r["logg_hdr"], errors="coerce"), pd.to_numeric(r["rad_hdr"], errors="coerce")
        if np.isfinite(lg) and np.isfinite(R) and R > 0:
            out[r["star"]] = dict(src="TIC", rho_cat=float(D.rho_from_logg(lg, R)), s_cat=c["TIC"]["sigma_used"],
                                  R_cat=float(R), sR=cr["TIC"]["sigma_used"])
        else:
            out[r["star"]] = dict(src="none")
    return out


def patch(ST, PER):
    import v3_dev_rerun as VR
    orig_assemble = VR.assemble

    def lc_density_v3b(s, L, grm, key):
        star = key[1]
        st = ST.get(star, {"src": "none"})
        if st["src"] == "none":
            return "CANNOT_RUN", "no FLAME or TIC stellar values (v3b)"
        rho, err = float(L.rho_fit), float(L.rho_fit_err)
        if not (np.isfinite(rho) and np.isfinite(err) and rho > 0):
            return "CANNOT_RUN", "no transit density from the fit"
        P = PER.get(star, np.inf)          # unknown period → prior applied (the more lenient case is not assumed)
        stat, lo, hi = S.v3b_density(rho, err, st["rho_cat"], st["s_cat"], P if np.isfinite(P) else 99.0)
        ratio = rho / st["rho_cat"]
        sig = abs(np.log(ratio)) / np.sqrt((err / rho) ** 2 + st["s_cat"] ** 2)
        return stat, f"transit / catalog = {ratio:.2f} ({sig:.1f}σ) [v3b, {st['src']}; allowed ln range {lo:.2f}…{hi:.2f}]"

    def assemble_v3b(v2row, *a, **k):
        s = orig_assemble(v2row, *a, **k)
        st = ST.get(v2row["star"], {"src": "none"})
        rprs, rerr = pd.to_numeric(v2row.get("Rp/Rs"), errors="coerce"), pd.to_numeric(v2row.get("Rp/Rs_err"), errors="coerce")
        if not np.isfinite(rprs):
            return s                                             # no fit: keep CANNOT_RUN from the baseline
        if st["src"] == "none":
            s.update(size_status="CANNOT_RUN", rp_jup=np.nan)
        else:
            stat, rp = S.v3b_size(rprs, rerr, v2row.get("flags", ""), st["R_cat"], st["sR"])
            s.update(size_status=stat, rp_jup=rp)
        return s

    A.lc_density = lc_density_v3b
    VR.assemble = assemble_v3b


def run(limit_stars=None):
    if os.path.exists(f"{OUTDIR}/ADOPTION.md"):
        sys.exit(f"Refusing: already run ({OUTDIR}/ADOPTION.md)")
    if limit_stars is None and not os.path.exists(SIMJSON):
        sys.exit(f"Refusing: simulation summary missing ({SIMJSON})")
    os.makedirs(OUTDIR, exist_ok=True)
    shutil.copy(f"{A.OUT2}/lc.csv", f"{OUTDIR}/lc.csv")        # verdict() reads lc.csv from OUT2
    ST = stellar_table()
    PER = {k: float(v) for k, v in A.p_hints().items()}
    patch(ST, PER)
    if limit_stars:
        s0 = A.stars
        A.stars = lambda: s0().head(limit_stars)
    A.OUT2 = OUTDIR
    import contextlib, io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        A.verdict(16, 2, True, 4, 16)                            # same call as the 2026-12-02 scorecard
    v = pd.read_csv(f"{OUTDIR}/verdicts.csv")
    if limit_stars:
        print(f"test: {len(v)} stars, errors {int((v.v3_class == 'ERROR').sum())}, "
              f"not testable {int((v.v3_class == 'NOT_TESTABLE').sum())}")
        return
    ok = v[v.v3_class.isin(["planet candidate", "needs follow-up", "likely false positive"])]
    pl_, fp = ok[ok.is_planet], ok[~ok.is_planet]
    n_pl_fp = int((pl_.v3_class == "likely false positive").sum())
    n_pl_c = int((pl_.v3_class == "planet candidate").sum())
    n_fp_c = int((fp.v3_class == "likely false positive").sum())
    sim = json.load(open(SIMJSON))
    L_ = pd.read_csv(f"{OUTDIR}/lc.csv")
    n_used = int(pd.to_numeric(L_.dens_n, errors="coerce").max())
    a1 = bool(sim["A1"] and sim["complete"] and sim["n_max"] is not None and sim["n_max"] >= n_used)
    r3 = bool(sim["R3_case"])
    a2 = n_pl_fp <= A2_MAX
    a3 = n_pl_c >= A3_PL and n_fp_c >= A3_FP and (n_pl_c > A3_PL or n_fp_c > A3_FP)
    adopt = a1 and r3 and a2 and a3
    P_ = lambda x: "PASS" if x else "FAIL"
    L = [f"# Density v3b — adoption decision ({time.strftime('%Y-%m-%d %H:%M')})", "",
         "Rules: docs/design_density_v3b.md §5 (FINAL, bdbe7a1). Run once; nothing changed after seeing results.", "",
         f"Dev stars scored: {len(ok)} ({len(pl_)} planets, {len(fp)} false positives); errors "
         f"{int((v.v3_class == 'ERROR').sum())}.", "",
         "| rule | measured | limit | result |", "|---|---|---|---|",
         f"| A1 simulation R1, R2, R4, S1 at the N used | sim N_max = {sim['n_max']}, S1 {'pass' if sim['S1_all'] else 'fail'}; "
         f"dev density fits use up to {n_used} sectors | N_max ≥ {n_used} and all pass | {P_(a1)} |",
         f"| R3 simulation gives v3b a case | {'current rule fails R1 somewhere' if r3 else 'current rule passes R1 everywhere'} | must fail somewhere | {P_(r3)} |",
         f"| A2 planets → likely FP | {n_pl_fp}/{len(pl_)} | ≤ {A2_MAX} | {P_(a2)} |",
         f"| A3 planets as candidate | {n_pl_c}/{len(pl_)} | ≥ {A3_PL} | |",
         f"| A3 fakes caught (likely FP) | {n_fp_c}/{len(fp)} | ≥ {A3_FP} | |",
         f"| A3 both, one strictly better | | | {P_(a3)} |", "",
         f"**Decision: {'ADOPT density v3b' if adopt else 'NOT adopted — v3 keeps the current density and size checks'}**", "",
         "Full scorecard (v2, baseline, 2026-12-01, this run) in SUMMARY.md next to this file. The 2026-12-02 scorecard "
         "(the comparison for A2/A3) is results/allsectors_dev_rerun_2026-12-02/SUMMARY.md."]
    open(f"{OUTDIR}/ADOPTION.md", "w").write("\n".join(L) + "\n")
    json.dump(dict(A1=a1, R3=r3, A2=a2, A3=a3, adopt=adopt, planets_fp=n_pl_fp, planets_cand=n_pl_c,
                   fakes_caught=n_fp_c), open(f"{OUTDIR}/adoption.json", "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run()
    elif sys.argv[1] == "test":
        run(limit_stars=int(sys.argv[2]) if len(sys.argv) > 2 else 5)
