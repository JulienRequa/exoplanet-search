"""Added diagnostic to the B against batch 2 repeat test: were the stars seen by TESS (2-min data) only after the catalogues' last sector?
Counts only. Written before the repeat test and before any sector split was looked at. It has no pass/fail and cannot change the repeat test.
  sector_check.py --test   made-up stars and labels only (no real result is read)
  sector_check.py          real run, once, right after the repeat test"""
import glob, json, os, re, sys, time
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from repeat_test import first_finish
CUTS = ((26, "after sector 26 (past the TESS EB catalogue and IJspeert+ 2021)"), (45, "after sector 45 (also past Shi+ 2022)"),
        (82, "after sector 82 (past all TESS catalogues used, Kostov+ 2025 included)"))
LAB = ("new binary candidate", "new, source not checked")
LISTS = {"B": "data/eb_stageB_sample_2026-12-23.csv", "B2": "data/eb_batch2_order_2026-12-23.csv"}
SEEN, FRESH = time.mktime((2026, 12, 27, 7, 15, 0, 0, 0, -1)), time.mktime((2026, 12, 27, 11, 15, 0, 0, 0, -1))

def first_sector(lc_files):           # lists hold the EARLIEST (up to 6) sectors, so the first one is the star's first 2-min sector
    return min(int(x) for x in re.findall(r"-s(\d{4})-", lc_files))

def table(stars, new):
    """stars: group, stage, tic, first. new: stage, tic, label (unmatched signals after the cross-check)."""
    out = []
    j = new.merge(stars, on=["stage", "tic"])
    for g, s in stars.groupby("group", sort=False):
        q = j[j.group == g]
        for cut, name in CUTS:
            r = s["first"] > cut; rq = q["first"] > cut
            row = {"sample": g, "first seen": name, "stars": len(s), "recent stars": int(r.sum()), "share %": round(100 * r.mean(), 1)}
            for lab, w in (("candidates", q.label == LAB[0]), ("not checked", q.label == LAB[1]), ("both", q.label.isin(LAB))):
                row[lab] = int(w.sum()); row[lab + " recent"] = int((w & rq).sum())
            row["both per 10k, recent stars"] = round(1e4 * row["both recent"] / max(r.sum(), 1), 1)
            row["both per 10k, other stars"] = round(1e4 * (row["both"] - row["both recent"]) / max((~r).sum(), 1), 1)
            out.append(row)
    return pd.DataFrame(out)

def test():
    assert first_sector("tess1-s0027-1-s_lc.fits tess2-s0104-1-s_lc.fits") == 27
    st = pd.DataFrame([("X", "B", 1, 26), ("X", "B", 2, 27), ("X", "B", 3, 83), ("X", "B", 4, 46), ("Y", "B2", 1, 5)], columns=["group", "stage", "tic", "first"])
    nw = pd.DataFrame([("B", 1, LAB[0]), ("B", 2, LAB[0]), ("B", 3, LAB[1]), ("B2", 1, LAB[0])], columns=["stage", "tic", "label"])
    t = table(st, nw); x = t[t["sample"] == "X"]
    assert list(x["recent stars"]) == [3, 2, 1] and list(x["candidates recent"]) == [1, 0, 0] and list(x["both recent"]) == [2, 1, 1]
    assert list(x["both per 10k, other stars"]) == [10000.0, 10000.0, 6666.7] and list(t[t["sample"] == "Y"]["candidates recent"]) == [0, 0, 0]
    print("ALL OK")

def main():
    first = {s: {int(t): first_sector(f) for t, f in zip(d.tic, d.lc_files)} for s, d in ((s, pd.read_csv(p)) for s, p in LISTS.items())}
    S = []
    for s in LISTS:
        for f in glob.glob(f"private/eb_search/{s}/stars/*.json"):
            if f.endswith("first_network.json"): continue
            d = json.load(open(f)); m = first_finish(f)      # re-run stars grouped by their first try
            if d["status"] != "ok": continue
            g = "stage B" if s == "B" else "batch 2 to 07:15 Dec 27" if m < SEEN else "batch 2 after 11:15 Dec 27 (repeat test)" if m > FRESH else None
            if g: S.append((g, s, d["tic"], first[s][d["tic"]]))
    S = pd.DataFrame(S, columns=["group", "stage", "tic", "first"])
    o = pd.read_csv("private/eb_search/crosscheck/outcomes.csv")
    o = o[o.before.isin(LAB) & (o.outcome == "no match in any catalogue")].drop_duplicates(["stage", "tic", "k"], keep="last")
    print(table(S, o.rename(columns={"before": "label"})[["stage", "tic", "label"]]).T.to_string())

if __name__ == "__main__":
    test() if "--test" in sys.argv else main()
