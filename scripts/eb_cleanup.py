"""Cleanup of no-signal light curves (Julien 2026-12-26; change to the storage rule of §13). Deletes, for good, the
light-curve files of stage B / batch 2 / batch 3 stars that were searched without errors and have no detection of any kind.
Not part of the search: it reads finished records and deletes files, nothing else.

    sample           draw the 200 kept stars (seed SEED; list private, rule and md5 committed) — once, before any deletion
    plan             what would go now (counts only)
    once [N]         one round, at most N stars
    loop             a round whenever ≥ ROUND stars are waiting; stops if anything is off
    restore DIR TIC… download a star's light curves again into DIR (not into the run's folders)

Order in every round: (1) manifest results/eb_cleanup_2026-12-26/redownload_manifest.csv gets the finished stars and their
sectors; (2) it is committed and the commit is read back; (3) only then files go. The manifest lists EVERY star searched
without errors, not only the cleaned ones, because "was deleted" would publish a per-star verdict (no detection). The exact
list of deleted files is private/eb_search/cleanup_deleted.csv."""
import os, sys, re, csv, glob, json, time, hashlib, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path[:0] = [HERE, ROOT]
EXO = "/Volumes/Extreme SSD/ExoData"
DIRS = {"B": "eb_search_B", "B2": "eb_search_B2", "B3": "eb_search_B3", "B4": "eb_search_B4"}
LISTS = {"B": "data/eb_stageB_sample_2026-12-23.csv", "B2": "data/eb_batch2_order_2026-12-23.csv",
         "B3": "data/eb_batch3_order_2026-12-24.csv", "B4": "data/eb_topup_order_2026-12-28.csv"}
PRIV = os.path.join(ROOT, "private/eb_search"); PUB = os.path.join(ROOT, "results/eb_search")
OUT = os.path.join(ROOT, "results/eb_cleanup_2026-12-26"); MAN = os.path.join(OUT, "redownload_manifest.csv")
KEEP = os.path.join(PRIV, "cleanup_kept_sample.csv"); GONE = os.path.join(PRIV, "cleanup_deleted.csv")
SEED, N_KEEP, QUIET_S, ROUND = 20261226, 200, 900, 1500
FN = re.compile(r"^tess\d+-s(\d{4})-(\d{16})-\d{4}-s_lc\.fits$")


def rows(stage):
    with open(os.path.join(ROOT, LISTS[stage])) as f:
        return {int(r["tic"]): r["lc_files"].split() for r in csv.DictReader(f)}


def rec_path(stage, tic):
    return os.path.join(PRIV, stage, "stars", f"{tic}.json")


def quiet(p):
    return time.time() - os.path.getmtime(p) > QUIET_S


def no_signal(stage, tic):
    """Finished for ≥ 15 min, status ok, search ok, zero detections of any class."""
    p = rec_path(stage, tic)
    if not os.path.exists(p) or not quiet(p):
        return False
    r = json.load(open(p)); s = r.get("search") or {}
    return r.get("tic") == tic and r.get("status") == "ok" and s.get("status") == "ok" and s.get("detections") == []


def running():
    """Stars being searched right now, from the process list; None if it cannot be read."""
    p = subprocess.run(["ps", "-Ao", "command"], capture_output=True, text=True, timeout=30)
    return None if p.returncode or not p.stdout else {int(t) for t in re.findall(r"eb_run\.py unit \S+ (\d+)", p.stdout)}


def halted():
    if not os.path.exists(os.path.join(EXO, ".exodata_marker")):
        return "SSD not there"
    if os.path.exists(os.path.join(PUB, "PAUSED")):
        return "run paused"
    if "AC Power" not in subprocess.run(["pmset", "-g", "ps"], capture_output=True, text=True).stdout:
        return "not on power"
    return None


def star_files(stage, tic, names):
    """→ files of this star that may be deleted; [] if there are none; None if anything at all looks wrong."""
    base = os.path.realpath(os.path.join(EXO, DIRS[stage], "mastDownload", "TESS"))
    if not base.startswith(os.path.realpath(EXO) + os.sep):
        return None
    out = []
    for fn in names:
        m = FN.match(fn)
        if not m or int(m[2]) != tic:
            return None
        d = os.path.join(base, fn[:-len("_lc.fits")]); p = os.path.join(d, fn)
        if not os.path.lexists(d):
            continue
        if os.path.islink(d) or os.path.islink(p) or os.path.dirname(os.path.realpath(p)) != d:
            return None
        if set(x for x in os.listdir(d) if not x.startswith("._")) - {fn}:
            return None                                    # a .part or anything unexpected: hands off
        if os.path.exists(p):
            if not os.path.isfile(p) or not quiet(p):
                return None
            out.append(p)
    return out


def kept():
    with open(KEEP) as f:
        k = {int(r["tic"]) for r in csv.DictReader(f)}
    if len(k) != N_KEEP or hashlib.md5(open(KEEP, "rb").read()).hexdigest() not in open(os.path.join(OUT, "kept_sample.md")).read():
        sys.exit("Refusing: the kept sample does not match its committed md5")
    return k


def elsewhere():
    """Stars that are also in stage A or a test list: never cleaned."""
    s = set()
    for p in glob.glob(os.path.join(ROOT, "data", "eb_*test*.csv")) + [os.path.join(ROOT, "data/eb_stageA_targets_2026-12-23.csv")]:
        with open(p) as f:
            s |= {int(float(r["tic"])) for r in csv.DictReader(f) if r.get("tic")}
    return s


def candidates():
    skip = kept() | elsewhere(); done = set()
    if os.path.exists(GONE):
        with open(GONE) as f:
            done = {int(r["tic"]) for r in csv.DictReader(f) if r["file"] == "*"}      # "*" = star fully dealt with
    return [(s, t, fl) for s in DIRS if os.path.isdir(os.path.join(PRIV, s, "stars")) for t, fl in rows(s).items()
            if t not in skip and t not in done and no_signal(s, t)]


