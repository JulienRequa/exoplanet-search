"""v3 hunt runner (Julien 2026-12-06): frozen v3 (tag v3-freeze), once per locked target list, A → B → C.

    python scripts/v3_hunt_run.py run LIST [WORKERS]     → results/v3_hunt_<LIST>/stars/NNNN.json (resumable)
    python scripts/v3_hunt_run.py one LIST i             (child process: one target)
    python scripts/v3_hunt_run.py report LIST            → results/v3_hunt_<LIST>/verdicts.csv, SUMMARY.md
    python scripts/v3_hunt_run.py check LIST             → the start guards only (prints OK or the refusal)

Refuses to start unless
  * every frozen .py file in results/v3_freeze/MANIFEST.md5 has its frozen md5 (the v3 code is the tag's code;
    this runner and the mover are new files, their md5 is written into RUN_STARTED),
  * the list's md5 matches its lock (LISTS below = data/hunt_v3_lists.lock),
  * the list is not FINISHED (a finished list is never run again).
Resume (crash, pause, 07:00 stop) is part of the same run: a target with a saved result ("ok") is never re-run or
changed; targets that errored or timed out are retried once at the end of the list (as the blind run).

Per target: the analysis is exactly the blind runner's (v3_blind_run.star_one, unchanged): fetch from MAST into a
staging folder on the Mac, frozen v2 fit on 2 sectors, v3 checks at the frozen sector limits, verdict version 3,
labels version 3. The drive is never read by the analysis. After a target finishes, its downloaded files are handed
to the one writer (scripts/v3_hunt_mover.py), which copies them to ExoData gently, or — in Mac mode (OUT/DRIVE_STOPPED
exists, or the drive is missing) — they are deleted at once (process-and-delete: results kept, files not).
Run hours: weeknights 18:00–07:00, weekends any time. Outside them no target is started; targets still running at
07:00 are stopped and redone from scratch at the next start (they had no result). Exit 3 = paused for run hours.
Targets are never printed: the log shows the row number and status only (not the class).
"""
import os, sys, json, time, glob, shutil, hashlib, argparse, subprocess, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE, os.path.join(ROOT, "sims")]
import pandas as pd
import v3_frozen as F

LISTS = {   # list → (file, md5, kind label); from data/hunt_v3_lists.lock (B waits for Julien)
    "A": ("data/hunt_v2_targets_2026-11-25.csv", "684506ef9e006f93f19e50b695e3986f", "hunt A"),
    "C": ("data/hunt_v3C_apc_2026-12-06.csv", "4319bd2e39aa2b4bf246b48d2dd9f35b", "hunt C"),
    "T": ("data/hunt_v3_devtest.csv", None, "hunt T"),          # dev-test list (dev stars only), never a hunt
}
LOCKFILE = os.path.join(ROOT, "data/hunt_v3_lists.lock")
for _line in (open(LOCKFILE).read().splitlines() if os.path.exists(LOCKFILE) else []):
    if _line.startswith("B data/"):          # List B is built and locked after A finishes (Julien 2026-12-06)
        _w = _line.split()
        LISTS["B"] = (_w[1], _w[3], "hunt B")
MANIFEST = os.path.join(ROOT, "results/v3_freeze/MANIFEST.md5")
STAGE = os.path.expanduser("~/exoplanet-data/v3_hunt_stage")
MAC_FLOOR_GB = 9.0          # Julien: keep the Mac above 9 GB free
EXIT_PAUSED, EXIT_DISK = 3, 76


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def in_window(t=None):
    t = t or dt.datetime.now()
    return t.weekday() >= 5 or t.hour >= 18 or t.hour < 7


def out_dir(L):
    return os.path.join(ROOT, f"results/v3_hunt_{L}")


def targets(L):
    path, m, kind = LISTS[L]
    p = os.path.join(ROOT, path)
    if m and md5(p) != m:
        sys.exit(f"Refusing: {path} md5 {md5(p)} ≠ lock {m}")
    t = pd.read_csv(p)
    return [dict(star=f"TIC {int(r['TIC ID'])}", P=float(r["Period (days)"]), kind=kind, TOI=r["TOI"],
                 disposition=r["TFOPWG Disposition"], comment=r.get("Comments", "")) for _, r in t.iterrows()]


def guards(L):
    bad = []
    for line in open(MANIFEST):
        h, f = line.split(maxsplit=1)
        f = f.strip()
        if f.endswith(".py") and (not os.path.exists(os.path.join(ROOT, f)) or md5(os.path.join(ROOT, f)) != h):
            bad.append(f)
    if bad:
        sys.exit(f"Refusing: frozen v3 code differs from MANIFEST.md5: {bad[:5]}")
    if L not in LISTS:
        sys.exit(f"Refusing: list {L} is not locked")
    targets(L)                                   # md5 check
    if os.path.exists(os.path.join(out_dir(L), "FINISHED")):
        sys.exit(f"Refusing: list {L} already finished (run once)")


def free_gb(p):
    return shutil.disk_usage(p).free / 1e9


def mac_mode(out):
    import exodata as X
    return os.path.exists(os.path.join(out, "DRIVE_STOPPED")) or not X.available()


def child(L, i):
    import io, contextlib, traceback
    import v3_blind_run as B
    out = out_dir(L)
    st = targets(L)[i]
    stage = os.path.join(STAGE, L, f"{i:04d}")
    shutil.rmtree(stage, ignore_errors=True)
    os.makedirs(stage)
    rec = dict(row=i, kind=st["kind"])
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            rec.update(B.star_one(st, stage, out))
        rec["status"] = "ok"
    except Exception as e:
        rec.update(status="ERROR", error=f"{type(e).__name__}: {e}"[:300], trace=traceback.format_exc()[-1500:])
    rec["row"] = i
    f = os.path.join(out, "stars", f"{i:04d}.json")
    json.dump(B._js(rec), open(f + ".tmp", "w"), indent=0, default=str)
    os.replace(f + ".tmp", f)


