"""Phase 1c: the fresh B-E2 set of real false positives (docs/design_sibling_B3b_2026-12-20.md §3; Julien approved
2026-12-20 with option 2 for the blind exclusion).

Every TFOPWG FP TOI in data/toi_2026-12-08.csv inside the frame of all earlier samples (sampling.pool: P 0.5–10 d,
depth > 2000 ppm, one TOI per star, lowest TOI kept) whose star is in no earlier table:
- every table sampling.used_tics() reads (data/*.csv except TOI snapshots and Claret; results/ and private/ tables;
  TIC / star / TOI columns; the 13 known hosts), except anything of the blind_v3 sample or its run, which is never
  opened here (an audit hook refuses any open of data/blind_v3*);
- the blind_v3 stars, from the blind run's results table: only its star-ID column is read (pandas usecols), in
  memory; the script checks it holds 200 unique stars and prints counts only. No class or verdict is read.
Writes data/b3b_fresh_fp_2026-12-20.csv and prints counts, the v3-hunt-list overlap (counts only) and the pass bar
K = floor(0.03 · N).

    python scripts/b3b_fresh_set.py
"""
import os, sys, glob, hashlib, math
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]
os.chdir(ROOT)


def _hook(event, args):
    if event == "open" and args and "blind_v3" in os.path.basename(str(args[0])):
        raise PermissionError("never open data/blind_v3*")


sys.addaudithook(_hook)
import pandas as pd
from sampling import pool, KNOWN_TICS, BLIND3_SNAPSHOT

SNAP = "data/toi_2026-12-08.csv"
OUT = "data/b3b_fresh_fp_2026-12-20.csv"
BLIND_RUN = "results/v3_blind_2026-12-06/verdicts.csv"
SKIP = ("blind_v3", "v3_blind_2", "v2_on_blind_v3")          # the blind sample and its runs: never read here
V3_HUNT = ("data/hunt_v3", "results/v3_hunt_")


def tics_of(f, toi2tic):
    try:
        d = pd.read_csv(f, low_memory=False)
    except Exception:
        return set()
    out = set()
    for c in d.columns:
        cl = c.strip().lower()
        if cl in ("tic id", "tic"):
            out |= set(pd.to_numeric(d[c], errors="coerce").dropna().astype(int))
        elif cl == "star":
            m = d[c].astype(str).str.extract(r"TIC\s*(\d+)")[0].dropna()
            out |= set(m.astype(int))
        elif cl == "toi":
            t = pd.to_numeric(d[c], errors="coerce").dropna().round(2)
            out |= {int(toi2tic[x]) for x in t if x in toi2tic}
    return out


def main():
    assert not os.path.exists(OUT), f"{OUT} already written; never redraw"
    toi = pd.concat([pd.read_csv("data/toi_2026-11-24.csv"), pd.read_csv(BLIND3_SNAPSHOT),
                     pd.read_csv(SNAP, comment="#")])
    toi2tic = dict(zip(toi["TOI"].round(2), toi["TIC ID"]))
    files = [f for f in glob.glob("data/*.csv") if "toi_" not in f and "claret" not in f]
    files += glob.glob("results/**/*.csv", recursive=True) + glob.glob("private/**/*.csv", recursive=True)
    files = [f for f in files if not any(s in f for s in SKIP)]
    used, hunt3 = set(KNOWN_TICS.values()), set()
    for f in files:
        t = tics_of(f, toi2tic)
        (hunt3 if f.startswith(V3_HUNT) else used).update(t)
    blind = pd.read_csv(BLIND_RUN, usecols=["star"])["star"].astype(str).str.extract(r"TIC\s*(\d+)")[0]
    blind = set(blind.dropna().astype(int))
    assert len(blind) == 200, f"blind run table: {len(blind)} unique stars, expected 200"

    snap = pd.read_csv(SNAP, comment="#")
    frame = pool(snap, ["FP"], set())
    before_blind = pool(snap, ["FP"], used)                       # not in any non-blind, non-v3-hunt table
    cand = pool(snap, ["FP"], used | blind)
    in_hunt3 = cand["TIC ID"].isin(hunt3)
    fresh = cand[~in_hunt3].sort_values("TOI")
    cols = ["TOI", "TIC ID", "TFOPWG Disposition", "Period (days)", "Depth (ppm)", "TESS Mag", "Comments"]
    fresh[cols].to_csv(OUT, index=False)
    raw = open(OUT, "rb").read()
    N = len(fresh)
    K = math.floor(0.03 * N)
    eb = fresh["Comments"].fillna("").str.contains(r"\bEB\b|SEB|NEB|BEB|eclips", case=False, regex=True)
    print(f"FP stars in the frame (12-08 snapshot): {len(frame)}")
    print(f"not in any earlier non-blind table (v3 hunt lists aside): {len(before_blind)}")
    print(f"blind run table: {len(blind)} unique star IDs read (ID column only); removed: {len(before_blind) - len(cand)}")
    print(f"also in the v3 hunt lists (removed): {int(in_hunt3.sum())}")
    print(f"fresh set N = {N} (EB-type ExoFOP comment: {int(eb.sum())})")
    print(f"pass bar K = floor(0.03 x {N}) = {K}")
    print(f"{OUT} md5 {hashlib.md5(raw).hexdigest()}")


if __name__ == "__main__":
    main()
