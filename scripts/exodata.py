"""Paths on the external drive's ExoData folder, and the guard every run calls before touching it.
Plan: docs/plan_exodata_move.md (Julien 2026-11-30). Code only ever reads or writes inside EXODATA; nothing
else on the drive is read, listed, moved, renamed or deleted.

    import exodata; exodata.require()        # at start and before every star

If the drive is not mounted (or is not the right drive), require() raises DriveMissing; run scripts catch it,
keep their saved progress, log "drive missing", and exit with EXIT_DRIVE_MISSING (75) — never fall back to a
folder on the Mac and never re-download. Paths are never created unless the drive is really mounted, because
a mkdir on /Volumes/<name> while the drive is out could create a fake folder on the internal disk.
"""
import os

VOLUME = "/Volumes/Extreme SSD"
EXODATA = os.path.join(VOLUME, "ExoData")
MARKER = os.path.join(EXODATA, ".exodata_marker")
MARKER_TEXT = "exoplanet-search ExoData 2026-11-30\n"
LK_CACHE = os.path.join(EXODATA, "lightkurve_cache")        # copy of ~/.lightkurve/cache (mastDownload/...)
PREPARED = os.path.join(EXODATA, "prepared")
ALLSECTORS = os.path.join(EXODATA, "allsectors")              # all-sectors downloads, one folder per star
EXIT_DRIVE_MISSING = 75


class DriveMissing(RuntimeError):
    pass


def available():
    if not os.path.ismount(VOLUME) or not os.path.isdir(EXODATA):
        return False
    try:
        return open(MARKER).read() == MARKER_TEXT
    except OSError:
        return False


def require():
    if not available():
        raise DriveMissing(f"ExoData drive not available ({VOLUME} mounted: {os.path.ismount(VOLUME)})")


def subdir(path):
    """Create a folder INSIDE ExoData only, and only while the drive is there."""
    require()
    path = os.path.abspath(path)
    if not path.startswith(EXODATA + os.sep):
        raise ValueError(f"refusing to write outside ExoData: {path}")
    os.makedirs(path, exist_ok=True)
    return path


def free_gb():
    require()
    st = os.statvfs(EXODATA)
    return st.f_bavail * st.f_frsize / 1e9


def write_marker():
    """One-time setup: the marker that tells the guard this is the right drive."""
    if not (os.path.ismount(VOLUME) and os.path.isdir(EXODATA)):
        raise DriveMissing("drive or ExoData folder missing")
    if not os.path.exists(MARKER):
        with open(MARKER, "w") as f:
            f.write(MARKER_TEXT)
