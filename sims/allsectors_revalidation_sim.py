"""Re-validation for using MORE THAN 2 SECTORS per star — PRE-REGISTERED RULES, committed before any run
(Julien 2026-11-30: "Before using the extra sectors in any check, re-validate the pixel check's '2 sectors agree'
rule and the tier thresholds, with rules committed first ... run the re-validation simulations if they don't need
the extra data"). Simulated stars only; no real extra-sector data is used. Extra sectors stay download-only until
these results are reported and Julien decides.

    python sims/allsectors_revalidation_sim.py pixel [WORKERS]   → results/allsectors_pixel_sim_2026-11-30.csv (resumable)
    python sims/allsectors_revalidation_sim.py tier  [WORKERS]   → results/allsectors_tier_sim_2026-11-30.csv  (resumable)
    python sims/allsectors_revalidation_sim.py summary           → sims/allsectors_revalidation_results_2026-11-30.md

Why re-validate: both were validated with 2 sectors (tier thresholds: 2 and 4). With N sectors,
  - pixel check (version 2): FAIL = off target in ≥ 2 usable sectors. Each sector has a small chance of a spurious
    "off" on a real planet, so the chance that 2 of N agree by accident grows with N;
  - detection thresholds (normal SNR 11.6, strict 25.5, rule R2): set at a 0.25% false-alarm rate on 2/4 sectors.
    A longer baseline means a finer period grid (more trials), so the false-alarm rate can grow with N.

=== PART P: pixel check, version 2, unchanged (scripts/v3_pixel_check.pixel_v3(..., version=2)) ===
Star model, settings and rules exactly as sims/pixel_v3_sim.py / pixel_v3b_sim.py (same jitter), except the number
of sectors per star: N = 4, 8, 16 (consecutive 27-d sectors, each with its own PSF, jitter and position error, as
the existing model already draws per sector). 1,000 planets + 1,000 NEBs per N; NEW seeds 200,000,000 +
N·1,000,000 + i (NEBs + 500,000).
  P1. Planets on the target: FAIL ≤ 1%.
  P2. NEBs with true separation ≥ 0.4 px and difference-image S/N ≥ 10 in at least 2 sectors: FAIL ≥ 85%.
      (At N = 2 this is the original "both sectors".)
  P3. Source match: the eclipsing neighbour is the matched star in ≥ 80% of NEBs that FAIL.

=== PART T: detection thresholds and noise tiers (sims/two_tier_threshold_sim.py run_star, unchanged) ===
Noise stars (no planet), N = 6, 10, 16 sectors: pairs of consecutive sectors (27 d apart), pairs 350 d apart
(span ≈ 0.35·N years, like TESS revisits). Red noise as the original validation: α from a random dev star's
beta_2h through the same table. 10,000 noise stars per N; NEW seeds 210,000,000 + N·1,000,000 + i.
Each star tiered by its own measured beta_hi (tier_of); false alarm = SNR above its tier's threshold
(normal 11.6, strict 25.5; tier 3 never claimed). f = 0.25% (the adopted rate).
  T1. Overall claimed false alarms / all noise stars: binomial 95% interval reaches ≤ f.
  T2. Per tier (normal, strict): false-alarm rate in the tier ≤ 2f = 0.5%.
  Reported (no gate): tier shares by N; median beta_2h by N.

=== DECISION RULE (fixed now) ===
Each part separately: the largest tested N at which ALL its rules pass (and they pass at every smaller tested N)
becomes that part's maximum number of sectors, N_max. A star with more sectors than N_max uses N_max of them: the
sectors with the most transits (ties: lower sector number) — chosen from coverage only, never from results.
If a part fails at its smallest tested N, that part stays at its validated setup (pixel: 2 sectors; detection:
2–4 sectors). No rule, limit or threshold is changed after seeing results; a failed rule is recorded as is.
Pixel check: no new version of its rules is attempted (pixel_v3b_sim.py: "no further attempts").
"""
import os, sys, time
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
sys.path[:0] = [".", "scripts", "sims"]
import numpy as np
import pandas as pd

DATE = "2026-11-30"
OUT_P = f"results/allsectors_pixel_sim_{DATE}.csv"
OUT_T = f"results/allsectors_tier_sim_{DATE}.csv"
MD = f"sims/allsectors_revalidation_results_{DATE}.md"
N_PIX = (4, 8, 16)
N_TIER = (6, 10, 16)
N_PL = N_NEB = 1000
N_NOISE = 10_000
SEED_P, SEED_T = 200_000_000, 210_000_000
FAR = 0.0025
THR = dict(normal=11.6, strict=25.5)