def commit(msg, *paths):
    for _ in range(6):
        subprocess.run(["git", "add", "--", *paths], cwd=ROOT, capture_output=True)
        r = subprocess.run(["git", "commit", "-q", "-m", msg + "\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>", "--", *paths],
                           cwd=ROOT, capture_output=True, text=True)
        same = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", *paths], cwd=ROOT, capture_output=True).returncode == 0
        if r.returncode == 0 or same:                      # committed now, or already committed exactly as it is
            return True
        time.sleep(10)
    return False


def manifest():
    """Every star searched without errors → manifest, committed; returns the stars read back from the commit."""
    out = []
    for s in DIRS:
        if os.path.isdir(os.path.join(PRIV, s, "stars")):
            for t, fl in rows(s).items():
                p = rec_path(s, t)
                if os.path.exists(p) and json.load(open(p)).get("status") == "ok":
                    out.append((s, t, " ".join(str(int(FN.match(f)[1])) for f in fl)))
    with open(MAN + ".new", "w") as f:
        f.write("stage,tic,sectors\n" + "".join(f"{a},{b},{c}\n" for a, b, c in out)); f.flush(); os.fsync(f.fileno())
    os.replace(MAN + ".new", MAN); rel = os.path.relpath(MAN, ROOT)
    if not commit(f"EB cleanup: re-download manifest, {len(out)} searched stars", rel):
        return None
    r = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=ROOT, capture_output=True, text=True)
    return {(x["stage"], int(x["tic"])): x["sectors"].split() for x in csv.DictReader(r.stdout.splitlines())} if r.returncode == 0 else None


def once(limit=None):
    todo = candidates()[:limit]
    if not todo:
        return dict(stars=0, files=0, gb=0.0, left_alone=0)
    man = manifest()
    if man is None:
        sys.exit("Refusing: manifest not committed; nothing deleted")
    new = not os.path.exists(GONE); n = nf = b = odd = 0; busy = set()
    with open(GONE, "a") as log:
        if new:
            log.write("stage,tic,file,bytes,time\n")
        for i, (s, t, names) in enumerate(todo):
            if i % 20 == 0:
                why = halted(); busy = running()
                if why or busy is None:
                    print("stopped early:", why or "process list unreadable", flush=True); break
            want = [str(int(FN.match(f)[1])) for f in names]
            fl = star_files(s, t, names) if t not in busy and man.get((s, t)) == want and no_signal(s, t) else None
            if fl is None:
                odd += 1; continue
            for p in fl:
                size = os.path.getsize(p)
                log.write(f"{s},{t},{os.path.basename(p)},{size},{time.strftime('%Y-%m-%d %H:%M:%S')}\n"); log.flush()
                os.remove(p); b += size; nf += 1
                side = os.path.join(os.path.dirname(p), "._" + os.path.basename(p))
                if os.path.exists(side):
                    os.remove(side)
                try:
                    os.rmdir(os.path.dirname(p))
                except OSError:
                    pass
            log.write(f"{s},{t},*,0,{time.strftime('%Y-%m-%d %H:%M:%S')}\n"); log.flush(); n += bool(fl)
    return dict(stars=n, files=nf, gb=round(b / 1e9, 2), left_alone=odd)


def restore(dest, tics):
    import eb_run as R
    for s in DIRS:
        rw = rows(s)
        for t in tics:
            for fn in rw.get(t, []):
                R.get(R.aws_url(fn), os.path.join(dest, fn))


def free():
    s = os.statvfs(EXO); return s.f_bavail * s.f_frsize / 1e9


def sample():
    if os.path.exists(KEEP):
        sys.exit("sample already drawn")
    pool = sorted(t for t in rows("B") if no_signal("B", t) and t not in elsewhere())
    pick = sorted(int(x) for x in np.random.default_rng(SEED).choice(pool, N_KEEP, replace=False))
    with open(KEEP, "w") as f:
        f.write("tic\n" + "".join(f"{t}\n" for t in pick))
    with open(os.path.join(OUT, "kept_sample.md"), "w") as f:
        f.write(f"# Kept sample of no-detection stars\n{N_KEEP} stars, drawn {time.strftime('%Y-%m-%d %H:%M')} before any deletion: stage-B stars finished without "
                f"errors and without any detection at that time ({len(pool)}), sorted by TIC, numpy default_rng({SEED}).choice, no replacement. "
                f"Their files are never cleaned. The list itself is private (it would publish per-star results): private/eb_search/cleanup_kept_sample.csv, "
                f"md5 {hashlib.md5(open(KEEP, 'rb').read()).hexdigest()}\n")
    print(f"kept {N_KEEP} of {len(pool)}")


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "sample":
        sample()
    elif c == "plan":
        k = candidates(); print(f"{len(k)} stars, {sum(len(x[2]) for x in k)} files listed; {free():.1f} GB free")
    elif c == "restore":
        restore(sys.argv[2], [int(x) for x in sys.argv[3:]])
    elif c in ("once", "loop"):
        if halted():
            sys.exit(f"not now: {halted()}")
        while True:
            if c == "once" or (not halted() and len(candidates()) >= ROUND):
                a = free(); r = once(int(sys.argv[2]) if c == "once" and len(sys.argv) > 2 else None)
                line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} cleaned {r['stars']} stars, {r['files']} files, {r['gb']} GB; left alone {r['left_alone']}; SSD {a:.1f} → {free():.1f} GB free"
                print(line, flush=True); open(os.path.join(OUT, "cleanup.log"), "a").write(line + "\n")
            if c == "once":
                break
            time.sleep(900)
