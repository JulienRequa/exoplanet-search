"""All-sectors download for the dev stars (Julien 2026-11-30). Download only: nothing here feeds a check. Before the
extra sectors are used in any check, the pixel check's "2 sectors agree" rule and the tier thresholds are
re-validated with rules committed first (sims/allsectors_revalidation_sim.py).

    python scripts/allsectors_download.py      → results/allsectors_download_2026-11-30/status.csv (resumable)
    (normally started by scripts/allsectors_run.sh, which also starts scripts/usb_reset_watch.py)

Stars: the 448 scored dev stars of the version-3 dev rerun (results/v3_dev_verdict_2026-11-30_e3/verdicts.csv;
dev and blind_v2 only — blind_v3 is never read).

File lists (speed-up, Julien 2026-11-30 evening): no MAST search per star. The saved sector census
(DATA/sector_census.csv: TIC and SPOC 2-min sectors per star, TIC found by ID or by name within 2″, as before)
plus the per-sector file stamp (DATA/sector_stamps.csv: every SPOC 2-min file of a sector shares one
timestamp and pipeline number; built from the ~22,000 files already cached: one stamp per sector, 108 sectors)
give each file name directly; files are fetched from MAST's download URL. A sector that is not there (HTTP 404)
is recorded and skipped. Stars without census sectors fall back to the position search of the first version
(SPOC 2-min products within 3″ of the TIC position).

Two stars are worked on at once (2 threads), but there is ONE writer: each file is fetched into memory and
checked against its Content-Length, then written under a lock in batches of ≤ CHUNK files (each to a .part file,
fsync, rename; os.sync() after the batch; short pause). A file only appears under its real name when complete,
so a kill never leaves a partial file that would be skipped later.

Two modes (Julien 2026-11-30):
  DRIVE mode: files go into ExoData/lightkurve_cache (the verified copy of the Mac cache), so sectors already
    there are skipped. While a batch is written OUTD/phase says "write"; the USB watcher treats a reset during a
    write (or within 10 s after its sync) as a write-time reset: it creates OUTD/DRIVE_STOPPED and kills this
    process at once. A drive that goes missing also creates DRIVE_STOPPED. Stops below STOP_FREE_GB free.
  MAC mode (process-and-delete), whenever OUTD/DRIVE_STOPPED exists — never goes back to the drive and never
    reads it: light curves into ~/.lightkurve/cache while the Mac stays above 8 + 0.6 GB free; pixel files one at a
    time to OUTD/_tpf_tmp/<thread>, measured with the unchanged pixel measurement (v3_pixel_check.pixel_v3 →
    sector_rows, one sector at a time) using the planet parameters saved in DATA/pixel_inputs.csv (in the repo,
    so a reboot does not lose them), numbers appended to OUTD/pixel_sectors.csv, file deleted. Saved as
    results only; no check uses them.

Pause (Julien: "At 3:15 am, pause cleanly at a star boundary"): with PAUSE_AT="YYYY-MM-DD HH:MM", no new star is
started from that time; stars in progress finish (a star still running PAUSE_GRACE min later stops between
batches and is redone on resume). Then: sync, check nothing on the drive is open by this process and no write
is in progress, write OUTD/SAFE_TO_EJECT.txt, exit PAUSED_EXIT.
End of the list: stars with an error are retried once with a longer timeout (WASP-126 timed out after 600 s).
"""
import os, sys, time, socket, shutil, threading, subprocess, warnings
warnings.filterwarnings("ignore"); socket.setdefaulttimeout(120)
sys.path[:0] = [".", "scripts"]
import numpy as np
import pandas as pd
import requests
import exodata as X

