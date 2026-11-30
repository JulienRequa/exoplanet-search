"""Run the v3 pixel check (c) on dev stars: process-and-delete in batches (D4). NOT RUN YET —
each batch needs Julien's OK, and the script refuses to start without --approved.

    python scripts/v3_pixel_dev.py PREP_DIR OUTDIR --batch FIRST:LAST --approved

PREP_DIR: output of scripts/v3_dev_prep.py (fitted parameters per star; blind_v3 is never in it).
For each dev star in the batch (index range in v3_dev_prep.targets() order):
  1. download ≤ 2 SPOC 2-min target pixel files (first two distinct sectors) into OUTDIR/_tpf_tmp
     (a folder of its own, NOT ~/.lightkurve; the survivors' kept pixel files are never touched);
  2. run v3_pixel_check.pixel_v3; save the difference and out-of-transit images and the results to
     OUTDIR/<star>.npz, one row to OUTDIR/pixel_v3.csv (status under version 1 and version 2 rules), and
     every sector's raw measurements (offset, error, S/N, usable or not, source and target positions,
     source match) to OUTDIR/sectors.csv, so any version of the rules can be re-scored without the files;
  3. delete OUTDIR/_tpf_tmp (only that folder) before the next star.
Disk guard: stops if free space would fall below 8 GB + 1 GB margin.
"""
import os, sys, shutil, socket, warnings, argparse
warnings.filterwarnings("ignore")
sys.path.insert(0, "."); sys.path.insert(0, "scripts")
socket.setdefaulttimeout(120)
import numpy as np
import pandas as pd

FLOOR_GB, MARGIN_GB = 8.0, 1.0


def free_gb(path):
    return shutil.disk_usage(path).free / 1e9


def star_inputs(prep, star):
    import pipeline as pl
    from report_cards import t14
    z = np.load(os.path.join(prep, star.replace(" ", "_") + ".npz"))
    p = z["popt"]
    inc = np.degrees(np.arccos(min(p[4] / p[3], 1.0)))
    return dict(t0=float(p[0]), P=float(p[1]), T14=float(t14(p[1], p[2], p[3], p[4], inc)),
                depth=float(1 - pl.transit_model(np.array([p[0]]), *p)[0]))


def tpfs_for(star, tmp, n=2):
    import lightkurve as lk
    sr = lk.search_targetpixelfile(star, mission="TESS", author="SPOC", exptime=120)
    seen, keep = set(), []
    for i, m in enumerate(sr.table["mission"]):
        if str(m) not in seen:
            seen.add(str(m)); keep.append(i)
    return list(sr[keep[:n]].download_all(download_dir=tmp)) if keep else []


def neighbours(tpf):
    import astropy.units as u
    from astropy.coordinates import SkyCoord
    from astroquery.mast import Catalogs
    h = tpf.hdu[0].header
    tt = Catalogs.query_region(SkyCoord(h["RA_OBJ"], h["DEC_OBJ"], unit="deg"), radius=60 * u.arcsec, catalog="TIC")
    return [dict(tic=int(r["ID"]), ra=float(r["ra"]), dec=float(r["dec"]), tmag=float(r["Tmag"])) for r in tt]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prep"); ap.add_argument("out")
    ap.add_argument("--batch", required=True, help="FIRST:LAST index range of dev targets")
    ap.add_argument("--approved", action="store_true", help="Julien approved this batch")
    a = ap.parse_args()
    if not a.approved:
        sys.exit("Refusing to run: pixel downloads need Julien's OK for each batch (D4). Add --approved.")
    from v3_dev_prep import targets
    from v3_pixel_check import pixel_v3, combine, sector_rows
    lo, hi = (int(x) for x in a.batch.split(":"))
    os.makedirs(a.out, exist_ok=True)
    tmp = os.path.join(a.out, "_tpf_tmp")
    csv = os.path.join(a.out, "pixel_v3.csv")
    scsv = os.path.join(a.out, "sectors.csv")
    done = set(pd.read_csv(csv).query("status != 'ERROR'").star) if os.path.exists(csv) else set()   # retry errors
    for star, P, kind, toi, _ in targets()[lo:hi]:
        if star in done or not os.path.exists(os.path.join(a.prep, star.replace(" ", "_") + ".npz")):
            continue
        if free_gb(a.out) < FLOOR_GB + MARGIN_GB:
            print(f"stopping: {free_gb(a.out):.1f} GB free (floor {FLOOR_GB} + {MARGIN_GB} GB)", flush=True)
            break
        rec = dict(star=star, kind=kind, TOI=toi)
        try:
            inp = star_inputs(a.prep, star)
            tpfs = tpfs_for(star, tmp)
            nb = neighbours(tpfs[0]) if tpfs else []
            tic = int(star[4:]) if star.startswith("TIC ") else int(tpfs[0].hdu[0].header["TICID"]) if tpfs else -1
            r = pixel_v3(tpfs, tic, inp["t0"], inp["P"], inp["T14"], inp["depth"], nb)
            srows = [dict(star=star, kind=kind, n_tpf=len(tpfs), **x) for x in sector_rows(r)] or \
                    [dict(star=star, kind=kind, n_tpf=0, usable=False, reason="no TPF")]
            pd.DataFrame(srows).to_csv(scsv, mode="a", header=not os.path.exists(scsv), index=False)
            rec.update(status=r["status"], status_v2=combine(r["sectors"], single_fail=False)[0], detail=r["detail"],
                       match=f"TIC {r['match']['tic']} ({r['match']['dist_px']:.2f} px)" if r["match"] else "")
            imgs = {f"S{s['sector']}_{k}": s[k] for s in r["sectors"] if s for k in ("dimg", "oimg")}
            np.savez_compressed(os.path.join(a.out, star.replace(" ", "_") + ".npz"), **imgs)
        except Exception as e:
            rec.update(status="ERROR", detail=f"{type(e).__name__}: {e}"[:200])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)                 # only our own temporary folder
        cols = ["star", "kind", "TOI", "status", "status_v2", "detail", "match"]       # fixed order (error rows too)
        pd.DataFrame([rec]).reindex(columns=cols).to_csv(csv, mode="a", header=not os.path.exists(csv), index=False)
        print(star if not kind.startswith("blind") else "(blind_v2 star)", rec["status"], flush=True)


if __name__ == "__main__":
    main()
