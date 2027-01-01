"""Paper 2 step (a): the frozen pixel check on other sectors (docs/design_eb_paper2_background_2026-12-31.md).
One try per signal; network failures are asked again. Pixel files go to the Mac and are deleted after use.

    python scripts/eb_source_retry.py plan      choose sectors from timing alone → private/eb_search/source_retry/plan.csv
    python scripts/eb_source_retry.py run I N   share I of N → one JSON per signal
    python scripts/eb_source_retry.py collect   new column, counts
"""
import os, sys, re, json, gzip, glob, shutil, time, datetime as dt
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eb_crosscheck as C

OUT = os.path.join(C.PRIV, "source_retry")
PUB = os.path.join(C.ROOT, "results/eb_paper2_background_2026-12-31")
INDEX = "eb_search_meta/tess_2min_lc_index_2026-12-23.tsv.gz"
TMP = os.path.expanduser("~/exoplanet-data/eb_source_retry")
NEED, FIRST, LAST = 3, 0.3, 26.5                          # eclipses; days after the start time in the file name
MAP = {"PASS": "new binary candidate", "WEAK": "new binary candidate", "FAIL": "neighbour, new", "CANNOT_RUN": "new, source not checked"}


def start(name):
    y, d, h, m = map(int, re.match(r"tess(\d{4})(\d{3})(\d\d)(\d\d)", name).groups())
    return (dt.datetime(y, 1, 1) + dt.timedelta(days=d - 1, hours=h, minutes=m) - dt.datetime(2000, 1, 1, 12)).total_seconds() / 86400 + 2451545 - 2457000


def expected(name, t0, P):
    a = start(name)
    return max(0, int(np.floor((a + LAST - t0) / P) - np.ceil((a + FIRST - t0) / P)) + 1)


def choose(secs, t0, P):
    """secs: (sector, name) in time order → the first two with at least 3 expected eclipses."""
    return [x for x in secs if expected(x[1], t0, P) >= NEED][:2]


def unchecked():
    o = pd.read_csv(os.path.join(C.OUT, "outcomes.csv"))
    return o[(o["outcome"] == C.OUTCOMES[8]) & (o["before"] == "new, source not checked")]


def plan():
    import exodata as X
    s = unchecked(); want, idx = set(s["tic"]), {}
    for l in gzip.open(os.path.join(X.EXODATA, INDEX), "rt"):
        t = l.rstrip("\n").split("\t")
        if int(t[0]) in want:
            idx.setdefault(int(t[0]), {}).setdefault(int(t[1]), t[2][:-len("_lc.fits")])
    rows = []
    for r in s.itertuples():
        d = json.load(open(os.path.join(C.PRIV, r.stage, "stars", f"{r.tic}.json")))["search"]["detections"][r.k]
        secs = sorted(idx[r.tic].items()); ch = choose(secs, d["cls"]["t0"], d["cls"]["P_adopt"]); old = [x[0] for x in secs[:2]]
        new = [x[0] for x in ch if x[0] not in old]; crowded = "crowded" in d["pixel"]["detail"]
        late = any(expected(n, d["cls"]["t0"], d["cls"]["P_adopt"]) >= NEED for _, n in secs[2:])
        rows.append(dict(stage=r.stage, tic=r.tic, k=r.k, P=r.P, old_sectors=" ".join(map(str, old)), sectors=" ".join(str(x[0]) for x in ch),
                         files=" ".join(x[1] for x in ch), old_detail=d["pixel"]["detail"],
                         todo="crowded" if crowded else "run" if new else "same two sectors again" if late else "no unused sector"))
    x = pd.DataFrame(rows); os.makedirs(OUT, exist_ok=True); x.to_csv(os.path.join(OUT, "plan.csv"), index=False)
    print(x["todo"].value_counts().to_string()); print("pixel files:", x[x["todo"] == "run"]["files"].str.split().map(len).sum())


def one(r):
    import lightkurve as lk
    import eb_run as R
    import v3_frozen as F
    from v3_pixel_check import pixel_v3, sector_rows
    from v3_pixel_dev import neighbours
    c = json.load(open(os.path.join(C.PRIV, r.stage, "stars", f"{r.tic}.json")))["search"]["detections"][r.k]["cls"]
    d = os.path.join(TMP, f"{r.tic}_{r.k}"); os.makedirs(d, exist_ok=True)
    try:
        have = {s: (fn, z) for s, fn, z in reversed(R.tp_list_aws(r.tic))}        # first file per sector
        tp = []
        for s in map(int, r.sectors.split()):
            if s not in have:
                continue
            fn, z = have[s]; p = os.path.join(d, fn); R.get(R.aws_url(fn), p)
            if os.path.getsize(p) != z:
                raise ConnectionError(f"network: {fn} incomplete")
            tp.append(lk.read(p))
        if not tp:
            return dict(status="CANNOT_RUN", detail="no pixel files")
        with R.stall_limit():
            nb = R.patient(lambda: neighbours(tp[0]), attempts=1)
        q = pixel_v3(tp, int(r.tic), c["t0"], c["P_adopt"], c["D1"], c["depth1"], nb, version=F.PIX_VERSION)
        return dict(status=q["status"], detail=q["detail"], rows=sector_rows(q), n_files=len(tp))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def run(i, n):
    import eb_run as R
    x = pd.read_csv(os.path.join(OUT, "plan.csv"), dtype=dict(sectors=str)); x = x[x["todo"] == "run"]
    for r in list(x.itertuples())[i::n]:
        f = os.path.join(OUT, f"{r.stage}_{r.tic}_{r.k}.json")
        if os.path.exists(f):
            continue                                      # one try
        for k in range(5):
            try:
                q = one(r); break
            except Exception as e:
                if not R.is_net(e):
                    q = dict(status="CANNOT_RUN", detail=f"error {type(e).__name__}: {e}"[:300]); break
                q = None; time.sleep(20)
        if q:
            json.dump(dict(q, stage=r.stage, tic=r.tic, k=r.k), open(f, "w"), default=float); print(q["status"], flush=True)
        else:
            print("network, not done", flush=True)


def collect():
    x = pd.read_csv(os.path.join(OUT, "plan.csv"), dtype=dict(sectors=str)); x["first_label"] = "new, source not checked"; st = []
    for r in x.itertuples():
        f = os.path.join(OUT, f"{r.stage}_{r.tic}_{r.k}.json")
        st.append(json.load(open(f)) if os.path.exists(f) else {})
    x["retry_status"] = [s.get("status", "") for s in st]; x["retry_detail"] = [s.get("detail", "") for s in st]
    assert not ((x["todo"] == "run") & (x["retry_status"] == "")).any(), "not finished"
    x["label_after_retry"] = [MAP[s["status"]] if s else "new, source not checked" for s in st]
    x.to_csv(os.path.join(OUT, "results.csv"), index=False); os.makedirs(PUB, exist_ok=True)
    t = pd.crosstab([x["todo"], x["retry_status"].replace("", "not run")], x["label_after_retry"]); t.to_csv(os.path.join(PUB, "T4_source_check.csv")); print(t)


if __name__ == "__main__":
    a = sys.argv[1:]; {"plan": plan, "run": run, "collect": collect}[a[0]](*map(int, a[1:]))
