"""All-sectors download for the dev stars (Julien 2026-11-30: "start the all-sectors downloads to ExoData. Look
stars up by position, not TIC number"). Download only: nothing here feeds a check. Before the extra sectors are
used in any check, the pixel check's "2 sectors agree" rule and the tier thresholds are re-validated with rules
committed first (docs/plan_all_sectors_ephemeris.md).

    python scripts/allsectors_download.py            → results/allsectors_download_2026-11-30/status.csv (resumable)

Stars: the 448 scored dev stars of the version-3 dev rerun (results/v3_dev_verdict_2026-11-30_e3/verdicts.csv;
dev and blind_v2 only — blind_v3 is never read). Position: TIC catalogue coordinates (by TIC ID for "TIC n" stars,
nearest-brightest TIC within 2″ for named stars). Products: SPOC 2-min target-pixel files and light curves whose
target position is within 3″ of the star (so data filed under a duplicate TIC entry is found). Files go into
ExoData/lightkurve_cache (the verified copy of the Mac cache), so sectors already downloaded are not fetched again.
One star at a time, at most 15 files per download call; status saved after every star. Stops cleanly with exit 75
if the drive is missing; stops if the drive's free space falls below STOP_FREE_GB (protects the drive's owner).
"""
import os, sys, time, socket, warnings
warnings.filterwarnings("ignore"); socket.setdefaulttimeout(120)
sys.path[:0] = [".", "scripts"]
import numpy as np
import pandas as pd
import exodata as X

OUTD = "results/allsectors_download_2026-11-30"
STATUS = os.path.join(OUTD, "status.csv")
RADIUS = 3.0              # arcsec
CHUNK = 15
STOP_FREE_GB = 700
COLS = ["kind", "star", "ra", "dec", "n_tpf", "n_lc", "targets", "sectors", "tpf_new", "lc_new", "seconds", "error"]


def position(star):
    from astroquery.mast import Catalogs
    import astropy.units as u
    if star.startswith("TIC "):
        t = Catalogs.query_criteria(catalog="Tic", ID=int(star[4:]))
    else:
        t = Catalogs.query_object(star, radius=2 * u.arcsec, catalog="TIC"); t.sort("Tmag")
    return float(t[0]["ra"]), float(t[0]["dec"])


def near(sr):
    if len(sr) == 0:
        return sr
    d = np.asarray(sr.table["distance"], float)
    return sr[d <= RADIUS]


def fetch(sr):
    """Download in chunks; returns how many files were new (not already in the cache)."""
    def have(row):
        return os.path.exists(os.path.join(X.LK_CACHE, "mastDownload", "TESS", str(row["obs_id"]), str(row["productFilename"])))
    new = 0
    for i in range(0, len(sr), CHUNK):
        X.require()
        part = sr[i:i + CHUNK]
        missing = [j for j in range(len(part)) if not have(part.table[j])]
        if missing:
            part[missing].download_all(download_dir=X.LK_CACHE)
            new += len(missing)
    return new


def main():
    import lightkurve as lk
    X.require()
    os.makedirs(OUTD, exist_ok=True)
    d = pd.read_csv("results/v3_dev_verdict_2026-11-30_e3/verdicts.csv")
    d = d[d.tier.notna()]                     # the 448 scored stars
    done = set(pd.read_csv(STATUS).star) if os.path.exists(STATUS) else set()
    todo = [r for r in d.itertuples() if r.star not in done]
    print(time.strftime("%H:%M"), f"{len(d)} stars, {len(done)} done, {len(todo)} to go", flush=True)
    for r in todo:
        X.require()
        if X.free_gb() < STOP_FREE_GB:
            print(time.strftime("%H:%M"), f"drive free space below {STOP_FREE_GB} GB — stopping", flush=True)
            return
        t0 = time.time()
        rec = dict(kind=r.kind, star=r.star)
        try:
            ra, dec = position(r.star)
            pos = f"{ra} {dec}"
            tp = near(lk.search_targetpixelfile(pos, radius=RADIUS, author="SPOC", exptime=120))
            lc = near(lk.search_lightcurve(pos, radius=RADIUS, author="SPOC", exptime=120))
            rec.update(ra=ra, dec=dec, n_tpf=len(tp), n_lc=len(lc),
                       targets=" ".join(sorted({str(x) for x in tp.table["target_name"]})) if len(tp) else "",
                       sectors=" ".join(str(s) for s in sorted({int(x) for x in tp.table["sequence_number"]})) if len(tp) else "")
            rec["lc_new"] = fetch(lc)
            rec["tpf_new"] = fetch(tp)
        except X.DriveMissing:
            raise
        except Exception as e:
            rec["error"] = f"{type(e).__name__}: {e}"[:200]
        rec["seconds"] = round(time.time() - t0)
        pd.DataFrame([rec]).reindex(columns=COLS).to_csv(STATUS, mode="a", header=not os.path.exists(STATUS), index=False)
        print(time.strftime("%H:%M"), r.star if r.kind == "known planet" else "(dev star)",
              f"tpf {rec.get('n_tpf')} lc {rec.get('n_lc')} new {rec.get('tpf_new')}+{rec.get('lc_new')} "
              f"{rec['seconds']}s {rec.get('error', '')}", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    try:
        main()
    except X.DriveMissing as e:
        print(time.strftime("%H:%M"), "DRIVE MISSING — stopped cleanly, progress kept:", e, flush=True)
        sys.exit(X.EXIT_DRIVE_MISSING)