OUTD = os.environ.get("ALLSEC_OUT", "results/allsectors_download_2026-11-30")
DATA = "results/allsectors_download_2026-11-30"          # saved census, stamps, planet parameters
STATUS = os.path.join(OUTD, "status.csv")
PHASE = os.path.join(OUTD, "phase")
STOPFLAG = os.path.join(OUTD, "DRIVE_STOPPED")
PIDFILE = os.path.join(OUTD, "downloader.pid")
PIXCSV = os.path.join(OUTD, "pixel_sectors.csv")
SAFE = os.path.join(OUTD, "SAFE_TO_EJECT.txt")
TMP = os.path.join(OUTD, "_tpf_tmp")
MAC_CACHE = os.path.expanduser("~/.lightkurve/cache")
URL = "https://mast.stsci.edu/api/v0.1/Download/file?uri=mast:TESS/product/"
RADIUS = 3.0              # arcsec, fallback search
CHUNK = 3                 # files per drive write batch
PAUSE = 2                 # s after each batch, inside the writer lock (gentle)
STOP_FREE_GB = 500        # drive: stop below this (Julien 2026-11-30: lowered from 700, then 600)
MAC_FLOOR_GB, MAC_MARGIN_GB = 8.0, 0.6
THREADS = int(os.environ.get("ALLSEC_THREADS", "2"))
TIMEOUT = 600
PAUSE_GRACE = 10          # min
PAUSED_EXIT = 3
COLS = ["mode", "kind", "star", "ra", "dec", "n_tpf", "n_lc", "targets", "sectors", "tpf_new", "lc_new",
        "tpf_measured", "lc_skipped_space", "gb_new", "seconds", "note", "error"]

WRITE_LOCK, CSV_LOCK = threading.Lock(), threading.Lock()
PAUSE_T = None
if os.environ.get("PAUSE_AT"):
    PAUSE_T = time.mktime(time.strptime(os.environ["PAUSE_AT"], "%Y-%m-%d %H:%M"))


class Paused(Exception):
    pass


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


def mac_free_gb():
    return shutil.disk_usage(os.path.expanduser("~")).free / 1e9


# ---------- file lists ----------
STAMPS = pd.read_csv(os.path.join(DATA, "sector_stamps.csv")).set_index("sector")
CENSUS = pd.read_csv(os.path.join(DATA, "sector_census.csv")).set_index("star")
INPUTS = pd.read_csv(os.path.join(DATA, "pixel_inputs.csv")).set_index("star")


def files_from_census(star):
    """([(kind 'tp'/'lc', relative path, url)], targets, sectors) from the saved census, or None."""
    if star not in CENSUS.index:
        return None
    c = CENSUS.loc[star]
    if not isinstance(c.sectors, str) or not c.sectors.strip() or pd.isna(c.tic):
        return None
    out = []
    for s in (int(x) for x in c.sectors.split()):
        oid = f"tess{int(STAMPS.loc[s, 'stamp'])}-s{s:04d}-{int(c.tic):016d}-{int(STAMPS.loc[s, 'scid']):04d}-s"
        for k, suf in (("lc", "_lc.fits"), ("tp", "_tp.fits")):
            out.append((k, f"mastDownload/TESS/{oid}/{oid}{suf}", URL + oid + suf))
    return out, str(int(c.tic)), c.sectors


def files_from_search(star, timeout):
    """Fallback: the first version's position search (SPOC 2-min products within 3″ of the TIC position)."""
    import lightkurve as lk
    from astroquery.mast import Catalogs, conf
    import astropy.units as u
    conf.timeout = timeout
    if star.startswith("TIC "):
        t = Catalogs.query_criteria(catalog="Tic", ID=int(star[4:]))
    else:
        t = Catalogs.query_object(star, radius=2 * u.arcsec, catalog="TIC"); t.sort("Tmag")
    pos = f"{float(t[0]['ra'])} {float(t[0]['dec'])}"
    out, targets, sectors = [], set(), set()
    for k, fn in (("lc", lk.search_lightcurve), ("tp", lk.search_targetpixelfile)):
        sr = fn(pos, radius=RADIUS, author="SPOC", exptime=120)
        if len(sr):
            sr = sr[np.asarray(sr.table["distance"], float) <= RADIUS]
        for row in sr.table:
            p = str(row["productFilename"])
            out.append((k, f"mastDownload/TESS/{row['obs_id']}/{p}", URL + p))
            targets.add(str(row["target_name"])); sectors.add(int(row["sequence_number"]))
    return out, " ".join(sorted(targets)), " ".join(map(str, sorted(sectors)))


