"""All-sectors download for the dev stars (Julien 2026-11-30: "start the all-sectors downloads to ExoData. Look
stars up by position, not TIC number"). Download only: nothing here feeds a check. Before the extra sectors are
used in any check, the pixel check's "2 sectors agree" rule and the tier thresholds are re-validated with rules
committed first (sims/allsectors_revalidation_sim.py).

    python scripts/allsectors_download.py            → results/allsectors_download_2026-11-30/status.csv (resumable)
    (normally started by scripts/allsectors_run.sh, which also starts scripts/usb_reset_watch.py)

Stars: the 448 scored dev stars of the version-3 dev rerun (results/v3_dev_verdict_2026-11-30_e3/verdicts.csv;
dev and blind_v2 only — blind_v3 is never read). Position: TIC catalogue coordinates (by TIC ID for "TIC n" stars,
nearest-brightest TIC within 2″ for named stars). Products: SPOC 2-min target-pixel files and light curves whose
target position is within 3″ of the star (so data filed under a duplicate TIC entry is found).

Two modes (Julien 2026-11-30, second try on the SanDisk):
  DRIVE mode ("gentle"): files go into ExoData/lightkurve_cache (the verified copy of the Mac cache), so sectors
    already there are skipped. One star at a time, at most CHUNK = 3 files per write, os.sync() after every chunk,
    then a pause. While writing, OUTD/phase says "write"; the USB watcher (scripts/usb_reset_watch.py) treats a
    reset during a write (or within WRITE_GRACE s after its sync) as a write-time reset: it creates
    OUTD/DRIVE_STOPPED and kills this process at once. Resets at other times are only logged.
    A drive that goes missing (exit 75) also creates DRIVE_STOPPED.
  MAC mode (process-and-delete), used whenever OUTD/DRIVE_STOPPED exists — never goes back to the drive (that
    needs Julien's OK) and never reads it either:
    - light curves go into the Mac cache ~/.lightkurve/cache and are kept only while the Mac stays above
      MAC_FLOOR_GB + margin free; otherwise skipped (recorded);
    - pixel files are downloaded one at a time to OUTD/_tpf_tmp, measured with the existing pixel-check
      measurement (v3_pixel_check.pixel_v3 → sector_rows, unchanged; one sector at a time), the raw per-sector
      numbers appended to OUTD/pixel_sectors.csv, and the file deleted (only that temporary folder is deleted;
      nothing that was already on the Mac is ever deleted). These numbers are saved as results only; no check
      uses them until the re-validation has passed and Julien says so.
Status saved after every star.
"""
import os, sys, time, socket, shutil, warnings
warnings.filterwarnings("ignore"); socket.setdefaulttimeout(120)
sys.path[:0] = [".", "scripts"]
import numpy as np
import pandas as pd
import exodata as X

OUTD = os.environ.get("ALLSEC_OUT", "results/allsectors_download_2026-11-30")
STATUS = os.path.join(OUTD, "status.csv")
PHASE = os.path.join(OUTD, "phase")
STOPFLAG = os.path.join(OUTD, "DRIVE_STOPPED")
PIDFILE = os.path.join(OUTD, "downloader.pid")
PIXCSV = os.path.join(OUTD, "pixel_sectors.csv")
TMP = os.path.join(OUTD, "_tpf_tmp")
MAC_CACHE = os.path.expanduser("~/.lightkurve/cache")
PREP = os.environ.get("ALLSEC_PREP", "")          # folder of fitted parameters (v3dev/*.npz), Mac mode only
RADIUS = 3.0              # arcsec
CHUNK = 3                 # files per drive write (gentle)
PAUSE = 3                 # s after each drive chunk
WRITE_GRACE = 10          # s after sync still counted as "writing"
STOP_FREE_GB = 700        # drive: stop when free space falls below this (protects the drive's owner)
MAC_FLOOR_GB, MAC_MARGIN_GB = 8.0, 0.6
COLS = ["mode", "kind", "star", "ra", "dec", "n_tpf", "n_lc", "targets", "sectors", "tpf_new", "lc_new",
        "tpf_measured", "lc_skipped_space", "gb_new", "seconds", "note", "error"]


