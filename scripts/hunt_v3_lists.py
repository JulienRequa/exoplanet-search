"""v3 hunt target lists (Julien 2026-12-06). Built once from a dated ExoFOP snapshot, then locked by md5
(data/hunt_v3_lists.lock) and committed before any run.

    python scripts/hunt_v3_lists.py build      → data/hunt_v3C_apc_2026-12-06.csv, data/hunt_v3_lists.lock
    python scripts/hunt_v3_lists.py report     → disposition / comment changes of List A since 2026-11-24 (counts)

Cuts (validated, as sampling.py): period 0.5–10 d, depth > 2000 ppm. Every list excludes every star (by TIC) of the
v1 FP sample, the 13 known-planet hosts, dev_v2, dev_v3, blind_v2 and blind_v3 (retired 2026-12-06).
  A (main)        data/hunt_v2_targets_2026-11-25.csv, unchanged (the v2 hunt list; md5 684506ef…).
  B (new)         Julien 2026-12-06 (after the first definition gave 0 TOIs): built AFTER List A finishes, from a
                  fresh ExoFOP download (data/toi_<date>.csv): TOIs added since the 2026-11-24 snapshot (TOI number
                  not in it), same cuts, TFOPWG disposition PC or none yet, every dev / blind_v2 / blind_v3 star
                  excluded, every TOI kept. `python scripts/hunt_v3_lists.py build_b data/toi_<date>.csv`
                  → data/hunt_v3B_new_<date>.csv, its line appended to the lock; committed before it runs.
  C (ambiguous)   TFOPWG = APC in data/toi_2026-12-06.csv, every TOI kept (one per star in practice).
"""
import hashlib
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import sampling as S  # noqa: E402  (KNOWN_TICS only)

SNAP_OLD = "data/toi_2026-11-24.csv"
SNAP = "data/toi_2026-12-06.csv"
LIST_A = "data/hunt_v2_targets_2026-11-25.csv"
LIST_A_MD5 = "684506ef9e006f93f19e50b695e3986f"
LIST_C = "data/hunt_v3C_apc_2026-12-06.csv"
LOCK = "data/hunt_v3_lists.lock"
COLS = ["TOI", "TIC ID", "TFOPWG Disposition", "Period (days)", "Depth (ppm)", "TESS Mag", "Comments"]


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def excluded():
    ex = set(pd.read_csv("data/fp_sample_v1.csv")["TIC ID"]) | set(S.KNOWN_TICS.values())
    for f in ("data/blind_v2.csv", "data/dev_v2.csv", "data/dev_v3.csv", "data/blind_v3.csv"):
        ex |= set(pd.read_csv(f)["TIC ID"])
    return ex


def cuts(t):
    return t["Period (days)"].between(0.5, 10) & (t["Depth (ppm)"] > 2000)


def build():
    assert md5(LIST_A) == LIST_A_MD5
    assert not os.path.exists(LOCK), "lists already locked; never rebuild"
    ex = excluded()
    toi = pd.read_csv(SNAP)
    a = pd.read_csv(LIST_A)
    assert not a["TIC ID"].isin(ex).any()
    c = toi[(toi["TFOPWG Disposition"] == "APC") & cuts(toi) & ~toi["TIC ID"].isin(ex)].sort_values("TOI")[COLS]
    c.to_csv(LIST_C, index=False)
    old = pd.read_csv(SNAP_OLD)
    new = toi[~toi.TOI.isin(old.TOI)]
    b_n = int(((new["TFOPWG Disposition"] == "PC") & cuts(new) & ~new["TIC ID"].isin(ex)).sum())
    lines = [f"snapshot {SNAP} md5 {md5(SNAP)} (downloaded 2026-12-06 from ExoFOP)",
             f"excluded stars {len(ex)}",
             f"A {LIST_A} md5 {LIST_A_MD5} rows {len(a)} stars {a['TIC ID'].nunique()}",
             f"B not built: {b_n} TOIs match 'TFOPWG = PC, added since {SNAP_OLD}' ({len(new)} new TOIs, "
             f"{int(cuts(new).sum())} in the cuts, TFOPWG disposition not yet assigned); waits for Julien",
             f"C {LIST_C} md5 {md5(LIST_C)} rows {len(c)} stars {c['TIC ID'].nunique()}",
             f"overlap A-C stars {len(set(a['TIC ID']) & set(c['TIC ID']))}"]
    open(LOCK, "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


def build_b(snap):
    lock = open(LOCK).read()
    assert "\nB data/" not in lock, "List B already locked; never rebuild"
    date = os.path.basename(snap)[4:14]
    out = f"data/hunt_v3B_new_{date}.csv"
    ex = excluded()
    toi = pd.read_csv(snap)
    old = pd.read_csv(SNAP_OLD)
    disp = toi["TFOPWG Disposition"]
    b = toi[~toi.TOI.isin(old.TOI) & cuts(toi) & (disp.isna() | (disp == "PC"))
            & ~toi["TIC ID"].isin(ex)].sort_values("TOI")[COLS]
    b.to_csv(out, index=False)
    a, c = pd.read_csv(LIST_A), pd.read_csv(LIST_C)
    line = (f"B {out} md5 {md5(out)} rows {len(b)} stars {b['TIC ID'].nunique()} (snapshot {snap} md5 {md5(snap)}; "
            f"TFOPWG PC {int((b['TFOPWG Disposition'] == 'PC').sum())}, none {int(b['TFOPWG Disposition'].isna().sum())}; "
            f"stars shared with A {len(set(b['TIC ID']) & set(a['TIC ID']))}, with C {len(set(b['TIC ID']) & set(c['TIC ID']))})")
    open(LOCK, "a").write(line + "\n")
    print(line)


def report():
    a = pd.read_csv(LIST_A)
    toi = pd.read_csv(SNAP)
    m = a.merge(toi[["TOI", "TFOPWG Disposition", "Comments"]], on="TOI", how="left", suffixes=("", "_now"))
    gone = m["TFOPWG Disposition_now"].isna()
    disp = ~gone & (m["TFOPWG Disposition_now"] != m["TFOPWG Disposition"])
    com = ~gone & (m["Comments"].fillna("") != m["Comments_now"].fillna(""))
    print(f"List A ({len(a)} TOIs) in {SNAP}: missing {int(gone.sum())}, disposition changed {int(disp.sum())}, "
          f"comment changed {int(com.sum())}")
    if disp.any():
        print(m[disp].groupby(["TFOPWG Disposition", "TFOPWG Disposition_now"]).size().to_string())


if __name__ == "__main__":
    if sys.argv[1] == "build_b":
        build_b(sys.argv[2])
    else:
        {"build": build, "report": report}[sys.argv[1]]()
