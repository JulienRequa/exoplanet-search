"""EB search §10.6 speedup test on the 30-star speedup batch (downloads only; the search never changes).

    python scripts/eb_speedup_test.py OUTDIR

Methods (light curves only, ≤ 6 SPOC 2-min sectors, earliest first — the files in data/eb_stageB_sample):
  baseline  lightkurve search_lightcurve + download, one star at a time (the way every earlier run fetched)
  direct    MAST Download/file URL per file, one stream
  aws       MAST's AWS open-data copy (stpubdata.s3.amazonaws.com, anonymous HTTPS), one stream
  then the faster of direct/aws (if it passed) with 2 and 3 parallel streams.
Pass for a method: 0 errors, no HTTP 429/503, every file md5-identical to the baseline's, faster than baseline.
(d) prefetch-while-searching is a scheduling change measured in the driver's dev test (search + download overlap).
Writes OUTDIR/speedup.json and OUTDIR/SPEEDUP.md (counts and rates only).
"""
import os, sys, time, json, hashlib, shutil, glob
from concurrent.futures import ThreadPoolExecutor
import urllib.request, urllib.error
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SAMPLE = os.path.join(ROOT, "data/eb_stageB_sample_2026-12-23.csv")
MAST = "https://mast.stsci.edu/api/v0.1/Download/file?uri=mast:TESS/product/"
AWS = "https://stpubdata.s3.amazonaws.com/tess/public/tid/"


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def aws_url(fn):
    sec, tic = fn.split("-")[1], fn.split("-")[2]
    return f"{AWS}{sec}/{tic[0:4]}/{tic[4:8]}/{tic[8:12]}/{tic[12:16]}/{fn}"


def get(url, dest, codes):
    for k in range(3):
        try:
            with urllib.request.urlopen(url, timeout=120) as r, open(dest + ".part", "wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
            os.rename(dest + ".part", dest)
            codes.append(200)
            return True
        except urllib.error.HTTPError as e:
            codes.append(e.code)
            if e.code in (429, 503):
                time.sleep(30)
        except Exception as e:
            codes.append(type(e).__name__)
            time.sleep(5)
    return False


def star_http(row, d, base, codes):
    ok = True
    for fn in row["lc_files"].split():
        url = (MAST + fn) if base == "direct" else aws_url(fn)
        ok &= get(url, os.path.join(d, fn), codes)
    return ok


def star_lk(row, d, codes):
    import lightkurve as lk
    want = set(row["lc_files"].split())
    try:
        sr = lk.search_lightcurve(f"TIC {row['tic']}", mission="TESS", author="SPOC", exptime=120)
        got = 0
        for i in range(len(sr)):
            fn = os.path.basename(str(sr.table["dataURI"][i]))
            if fn in want:
                sr[i].download(download_dir=d)
                p = glob.glob(os.path.join(d, "**", fn), recursive=True)
                if p:
                    shutil.move(p[0], os.path.join(d, fn)); got += 1
        codes.append(200 if got == len(want) else f"missing {len(want) - got}")
        return got == len(want)
    except Exception as e:
        codes.append(type(e).__name__)
        return False


def run(method, rows, out, streams=1):
    d = os.path.join(out, f"{method}_{streams}")
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    codes = []
    t0 = time.time()
    f = (lambda r: star_lk(r, d, codes)) if method == "baseline" else (lambda r: star_http(r, d, method, codes))
    with ThreadPoolExecutor(streams) as ex:
        oks = list(ex.map(f, rows))
    dt = time.time() - t0
    sums = {os.path.basename(p): md5(p) for p in glob.glob(os.path.join(d, "*.fits"))}
    bad = [c for c in codes if c != 200]
    return dict(method=method, streams=streams, seconds=round(dt, 1), stars_per_h=round(len(rows) / dt * 3600, 1),
                stars_ok=sum(oks), files=len(sums), errors=len(bad), throttle=sum(c in (429, 503) for c in bad),
                other_codes=sorted({str(c) for c in bad})), sums


def main(out):
    os.makedirs(out, exist_ok=True)
    rows = pd.read_csv(SAMPLE).query("role == 'speedup_batch'").to_dict("records")
    n_files = sum(len(r["lc_files"].split()) for r in rows)
    res, ref = [], None
    for m in ("baseline", "direct", "aws"):
        r, s = run(m, rows, out)
        if m == "baseline":
            ref = s
        r["identical_to_baseline"] = (s == ref) and len(s) == n_files
        res.append(r); print(r, flush=True)
    base = res[0]
    ok = lambda r: (r["errors"] == 0 and r["throttle"] == 0 and r["identical_to_baseline"]
                    and r["stars_per_h"] > base["stars_per_h"])
    singles = [r for r in res[1:] if ok(r)]
    if singles:
        best = max(singles, key=lambda r: r["stars_per_h"])["method"]
        for n in (2, 3):
            r, s = run(best, rows, out, n)
            r["identical_to_baseline"] = (s == ref) and len(s) == n_files
            res.append(r); print(r, flush=True)
    for r in res:
        r["kept"] = bool(r["method"] != "baseline" and ok(r))
    json.dump(dict(n_stars=len(rows), n_files=n_files, results=res), open(os.path.join(out, "speedup.json"), "w"), indent=1)
    with open(os.path.join(out, "SPEEDUP.md"), "w") as f:
        f.write(f"# EB speedup test (§10.6): {len(rows)} stars, {n_files} light-curve files\n\n")
        f.write("| method | streams | stars/h | errors | throttling | identical files | kept |\n|---|---|---|---|---|---|---|\n")
        for r in res:
            f.write(f"| {r['method']} | {r['streams']} | {r['stars_per_h']} | {r['errors']} | {r['throttle']} | "
                    f"{r['identical_to_baseline']} | {r['kept']} |\n")
    print("DONE", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
