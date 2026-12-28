"""Batch 3 comparison test, fixed 2026-12-28 before any batch 3 label was looked at (rule: COUNTS.md). Counts only. Run once, when batch 3 has
ended, its network re-run included, and the last cross-check round had no failed catalogue.
  batch3_test.py --test   made-up numbers only
  batch3_test.py          the test"""
import json, os, sys, time
import pandas as pd
from scipy.stats import fisher_exact
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from repeat_test import LAB, first_finish, stars
START = time.mktime((2026, 12, 28, 14, 0, 0, 0, 0, -1))      # batch 3 stars whose first try ended after 14:00 Dec 28
LOW, HIGH = 49.0, 63.0                                       # per 10,000: the outer quarters of 42-70

def read(k3, n3, kb, nb, k2, n2):
    r = 1e4 * k3 / n3
    pb, p2 = (fisher_exact([[k3, n3 - k3], [k, n - k]])[1] for k, n in ((kb, nb), (k2, n2)))
    if r >= HIGH and pb < 0.05 and p2 >= 0.05:
        v = "stage B was probably a low draw"
    elif r <= LOW and p2 < 0.05 and pb >= 0.05:
        v = "batch 2 is the odd one"
    else:
        v = "unresolved"
    return r, pb, p2, v

def test():
    f = lambda r: read(round(r * 4.48), 44800, 42, 10000, 281, 39978)[3]
    assert [f(r) for r in (20, 42, 48)] == ["unresolved", "batch 2 is the odd one", "batch 2 is the odd one"]
    assert [f(r) for r in (52, 58, 61)] == ["unresolved"] * 3
    assert [f(r) for r in (64, 70, 78, 100)] == ["stage B was probably a low draw"] * 3 + ["unresolved"]
    print("ALL OK")

def main():
    assert os.path.exists("results/eb_search/FINISHED_B3"), "batch 3 has not ended"
    recs = {s: [(f, json.load(open(f))) for f in stars(s)] for s in ("B", "B2", "B3")}
    ok = {s: {d["tic"] for f, d in recs[s] if d["status"] == "ok" and (s != "B3" or first_finish(f) > START)} for s in recs}
    lab = {(s, d["tic"], k): q.get("category") for s in recs for _, d in recs[s] if d["tic"] in ok[s] for k, q in enumerate(d["search"]["detections"]) if q.get("category") in LAB}
    o = pd.read_csv("private/eb_search/crosscheck/outcomes.csv").drop_duplicates(["stage", "tic", "k"], keep="last")
    out = {(r.stage, r.tic, r.k): r.outcome for r in o.itertuples()}
    miss = sum(k not in out for k in lab); assert miss == 0, f"{miss} signals have no cross-check outcome: run a round first"
    hit = {s: [sum(k[0] == s and c == x and out[k] == "no match in any catalogue" for k, c in lab.items()) for x in LAB] for s in recs}
    for s in recs:
        print(f"{s}: {hit[s]} of {len(ok[s])} = {sum(hit[s]) / len(ok[s]) * 1e4:.1f} per 10,000")
    r, pb, p2, v = read(sum(hit["B3"]), len(ok["B3"]), sum(hit["B"]), len(ok["B"]), sum(hit["B2"]), len(ok["B2"]))
    print(f"batch 3 against stage B p = {pb:.4g} | against batch 2 p = {p2:.4g} | reading: {v}")

if __name__ == "__main__":
    test() if "--test" in sys.argv else main()