def fetch(url, timeout):
    """File contents in memory, checked against Content-Length; None if MAST has no such file."""
    r = requests.get(url, timeout=(60, timeout))
    if r.status_code == 404:
        return None
    r.raise_for_status()
    n = r.headers.get("Content-Length")
    if n is not None and int(n) != len(r.content):
        raise IOError(f"short download {len(r.content)} of {n} bytes")
    return r.content


def write_files(batch, root):
    """batch: [(rel, bytes)]. Writes each to .part, fsync, rename."""
    for rel, data in batch:
        dst = os.path.join(root, rel)
        if root == MAC_CACHE:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
        else:
            X.subdir(os.path.dirname(dst))        # refuses anything outside ExoData
        with open(dst + ".part", "wb") as f:
            f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(dst + ".part", dst)


def flush_drive(batch):
    if not batch:
        return
    with WRITE_LOCK:                                # one writer at a time
        X.require()
        with open(os.path.join(OUTD, "last_write.txt"), "w") as f:   # files being written (suspect if a reset hits)
            f.write("\n".join(r for r, _ in batch) + "\n")
        set_phase("write")
        write_files(batch, X.LK_CACHE)
        os.sync()
        set_phase("after_write")                    # watcher still counts 10 s after this as writing
        time.sleep(PAUSE)


def hard_stop():
    return PAUSE_T is not None and time.time() >= PAUSE_T + PAUSE_GRACE * 60


# ---------- one star ----------
def do_star(r, timeout):
    mode = "drive" if drive_mode() else "mac"
    t0 = time.time()
    rec = dict(mode=mode, kind=r.kind, star=r.star)
    try:
        if mode == "drive":
            X.require()
        lst = files_from_census(r.star)
        how = "census"
        if lst is None:
            lst = files_from_search(r.star, timeout); how = "search"
        files, targets, sectors = lst
        rec.update(n_tpf=sum(k == "tp" for k, _, _ in files), n_lc=sum(k == "lc" for k, _, _ in files),
                   targets=targets, sectors=sectors)
        new = dict(tp=0, lc=0); gb, missing, measured, skipped = 0.0, 0, 0, 0
        if mode == "drive":
            batch = []
            for k, rel, url in files:
                if hard_stop():
                    flush_drive(batch); raise Paused()
                if os.path.exists(os.path.join(X.LK_CACHE, rel)):
                    continue
                data = fetch(url, timeout)
                if data is None:
                    missing += 1; continue
                batch.append((rel, data)); new[k] += 1; gb += len(data) / 1e9
                if len(batch) >= CHUNK:
                    flush_drive(batch); batch = []
            flush_drive(batch)
        else:
            measured, skipped, gb, missing = mac_star(r, files, timeout, new)
        rec.update(tpf_new=new["tp"], lc_new=new["lc"], tpf_measured=measured, lc_skipped_space=skipped,
                   gb_new=round(gb, 3),
                   note=" ".join(x for x in [f"list from {how}", f"{missing} files not on MAST" if missing else ""] if x))
    except (X.DriveMissing, Paused):
        raise
    except Exception as e:
        rec["error"] = f"{type(e).__name__}: {e}"[:200]
    rec["seconds"] = round(time.time() - t0)
    with CSV_LOCK:
        pd.DataFrame([rec]).reindex(columns=COLS).to_csv(STATUS, mode="a", header=not os.path.exists(STATUS), index=False)
        print(time.strftime("%H:%M"), mode, r.star if r.kind == "known planet" else "(dev star)",
              f"tpf {rec.get('n_tpf')} lc {rec.get('n_lc')} new {rec.get('tpf_new')}+{rec.get('lc_new')} "
              f"measured {rec.get('tpf_measured', 0)} {rec.get('gb_new', 0)} GB {rec['seconds']}s "
              f"{rec.get('note') or ''} {rec.get('error') or ''}", flush=True)


