"""Re-download the data files of the List A targets that ran in Mac process-and-delete mode, onto ExoData.

    nohup caffeinate -i python scripts/v3_hunt_refetch.py A &        (Julien 2026-12-08)

Julien: "re-download the data files for the 152 targets that ran in Mac-only mode, to ExoData in gentle mode
(results unchanged)". The 152 are the rows logged "mac-deleted" in results/v3_hunt_A/storage.csv (2026-12-07,
drive unplugged). Downloads only: v3_blind_run.fetch (the hunt's own fetch: SPOC 120 s light curves, every sector,
plus pixel files for the first 2 distinct sectors, MAST order) into a staging folder; nothing is analysed and no
result, verdict or run record of List A is touched.

Writing: the hunt's one gentle writer (scripts/v3_hunt_mover.py A refetch → ExoData/hunt_v3/A/, same paths as the
hunt) with the USB reset watcher on results/v3_hunt_A_refetch/. Same drive lines as the hunt (pixel files skipped
below 115 GB free, nothing below 100; Julien 2026-12-23, was 315 / 300). A write-time reset (DRIVE_STOPPED) or a missing drive stops this job — there
is no Mac fallback, since a re-download that is deleted again is pointless. At most 2 targets wait for the writer.
Stops at 07:00 on weekdays (run hours) and when the Mac is below 9 GB free; restart resumes (done rows are skipped).

MAST: each target's download runs in its own child process, killed after FETCH_TIMEOUT s (a hung MAST request
otherwise stalls the job; seen 2026-12-08 23:36). After 2 failures in a row the job rests MAST_REST s. Failed rows
are tried again in later passes until 07:00.

Log: results/v3_hunt_A_refetch/refetch.csv — time, row, status, light-curve files, pixel files, and whether the
light-curve sectors equal those the hunt used (MAST's list may have changed since; reported, never acted on).
"""
import os, sys, io, csv, json, time, shutil, signal, subprocess, contextlib
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]
import v3_hunt_run as R
import exodata as X

TAG, MAX_WAITING = "refetch", 2
FETCH_TIMEOUT, MAST_REST = 900, 600
PY = sys.executable


def say(out, m):
    line = f"{time.strftime('%Y-%m-%d %H:%M')} {m}"
    print(line, flush=True)
    open(os.path.join(out, "run.log"), "a").write(line + "\n")


def start(args, out):
    return subprocess.Popen([PY] + args, cwd=ROOT, start_new_session=True, stderr=subprocess.STDOUT,
                            stdout=open(os.path.join(out, "children.log"), "a"))


def stop(p):
    if p and p.poll() is None:
        os.killpg(p.pid, signal.SIGTERM)
        try:
            p.wait(30)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)


def _fetch_child(star, d, q):
    import v3_blind_run as B
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            man = B.fetch(star, d)
        q.put(("ok", [s for s, _ in man["lc"]], len(man["tp"])))
    except Exception as e:
        q.put((f"ERROR {type(e).__name__}", [], 0))


def fetch_timed(star, d):
    import multiprocessing as mp
    q = mp.Queue()
    p = mp.Process(target=_fetch_child, args=(star, d, q))
    p.start()
    p.join(FETCH_TIMEOUT)
    if p.is_alive():
        p.kill(); p.join()
        return "TIMEOUT", [], 0
    return q.get() if not q.empty() else ("ERROR no result", [], 0)


def main(L):
    src_out = R.out_dir(L)
    out = os.path.join(ROOT, f"results/v3_hunt_{L}_{TAG}")
    stage = os.path.join(R.STAGE, f"{L}_{TAG}")
    os.makedirs(out, exist_ok=True)
    os.makedirs(stage, exist_ok=True)
    rows = [int(r[1]) for r in csv.reader(open(os.path.join(src_out, "storage.csv"))) if r[2] == "mac-deleted"]
    tg = R.targets(L)                                     # md5-checked against the lock
    used = {}                                             # light-curve sectors the hunt used (private record)
    vf = os.path.join(ROOT, f"private/v3_hunt_{L}/raw/stars")
    for i in rows:
        try:
            used[i] = str(json.load(open(os.path.join(vf, f"{i:04d}.json"))).get("lc_sectors_mast_order", ""))
        except Exception:
            used[i] = None
    logf = os.path.join(out, "refetch.csv")
    if not os.path.exists(logf):
        open(logf, "w").write("time,row,status,lc_files,tp_files,same_lc_sectors_as_hunt\n")
    done = {int(r["row"]) for r in csv.DictReader(open(logf)) if r["status"] == "ok"}
    todo = [i for i in rows if i not in done]
    say(out, f"refetch {L}: {len(rows)} mac-deleted rows, {len(done)} done, {len(todo)} to do; "
             f"Mac {R.free_gb(R.STAGE):.1f} GB free")
    for d in os.listdir(stage):                           # leftovers of an interrupted target (not .ready)
        if not d.endswith(".ready"):
            shutil.rmtree(os.path.join(stage, d), ignore_errors=True)
    stop_f = os.path.join(out, "DRIVE_STOPPED")
    signal.signal(signal.SIGTERM, lambda *a: sys.exit(143))     # kill → the writer and watcher are stopped too
    watch = start(["scripts/usb_reset_watch.py", out], out)
    mover = start(["scripts/v3_hunt_mover.py", L, TAG], out)
    code = 0
    fails = 0
    try:
      for pas in range(1, 100):
        todo = [i for i in rows if i not in done]
        if not todo:
            break
        say(out, f"pass {pas}: {len(todo)} rows")
        for i in todo:
            if not R.in_window():
                say(out, "07:00: stopping for run hours"); code = 3; break
            if R.free_gb(R.STAGE) < R.MAC_FLOOR_GB + 1:
                say(out, "Mac below 10 GB free: stopping"); code = 76; break
            if os.path.exists(stop_f) or not X.available():
                say(out, "drive stopped or missing: stopping (no Mac fallback for a re-download)"); code = 4; break
            while len([d for d in os.listdir(stage) if d.endswith(".ready")]) >= MAX_WAITING:
                if mover.poll() is not None:
                    mover = start(["scripts/v3_hunt_mover.py", L, TAG], out)
                time.sleep(5)
            d = os.path.join(stage, f"{i:04d}")
            shutil.rmtree(d, ignore_errors=True)
            os.makedirs(d)
            st, secs, nt = fetch_timed(tg[i]["star"], d)
            if st == "ok":
                fails = 0
                same = "" if used[i] is None else str(" ".join(map(str, secs)) == used[i])
                os.rename(d, d + ".ready")
                done.add(i)
            else:
                fails += 1
                same = ""
                shutil.rmtree(d, ignore_errors=True)
            open(logf, "a").write(f"{time.strftime('%Y-%m-%d %H:%M:%S')},{i},{st},{len(secs)},{nt},{same}\n")
            if fails >= 2:
                say(out, f"MAST: {fails} failures in a row; resting {MAST_REST} s")
                time.sleep(MAST_REST)
                fails = 0
        if code:
            break
        # let the writer finish what is waiting (it stops by itself if the drive goes)
        while [d for d in os.listdir(stage) if d.endswith(".ready")]:
            if os.path.exists(stop_f) or not X.available():
                break
            if mover.poll() is not None:
                mover = start(["scripts/v3_hunt_mover.py", L, TAG], out)
            time.sleep(5)
    finally:
        stop(mover)
        stop(watch)
    left = [d for d in os.listdir(stage) if d.endswith(".ready")]
    say(out, f"refetch {L}: stopped (code {code}); waiting for the writer: {len(left)}")
    sys.exit(code)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "A")
