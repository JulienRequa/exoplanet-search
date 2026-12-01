"""Re-verify the Mac copy against ExoData, then delete the Mac copy of the moved folders (Julien 2026-11-30:
"When the downloads and retries finish: if there were 0 USB resets, re-verify that every file in the Mac copy
matches ExoData, then delete the Mac copy of the moved folders only (lightkurve cache and prepared light
curves). Delete nothing else. If there was any reset, keep the Mac copy.")

Moved folders (docs/plan_exodata_move.md):
  ~/.lightkurve/cache/mastDownload       ↔ ExoData/lightkurve_cache/mastDownload
  <scratchpad>/v3dev_raw, <scratchpad>/v3dev ↔ ExoData/prepared/v3dev_raw, ExoData/prepared/v3dev

Deletes only if ALL of these hold, otherwise deletes nothing:
  - the downloader is not running; no DRIVE_STOPPED; usb_resets.csv has no reset rows (checked before AND after
    the comparison, so a reset during verification also keeps the copy);
  - every file in each Mac folder exists in ExoData with identical bytes (full byte compare, not just size);
  - finished before STOP_BY (default 03:05) so the 3:15 pause finds nothing open on the drive.
Only reads on the drive. Writes its log to results/mac_copy_cleanup_2026-11-30.log.
    python scripts/verify_and_clean_mac_copy.py [--dry-run]
"""
import os, sys, time, shutil, filecmp
import pandas as pd
sys.path.insert(0, "scripts")
import exodata as X

SP = "/private/tmp/claude-501/-Users-julienrequa-code-exoplanet-hunting/f119d1ba-8552-4394-adc3-33c89a1278e1/scratchpad"
PAIRS = [(os.path.expanduser("~/.lightkurve/cache/mastDownload"), os.path.join(X.LK_CACHE, "mastDownload")),
         (os.path.join(SP, "v3dev_raw"), os.path.join(X.PREPARED, "v3dev_raw")),
         (os.path.join(SP, "v3dev"), os.path.join(X.PREPARED, "v3dev"))]
R = "results/allsectors_download_2026-11-30"
LOG = "results/mac_copy_cleanup_2026-11-30.log"
STOP_BY = os.environ.get("STOP_BY", "03:05")


def log(msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    print(line, flush=True)
    open(LOG, "a").write(line + "\n")


def resets():
    p = os.path.join(R, "usb_resets.csv")
    return len(pd.read_csv(p)) if os.path.exists(p) and os.path.getsize(p) > 0 else 0


def downloader_running():
    try:
        os.kill(int(open(os.path.join(R, "downloader.pid")).read()), 0); return True
    except Exception:
        return False


def safe(stage):
    problems = []
    if downloader_running(): problems.append("downloader still running")
    if os.path.exists(os.path.join(R, "DRIVE_STOPPED")): problems.append("DRIVE_STOPPED exists")
    n = resets()
    if n: problems.append(f"{n} USB reset(s) logged")
    if not X.available(): problems.append("drive not available")
    if problems: log(f"{stage}: KEEP the Mac copy — " + "; ".join(problems))
    return not problems


def past_stop():
    return time.strftime("%H:%M") >= STOP_BY and time.strftime("%H:%M") < "12:00"


def verify(mac, exo):
    n = bad = 0; nbytes = 0
    for root, dirs, files in os.walk(mac):
        for f in files:
            if past_stop(): return None
            a = os.path.join(root, f); b = os.path.join(exo, os.path.relpath(a, mac))
            n += 1; nbytes += os.path.getsize(a)
            if not (os.path.isfile(b) and os.path.getsize(a) == os.path.getsize(b) and filecmp.cmp(a, b, shallow=False)):
                bad += 1
                if bad <= 20: log(f"  MISMATCH or missing on ExoData: {os.path.relpath(a, mac)}")
            if n % 2000 == 0: log(f"  {os.path.basename(mac)}: {n:,} files checked, {bad} bad")
    return n, bad, nbytes


def main():
    dry = "--dry-run" in sys.argv
    log(f"start ({'dry run' if dry else 'verify, then delete if all match'})")
    if not safe("before"): return 1
    results = []
    for mac, exo in PAIRS:
        if not os.path.isdir(mac): log(f"{mac}: not on the Mac (nothing to do)"); continue
        r = verify(mac, exo)
        if r is None: log(f"reached {STOP_BY} before finishing — KEEP the Mac copy (nothing deleted)"); return 1
        n, bad, nb = r
        log(f"{mac}: {n:,} files, {nb / 1e9:.2f} GB, {bad} mismatched or missing")
        results.append((mac, n, bad, nb))
    if any(bad for _, _, bad, _ in results) or not results:
        log("not every file matches — KEEP the Mac copy (nothing deleted)"); return 1
    if not safe("after verification"): return 1
    if dry:
        log("dry run: all files match; would delete " + ", ".join(m for m, *_ in results)); return 0
    for mac, n, _, nb in results:
        shutil.rmtree(mac)
        log(f"deleted Mac copy {mac} ({n:,} files, {nb / 1e9:.2f} GB)")
    st = os.statvfs(os.path.expanduser("~"))
    log(f"done; Mac free space now {st.f_bavail * st.f_frsize / 1e9:.1f} GB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
