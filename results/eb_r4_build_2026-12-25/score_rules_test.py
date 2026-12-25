"""Round 4 build check: which configuration score() picks (§15.3–4), on round-3 records standing in for T1‴–T3‴.
Run with EB_DEV=<scratch> so that nothing is written to the real results folder."""
import os, sys, json
assert os.environ.get("EB_DEV"), "scratch only"
sys.path[:0] = [os.path.expanduser("~/code/exoplanet-search/scripts")]; os.chdir(os.path.expanduser("~/code/exoplanet-search"))
import eb_run as R, eb_search as E
for a in "123": R.STAGES[f"T{a}ppp"] = R.STAGES[f"T{a}pp"]
real_rec, real_counts = R.record, R.counts
def case(name, rec=real_rec, cnt=real_counts):
    R.record, R.counts = rec, cnt
    for f in os.listdir(R.PUB): os.remove(os.path.join(R.PUB, f))
    go = R.score(); c = json.load(open(R.PUB + "/RUN_CONFIG.json")); out = []
    for st in ("T2ppp", "A", "B3"):
        R.set_flags(E, st); out.append((st, E.FIX_R4B, E.FIX_R4C1, E.FIX_R4C2, E.PERIOD_CLEANUP))
    print(f"{name}: starts {go}, config {c['config']!r} ({c['reason']}), markers {sorted(f for f in os.listdir(R.PUB) if f.startswith('TESTS_'))}, flags {out}")
def alter(stage, k, cls, P=None):
    rows = {int(r["tic"]): r for r in R.rows(stage)}; pick = set(list(rows)[:k])
    def f(st, tic):
        r = real_rec(st, tic)
        if st == stage and int(tic) in pick:
            r = dict(r, status="ok", search=dict(detections=[dict(same_system_as=None, cls=dict(cls=cls, P_adopt=rows[int(tic)].get("P_cat", 1) * (P or 1), twin_ambiguous=False, edge_short=False, box_cut=False))]))
        return r
    return f
case("as round 3 (T1 fails, T2/T3 pass)")
case("T2 fails", alter("T2ppp", 20, "EB-2"))
case("T3 fails", alter("T3ppp", 40, "EB-1"))
case("fallback", alter("T1ppp", 200, "EB-2", 3.0))
case("all pass", alter("T1ppp", 200, "EB-2", 1.0))
case("T3 > 2 % errors", cnt=lambda s: (lambda c: dict(c, status=dict(c["status"], error=60)) if s == "T3ppp" else c)(real_counts(s)))
