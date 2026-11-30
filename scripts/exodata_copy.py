"""Copy the lightkurve cache and prepared light curves to ExoData, verifying every file (Julien 2026-11-30:
"batches, caffeinate on, verify every file. Don't delete the Mac copy until I give a second OK").

    python scripts/exodata_copy.py copy PREPDIR     → copies in batches of 1,000 folders; resumable
    python scripts/exodata_copy.py verify PREPDIR   → re-reads every destination file, compares with the source
    python scripts/exodata_copy.py copy PREPDIR --limit N   → test: only the first N folders (after the 2026-11-30 dropout)

Copies file contents only (no macOS extended attributes, so no '._' files). Each file: MD5 of the source while
copying, then MD5 of the destination read back; any mismatch is recorded and the file re-copied once.
Manifest (path, size, md5, status) saved after every batch: results/exodata_copy_2026-11-30/manifest.csv.
Never deletes anything. Exit 75 if the drive goes missing (progress kept).
"""
import os, sys, csv, hashlib, time
sys.path.insert(0, "scripts")
import exodata as X

OUTD = "results/exodata_copy_2026-11-30"
MAN = os.path.join(OUTD, "manifest.csv")
SRC_LK = os.path.expanduser("~/.lightkurve/cache")
BATCH = 1000
CHUNK = 8 << 20


def md5_of(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def copy_one(src, dst):
    h = hashlib.md5()
    tmp = dst + ".part"
    with open(src, "rb") as fi, open(tmp, "wb") as fo:
        for b in iter(lambda: fi.read(CHUNK), b""):
            h.update(b); fo.write(b)
        fo.flush(); os.fsync(fo.fileno())
    os.replace(tmp, dst)
    return h.hexdigest()


def units(prep):
    """(label, source folder, destination folder) per star folder — the batch unit."""
    U = []
    for top in sorted(os.listdir(os.path.join(SRC_LK, "mastDownload"))):
        base = os.path.join(SRC_LK, "mastDownload", top)
        for d in sorted(os.listdir(base)):
            U.append((f"mastDownload/{top}/{d}", os.path.join(base, d), os.path.join(X.LK_CACHE, "mastDownload", top, d)))
    for name in ("v3dev_raw", "v3dev"):
        s = os.path.join(prep, name)
        if os.path.isdir(s):
            U.append((f"prepared/{name}", s, os.path.join(X.PREPARED, name)))
    return U


def load_manifest():
    if not os.path.exists(MAN):
        return {}
    with open(MAN) as f:
        return {r["path"]: r for r in csv.DictReader(f)}


def save_manifest(M):
    tmp = MAN + ".tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["path", "size", "md5", "status"])
        w.writeheader(); w.writerows(M.values())
    os.replace(tmp, MAN)


def copy(prep, limit=None):
    X.write_marker(); X.require()
    os.makedirs(OUTD, exist_ok=True)
    M = load_manifest()
    U = units(prep)
    if limit:
        U = U[:limit]
    print(time.strftime("%H:%M"), f"{len(U)} folders; {len(M)} files already in the manifest", flush=True)
    for bi in range(0, len(U), BATCH):
        X.require()
        for label, s, d in U[bi:bi + BATCH]:
            for root, _, files in os.walk(s):
                rel = os.path.relpath(root, s)
                for fn in files:
                    if fn.startswith("._") or fn == ".DS_Store":
                        continue
                    key = os.path.normpath(os.path.join(label, rel, fn))
                    sp = os.path.join(root, fn); dp = os.path.normpath(os.path.join(d, rel, fn))
                    size = os.path.getsize(sp)
                    if key in M and M[key]["status"] == "ok" and int(M[key]["size"]) == size:
                        continue
                    X.subdir(os.path.dirname(dp))
                    status = "MISMATCH"
                    for _ in range(2):                          # copy, verify, one retry
                        h = copy_one(sp, dp)
                        if os.path.getsize(dp) == size and md5_of(dp) == h:
                            status = "ok"; break
                    M[key] = dict(path=key, size=size, md5=h, status=status)
        save_manifest(M)
        n_ok = sum(r["status"] == "ok" for r in M.values())
        print(time.strftime("%H:%M"), f"batch {bi // BATCH + 1}/{(len(U) + BATCH - 1) // BATCH}: "
              f"{n_ok} files ok, {len(M) - n_ok} mismatched; drive free {X.free_gb():.0f} GB", flush=True)
    print("copy done", flush=True)


def verify(prep):
    """Independent pass: every source file must be in the manifest as ok, and the destination's MD5 re-read now
    must equal the source's MD5 re-read now."""
    X.require()
    M = load_manifest()
    bad, n, total = [], 0, 0
    for label, s, d in units(prep):
        X.require()
        for root, _, files in os.walk(s):
            rel = os.path.relpath(root, s)
            for fn in files:
                if fn.startswith("._") or fn == ".DS_Store":
                    continue
                key = os.path.normpath(os.path.join(label, rel, fn))
                sp = os.path.join(root, fn); dp = os.path.normpath(os.path.join(d, rel, fn))
                n += 1; total += os.path.getsize(sp)
                ok = key in M and M[key]["status"] == "ok" and os.path.exists(dp) and md5_of(sp) == md5_of(dp)
                if not ok:
                    bad.append(key)
        if n and n % 5000 < 50:
            print(time.strftime("%H:%M"), f"verified {n} files", flush=True)
    L = [f"# ExoData copy verification ({time.strftime('%Y-%m-%d %H:%M')})", "",
         f"Source files: {n} ({total / 1e9:.1f} GB). Verified identical (MD5 of source and destination re-read): "
         f"{n - len(bad)}. Problems: {len(bad)}.", "", "Mac copy NOT deleted (needs Julien's second OK)."]
    L += [f"- {b}" for b in bad[:50]]
    open(os.path.join(OUTD, "VERIFY.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L), flush=True)
    return len(bad)


if __name__ == "__main__":
    try:
        if sys.argv[1] == "copy":
            copy(sys.argv[2], int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None)
        elif sys.argv[1] == "verify":
            sys.exit(1 if verify(sys.argv[2]) else 0)
    except X.DriveMissing as e:
        print(time.strftime("%H:%M"), "DRIVE MISSING — stopped cleanly, progress kept:", e, flush=True)
        sys.exit(X.EXIT_DRIVE_MISSING)
