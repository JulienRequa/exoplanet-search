"""v3 hunt target lists (Julien 2026-12-06). Built once from a dated ExoFOP snapshot, then locked by md5
(data/hunt_v3_lists.lock) and committed before any run.

    python scripts/hunt_v3_lists.py build      → data/hunt_v3C_apc_2026-12-06.csv, data/hunt_v3_lists.lock
    python scripts/hunt_v3_lists.py report     → disposition / comment changes of List A since 2026-11-24 (counts)

Cuts (validated, as sampling.py): period 0.5–10 d, depth > 2000 ppm. Every list excludes every star (by TIC) of the
v1 FP sample, the 13 known-planet hosts, dev_v2, dev_v3, blind_v2 and blind_v3 (retired 2026-12-06).
  A (main)        data/hunt_v2_targets_2026-11-25.csv, unchanged (the v2 hunt list; md5 684506ef…).
  B (new)         open TOIs (TFOPWG = PC) added to ExoFOP since the 2026-11-24 snapshot — EMPTY in the 2026-12-06
                  snapshot (the 8 new TOIs, alerted 2026-12-04, have no TFOPWG disposition yet). Not built until
                  Julien decides what B should be.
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
    {"build": build, "report": report}[sys.argv[1]]()
