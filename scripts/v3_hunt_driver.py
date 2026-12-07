"""Runs the v3 hunt lists in order, in Julien's run hours, and keeps it going through pauses and crashes.

    nohup caffeinate -i python scripts/v3_hunt_driver.py A C [WORKERS] &

For each list (skipped if FINISHED): start the USB reset watcher (scripts/usb_reset_watch.py, read-only on the system
log) and the one drive writer (scripts/v3_hunt_mover.py), then the runner (scripts/v3_hunt_run.py run LIST).
  runner exit 0  → list finished: wait for the writer to empty its backlog, stop writer and watcher, next list
  runner exit 3  → paused for run hours (weekday 07:00): wait for 18:00, resume
  runner exit 76 → Mac below 9 GB free: stop everything (progress kept), log it
  other          → crash: restart after 2 min, at most 5 times per list
A writer that dies (killed by the watcher after a write-time reset, or a crash) is restarted; once DRIVE_STOPPED
exists it only deletes (Mac process-and-delete mode). Log: results/v3_hunt_driver.log.
"""
import datetime as dt
import os
import signal
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
LOG = os.path.join(ROOT, "results", "v3_hunt_driver.log")
STAGE = os.path.expanduser("~/exoplanet-data/v3_hunt_stage")


def say(m):
    with open(LOG, "a") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M ") + m + "\n")


def in_window(t=None):
    t = t or dt.datetime.now()
    return t.weekday() >= 5 or t.hour >= 18 or t.hour < 7


def start(args, L):
    return subprocess.Popen([PY] + args, cwd=ROOT, start_new_session=True, stderr=subprocess.STDOUT,
                            stdout=open(os.path.join(ROOT, f"results/v3_hunt_{L}", "children.log"), "a"))


def stop(p):
    if p and p.poll() is None:
        try:
            os.killpg(p.pid, signal.SIGTERM); p.wait(30)
        except Exception:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass


def backlog(L):
    d = os.path.join(STAGE, L)
    return [e for e in os.listdir(d) if e.endswith(".ready")] if os.path.isdir(d) else []


def one_list(L, workers):
    out = os.path.join(ROOT, f"results/v3_hunt_{L}")
    if os.path.exists(os.path.join(out, "FINISHED")):
        say(f"list {L}: already finished; skipped")
        return True
    os.makedirs(out, exist_ok=True)
    os.makedirs(os.path.join(STAGE, L), exist_ok=True)
    watch = start(["scripts/usb_reset_watch.py", out], L)
    mover, crashes = None, 0
    try:
        while True:
            if not in_window():
                say(f"list {L}: outside run hours; waiting for 18:00")
                while not in_window():
                    time.sleep(120)
            say(f"list {L}: runner start ({workers} workers)")
            run = start(["scripts/v3_hunt_run.py", "run", L, str(workers)], L)
            while run.poll() is None:
                if mover is None or mover.poll() is not None:
                    if mover is not None:
                        say(f"list {L}: writer stopped (exit {mover.returncode}); restarted"
                            + (" — DRIVE_STOPPED, delete-only" if os.path.exists(os.path.join(out, "DRIVE_STOPPED")) else ""))
                    mover = start(["scripts/v3_hunt_mover.py", L], L)
                time.sleep(20)
            rc = run.returncode
            say(f"list {L}: runner exit {rc}")
            if rc == 0:
                break
            if rc == 3:
                continue
            if rc == 76:
                say(f"list {L}: STOP — Mac below 9 GB free; progress kept; needs a look")
                return False
            crashes += 1
            if crashes > 5:
                say(f"list {L}: more than 5 crashes; stopped")
                return False
            time.sleep(120)
        while backlog(L):
            if mover is None or mover.poll() is not None:
                mover = start(["scripts/v3_hunt_mover.py", L], L)
            time.sleep(10)
        say(f"list {L}: finished; drive backlog empty")
        return True
    finally:
        stop(mover)
        stop(watch)


if __name__ == "__main__":
    lists = [a for a in sys.argv[1:] if not a.isdigit()]
    workers = int(next((a for a in sys.argv[1:] if a.isdigit()), "2"))
    say(f"driver start, lists {lists}, pid {os.getpid()}")
    for L in lists:
        if not one_list(L, workers):
            break
    say("driver finished")