def starts(n):
    return [350.0 * (i // 2) + 27.0 * (i % 2) for i in range(n)]


# ---------------------------------------------------------------- part P
def pixel_one(args):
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
    try:
        r = pixel_v3(tpfs, 1, s["t0"], s["P"], s["T14"], s["d_obs"], nb, version=2)
        snr = sorted([x["diff_snr"] if x else 0.0 for x in r["sectors"]], reverse=True)
        rec.update(status=r["status"], snr_2nd=snr[1] if len(snr) > 1 else 0.0,
                   n_usable=sum(c != "unusable" for c, _ in r["classes"]),
                   n_off=sum(c == "off" for c, _ in r["classes"]),
                   match_tic=r["match"]["tic"] if r["match"] else np.nan)
    except Exception as e:
        rec.update(status="ERROR", error=f"{type(e).__name__}: {e}"[:150])
    return rec


def pixel_jobs():
    J = []
    for n in N_PIX:
        b = SEED_P + n * 1_000_000
        J += [(b + i, False, n) for i in range(N_PL)] + [(b + 500_000 + i, True, n) for i in range(N_NEB)]
    return J


def pixel_rules(g):
    pl, nb = g[g.kind == "planet"], g[g.kind == "NEB"]
    p1 = (pl.status == "FAIL").mean()
    sub = nb[(nb.sep_px >= 0.4) & (nb.snr_2nd >= 10)]
    p2 = (sub.status == "FAIL").mean()
    f = nb[nb.status == "FAIL"]
    p3 = (f.match_tic == 2).mean()
    return dict(P1=(p1, len(pl), p1 <= 0.01, "≤ 1%"), P2=(p2, len(sub), p2 >= 0.85, "≥ 85%"),
                P3=(p3, len(f), p3 >= 0.80, "≥ 80%"))


# ---------------------------------------------------------------- part T
def tier_one(job):
    _a, sys.argv = sys.argv, sys.argv[:1]       # multisector_search_sim reads sys.argv at import (as run_star does)
    import multisector_search_sim as M
    sys.argv = _a
    import two_tier_threshold_sim as T
    n = job[1]
    M.STARTS.setdefault(n, starts(n))           # the same dict rednoise_snr_sim.make reads
    return T.run_star(job)


def tier_jobs():
    import two_tier_threshold_sim as T
    devb = pd.read_csv(T.DEVTAB).beta_2h.dropna().values
    J = []
    for n in N_TIER:
        b = SEED_T + n * 1_000_000
        for i in range(N_NOISE):
            rng = np.random.default_rng(b + i)
            db = float(devb[rng.integers(devb.size)])
            J.append(("noise", n, T.beta_to_alpha(db), b + i, {"dev_beta": db}))
    return J


def _ci_low(k, n, z=1.96):
    p = k / n if n else 0.0
    d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d


def tier_rules(g):
    fa = g.apply(lambda r: r.tier in THR and r.snr > THR[r.tier], axis=1)
    k, n = int(fa.sum()), len(g)
    R = dict(T1=(k / n, n, _ci_low(k, n) <= FAR, "95% interval reaches ≤ 0.25%"))
    for t in ("normal", "strict"):
        m = g.tier == t
        r = fa[m].mean() if m.any() else 0.0
        R[f"T2 {t}"] = (r, int(m.sum()), r <= 2 * FAR, "≤ 0.5%")
    return R


# ---------------------------------------------------------------- running
PAUSE_FILE = "results/PAUSE_SIMS"             # created at 3:15 am by scripts/pause_at.sh (Julien 2026-11-30)
PAUSE_LOG = "results/sim_pause_status.csv"
PAUSED_EXIT = 3


def save(rows, out):
    """Atomic checkpoint: a crash or restart can never leave a half-written file."""
    pd.DataFrame(rows).to_csv(out + ".tmp", index=False)
    os.replace(out + ".tmp", out)


def note_pause(name, done, total):
    new = not os.path.exists(PAUSE_LOG)
    with open(PAUSE_LOG, "a") as f:
        f.write(("time,simulation,done,total\n" if new else "") + f"{time.strftime('%Y-%m-%d %H:%M:%S')},{name},{done},{total}\n")


def run(fn, jobs, out, workers, key, name, every=50):
    """Resumable: finished stars are saved (atomically) every `every` stars and skipped on restart (same seeds,
    so a resumed run gives the same results). If PAUSE_FILE exists: save at once and exit with PAUSED_EXIT.
    When all jobs are done, out + '.complete' is written."""
    from multiprocessing import Pool
    rows = []
    if os.path.exists(out):
        rows = pd.read_csv(out).to_dict("records")
        done = {(int(r["n_sec"]), int(r["seed"])) for r in rows}
        jobs = [j for j in jobs if (key(j)) not in done]
        print(f"resuming: {len(done)} done, {len(jobs)} to go", flush=True)
    total = len(rows) + len(jobs)
    if os.path.exists(PAUSE_FILE):
        note_pause(name, len(rows), total); print("pause requested — not starting", flush=True); sys.exit(PAUSED_EXIT)
    with Pool(workers) as p:
        for i, rec in enumerate(p.imap_unordered(fn, jobs, chunksize=2)):
            rows.append(rec)
            if os.path.exists(PAUSE_FILE):
                save(rows, out); note_pause(name, len(rows), total)
                print(time.strftime("%H:%M"), f"PAUSED at a clean checkpoint: {len(rows)}/{total} saved", flush=True)
                p.terminate(); sys.exit(PAUSED_EXIT)
            if (i + 1) % every == 0:
                save(rows, out)
                if (i + 1) % 100 == 0:
                    print(time.strftime("%H:%M"), f"{i + 1}/{len(jobs)}", flush=True)
    save(rows, out)
    open(out + ".complete", "w").write(f"{len(rows)} rows {time.strftime('%Y-%m-%d %H:%M')}\n")
    print("saved", out, flush=True)


def summary():
    L = [f"# More-sector re-validation — {DATE}", "", "Rules: sims/allsectors_revalidation_sim.py header (committed before any run).", ""]
    for part, out, rules, Ns in (("P: pixel check v2", OUT_P, pixel_rules, N_PIX), ("T: detection thresholds", OUT_T, tier_rules, N_TIER)):
        L += [f"## Part {part}", ""]
        if not os.path.exists(out):
            L += ["Not run yet.", ""]; continue
        d = pd.read_csv(out)
        L += [f"Stars: {len(d)}; errors {int((d.get('status', pd.Series(dtype=str)) == 'ERROR').sum() + d.get('error', pd.Series(dtype=str)).notna().sum() * 0)}.", "",
              "| N | rule | measured | n | target | result |", "|---|---|---|---|---|---|"]
        nmax = None
        for n in Ns:
            g = d[d.n_sec == n]
            full = len(g) >= (N_PL + N_NEB if part.startswith("P") else N_NOISE)
            if not len(g):
                continue
            R = rules(g)
            for k, (v, m, ok, tgt) in R.items():
                L.append(f"| {n}{'' if full else ' (partial)'} | {k} | {v:.2%} | {m} | {tgt} | {'PASS' if ok else 'FAIL'} |")
            if full and all(x[2] for x in R.values()) and (nmax is not None or n == Ns[0]):
                nmax = n
            elif full:
                break
        if part.startswith("T") and len(d):
            L += ["", "Tier shares by N (reported):", "```", pd.crosstab(d.n_sec, d.tier, normalize="index").round(3).to_string(), "```"]
        L += ["", f"N_max ({'pixel' if part.startswith('P') else 'detection'}): {nmax if nmax else 'not established (keeps its validated setup)'}", ""]
    open(MD, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    cmd = sys.argv[1]
    w = int(sys.argv[2]) if len(sys.argv) > 2 else 2
    if cmd == "pixel":
        run(pixel_one, pixel_jobs(), OUT_P, w, key=lambda j: (j[2], j[0]), name="pixel re-validation")
    elif cmd == "tier":
        run(tier_one, tier_jobs(), OUT_T, w, key=lambda j: (j[1], j[3]), name="tier re-validation")
    elif cmd == "summary":
        summary()
    elif cmd == "smoke":                       # timing only, seeds 999,000,000+ (not results)
        t = time.time(); r = pixel_one((999_000_000, False, 8)); print("pixel N=8:", r.get("status"), r.get("error"), f"{time.time() - t:.1f}s")
        t = time.time(); r = tier_one(("noise", 10, 0.1, 999_000_001, {})); print("tier N=10:", r.get("tier"), round(r.get("snr", 0), 1), r.get("error"), f"{time.time() - t:.1f}s")
