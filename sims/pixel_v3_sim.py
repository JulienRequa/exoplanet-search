"""Validation simulation for v3 design (c), the pixel (difference-image) check
(scripts/v3_pixel_check.py). Synthetic pixel stamps go through the SAME code as real TPFs
(diffimage_check.sector_result + the v3 decision layer), via a minimal TPF-like object.

    python sims/pixel_v3_sim.py run [WORKERS] [N_PL N_NEB]   → results/pixel_v3_sim_<date>.csv
    python sims/pixel_v3_sim.py smoke                         → small test on separate seeds, not results
    python sims/pixel_v3_sim.py summary                       → sims/pixel_v3_sim_results_<date>.md

PRE-REGISTERED RULES (written 2026-11-28/29 night, committed before any full run; design (c)):
  1. Planets on the target: FAIL ≤ 1% (of all simulated planets).
  2. NEBs with true separation ≥ 0.4 px and difference-image S/N ≥ 10 in both sectors: FAIL ≥ 85%.
  3. Source match: the eclipsing neighbour is the matched star in ≥ 80% of NEBs that FAIL.
  (4. Dev re-check on real dev stars needs pixel files: not part of this simulation.)
  PASS requires 1–3. Also reported (no rule): WEAK and CANNOT_RUN rates, catches by separation
  and brightness difference.

Simulated stars (settings fixed before any run; seeds start at 150,000,000; smoke test uses
990,000,000+ and is never used for results):
  - 11×11 px stamps, 2 sectors of 27 d, 2-min cadence (only cadences within 2·T14 of a transit are
    made; the check uses nothing else). Target Tmag U(8, 14); 15,000·10^(−0.4(T−10)) e⁻/s.
  - PSF ("PRF-like"): Gaussian integrated over pixels, σx, σy each U(0.65, 0.90) px per sector, so
    the check's fixed σ = 0.75 px model is wrong by up to ±15% and slightly elliptical.
  - Pointing jitter: per-cadence shift N(0, j) per axis, j U(0.01, 0.05) px per sector.
  - Target-position error per sector N(0, 0.06 px) per axis (WCS + catalogue). 0.06 px is set from
    the dev go/no-go median planet offset (0.09 px ≈ 1.18 · 0.077 px for a 2-D Gaussian, which also
    includes photon noise); dev data are allowed for development.
  - Background U(100, 400) e⁻ per pixel per cadence; Gaussian photon noise √(counts).
  - Field: Poisson(1.5) catalogue neighbours within 3 px, ΔT U(0, 8) mag (Gaia-like, mid latitude).
  - Period log-U(0.5, 8) d; T14 = 13 h · (P/365 d)^(1/3) · U(0.5, 1.2); 10% ingress/egress.
  - Planets: observed depth log-U(0.05%, 2%) on the target.
  - NEBs: one extra neighbour at separation U(0.1, 2) px, ΔT U(0, 6) mag, eclipsing with the depth
    needed for the observed depth (δ_obs log-U(0.05%, 2%)) after dilution in the SPOC-like aperture
    (pixels with ≥ 1% of the target's light); draws needing an eclipse deeper than 100% are redrawn.
  - Observed depth passed to the source match = the true diluted depth (the light-curve fit's job).
"""
import os, sys, time
sys.path.insert(0, "."); sys.path.insert(0, "scripts")
import numpy as np
import pandas as pd
from types import SimpleNamespace
from scipy.special import erf

SEED0, SEED_SMOKE = 150_000_000, 990_000_000
N_PL, N_NEB = 1000, 1000
NPIX = 11
DATE = "2026-11-28"
OUT = f"results/pixel_v3_sim_{DATE}.csv"
SCALE = 21.0 / 3600


def make_wcs(ra0, dec0):
    from astropy.wcs import WCS
    w = WCS(naxis=2)
    w.wcs.ctype = ["RA---TAN", "DEC--TAN"]
    w.wcs.crval = [ra0, dec0]
    w.wcs.crpix = [6.0, 6.0]                      # 1-based → pixel (5, 5) in 0-based coordinates
    w.wcs.cdelt = [-SCALE, SCALE]
    return w


def render(xs, ys, sx, sy):
    """Pixel-integrated Gaussian for positions xs, ys (arrays, per cadence) → (n, NPIX, NPIX)."""
    e = np.arange(NPIX + 1) - 0.5
    ex = np.diff(0.5 * (1 + erf((e[None, :] - xs[:, None]) / (np.sqrt(2) * sx))), axis=1)
    ey = np.diff(0.5 * (1 + erf((e[None, :] - ys[:, None]) / (np.sqrt(2) * sy))), axis=1)
    return ey[:, :, None] * ex[:, None, :]


def dip(dt, T14, depth):
    a = np.abs(dt)
    tau = 0.1 * T14
    return depth * np.clip((T14 / 2 - a) / tau, 0, 1)


