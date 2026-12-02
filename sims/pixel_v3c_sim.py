"""Pixel check VERSION 3 (combined multi-sector offset) — ONE attempt, PRE-REGISTERED RULES, committed before any run.

Why: version 2 ("off target in ≥ 2 usable sectors") failed P1 at 4, 8 and 16 sectors (planets wrongly FAIL 2.4 / 8.6 /
21.3%; sims/allsectors_revalidation_sim.py, results/allsectors_pixel_sim_2026-11-30.csv), because each usable sector
of a real planet reads "off" ~10.7% of the time and 2-of-N grows with N. Julien 2026-12-01 (DEVLOG): "Amending the
'no further attempts' rule for the pixel check: one attempt at a multi-sector design, decided after the P1 failure and
before any result. If it fails any rule at any sector count (2, 4, 8, 16), the pixel check stays at the current
2-sector version."

Method: scripts/v3_pixel_check.pixel_v3(..., version=3) → combine_v3 (design in that module's docstring). Per-sector
measurement and "usable" test unchanged; all usable sectors combined into one sky-frame offset with a per-sector
systematic σ_sys = 0.19 px / 2.448 = 0.078 px per axis (from the dev 0.19 px floor, fixed before this run);
FAIL = ≥ 2 combined sectors, combined offset > 0.19 px, p < 0.001, and the sectors consistent (p ≥ 0.001).

Simulated stars: exactly the star model of sims/pixel_v3_sim.py (settings, jitter, PSF error, per-sector target-position
error, field, NEBs) and the sector layout of sims/allsectors_revalidation_sim.py Part P (sector k uses the same model
draw per sector). Sector counts N = 2, 4, 8, 16. 1,000 planets + 1,000 NEBs per N.
NEW seeds: 230,000,000 + N·1,000,000 + i (NEBs + 500,000). Smoke test: 993,000,000+ (never used for results).

PRE-REGISTERED RULES (same limits as the original pixel validation and Part P):
  P1. Planets on the target: FAIL ≤ 1% (of all simulated planets at that N).
  P2. NEBs with true separation ≥ 0.4 px and difference-image S/N ≥ 10 in at least 2 sectors: FAIL ≥ 85%.
  P3. Source match: the eclipsing neighbour is the matched star in ≥ 80% of NEBs that FAIL.
DECISION (fixed now): version 3 is adopted only if P1, P2 and P3 all PASS at every N in (2, 4, 8, 16); then the pixel
check uses version 3 with up to 16 sectors (more sectors: the 16 with the most transits, ties lower sector number,
coverage only). If ANY rule fails at ANY N, version 3 is not used and the pixel check stays at version 2 with 2
sectors. No further attempt. Nothing is changed after seeing results; a failed rule is recorded as is.
Reported (no rule): WEAK and CANNOT_RUN rates per N, median combined offset error.

    python sims/pixel_v3c_sim.py run [WORKERS]   → results/pixel_v3c_sim_2026-12-01.csv (resumable; PAUSE_SIMS aware)
    python sims/pixel_v3c_sim.py smoke           → 2 planets + 2 NEBs at N = 4 on smoke seeds, timing only
    python sims/pixel_v3c_sim.py summary         → sims/pixel_v3c_sim_results_2026-12-01.md (+ prints N_max)
"""
import os, sys, time
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
sys.path[:0] = [".", "scripts", "sims"]
import numpy as np
import pandas as pd

DATE = "2026-12-01"
OUT = f"results/pixel_v3c_sim_{DATE}.csv"
MD = f"sims/pixel_v3c_sim_results_{DATE}.md"
NS = (2, 4, 8, 16)
N_PL = N_NEB = 1000
SEED0, SEED_SMOKE = 230_000_000, 993_000_000


