"""Runs the blind_v3 test start to finish: frozen v3 first, then frozen v2 (tag v2-freeze).

Only runs in Julien's window: weekends, and weeknights 18:00–07:00. At 07:00 on a weekday the
current run is stopped (progress kept) and resumed at 18:00. A v2 star that hangs (no new
result for STALL_S) is restarted; a star that hangs twice is listed in skip.txt and recorded
as an error row. Everything is logged to results/blind_v3_driver.log.

    nohup caffeinate -i python scripts/blind_v3_driver.py &
"""
import datetime as dt
import os
import signal
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
LOG = os.path.join(ROOT, "results", "blind_v3_driver.log")
WT = os.path.expanduser("~/exoplanet-data/v2-freeze-worktree")
V2OUT = os.path.join(ROOT, "results", "v2_on_blind_v3", "v2_verdicts.csv")
STALL_S = 45 * 60


def say(m):
    with open(LOG, "a") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M ") + m + "\n")


def in_window(t=None):
    t = t or dt.datetime.now()
    return t.weekday() >= 5 or t.hour >= 18 or t.hour < 7


def wait_window():
    if not in_window():
        say("outside run hours; waiting for 18:00")
    while not in_window():
        time.sleep(120)


def kill(p):
    try:
        os.killpg(p.pid, signal.SIGTERM)
        time.sleep(20)
        os.killpg(p.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def supervise(cmd, env=None, stall=None):
    """Run cmd in its own process group. Returns 'done', 'window' or 'stall'."""
    p = subprocess.Popen(cmd, cwd=ROOT, env=env, start_new_session=True,
                         stdout=open(LOG.replace(".log", "_child.log"), "a"), stderr=subprocess.STDOUT)
    last = time.time()
    while p.poll() is None:
        time.sleep(30)
        if stall:
            m = os.path.getmtime(stall) if os.path.exists(stall) else 0
            last = max(last, m)
            if time.time() - last > STALL_S:
                kill(p)
                return "stall"
        if not in_window():
            kill(p)
            return "window"
    say(f"exit code {p.returncode}: {' '.join(cmd[1:])}")
    return "done" if p.returncode == 0 else f"exit {p.returncode}"


def v3():
    started = False
    while True:
        wait_window()
        env = dict(os.environ)
        if started:
            env["V3B_RESUME"] = "1"
            say("v3: resuming after a stop for run hours (not a crash; RUN_STARTED notes it as a resume)")
        say("v3: run 3 workers")
        r = supervise([PY, "scripts/v3_blind_run.py", "run", "3"], env=env)
        started = True
        if r == "done":
            break
        if r != "window":
            say(f"v3: runner stopped ({r}); not restarting automatically")
            return False
    r = supervise([PY, "scripts/v3_blind_run.py", "report"])
    say(f"v3: report {r}")
    return True


def v2():
    os.makedirs(os.path.dirname(V2OUT), exist_ok=True)
    cur = os.path.join(os.path.dirname(V2OUT), "current.txt")
    hangs = {}
    for _ in range(60):
        wait_window()
        say("v2: run (v2-freeze worktree)")
        r = supervise([PY, "scripts/v2_on_blind_v3.py", WT, V2OUT], stall=V2OUT)
        if r == "done":
            break
        if r == "stall":
            star = open(cur).read().strip() if os.path.exists(cur) else "?"
            hangs[star] = hangs.get(star, 0) + 1
            say(f"v2: no new result for {STALL_S // 60} min; restarting (hang {hangs[star]} on this star)")
            if hangs[star] >= 2:
                open(os.path.join(os.path.dirname(V2OUT), "skip.txt"), "a").write(star + "\n")
                say("v2: star hung twice → skip.txt (error row)")
        elif r != "window":
            say(f"v2: runner stopped ({r}); not restarting automatically")
            return False
    r = supervise([PY, os.path.join(WT, "dev_set.py"), "summary", V2OUT])
    return True


if __name__ == "__main__":
    say(f"driver start, pid {os.getpid()}")
    ok = v3()
    if ok:
        v2()
    say("driver finished")