def draw(rng, neb):
    from v3_pixel_check import pix_frac, flux_of
    for _ in range(200):
        T = rng.uniform(8, 14)
        P = float(np.exp(rng.uniform(np.log(0.5), np.log(8))))
        T14 = 13 / 24 * (P / 365) ** (1 / 3) * rng.uniform(0.5, 1.2)
        d_obs = float(np.exp(rng.uniform(np.log(5e-4), np.log(2e-2))))
        tx, ty = 5 + rng.uniform(-0.5, 0.5, 2)
        stars = [dict(tic=1, x=tx, y=ty, tmag=T)]
        for k in range(rng.poisson(1.5)):
            r, a = 3 * np.sqrt(rng.uniform()), rng.uniform(0, 2 * np.pi)
            stars.append(dict(tic=100 + k, x=tx + r * np.cos(a), y=ty + r * np.sin(a), tmag=T + rng.uniform(0, 8)))
        sep = np.nan
        if neb:
            sep, a = rng.uniform(0.1, 2.0), rng.uniform(0, 2 * np.pi)
            stars.append(dict(tic=2, x=tx + sep * np.cos(a), y=ty + sep * np.sin(a), tmag=T + rng.uniform(0, 6)))
        ap = pix_frac(tx, ty, (NPIX, NPIX)) >= 0.01
        share = np.array([flux_of(s["tmag"]) * pix_frac(s["x"], s["y"], (NPIX, NPIX))[ap].sum() for s in stars])
        f = share / share.sum()
        ecl = 2 if neb else 1
        i = [s["tic"] for s in stars].index(ecl)
        d_star = d_obs / f[i]
        if d_star > 1:
            continue
        for s in stars:
            s["depth"] = d_star if s["tic"] == ecl else 0.0
        return dict(T=T, P=P, T14=T14, d_obs=d_obs, stars=stars, ap=ap, sep=sep,
                    dT=(stars[-1]["tmag"] - T) if neb else np.nan, t0=rng.uniform(0, P))
    return None


def sector(rng, s, k, fixed=None):
    """Fake TPF for sector k of star s. fixed: optional overrides of sx, sy, j, werr (tests only)."""
    P, T14, t0 = s["P"], s["T14"], s["t0"]
    lo, hi = 1500.0 + 30 * k, 1527.0 + 30 * k
    n = np.arange(np.ceil((lo - t0) / P), np.floor((hi - t0) / P) + 1)
    cad = 2 / 1440
    off = np.arange(-2 * T14, 2 * T14 + cad / 2, cad)
    t = (t0 + n[:, None] * P + off[None, :]).ravel()
    t = t[(t >= lo) & (t <= hi)]
    sx, sy = rng.uniform(0.65, 0.90, 2)
    j = rng.uniform(0.01, 0.05)
    werr = rng.normal(0, 0.06, 2)
    if fixed:
        sx, sy = fixed.get("sx", sx), fixed.get("sy", sy)
        j, werr = fixed.get("j", j), np.asarray(fixed.get("werr", werr), float)
    jx, jy = rng.normal(0, j, t.size), rng.normal(0, j, t.size)
    bkg = rng.uniform(100, 400)
    dt = (t - t0 + P / 2) % P - P / 2
    img = np.full((t.size, NPIX, NPIX), bkg)
    for st in s["stars"]:
        F = 15000 * 10 ** (-0.4 * (st["tmag"] - 10)) * 120
        lc = F * (1 - dip(dt, T14, st["depth"])) if st["depth"] else np.full(t.size, F)
        img += lc[:, None, None] * render(st["x"] + werr[0] + jx, st["y"] + werr[1] + jy, sx, sy)
    img = img + rng.normal(0, 1, img.shape) * np.sqrt(img)
    w = make_wcs(150.0, 20.0)
    ra, dec = w.pixel_to_world_values(s["stars"][0]["x"], s["stars"][0]["y"])
    tpf = SimpleNamespace(time=SimpleNamespace(value=t), flux=SimpleNamespace(value=img),
                          quality=np.zeros(t.size, int), sector=k + 1, wcs=w, pipeline_mask=s["ap"],
                          hdu=[SimpleNamespace(header={"RA_OBJ": float(ra), "DEC_OBJ": float(dec),
                                                       "PMRA": 0.0, "PMDEC": 0.0})])
    return tpf


