"""Round 4 on real stars, before vs after (counts only). `spent`: used test sets of rounds 1–3 — variables T2, T2′, T2″
and flipped stars T3′, T3″ that had a detection a round-4 fix could touch (EW-like, variable, eclipse-like; other stars
cannot change). They are used up, so this is a safety check, not a test. `t1`: the T1″ detached binaries never called a
binary (the misses the fixes were designed from — not evidence that the fixes work). `dev`: data/dev_v3.csv.

    python r4_real.py spent|t1|dev OUT.jsonl"""
import sys, os, json, time, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from multiprocessing import Pool
from collections import Counter
from r4_common import E, BIN, both, ROOT
os.chdir(ROOT)
import eb_run as R
TOUCH = ("EW-like", "variable, not a binary", "eclipse-like, not confirmed")


def acts(raw, star, flip, dets):
    """Speed only: the fixes act after a detection, so the stored detections are classified again (round-3 code, same
    data, same masks) with the fixes on; the full before/after search runs only when a fix acts on one of them."""
    from r4_common import flags, which
    flags(True); masks = []
    for d in dets:
        d = {k: v for k, v in d.items()}
        secs = E.prepare(raw, masks, flip); t, f, _, sec = E.S.stitch(secs)
        sm = E.prepare(raw, masks + E.mask_of(dict(d, cls=None)), flip, keep_masked=True)
        tc, fc, _, sc = E.S.stitch(sm); c1 = E.classify(tc, fc, sc, d, star)
        sm = E.prepare(raw, masks + E.mask_of(dict(d, cls=c1)), flip, keep_masked=True)
        tc, fc, _, sc = E.S.stitch(sm)
        if which(E.classify(tc, fc, sc, d, star)):
            return True
        masks += E.mask_of(d)
    return False


def one(a):
    import sibling_search as S
    tag, files, flip, tic = a
    try:
        raw = S.load(files)
        if tic is not None and tag != "T2":           # T2 is from round 1 (older detection code): always searched in full
            r = R.record(tag, tic); ds = r["search"]["detections"]
            if not acts(raw, R.header(files[0][1]), flip, ds):
                x = [dict(cls=d["cls"]["cls"], P=d["cls"]["P_adopt"], fix=None, snr=d["snr"], d1=d["cls"]["depth1"]) for d in ds]
                return tag, x, x, None
        b, c = both(raw, R.header(files[0][1]), flip)
        return tag, b, c, None
    except Exception as ex:
        import traceback
        return tag, None, None, traceback.format_exc()[-500:]


def jobs(what):
    out, miss = [], 0
    roots = R.roots()
    if what == "dev":
        import pandas as pd, sibling_search as S
        for _, r in pd.read_csv("data/dev_v3.csv").iterrows():
            fl = S.star_files(int(r["TIC ID"]), roots)[:6]
            if fl: out.append(("dev " + str(r["group"]), fl, False, None))
            else: miss += 1
        return out, miss
    for st in (("T2", "T2p", "T2pp", "T3p", "T3pp") if what == "spent" else ("T1pp",)):
        for r in R.rows(st):
            ds = [d["cls"]["cls"] for d in R.best_det(R.record(st, r["tic"]))]
            if what == "t1":
                if r["group"] != "detached" or any(c in BIN for c in ds) or not ds: continue
            elif not any(c in TOUCH for c in ds): continue
            fl = [(int(fn.split("-")[1][1:]), R.find_existing(fn)) for fn in str(r["lc_files"]).split()]
            fl = sorted(x for x in fl if x[1])
            if fl: out.append((st, fl, st in R.FLIPPED, None if what == "t1" else int(r["tic"])))
            else: miss += 1
    return out, miss


if __name__ == "__main__":
    t0 = time.time(); js, miss = jobs(sys.argv[1]); js = [j for j in js if not os.environ.get('ONLY') or j[0] in os.environ['ONLY'].split(',')]; print(len(js), "stars; no files", miss, flush=True)
    res = []
    with Pool(int(sys.argv[3]) if len(sys.argv) > 3 else 4, maxtasksperchild=10) as p, open(sys.argv[2], "w") as f:
        for r in p.imap_unordered(one, js):
            res.append(r); f.write(json.dumps(r, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n"); f.flush()
    for g in sorted({r[0] for r in res}):
        ok = [r for r in res if r[0] == g and not r[3]]; n = lambda j, cl: sum(any(d["cls"] in cl for d in r[j]) for r in ok)
        print(f"{g}: {len(ok)} stars, binary before {n(1, BIN)} after {n(2, BIN)}; EW-like before {n(1, ('EW-like',))} after "
              f"{n(2, ('EW-like',))}; errors {sum(1 for r in res if r[0] == g and r[3])}; fixes "
              f"{dict(Counter(d['fix'] for r in ok for d in r[2] if d['fix'] and d['cls'] in BIN))}")
    print(f"{time.time() - t0:.0f} s"); [print(r[3]) for r in res if r[3]][:1]
