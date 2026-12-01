"""Write the SAFE TO EJECT message (called by scripts/pause_at.sh after the 3:15 am pause, Julien 2026-11-30).
Checks: no write in progress (downloader phase), no file on the drive open by any program (lsof; Spotlight's mds
listed separately), downloader stopped. Lists every simulation with how far it got. Reads only our own files,
the process list and lsof; nothing on the drive is read or written."""
import os, sys, time, subprocess
sys.path.insert(0, "scripts")
import pandas as pd
import exodata as X

R = "results/allsectors_download_2026-11-30"
PYCMD = "/opt/anaconda3/envs/exoplanet/bin/python sims/"
OUT = os.environ.get("SAFE_OUT", os.path.join(R, "SAFE_TO_EJECT.txt"))


def alive(pidfile):
    try:
        os.kill(int(open(pidfile).read()), 0); return True
    except Exception:
        return False


def sims():
    pause = pd.read_csv("results/sim_pause_status.csv") if os.path.exists("results/sim_pause_status.csv") else None
    L = []
    for name, final, pat in (("(e)/(f) simulation", "results/verdict_v3_sim_2026-11-30.csv", "verdict_v3_sim.py run"),
                             ("pixel re-validation", "results/allsectors_pixel_sim_2026-11-30.csv.complete",
                              "allsectors_revalidation_sim.py pixel"),
                             ("tier re-validation", "results/allsectors_tier_sim_2026-11-30.csv.complete",
                              "allsectors_revalidation_sim.py tier")):
        procs = subprocess.run(["ps", "-axo", "command"], capture_output=True, text=True).stdout.splitlines()
        running = any(l.startswith(PYCMD + pat) for l in procs)          # the python process itself, not a waiter
        if os.path.exists(final):
            L.append(f"  {name}: FINISHED")
        elif running:
            L.append(f"  {name}: STILL RUNNING (did not pause in time; it does not use the drive)")
        elif pause is not None and (pause.simulation == name).any():
            r = pause[pause.simulation == name].iloc[-1]
            L.append(f"  {name}: PAUSED at a clean checkpoint, {r.done:,} of {r.total:,} saved ({r.done / r.total:.0%}) at {r.time[11:16]}")
        else:
            L.append(f"  {name}: not started")
    return L


def main():
    os.sync()
    phase = open(os.path.join(R, "phase")).read().split()[0] if os.path.exists(os.path.join(R, "phase")) else "none"
    dl_running = alive(os.path.join(R, "downloader.pid"))
    ls = subprocess.run(f"lsof 2>/dev/null | grep -F '{X.VOLUME}' || true", shell=True, capture_output=True,
                        text=True).stdout.strip().splitlines()
    spotlight = [l for l in ls if l.startswith("mds")]
    others = [l for l in ls if not l.startswith("mds")]
    mounted = os.path.ismount(X.VOLUME)
    ok = (not dl_running) and phase != "write" and not others
    s = pd.read_csv(os.path.join(R, "status.csv"))
    okr = s[s.error.isna()]
    stopped = os.path.exists(os.path.join(R, "DRIVE_STOPPED"))
    L = [f"{'SAFE TO EJECT' if ok else 'NOT SAFE YET — wait, or ask Claude'}   ({time.strftime('%Y-%m-%d %H:%M')})", "",
         "DRIVE",
         f"  mounted: {'yes' if mounted else 'no'}; downloader running: {'yes' if dl_running else 'no'}; "
         f"last phase: {phase}; all writes flushed (sync)",
         f"  programs with files open on the drive: {len(others)}" + (f" (Spotlight: {len(spotlight)}, harmless)" if spotlight else ""),
         f"  downloads: {okr.star.nunique()} of 448 stars done, {int(okr.tpf_new.sum())} pixel files + "
         f"{int(okr.lc_new.sum())} light curves new, {okr.gb_new.sum():.1f} GB"
         + ("; drive work was STOPPED after a USB reset (Mac mode)" if stopped else ""),
         "  to eject: Finder → Eject \"Extreme SSD\"", "",
         "SIMULATIONS (they do not use the drive)"] + sims() + ["",
         "RESUME AT SCHOOL",
         "  downloads:   plug the drive in — the waiting wrapper resumes by itself. If the Mac was restarted:",
         "               cd ~/code/exoplanet-search && zsh scripts/allsectors_run.sh",
         "  simulations: cd ~/code/exoplanet-search && zsh scripts/resume_sims.sh"]
    L += [f"  open: {l[:120]}" for l in others[:10]]
    open(OUT, "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
