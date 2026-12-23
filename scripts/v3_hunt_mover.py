"""The one writer to the drive for the v3 hunt (gentle mode, as the all-sectors download).

    python scripts/v3_hunt_mover.py LIST        (started by scripts/v3_hunt_driver.py with scripts/usb_reset_watch.py)
    python scripts/v3_hunt_mover.py LIST TAG    (2026-12-08: staging ~/exoplanet-data/v3_hunt_stage/<LIST>_<TAG>/, logs in
                                                 results/v3_hunt_<LIST>_<TAG>/, files still go to ExoData/hunt_v3/<LIST>/;
                                                 used by scripts/v3_hunt_refetch.py)

Takes each finished target's staging folder (~/exoplanet-data/v3_hunt_stage/<LIST>/NNNN.ready, made by the runner)
and copies its files into ExoData/hunt_v3/<LIST>/ — light curves and pixel files keep their mastDownload paths.
Gentle: batches of CHUNK files, each written to a .part file, fsync, rename; os.sync() after the batch; PAUSE s rest.
OUT/phase says "write" during a batch and "after_write" after its sync, so the USB watcher can tell a write-time
reset (→ OUT/DRIVE_STOPPED and this process is killed at once; it is never restarted for this list). Only ExoData is
ever written (exodata.subdir refuses anything else); nothing on the drive is read except exodata's marker check
and the free-space number.

Drive space (Julien 2026-12-23: lowered from 300 / 315; 2026-12-06 from 365 / 351): below STOP_GB + PIX_MARGIN_GB = 115 GB free,
pixel files are not copied (process-and-delete: the results are already saved, the file is deleted); below
STOP_GB = 100 GB free nothing is copied. Storage only; the analysis is unchanged.
Drive missing or DRIVE_STOPPED: every waiting folder is deleted (Mac process-and-delete mode). Each target gets one
line in OUT/storage.csv: time, row, mode, files copied, files deleted.
"""
import os, sys, time, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]
import exodata as X

STOP_GB, PIX_MARGIN_GB = 100.0, 15.0   # Julien 2026-12-23: was 300 / 315
CHUNK, PAUSE = 3, 2
STAGE = os.path.expanduser("~/exoplanet-data/v3_hunt_stage")


def main(L, tag=None):
    name = f"{L}_{tag}" if tag else L
    out = os.path.join(ROOT, f"results/v3_hunt_{name}")
    phase_f, stop_f = os.path.join(out, "phase"), os.path.join(out, "DRIVE_STOPPED")
    open(os.path.join(out, "downloader.pid"), "w").write(str(os.getpid()))
    phase = lambda p: open(phase_f, "w").write(f"{p} {time.time():.1f}\n")
    log = lambda row, mode, c, d: open(os.path.join(out, "storage.csv"), "a").write(
        f"{time.strftime('%Y-%m-%d %H:%M:%S')},{row},{mode},{c},{d}\n")
    phase("idle")
    while True:
        ready = sorted(e for e in os.listdir(os.path.join(STAGE, name)) if e.endswith(".ready"))
        if not ready:
            time.sleep(5)
            continue
        src = os.path.join(STAGE, name, ready[0])
        row = ready[0].split(".")[0]
        files = [os.path.relpath(os.path.join(dp, f), src) for dp, _, fs in os.walk(src) for f in fs]
        if not os.path.exists(stop_f) and not X.available():
            open(stop_f, "w").write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} drive missing\n")
        if os.path.exists(stop_f):
            shutil.rmtree(src, ignore_errors=True)
            log(row, "mac-deleted (drive stopped)", 0, len(files))
            continue
        free = shutil.disk_usage(X.EXODATA).free / 1e9
        if free < STOP_GB:
            keep, mode = [], "drive at stop line: all deleted"
        elif free < STOP_GB + PIX_MARGIN_GB:
            keep, mode = [f for f in files if not f.endswith("_tp.fits")], "near stop line: pixel files deleted"
        else:
            keep, mode = files, "drive"
        dest = X.subdir(os.path.join(X.EXODATA, "hunt_v3", L))
        for k in range(0, len(keep), CHUNK):
            if os.path.exists(stop_f) or not X.available():
                break                            # next loop: the folder is deleted (Mac mode)
            phase("write")
            for f in keep[k:k + CHUNK]:
                d = os.path.join(dest, f)
                if os.path.exists(d) and os.path.getsize(d) == os.path.getsize(os.path.join(src, f)):
                    continue
                X.subdir(os.path.dirname(d))
                with open(os.path.join(src, f), "rb") as a, open(d + ".part", "wb") as b:
                    shutil.copyfileobj(a, b, 1 << 20)
                    b.flush(); os.fsync(b.fileno())
                os.rename(d + ".part", d)
            os.sync()
            phase("after_write")
            time.sleep(PAUSE)
        if os.path.exists(stop_f) or not X.available():
            continue
        for f in keep:
            assert os.path.getsize(os.path.join(dest, f)) == os.path.getsize(os.path.join(src, f)), f
        shutil.rmtree(src, ignore_errors=True)
        log(row, mode, len(keep), len(files) - len(keep))
        phase("idle")


if __name__ == "__main__":
    main(*sys.argv[1:3])