def drive_mode():
    return not os.path.exists(STOPFLAG)


def set_phase(s):
    with open(PHASE + ".tmp", "w") as f:
        f.write(f"{s} {time.time():.1f}\n")
    os.replace(PHASE + ".tmp", PHASE)


def stop_drive(reason):
    if not os.path.exists(STOPFLAG):
        with open(STOPFLAG, "w") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {reason}\n")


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


def rel(row):
    return os.path.join("mastDownload", "TESS", str(row["obs_id"]), str(row["productFilename"]))


def size_gb(row):
    try:
        return float(row["size"]) / 1e9
    except Exception:
        return 0.0


def fetch_drive(sr):
    """Gentle drive writes: ≤ CHUNK files, sync, pause. Returns (new files, GB)."""
    new, gb = 0, 0.0
    for i in range(0, len(sr), CHUNK):
        X.require()
        part = sr[i:i + CHUNK]
        missing = [j for j in range(len(part)) if not os.path.exists(os.path.join(X.LK_CACHE, rel(part.table[j])))]
        if not missing:
            continue
        with open(os.path.join(OUTD, "last_write.txt"), "w") as f:      # files being written (suspect if a reset hits)
            f.write("\n".join(rel(part.table[j]) for j in missing) + "\n")
        set_phase("write")
        part[missing].download_all(download_dir=X.LK_CACHE)
        os.sync()
        set_phase("after_write")            # watcher still counts WRITE_GRACE s after this as writing
        new += len(missing); gb += sum(size_gb(part.table[j]) for j in missing)
        time.sleep(PAUSE)
    set_phase("idle")
    return new, gb


def mac_free_gb():
    return shutil.disk_usage(os.path.expanduser("~")).free / 1e9


def fetch_lc_mac(sr):
    """Light curves into the Mac cache, kept only while the Mac stays above the floor. Returns (new, GB, skipped)."""
    new, gb, skipped = 0, 0.0, 0
    for j in range(len(sr)):
        row = sr.table[j]
        if os.path.exists(os.path.join(MAC_CACHE, rel(row))):
            continue
        if mac_free_gb() - max(size_gb(row), 0.01) < MAC_FLOOR_GB + MAC_MARGIN_GB:
            skipped += 1
            continue
        sr[j].download(download_dir=MAC_CACHE)
        new += 1; gb += size_gb(row)
    return new, gb, skipped


def star_inputs(star):
    from v3_pixel_dev import star_inputs as si
    return si(PREP, star)


def measure_tpf_mac(star, kind, sr):
    """Process-and-delete: one pixel file at a time → raw per-sector numbers → delete. Returns (measured, GB, skipped)."""
    from v3_pixel_dev import neighbours
    from v3_pixel_check import pixel_v3, sector_rows
    if not PREP or not os.path.exists(os.path.join(PREP, star.replace(" ", "_") + ".npz")):
        return 0, 0.0, len(sr)                    # no fitted parameters → nothing to measure, nothing downloaded
    inp = star_inputs(star)
    nb, n, gb, skipped = None, 0, 0.0, 0
    for j in range(len(sr)):
        row = sr.table[j]
        if os.path.exists(os.path.join(MAC_CACHE, rel(row))):
            continue                               # already on the Mac
        if mac_free_gb() - max(size_gb(row), 0.3) < MAC_FLOOR_GB + MAC_MARGIN_GB:
            skipped += 1
            continue
        shutil.rmtree(TMP, ignore_errors=True)
        try:
            tpf = sr[j].download(download_dir=TMP)
            if nb is None:
                nb = neighbours(tpf)
            tic = int(tpf.hdu[0].header["TICID"])
            r = pixel_v3([tpf], tic, inp["t0"], inp["P"], inp["T14"], inp["depth"], nb, version=2)
            rows = [dict(star=star, kind=kind, obs_id=str(row["obs_id"]), tpf_tic=tic, **x) for x in sector_rows(r)]
            pd.DataFrame(rows).to_csv(PIXCSV, mode="a", header=not os.path.exists(PIXCSV), index=False)
            n += 1; gb += size_gb(row)
        finally:
            shutil.rmtree(TMP, ignore_errors=True)    # only our own temporary folder
    return n, gb, skipped