def one(args):
    seed, neb, *rest = args
    version = rest[0] if rest else 1                  # pixel check rules version (2: sims/pixel_v3b_sim.py)
    import warnings; warnings.filterwarnings("ignore")
    from v3_pixel_check import pixel_v3
    rng = np.random.default_rng(seed)
    s = draw(rng, neb)
    w = make_wcs(150.0, 20.0)
    nb = []
    for st in s["stars"]:
        ra, dec = w.pixel_to_world_values(st["x"], st["y"])
        nb.append(dict(tic=st["tic"], ra=float(ra), dec=float(dec), tmag=st["tmag"]))
    tpfs = [sector(rng, s, k) for k in range(2)]
    try:
        r = pixel_v3(tpfs, 1, s["t0"], s["P"], s["T14"], s["d_obs"], nb, version=version)
        err = ""
    except Exception as e:
        r, err = None, f"{type(e).__name__}: {e}"[:150]
    rec = dict(seed=seed, kind="NEB" if neb else "planet", Tmag=s["T"], P=s["P"], T14_h=s["T14"] * 24,
               depth=s["d_obs"], sep_px=s["sep"], dT=s["dT"], n_field=len(s["stars"]) - 1 - int(neb), error=err)
    if r is not None:
        rec.update(status=r["status"], detail=r["detail"],
                   snr_min=min([x["diff_snr"] if x else 0.0 for x in r["sectors"]] or [0.0]),
                   match_tic=r["match"]["tic"] if r["match"] else np.nan,
                   classes="|".join(c for c, _ in r["classes"]))
    else:
        rec.update(status="ERROR")
    return rec


def run(workers, n_pl, n_neb, seed0, out, version=1):
    from multiprocessing import Pool
    jobs = [(seed0 + i, False, version) for i in range(n_pl)] + [(seed0 + 500_000 + i, True, version) for i in range(n_neb)]
    rows = []
    with Pool(workers) as p:
        for i, rec in enumerate(p.imap_unordered(one, jobs, chunksize=4)):
            rows.append(rec)
            if (i + 1) % 250 == 0:
                print(time.strftime("%H:%M"), f"{i + 1}/{len(jobs)}", flush=True)
    pd.DataFrame(rows).to_csv(out, index=False)
    print("saved", out)


def rules(d):
    pl, nb = d[d.kind == "planet"], d[d.kind == "NEB"]
    r1 = (pl.status == "FAIL").mean()
    sub = nb[(nb.sep_px >= 0.4) & (nb.snr_min >= 10)]
    r2 = (sub.status == "FAIL").mean()
    f = nb[nb.status == "FAIL"]
    r3 = (f.match_tic == 2).mean()
    return dict(r1=(r1, len(pl), r1 <= 0.01), r2=(r2, len(sub), r2 >= 0.85), r3=(r3, len(f), r3 >= 0.80))


def summary(csv=OUT, out=None, title=None):
    d = pd.read_csv(csv)
    R = rules(d)
    ok = all(v[2] for v in R.values())
    pl, nb = d[d.kind == "planet"], d[d.kind == "NEB"]
    L = [title or f"# v3 (c) pixel check simulation — {DATE}", "", f"Stars: {len(pl)} planets, {len(nb)} NEBs; "
         f"errors {(d.status == 'ERROR').sum()}.", "",
         "| rule | measured | n | target | result |", "|---|---|---|---|---|",
         f"| 1 planets FAIL | {R['r1'][0]:.1%} | {R['r1'][1]} | ≤ 1% | {'PASS' if R['r1'][2] else 'FAIL'} |",
         f"| 2 NEBs ≥ 0.4 px, S/N ≥ 10 caught | {R['r2'][0]:.1%} | {R['r2'][1]} | ≥ 85% | {'PASS' if R['r2'][2] else 'FAIL'} |",
         f"| 3 correct source match | {R['r3'][0]:.1%} | {R['r3'][1]} | ≥ 80% | {'PASS' if R['r3'][2] else 'FAIL'} |",
         "", f"**Overall: {'PASS' if ok else 'FAIL'}** (rules pre-registered in sims/pixel_v3_sim.py)", "",
         "## Status counts", "", "```\n" + d.groupby(["kind", "status"]).size().unstack(fill_value=0).to_string() + "\n```", "",
         "## NEBs caught (FAIL) by separation", ""]
    nb = nb.assign(sep_bin=pd.cut(nb.sep_px, [0.1, 0.2, 0.4, 0.7, 1.0, 1.5, 2.0]),
                   dT_bin=pd.cut(nb.dT, [0, 2, 4, 6]))
    L += [nb.groupby("sep_bin", observed=True).status.apply(lambda s: f"{(s == 'FAIL').mean():.0%} of {len(s)}").to_string(), ""]
    L += ["## NEBs caught (FAIL) by brightness difference ΔT", "",
          nb.groupby("dT_bin", observed=True).status.apply(lambda s: f"{(s == 'FAIL').mean():.0%} of {len(s)}").to_string(), ""]
    out = out or f"sims/pixel_v3_sim_results_{DATE}.md"
    open(out, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "run":
        a = sys.argv[2:]
        run(int(a[0]) if a else 4, int(a[1]) if len(a) > 2 else N_PL, int(a[2]) if len(a) > 2 else N_NEB, SEED0, OUT)
    elif cmd == "smoke":
        sp = sys.argv[2] if len(sys.argv) > 2 else "pixel_smoke.csv"
        run(2, 20, 20, SEED_SMOKE, sp)
    elif cmd == "summary":
        summary(*(sys.argv[2:3]))