def one(args):
    seed, neb, n = args
    import warnings; warnings.filterwarnings("ignore")
    import pixel_v3_sim as S
    from v3_pixel_check import pixel_v3
    rng = np.random.default_rng(seed)
    s = S.draw(rng, neb)
    w = S.make_wcs(150.0, 20.0)
    nb = []
    for st in s["stars"]:
        ra, dec = w.pixel_to_world_values(st["x"], st["y"])
        nb.append(dict(tic=st["tic"], ra=float(ra), dec=float(dec), tmag=st["tmag"]))
    tpfs = [S.sector(rng, s, k) for k in range(n)]
    rec = dict(seed=seed, n_sec=n, kind="NEB" if neb else "planet", Tmag=s["T"], P=s["P"], depth=s["d_obs"],
               sep_px=s["sep"], error="")
    t1 = time.time()
    try:
        r = pixel_v3(tpfs, 1, s["t0"], s["P"], s["T14"], s["d_obs"], nb, version=3)
        snr = sorted([x["diff_snr"] if x else 0.0 for x in r["sectors"]], reverse=True)
        v = r.get("v3", {})
        rec.update(status=r["status"], snr_2nd=snr[1] if len(snr) > 1 else 0.0,
                   n_usable=v.get("n_usable", 0), n_comb=v.get("n_comb", 0), comb_off_px=v.get("off_px", np.nan),
                   comb_off_err=v.get("off_err", np.nan), p_off=v.get("p_off", np.nan), p_cons=v.get("p_cons", np.nan),
                   match_tic=r["match"]["tic"] if r["match"] else np.nan)
    except Exception as e:
        rec.update(status="ERROR", error=f"{type(e).__name__}: {e}"[:150])
    rec["runtime_s"] = time.time() - t1
    return rec


def jobs(smoke=False):
    J = []
    for n in ((4,) if smoke else NS):
        b = (SEED_SMOKE if smoke else SEED0) + n * 1_000_000
        npl = 2 if smoke else N_PL
        J += [(b + i, False, n) for i in range(npl)] + [(b + 500_000 + i, True, n) for i in range(npl)]
    return J


def rules(g):
    pl, nb = g[g.kind == "planet"], g[g.kind == "NEB"]
    p1 = (pl.status == "FAIL").mean()
    sub = nb[(nb.sep_px >= 0.4) & (nb.snr_2nd >= 10)]
    p2 = (sub.status == "FAIL").mean()
    f = nb[nb.status == "FAIL"]
    p3 = (f.match_tic == 2).mean()
    return dict(P1=(p1, len(pl), p1 <= 0.01, "≤ 1%"), P2=(p2, len(sub), p2 >= 0.85, "≥ 85%"),
                P3=(p3, len(f), p3 >= 0.80, "≥ 80%"))


def summary():
    L = [f"# Pixel check version 3 (combined offset) — one attempt — {DATE}", "",
         "Rules: sims/pixel_v3c_sim.py header (committed before any run).", ""]
    if not os.path.exists(OUT):
        print("not run yet"); return None
    d = pd.read_csv(OUT)
    complete = os.path.exists(OUT + ".complete")
    L += [f"Stars: {len(d)}{'' if complete else ' (NOT complete)'}; errors {int((d.status == 'ERROR').sum())}.", "",
          "| N | rule | measured | n | target | result |", "|---|---|---|---|---|---|"]
    all_ok = complete
    for n in NS:
        g = d[d.n_sec == n]
        if len(g) < N_PL + N_NEB:
            all_ok = False
        if not len(g):
            L.append(f"| {n} | — | not run | | | |"); continue
        for k, (v, m, ok, tgt) in rules(g).items():
            all_ok &= bool(ok)
            L.append(f"| {n} | {k} | {v:.2%} | {m} | {tgt} | {'PASS' if ok else 'FAIL'} |")
    L += ["", "Status shares by N (reported, no rule):", "```",
          pd.crosstab([d.n_sec, d.kind], d.status, normalize="index").round(3).to_string(), "```", "",
          "Median combined offset error (px) by N: " +
          ", ".join(f"{n}: {d[d.n_sec == n].comb_off_err.median():.3f}" for n in NS if (d.n_sec == n).any()), ""]
    nmax = 16 if all_ok else 2
    L.append(f"**N_max (pixel, version 3): {nmax}**" + ("" if all_ok else
             " — version 3 NOT adopted; the pixel check stays at version 2 with 2 sectors"))
    open(MD, "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    return nmax


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "run":
        from allsectors_revalidation_sim import run
        run(one, jobs(), OUT, int(sys.argv[2]) if len(sys.argv) > 2 else 4, lambda j: (j[2], j[0]),
            "pixel v3c (combined offset)")
    elif what == "smoke":
        for j in jobs(smoke=True):
            r = one(j)
            print(r["kind"], r["status"], f"comb {r.get('comb_off_px', np.nan):.3f} ± {r.get('comb_off_err', np.nan):.3f}",
                  r.get("n_comb"), r["error"], f"{r['runtime_s']:.1f}s", flush=True)
    elif what == "summary":
        summary()
