"""Prepare dev light curves for the v3 light-curve checks (design (b) secondary, (a) odd/even).
No v3 check is computed here. For every dev target (dev_set.py: known planets, v1 FPs, dev_v2,
dev_v3, blind_v2 — dev data since D1), run the frozen v2 pipeline (pipeline.analyze_star, same
call as regression.row_for: 2 sectors, period hint, vet=False) and save the cleaned light curve
and fitted parameters, so v2 and v3 checks can be compared on identical data.
blind_v3 is never touched (asserted).

    python scripts/v3_dev_prep.py OUTDIR [WORKERS]
Saves OUTDIR/<star>.npz (t, f, sector, popt, teff, logg, rad, n_sectors) and OUTDIR/index.csv.
"""
import os, sys, io, contextlib, warnings, socket
socket.setdefaulttimeout(120)
warnings.filterwarnings("ignore")
sys.path.insert(0, ".")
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
    outdir, (star, P, kind, toi, comment) = args
    out = fname(outdir, star)
    rec = {"star": star, "kind": kind, "TOI": toi, "P_hint": P}
    if os.path.exists(out):
        rec["status"] = "ok (cached)"
        return rec
    import pipeline as pl
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            r = pl.analyze_star(star, n_sectors=2, verbose=False, vet=False, period_hint=P)
        lc = r["lc"]
        popt = np.array([r[n][0] for n in pl.PARAM_NAMES], float)
        sec = np.asarray(lc["sector"]) if "sector" in lc.colnames else np.zeros(len(lc), int)
        si = r["star_info"]
        np.savez_compressed(out, t=np.asarray(lc.time.value, float), f=np.asarray(lc.flux.value, float),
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
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    os.makedirs(outdir, exist_ok=True)
    jobs = [(outdir, t) for t in targets()]
    rows = []
    with Pool(workers) as p:
        for i, rec in enumerate(p.imap_unordered(one, jobs)):
            rows.append(rec)
            if (i + 1) % 25 == 0:
                print(f"{i + 1}/{len(jobs)}", flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(outdir, "index.csv"), index=False)
    print("done", pd.DataFrame(rows)["status"].str.slice(0, 5).value_counts().to_dict())