def mac_star(r, files, timeout, new):
    """Process-and-delete on the Mac. Returns (pixel files measured, files skipped for space, GB, missing)."""
    import lightkurve as lk
    from v3_pixel_dev import neighbours
    from v3_pixel_check import pixel_v3, sector_rows
    inp = INPUTS.loc[r.star].to_dict() if r.star in INPUTS.index else None
    tmp = os.path.join(TMP, threading.current_thread().name)
    nb, measured, skipped, gb, missing = None, 0, 0, 0.0, 0
    for k, rel, url in files:
        if hard_stop():
            raise Paused()
        if os.path.exists(os.path.join(MAC_CACHE, rel)):
            continue
        if k == "lc":
            if mac_free_gb() - 0.01 < MAC_FLOOR_GB + MAC_MARGIN_GB:
                skipped += 1; continue
            data = fetch(url, timeout)
            if data is None:
                missing += 1; continue
            write_files([(rel, data)], MAC_CACHE); new["lc"] += 1; gb += len(data) / 1e9
        else:
            if inp is None or mac_free_gb() - 0.3 < MAC_FLOOR_GB + MAC_MARGIN_GB:
                skipped += 1; continue
            data = fetch(url, timeout)
            if data is None:
                missing += 1; continue
            shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
            try:
                p = os.path.join(tmp, os.path.basename(rel))
                with open(p, "wb") as f:
                    f.write(data)
                tpf = lk.read(p)
                if nb is None:
                    nb = neighbours(tpf)
                tic = int(tpf.hdu[0].header["TICID"])
                res = pixel_v3([tpf], tic, inp["t0"], inp["P"], inp["T14"], inp["depth"], nb, version=2)
                rows = [dict(star=r.star, kind=r.kind, obs_id=os.path.basename(rel)[:-8], tpf_tic=tic, **x)
                        for x in sector_rows(res)]
                with CSV_LOCK:
                    pd.DataFrame(rows).to_csv(PIXCSV, mode="a", header=not os.path.exists(PIXCSV), index=False)
                measured += 1; gb += len(data) / 1e9
            finally:
                shutil.rmtree(tmp, ignore_errors=True)   # only our own temporary folder
    return measured, skipped, gb, missing


# ---------- run ----------
def worker(queue, timeout, state):
    while True:
        if PAUSE_T is not None and time.time() >= PAUSE_T:
            state["paused"] = True; return
        if state.get("stop") or "missing" in state:
            return
        with CSV_LOCK:
            if not queue:
                return
            r = queue.pop(0)
        if drive_mode():
            try:
                if X.free_gb() < STOP_FREE_GB:
                    print(time.strftime("%H:%M"), f"drive free space below {STOP_FREE_GB} GB — stopping", flush=True)
                    state["stop"] = True; return
            except X.DriveMissing as e:
                state["missing"] = e; return
        elif mac_free_gb() < MAC_FLOOR_GB + MAC_MARGIN_GB:
            print(time.strftime("%H:%M"), f"Mac free space {mac_free_gb():.1f} GB — stopping", flush=True)
            state["stop"] = True; return
        try:
            do_star(r, timeout)
        except Paused:
            print(time.strftime("%H:%M"), "pause: a star was stopped between batches; it is redone on resume", flush=True)
            state["paused"] = True; return
        except X.DriveMissing as e:
            state["missing"] = e; return


