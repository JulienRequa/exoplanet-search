"""EB search §5 cross-match (LOCKED 2026-12-23): known binaries and what counts as "new".

    python scripts/eb_xmatch.py snapshot     → data/eb_catalogs_2026-12-23/ (TESS EB catalogue, ExoFOP TOI, CTOI)

Catalogues (snapshots dated and saved; cone queries saved per star in the run's private cache):
  TESS EB catalogue (Prša+ 2022, VizieR J/ApJS/258/16): full table snapshot, TIC match;
  Gaia DR3 eclipsing binaries (VizieR I/358/veb, P = 1/Freq): cone 2′ (on target: ≤ 21″);
  VSX (VizieR B/vsx/vsx): cone 2′; eclipsing = type containing E (E, EA, EB, EW, ELL and sub-types);
  ExoFOP TOI and CTOI tables: full snapshot, same TIC.
Period match: within 0.5 % of P, P/2, 2P, P/3 or 3P. Network errors raise NetworkError (→ "not searched (network)").
"""
import os, sys, io, json, time, hashlib
import urllib.request, urllib.error, urllib.parse
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SNAP = os.path.join(ROOT, "data/eb_catalogs_2026-12-23")
VIZ = "https://vizier.idia.ac.za/viz-bin/asu-tsv"      # South Africa copy since 2026-12-30 (was vizier.cfa.harvard.edu)
EXOFOP = {"toi": "https://exofop.ipac.caltech.edu/tess/download_toi.php?sort=toi&output=csv",
          "ctoi": "https://exofop.ipac.caltech.edu/tess/download_ctoi.php?sort=ctoi&output=csv"}
ON_TARGET_ARCSEC, NEIGH_ARCMIN, PTOL = 21.0, 2.0, 0.005
HARM = (1.0, 0.5, 2.0, 1 / 3, 3.0)


class NetworkError(RuntimeError):
    pass


def fetch(url, timeout=120):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code >= 500 or e.code == 429:
            raise NetworkError(f"HTTP {e.code}")
        raise
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
        raise NetworkError(f"{type(e).__name__}: {e}")


def read_tsv(txt):
    lines = [l for l in txt.splitlines() if l and not l.startswith("#")]
    if len(lines) < 3:
        return pd.DataFrame()
    head = lines[0].split("\t")
    rows = [l.split("\t") for l in lines[3:]]
    return pd.DataFrame(rows, columns=head).apply(lambda c: c.str.strip())


def snapshot():
    os.makedirs(SNAP, exist_ok=True)
    t = fetch(f"{VIZ}?-source=J/ApJS/258/16&-out.max=unlimited&-out=TIC,RAJ2000,DEJ2000,Per,Morph,Sectors", 600)
    open(os.path.join(SNAP, "tess_eb_catalogue.tsv"), "w").write(t)
    for k, u in EXOFOP.items():
        open(os.path.join(SNAP, f"exofop_{k}.csv"), "w").write(fetch(u, 600))
    for f in sorted(os.listdir(SNAP)):
        p = os.path.join(SNAP, f)
        print(f, hashlib.md5(open(p, "rb").read()).hexdigest())


_cat = {}


def catalogs():
    if not _cat:
        eb = read_tsv(open(os.path.join(SNAP, "tess_eb_catalogue.tsv")).read())
        eb["TIC"] = pd.to_numeric(eb["TIC"], errors="coerce"); eb["Per"] = pd.to_numeric(eb["Per"], errors="coerce")
        eb["Morph"] = pd.to_numeric(eb["Morph"], errors="coerce")
        _cat["eb"] = eb
        toi = pd.read_csv(os.path.join(SNAP, "exofop_toi.csv"), low_memory=False)
        ctoi = pd.read_csv(os.path.join(SNAP, "exofop_ctoi.csv"), low_memory=False)
        _cat["toi"] = toi[["TIC ID", "Period (days)"]].rename(columns={"TIC ID": "tic", "Period (days)": "P"})
        pc = [c for c in ctoi.columns if c.lower().startswith("period") and "err" not in c.lower()][0]
        tc = [c for c in ctoi.columns if c.lower().startswith("tic")][0]
        _cat["ctoi"] = ctoi[[tc, pc]].rename(columns={tc: "tic", pc: "P"})
    return _cat


