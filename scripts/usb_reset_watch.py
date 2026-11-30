"""USB reset watcher for the all-sectors downloads (Julien 2026-11-30: "If any USB reset happens while writing to
the drive: stop all drive writes immediately and switch the downloads to the Mac ... Resets while only reading are
less serious, but log every one").

    python scripts/usb_reset_watch.py OUTD            → streams the kernel log (read-only)
    python scripts/usb_reset_watch.py OUTD --stdin    → test: reads log lines from stdin instead

Every kernel line about the SanDisk ("Extreme SSD") is appended to OUTD/usb_events.log. A "terminateDevice" line is
a reset (the drive dropped off USB, even if it came back within milliseconds). For each reset the downloader's
phase (OUTD/phase, written by scripts/allsectors_download.py) decides:
  write, or after_write within WRITE_GRACE s of the sync  → WRITE-TIME reset: create OUTD/DRIVE_STOPPED and kill the
                                                            downloader (pid in OUTD/downloader.pid) at once; the
                                                            wrapper restarts it in Mac mode
  anything else (idle, searching, reading, stopped)       → logged as a non-write reset only
Every reset gets one line in OUTD/usb_resets.csv (time, phase, action).
"""
import os, sys, time, signal, subprocess

OUTD = sys.argv[1]
PHASE = os.path.join(OUTD, "phase")
STOPFLAG = os.path.join(OUTD, "DRIVE_STOPPED")
PIDFILE = os.path.join(OUTD, "downloader.pid")
EVENTS = os.path.join(OUTD, "usb_events.log")
RESETS = os.path.join(OUTD, "usb_resets.csv")
WRITE_GRACE = 10.0


def phase():
    try:
        p, t = open(PHASE).read().split()[:2]
        return p, float(t)
    except Exception:
        return "unknown", 0.0


def handle(line):
    if "Extreme SSD" not in line:
        return
    with open(EVENTS, "a") as f:
        f.write(line.rstrip("\n") + "\n")
    if "terminateDevice" not in line:
        return
    p, t = phase()
    now = time.time()
    writing = (p == "write") or (p == "after_write" and now - t <= WRITE_GRACE)
    action = "logged (not writing)"
    if writing and not os.path.exists(STOPFLAG):
        with open(STOPFLAG, "w") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} USB reset while writing (phase {p})\n")
        action = "DRIVE_STOPPED"
        try:
            os.kill(int(open(PIDFILE).read()), signal.SIGKILL)   # immediately; no further write calls
            action += ", downloader killed"
        except Exception as e:
            action += f", kill failed: {e}"
    elif writing:
        action = "write-time (drive already stopped)"
    new = not os.path.exists(RESETS)
    with open(RESETS, "a") as f:
        if new:
            f.write("time,phase,seconds_since_phase,action\n")
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')},{p},{now - t:.1f},{action}\n")


def main():
    if "--stdin" in sys.argv:
        src = sys.stdin
    else:
        src = subprocess.Popen(["/usr/bin/log", "stream", "--style", "compact", "--predicate",
                                'process == "kernel" AND eventMessage CONTAINS "Extreme SSD"'],
                               stdout=subprocess.PIPE, text=True, bufsize=1).stdout
    for line in src:
        handle(line)


if __name__ == "__main__":
    main()
