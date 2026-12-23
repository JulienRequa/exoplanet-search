"""EB search stage A target list (draft design docs/design_eb_search_2026-12-23.md §1; setup only, nothing searched).

    python scripts/eb_stageA_targets.py        → data/eb_stageA_targets_2026-12-23.csv (+ counts printed)

Targets = union of the named non-blind lists (hunt A = v2 targets, hunt B, hunt C, sibling search set, sibling
calibration set) that have SPOC 2-min light-curve files on the SSD (ExoData; only folder names are listed, no file
is opened). Excluded: blind_v2, the hunt dev-test list (blind_v2 stars), and blind_v3 through the
blind run's own result table (star column only, as scripts/b3b_fresh_set.py, Julien 2026-12-20 option 2);
data/blind_v3* is never opened (audit hook). Counts only are printed.
"""
import os, re, sys, glob
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]


def _hook(event, args):
    if event == "open" and args and isinstance(args[0], str) and "blind_v3" in os.path.basename(args[0]):
        raise PermissionError("never open data/blind_v3*")


sys.addaudithook(_hook)
import pandas as pd
import exodata as X

OUT = os.path.join(ROOT, "data/eb_stageA_targets_2026-12-23.csv")
LISTS = {"hunt_A": "data/hunt_v2_targets_2026-11-25.csv", "hunt_B": "data/hunt_v3B_new_2026-12-08.csv",
         "hunt_C": "data/hunt_v3C_apc_2026-12-06.csv", "sib_search": "data/sibling_search_set_2026-12-09.csv",
         "sib_calib": "data/sibling_calibration_2026-12-09.csv"}
EXCL = ["data/blind_v2.csv", "data/hunt_v3_devtest.csv"]   # blind lists only (design §1); dev stars may be searched
BLIND_RUN = "results/v3_blind_2026-12-06/verdicts.csv"
PAT = re.compile(r"^tess\d{13}-s(\d{4})-(\d{16})-\d{4}-s$")


def tics(f):
    d = pd.read_csv(os.path.join(ROOT, f), comment="#", low_memory=False)
    for c in d.columns:
        if c.strip().lower() in ("tic id", "tic"):
            return set(pd.to_numeric(d[c], errors="coerce").dropna().astype(int))
        if c.strip().lower() == "star":
            return set(d[c].astype(str).str.extract(r"TIC\s*(\d+)")[0].dropna().astype(int))
    raise ValueError(f"no TIC column in {f}")


def main():
    assert not os.path.exists(OUT), f"{OUT} already written; never redraw"
    X.require()
    src = {k: tics(f) for k, f in LISTS.items()}
    excl = set().union(*(tics(f) for f in EXCL))
    blind = pd.read_csv(os.path.join(ROOT, BLIND_RUN), usecols=["star"])["star"].astype(str).str.extract(r"TIC\s*(\d+)")[0]
    blind = set(blind.dropna().astype(int))
    assert len(blind) == 200, f"blind run table: {len(blind)} unique stars, expected 200"
    union = set().union(*src.values())
    keep = union - excl - blind
    sectors = {}
    for base in glob.glob(os.path.join(X.EXODATA, "**", "mastDownload", "TESS"), recursive=True):
        for d in os.listdir(base):
            m = PAT.match(d)
            if m and int(m.group(2)) in keep and os.path.exists(os.path.join(base, d, d + "_lc.fits")):
                sectors.setdefault(int(m.group(2)), set()).add(int(m.group(1)))
    rows = [dict(tic=t, lists="+".join(k for k in LISTS if t in src[k]), n_lc_sectors=len(s),
                 sectors=" ".join(str(x) for x in sorted(s))) for t, s in sorted(sectors.items())]
    pd.DataFrame(rows).to_csv(OUT, index=False)
    print(f"union {len(union)}; excluded blind_v2/devtest {len(union & excl)}; excluded blind_v3 (run table) "
          f"{len(union & blind)}; listed non-blind {len(keep)}; with light curves on the SSD {len(rows)}; "
          f"star-sectors {sum(r['n_lc_sectors'] for r in rows)}")
    for k in LISTS:
        print(f"  {k}: {sum(1 for r in rows if k in r['lists'].split('+'))}")


if __name__ == "__main__":
    main()
