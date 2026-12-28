"""The fixed repeat test (COUNTS.md): "both labels" after the cross-check, stage B against batch 2 stars finished after 11:15 Dec 27.
Fisher, two-sided, p < 0.05. Run once when batch 2 has ended and the last cross-check round is done. Counts only.
  repeat_test.py --times   how many re-run stars fall in each time group (no labels read)
  repeat_test.py           the test"""
import glob, json, os, sys, time
import pandas as pd
from scipy.stats import fisher_exact
SEEN, FRESH = time.mktime((2026, 12, 27, 7, 15, 0, 0, 0, -1)), time.mktime((2026, 12, 27, 11, 15, 0, 0, 0, -1))
LAB = ("new binary candidate", "new, source not checked")

def first_finish(f):
    """When the star's first try ended: a network re-run writes a new record, so its first try is read from the kept copy."""
    g = f[:-5] + ".first_network.json"
    if not os.path.exists(g):
        return os.path.getmtime(f)
    d = json.load(open(g))
    return time.mktime(time.strptime(d["started"][:19].replace("T", " "), "%Y-%m-%d %H:%M:%S")) + (d.get("seconds") or 0)

def stars(stage):
    return [f for f in glob.glob(f"private/eb_search/{stage}/stars/*.json") if not f.endswith("first_network.json")]

def times():
    r = [first_finish(f[:-len(".first_network.json")] + ".json") for f in glob.glob("private/eb_search/B2/stars/*.first_network.json")]
    print("re-run stars", len(r), "| first try before 07:15:", sum(t < SEEN for t in r), "| 07:15-11:15:", sum(SEEN <= t <= FRESH for t in r),
          "| after 11:15:", sum(t > FRESH for t in r))

def main():
    assert os.path.exists("results/eb_search/FINISHED_B2"), "batch 2 has not ended"
    recs = {s: [(f, json.load(open(f))) for f in stars(s)] for s in ("B", "B2")}
    cat = {(s, d["tic"], k): q.get("category") for s in recs for _, d in recs[s] if d["status"] == "ok" for k, q in enumerate(d["search"]["detections"])}
    o = pd.read_csv("private/eb_search/crosscheck/outcomes.csv").drop_duplicates(["stage", "tic", "k"], keep="last")
    o = o[o.stage.isin(["B", "B2"])]
    labelled = {k for k, c in cat.items() if c in LAB}
    looked = {(r.stage, r.tic, r.k) for r in o.itertuples() if r.before in LAB}
    print("new-labelled signals", len(labelled), "| without a cross-check outcome:", len(labelled - looked), "| old rows no longer labelled new:", len(looked - labelled))
    hit = [(r.stage, r.tic, r.before) for r in o.itertuples() if (r.stage, r.tic, r.k) in labelled and r.outcome == "no match in any catalogue"]
    B = {d["tic"] for _, d in recs["B"] if d["status"] == "ok"}
    a = [sum(s == "B" and t in B and l == x for s, t, l in hit) for x in LAB]
    for name, when in (("as written (record time)", os.path.getmtime), ("by first try", first_finish)):
        S = {d["tic"] for f, d in recs["B2"] if d["status"] == "ok" and when(f) > FRESH}
        b = [sum(s == "B2" and t in S and l == x for s, t, l in hit) for x in LAB]
        p = fisher_exact([[sum(a), len(B) - sum(a)], [sum(b), len(S) - sum(b)]])[1]
        print(f"{name}: stage B {a} of {len(B)} = {sum(a)/len(B)*1e4:.1f}/10k | batch 2 {b} of {len(S)} = {sum(b)/len(S)*1e4:.1f}/10k | p = {p:.4g}")

if __name__ == "__main__":
    times() if "--times" in sys.argv else main()