def handoff(out, L, i, ok):
    """After a target: give its files to the mover (drive mode) or delete them (Mac mode / failed target)."""
    stage = os.path.join(STAGE, L, f"{i:04d}")
    if not os.path.isdir(stage):
        return
    if ok and not mac_mode(out):
        os.rename(stage, stage + ".ready")       # the mover copies *.ready folders to ExoData, then deletes them
    else:
        n = sum(len(fs) for _, _, fs in os.walk(stage))
        shutil.rmtree(stage, ignore_errors=True)
        with open(os.path.join(out, "storage.csv"), "a") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')},{i},{'mac-deleted' if ok else 'failed-deleted'},0,{n}\n")


def run(L, workers):
    guards(L)
    out = out_dir(L)
    os.makedirs(os.path.join(out, "stars"), exist_ok=True)
    os.makedirs(os.path.join(STAGE, L), exist_ok=True)
    lock = os.path.join(out, "RUN_STARTED")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    code = f"runner {md5(__file__)} mover {md5(os.path.join(HERE, 'v3_hunt_mover.py'))}"
    word = "resumed" if os.path.exists(lock) else "started"
    with open(lock, "a") as f:
        f.write(f"{word} {time.strftime('%Y-%m-%d %H:%M')} at {head}; {code}\n")
    for d in glob.glob(os.path.join(STAGE, L, "[0-9][0-9][0-9][0-9]")):      # leftovers of stopped targets
        shutil.rmtree(d, ignore_errors=True)
    n = len(targets(L))
    log = open(os.path.join(out, "run.log"), "a")
    say = lambda m: (log.write(time.strftime("%Y-%m-%d %H:%M ") + m + "\n"), log.flush())

    def status(i):
        f = os.path.join(out, "stars", f"{i:04d}.json")
        return json.load(open(f)).get("status") if os.path.exists(f) else None

    for attempt, tmo in ((1, F.STAR_TIMEOUT_S), (2, 2 * F.STAR_TIMEOUT_S)):
        todo = [i for i in range(n) if status(i) != "ok" and not (attempt == 1 and status(i) is not None)]
        say(f"list {L} pass {attempt}: {len(todo)} targets, {workers} workers, Mac {free_gb(STAGE):.1f} GB free, "
            f"{'Mac (process-and-delete)' if mac_mode(out) else 'drive'} mode")
        running = {}
        while todo or running:
            if not in_window():
                for i, (p, _) in running.items():
                    p.kill(); p.wait()
                    shutil.rmtree(os.path.join(STAGE, L, f"{i:04d}"), ignore_errors=True)
                say(f"paused for run hours; {len(running)} targets in progress stopped (redone at the next start)")
                sys.exit(EXIT_PAUSED)
            while todo and len(running) < workers:
                if free_gb(STAGE) < MAC_FLOOR_GB + 1:
                    if not running:
                        say(f"waiting: Mac {free_gb(STAGE):.1f} GB free (mover backlog?)")
                        time.sleep(60)
                        if free_gb(STAGE) < MAC_FLOOR_GB:
                            say("STOP: Mac below 9 GB free; progress kept"); sys.exit(EXIT_DISK)
                    break
                i = todo.pop(0)
                cmd = [sys.executable, os.path.abspath(__file__), "one", L, str(i)]
                running[i] = (subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
                              time.time())
            time.sleep(2)
            for i, (p, t0) in list(running.items()):
                if p.poll() is not None:
                    del running[i]
                    s = status(i)
                    handoff(out, L, i, s == "ok")
                    say(f"row {i:04d}: {s or 'no result'}")
                elif time.time() - t0 > tmo:
                    p.kill(); p.wait()
                    del running[i]
                    f = os.path.join(out, "stars", f"{i:04d}.json")
                    json.dump(dict(row=i, status="TIMEOUT", error=f"killed after {tmo} s (attempt {attempt})"), open(f, "w"))
                    handoff(out, L, i, False)
                    say(f"row {i:04d}: TIMEOUT after {tmo} s")
    open(os.path.join(out, "FINISHED"), "w").write(time.strftime("%Y-%m-%d %H:%M") + "\n")
    say(f"list {L} finished")
    report(L)


def report(L):
    """Raw table and counts only; the comparison and FP-fraction steps are scripts/v3_hunt_compare.py (planned in
    docs/v3_hunt_plan.md before any run)."""
    out = out_dir(L)
    recs = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(out, "stars", "*.json")))]
    d = pd.DataFrame(recs)
    d.to_csv(os.path.join(out, "verdicts.csv"), index=False)
    L_ = [f"# v3 hunt, list {L} — {time.strftime('%Y-%m-%d %H:%M')}", "",
          f"Targets {len(d)}; status {d.status.value_counts().to_dict()}.", ""]
    if "v3_class" in d:
        L_ += ["v3 classes: " + str(d.v3_class.value_counts().to_dict()), ""]
    open(os.path.join(out, "SUMMARY.md"), "w").write("\n".join(L_))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["run", "one", "report", "check"])
    ap.add_argument("list")
    ap.add_argument("arg", nargs="?", type=int, default=None)
    a = ap.parse_args()
    if a.mode == "one":
        child(a.list, a.arg)
    elif a.mode == "run":
        run(a.list, a.arg or 2)
    elif a.mode == "check":
        guards(a.list); print("OK")
    else:
        report(a.list)
