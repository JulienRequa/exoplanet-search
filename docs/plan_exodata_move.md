# Plan: moving bulk data to the external drive (ExoData) — 2026-11-30, NOT STARTED

Status: plan only. Nothing moves until Julien approves. The drive holds other people's files: code and
scripts only ever touch `<drive>/ExoData/`, never anything else on the drive.

## What moves

| What | Where now | Size | Files | Goes to |
|---|---|---|---|---|
| lightkurve download cache (dev, sibling-pool prefetch, extra sectors) | `~/.lightkurve/cache/mastDownload` | 42 GB | 21,944 (≈ 1.9 MB each) | `ExoData/lightkurve_cache/` |
| prepared dev light curves (`v3dev_raw`, `v3dev`) | session scratchpad (wiped on reboot) | 0.45 GB | ~900 | `ExoData/prepared/` |
| pixel-file downloads (all-sectors run) | temporary folders, deleted per star | 0 now; ≤ 0.75 GB at a time | — | `ExoData/pixel_tmp/` |
| sibling-pool star list and status | `data/`, `results/` in the repo | < 1 MB | — | **stays** (small, in git) |
| repo, results, DEVLOG, private/ | `~/code/exoplanet-search` | 0.2 GB | — | **stays** |

Space freed on the Mac: about **42.5 GB** (free space 10 GB → about 52 GB).
Space used on the drive: about 53 GB (exFAT stores every file in 1 MB blocks, so ~21,900 files of
~1.9 MB waste ~0.5 MB each, ≈ +11 GB). The drive has 914 GB free.

## How the move would run (after approval)
1. Copy, don't move: folders copied in batches of 1,000 star folders, with caffeinate on.
   Copy without macOS extended attributes (avoids the hidden `._` files on exFAT).
2. Check every copied file (size + checksum) against the original. Any mismatch → stop and report.
3. Only after Julien approves a second time: delete the Mac copy of the cache. (Deleting is asked separately.)

## Pointing the code at the drive
- One small module, `scripts/exodata.py`, owns the paths: `EXODATA = /Volumes/<drive>/ExoData`,
  lightkurve `cache_dir`, `PREP_DIR`, `PIXEL_TMP`. Every run script calls `exodata.require()` at start.
- lightkurve: set `cache_dir` in `~/.lightkurve/config/lightkurve.cfg`, or via the module. Important:
  lightkurve **silently falls back to the current folder** if its cache folder is missing, and would then
  re-download everything into the repo. The guard below prevents that.

## If the drive is unplugged (stop cleanly, no crash, no re-download)
`exodata.require()` checks, before a run AND before every star:
- the drive is actually mounted (`os.path.ismount`) and it is the right drive (a marker file inside
  ExoData). This matters: if a script just did `mkdir` on the path while the drive is out, macOS could
  create a fake folder on the Mac and fill the internal disk.
- If the check fails: the current star's partial files are discarded, progress so far is already saved
  (all long runs save after every star), a line goes to the log and DEVLOG ("drive missing — stopped
  cleanly at star N"), and the script exits with a dedicated code (75). It never downloads to a fallback.
- The overnight wrapper treats code 75 as "wait": it checks every 5 minutes for the drive and resumes
  from the saved progress when it is back. No restart from scratch, no re-download.
- Results and logs are always written to the repo on the Mac, so an unplug never loses results.

## Write safety (agreed 2026-11-30)
- Short bursts: one result file per star (an `.npz` per star), never thousands of tiny files.
- caffeinate runs during every run that uses the drive.
- Spotlight exclusion: Julien does it himself (not changed by Claude).