def pmatch(P, Pc):
    try:
        Pc = float(Pc)
    except (TypeError, ValueError):
        return False
    return bool(np.isfinite(Pc) and Pc > 0 and any(abs(P / (m * Pc) - 1) < PTOL for m in HARM))


def complete(t):
    """A whole VizieR answer? Outages return HTTP 200 with an error page, or a reply without the column header
    (2026-12-26: both were read as "no rows"). Every row must have as many fields as the header."""
    if "QUERY_STATUS=ERROR" in t or "#Column" not in t:
        return False
    L = [l for l in t.splitlines() if l and not l.startswith("#")]
    return not L or (len(L) >= 3 and all(l.count("\t") == L[0].count("\t") for l in L[3:]))


def cone(source, ra, dec, cols, cache):
    key = os.path.join(cache, f"{source.replace('/', '_')}_{ra:.5f}_{dec:.5f}.tsv")
    if os.path.exists(key) and complete(open(key).read()):
        return read_tsv(open(key).read())
    q = urllib.parse.urlencode({"-source": source, "-c": f"{ra:.6f} {dec:+.6f}", "-c.rm": NEIGH_ARCMIN,
                                "-out": cols, "-out.add": "_r", "-out.max": 500})
    t = fetch(f"{VIZ}?{q}")
    if not complete(t):
        raise NetworkError(f"VizieR error or incomplete answer ({source})")
    os.makedirs(cache, exist_ok=True)
    open(key, "w").write(t)
    return read_tsv(t)


def crossmatch(tic, ra, dec, P, cache):
    """→ dict(category, matches=[...]) for one binary-class or EW-like detection at adopted period P."""
    C = catalogs()
    m = []
    for _, r in C["eb"][C["eb"]["TIC"] == int(tic)].iterrows():
        m.append(dict(cat="TESS EB", on_target=True, P=r["Per"], pmatch=pmatch(P, r["Per"]), sep_arcsec=0.0))
    for k in ("toi", "ctoi"):
        for _, r in C[k][pd.to_numeric(C[k]["tic"], errors="coerce") == int(tic)].iterrows():
            m.append(dict(cat=k.upper(), on_target=True, P=r["P"], pmatch=pmatch(P, r["P"]), sep_arcsec=0.0))
    if np.isfinite(ra) and np.isfinite(dec):
        g = cone("I/358/veb", ra, dec, "Source,Freq,RA_ICRS,DE_ICRS", cache)
        for _, r in g.iterrows():
            f = pd.to_numeric(r.get("Freq"), errors="coerce")
            sep = float(r["_r"]) * 60
            m.append(dict(cat="Gaia DR3 EB", on_target=sep <= ON_TARGET_ARCSEC, P=(1 / f if f and f > 0 else np.nan),
                          pmatch=pmatch(P, 1 / f) if f and f > 0 else False, sep_arcsec=sep))
        v = cone("B/vsx/vsx", ra, dec, "Name,Type,Period", cache)
        for _, r in v.iterrows():
            if "E" not in str(r.get("Type", "")).upper():
                continue
            sep = float(r["_r"]) * 60
            per = pd.to_numeric(r.get("Period"), errors="coerce")
            m.append(dict(cat="VSX", on_target=sep <= ON_TARGET_ARCSEC, P=per, pmatch=pmatch(P, per),
                          sep_arcsec=sep, vsx_type=str(r.get("Type"))))
    tgt_bin = [x for x in m if x["on_target"] and x["cat"] in ("TESS EB", "Gaia DR3 EB", "VSX")]
    tgt_toi = [x for x in m if x["cat"] in ("TOI", "CTOI")]
    neigh = [x for x in m if not x["on_target"] and x["pmatch"]]
    if any(x["pmatch"] for x in tgt_bin):
        cat = "known binary, recovered"
    elif tgt_bin:
        cat = "known binary, new period info"
    elif neigh:
        cat = "neighbour's binary"
    elif any(x["pmatch"] for x in tgt_toi):
        cat = "at a known TOI"
    else:
        cat = "no catalogue match"
    for x in m:
        for k, val in list(x.items()):
            if isinstance(val, (np.floating, float)) and not np.isfinite(val):
                x[k] = None
            elif isinstance(val, np.floating):
                x[k] = float(val)
    return dict(category=cat, matches=m)


if __name__ == "__main__":
    if sys.argv[1] == "snapshot":
        snapshot()
