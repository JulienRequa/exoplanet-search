"""Prepare dev light curves for the v3 light-curve checks (design (b) secondary, (a) odd/even).
No v3 check is computed here. For every dev target (dev_set.py: known planets, v1 FPs, dev_v2,
dev_v3, blind_v2 — dev data since D1), run the frozen v2 pipeline (pipeline.analyze_star, same
call as regression.row_for: 2 sectors, period hint, vet=False) and save the cleaned light curve
and fitted parameters, so v2 and v3 checks can be compared on identical data.
blind_v3 is never touched (asserted).

    python scripts/v3_dev_prep.py OUTDIR [WORKERS] [--raw]
Saves OUTDIR/<star>.npz (t, f, sector, popt, teff, logg, rad, n_sectors) and OUTDIR/index.csv.
--raw (added 2026-11-28 for (a) version 2) also saves the UNCLEANED light curve of every sector
(raw_t, raw_f, raw_fe, raw_sec) and the cleaning mask settings of the final v2 cleaning call
(clean_par = period, t0, duration; stitch = more than one sector), captured by wrapping
pipeline.clean (pipeline.py itself is unchanged), and checks that re-cleaning them with
v3_lc_checks.reclean reproduces the saved cleaned light curve exactly (raw_match in index.csv).
"""
import os, sys, io, contextlib, warnings, socket
socket.setdefaulttimeout(120)
warnings.filterwarnings("ignore")
sys.path.insert(0, "."); sys.path.insert(0, "scripts")
import numpy as np
import pandas as pd
from multiprocessing import Pool


def targets():
    import dev_set
    t = dev_set.targets() + dev_set.dev3_targets() + dev_set.blind_targets()
    b3 = set(pd.read_csv("data/blind_v3.csv")["TIC ID"].astype(int))
    for star, *_ in t:
        if star.startswith("TIC "):
            assert int(star[4:]) not in b3, "a dev target is in blind_v3 — stopping"
    return t


def fname(outdir, star):
    return os.path.join(outdir, star.replace(" ", "_") + ".npz")


def one(args):
    outdir, (star, P, kind, toi, comment), raw = args
    out = fname(outdir, star)
    rec = {"star": star, "kind": kind, "TOI": toi, "P_hint": P}
    if os.path.exists(out):
        rec["status"] = "ok (cached)"
        return rec
    import pipeline as pl
    calls = []
    if raw and not getattr(pl.clean, "_spy", False):
        orig = pl.clean
        def spy(lc, *a, **k):
            if k.get("period") is not None:
                calls.append(tuple(pl.plain(k[n]) for n in ("period", "t0", "duration")))
            return orig(lc, *a, **k)
        spy._spy = True
        spy._calls = calls
        pl.clean = spy
    elif raw:
        calls = pl.clean._calls
        calls.clear()
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            r = pl.analyze_star(star, n_sectors=2, verbose=False, vet=False, period_hint=P)
        lc = r["lc"]
        popt = np.array([r[n][0] for n in pl.PARAM_NAMES], float)
        sec = np.asarray(lc["sector"]) if "sector" in lc.colnames else np.zeros(len(lc), int)
        si = r["star_info"]
        extra = {}
        if raw:
            from v3_lc_checks import preclean, reclean
            lcs = r["raw_lcs"]
            secs = [int(l.meta.get("SECTOR") or j) for j, l in enumerate(lcs)]
            parts = [(np.asarray(l.time.value, float), np.asarray(l.flux.value),
                      np.asarray(l.flux_err.value)) for l in lcs]          # stored precision kept
            cp = np.array(calls[-1], float)
            fmt = lcs[0].time.format
            tt, ff, _ = reclean([preclean(*p_, fmt=fmt) for p_ in parts], secs, *cp, stitch=len(lcs) > 1)
            rec["raw_match"] = bool(np.array_equal(tt, np.asarray(lc.time.value, float))
                                    and np.array_equal(ff, np.asarray(lc.flux.value, float)))
            extra = dict(raw_t=np.concatenate([p_[0] for p_ in parts]), raw_f=np.concatenate([p_[1] for p_ in parts]),
                         raw_fe=np.concatenate([p_[2] for p_ in parts]),
                         raw_sec=np.concatenate([np.full(p_[0].size, s_) for p_, s_ in zip(parts, secs)]),
                         clean_par=cp, stitch=len(lcs) > 1, time_format=np.array(fmt))
        np.savez_compressed(out, **extra, t=np.asarray(lc.time.value, float), f=np.asarray(lc.flux.value, float),
                            sector=sec, popt=popt, flags=np.array(", ".join(r["flags"])),
                            teff=np.nan if si.get("TEFF") is None else si["TEFF"],
                            logg=np.nan if si.get("LOGG") is None else si["LOGG"],
                            rad=np.nan if si.get("RADIUS") is None else si["RADIUS"],
                            n_sectors=r["n_sectors"])
        rec["status"] = "ok"
    except Exception as e:
        rec["status"] = f"error: {type(e).__name__}: {e}"[:200]
    return rec


if __name__ == "__main__":
    outdir = sys.argv[1]
    args = [a for a in sys.argv[2:] if a != "--raw"]
    raw = "--raw" in sys.argv
    workers = int(args[0]) if args else 3
    os.makedirs(outdir, exist_ok=True)
    jobs = [(outdir, t, raw) for t in targets()]
    rows = []
    with Pool(workers) as p:
        for i, rec in enumerate(p.imap_unordered(one, jobs)):
            rows.append(rec)
            if (i + 1) % 25 == 0:
                print(f"{i + 1}/{len(jobs)}", flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(outdir, "index.csv"), index=False)
    print("done", pd.DataFrame(rows)["status"].str.slice(0, 5).value_counts().to_dict())