def main():
    import lightkurve as lk
    os.makedirs(OUTD, exist_ok=True)
    with open(PIDFILE, "w") as f:
        f.write(str(os.getpid()))
    if drive_mode():
        X.require()
    d = pd.read_csv("results/v3_dev_verdict_2026-11-30_e3/verdicts.csv")
    d = d[d.tier.notna()]                     # the 448 scored stars
    done = set()
    if os.path.exists(STATUS):
        s = pd.read_csv(STATUS)
        done = set(s[s.error.isna()].star)    # stars with an error are tried again
    todo = [r for r in d.itertuples() if r.star not in done]
    if os.environ.get("ALLSEC_ONLY"):         # test runs only
        todo = [r for r in todo if r.star == os.environ["ALLSEC_ONLY"]]
    print(time.strftime("%H:%M"), f"{'DRIVE' if drive_mode() else 'MAC'} mode: {len(d)} stars, {len(done)} done, "
          f"{len(todo)} to go", flush=True)
    for r in todo:
        mode = "drive" if drive_mode() else "mac"
        if mode == "drive":
            X.require()
            if X.free_gb() < STOP_FREE_GB:
                print(time.strftime("%H:%M"), f"drive free space below {STOP_FREE_GB} GB — stopping", flush=True)
                return
        elif mac_free_gb() < MAC_FLOOR_GB + MAC_MARGIN_GB:
            print(time.strftime("%H:%M"), f"Mac free space {mac_free_gb():.1f} GB — stopping", flush=True)
            return
        t0 = time.time()
        rec = dict(mode=mode, kind=r.kind, star=r.star)
        try:
            ra, dec = position(r.star)
            pos = f"{ra} {dec}"
            tp = near(lk.search_targetpixelfile(pos, radius=RADIUS, author="SPOC", exptime=120))
            lc = near(lk.search_lightcurve(pos, radius=RADIUS, author="SPOC", exptime=120))
            rec.update(ra=ra, dec=dec, n_tpf=len(tp), n_lc=len(lc),
                       targets=" ".join(sorted({str(x) for x in tp.table["target_name"]})) if len(tp) else "",
                       sectors=" ".join(str(s) for s in sorted({int(x) for x in tp.table["sequence_number"]})) if len(tp) else "")
            if mode == "drive":
                a, ga = fetch_drive(lc); b, gbb = fetch_drive(tp)
                rec.update(lc_new=a, tpf_new=b, gb_new=round(ga + gbb, 3))
            else:
                a, ga, sa = fetch_lc_mac(lc); b, gbb, sb = measure_tpf_mac(r.star, r.kind, tp)
                rec.update(lc_new=a, tpf_measured=b, lc_skipped_space=sa, tpf_new=0, gb_new=round(ga + gbb, 3),
                           note=f"{sb} pixel files skipped (space or no fit)" if sb else None)
        except X.DriveMissing:
            raise
        except Exception as e:
            rec["error"] = f"{type(e).__name__}: {e}"[:200]
        rec["seconds"] = round(time.time() - t0)
        pd.DataFrame([rec]).reindex(columns=COLS).to_csv(STATUS, mode="a", header=not os.path.exists(STATUS), index=False)
        print(time.strftime("%H:%M"), mode, r.star if r.kind == "known planet" else "(dev star)",
              f"tpf {rec.get('n_tpf')} lc {rec.get('n_lc')} new {rec.get('tpf_new')}+{rec.get('lc_new')} "
              f"measured {rec.get('tpf_measured', 0)} {rec.get('gb_new', 0)} GB {rec['seconds']}s "
              f"{rec.get('note') or ''} {rec.get('error') or ''}", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    try:
        main()
    except X.DriveMissing as e:
        stop_drive(f"drive missing: {e}")
        print(time.strftime("%H:%M"), "DRIVE MISSING — drive work stopped, switching to Mac mode:", e, flush=True)
        sys.exit(X.EXIT_DRIVE_MISSING)
    finally:
        try:
            set_phase("stopped")
        except OSError:
            pass