def run_pass(rows, timeout):
    state, queue = {}, list(rows)
    ts = [threading.Thread(target=worker, args=(queue, timeout, state), name=f"w{i}") for i in range(THREADS)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    if "missing" in state:
        raise X.DriveMissing(str(state["missing"]))
    return state


def todo_rows():
    d = pd.read_csv("results/v3_dev_verdict_2026-11-30_e3/verdicts.csv")
    d = d[d.tier.notna()]                        # the 448 scored stars
    done = set()
    if os.path.exists(STATUS):
        s = pd.read_csv(STATUS)
        done = set(s[s.error.isna()].star)       # stars with an error are tried again
    todo = [r for r in d.itertuples() if r.star not in done]
    if os.environ.get("ALLSEC_ONLY"):            # test runs only
        todo = [r for r in todo if r.star in os.environ["ALLSEC_ONLY"].split(",")]
    return d, done, todo


def safe_to_eject():
    os.sync()
    ph = open(PHASE).read().split()[0] if os.path.exists(PHASE) else "none"
    lsof = subprocess.run(["lsof", "-p", str(os.getpid())], capture_output=True, text=True).stdout
    open_here = [l for l in lsof.splitlines() if X.VOLUME in l]
    others = subprocess.run(f"lsof 2>/dev/null | grep -F '{X.VOLUME}' | grep -v '^mds' || true", shell=True,
                            capture_output=True, text=True).stdout.strip().splitlines()
    ok = ph != "write" and not open_here
    msg = [f"{'SAFE TO EJECT' if ok else 'NOT SAFE YET'} — {time.strftime('%Y-%m-%d %H:%M:%S')}", "",
           f"Downloads paused at a star boundary. Last phase: {ph}. Files open on the drive by the downloader: "
           f"{len(open_here)}. Other programs with files open on the drive (Spotlight excluded): {len(others)}.",
           "All writes were flushed (os.sync).",
           "", "To eject: Finder → Eject \"Extreme SSD\" (or: diskutil eject \"/Volumes/Extreme SSD\").",
           "Resume: the wrapper is waiting. When the drive is plugged in again it resumes by itself from the next",
           "star (stars already done are skipped; files already on the drive are not fetched again).",
           "If the Mac was restarted: cd ~/code/exoplanet-search && zsh scripts/allsectors_run.sh"]
    msg += [f"  open: {l}" for l in others[:10]]
    open(SAFE, "w").write("\n".join(msg) + "\n")
    print("\n".join(msg), flush=True)
    return ok


def main():
    os.makedirs(OUTD, exist_ok=True)
    with open(PIDFILE, "w") as f:
        f.write(str(os.getpid()))
    if os.path.exists(SAFE):
        os.remove(SAFE)                           # our own message file; a new run means not paused any more
    if drive_mode():
        X.require()
    d, done, todo = todo_rows()
    print(time.strftime("%H:%M"), f"{'DRIVE' if drive_mode() else 'MAC'} mode, {THREADS} stars at a time: "
          f"{len(d)} stars, {len(done)} done, {len(todo)} to go", flush=True)
    state = run_pass(todo, TIMEOUT)
    if not state.get("paused") and not state.get("stop"):
        _, _, retry = todo_rows()                 # stars that ended with an error: once more, longer timeout
        if retry:
            print(time.strftime("%H:%M"), f"retrying {len(retry)} stars with errors (timeout 1800 s)", flush=True)
            socket.setdefaulttimeout(1800)
            state = run_pass(retry, 1800)
    if state.get("paused"):
        if drive_mode():
            safe_to_eject()
        else:
            print(time.strftime("%H:%M"), "paused (Mac mode: the drive was not in use)", flush=True)
        sys.exit(PAUSED_EXIT)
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
            if os.path.exists(PHASE) and open(PHASE).read().split()[0] != "write":
                set_phase("stopped")
        except OSError:
            pass
