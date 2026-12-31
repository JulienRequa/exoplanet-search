"""Catalogue cross-check of EB-search signals (docs/design_eb_crosscheck_2026-12-26.md). Reads finished records and
catalogues; writes only private/eb_search/crosscheck/ and counts in results/eb_crosscheck_2026-12-26/.

    nice -n 19 python scripts/eb_crosscheck.py tables    whole small tables + ExoFOP TOI/CTOI, dated copy
    nice -n 19 python scripts/eb_crosscheck.py round     list the signals, look them up, write outcomes

Fixed before any candidate was looked up: radii, period rule, catalogues, class maps, order of outcomes.
"""
import os, sys, re, io, csv, json, glob, time, hashlib, collections
import urllib.request
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eb_xmatch as XM

ROOT = XM.ROOT
PRIV = os.path.join(ROOT, "private/eb_search")
OUT = os.path.join(PRIV, "crosscheck")
PUB = os.path.join(ROOT, "results/eb_crosscheck_2026-12-26")
ON, NEAR, SAME = 21.0, 120.0, 3.0                      # arcsec (§4)
pmatch = XM.pmatch                                     # 0.5 % of P, P/2, 2P, P/3, 3P: the locked search's own function
HOSTS = ("https://vizier.idia.ac.za/viz-bin/asu-tsv", "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv",
         "https://vizier.cds.unistra.fr/viz-bin/asu-tsv")     # South Africa copy first since 2026-12-30
LIMIT, BATCH, MIN_MEM = 20000, 60, 1.1
BINARY = ("EB-2", "EB-T", "EB-1")

# whole tables: name → (source, period column, TIC column, fewest rows accepted)
TABLES = {"TESS EB": ("J/ApJS/258/16/tess-ebs", "Per", "TIC", 4500), "T10K new": ("J/ApJS/279/50/table3", "Per", "TIC", 7900),
          "T10K known": ("J/ApJS/279/50/table4", "Per-TESS", "TIC", 2000), "Shi EA": ("J/ApJS/259/50/table1", "Per", "TIC", 1500),
          "OBA EB": ("J/A+A/652/A120/eb-cat", "eclPer", "TIC", 3000), "Kepler EB": ("J/AJ/151/68/catalog", "Per", None, 2800)}
# asked by position: name → (source, columns, type column, period column, epoch of the positions)
CONES = {"Gaia EB": ("I/358/veb", "Source,Freq", None, "Freq", 2016), "Gaia orbit": ("I/357/tboeb", "Source,Per", None, "Per", 2016),
         "VSX": ("B/vsx/vsx", "Name,Type,Period", "Type", "Period", None),
         "Gaia class": ("I/358/vclassre", "Source,Class", "Class", None, 2016),
         "ASAS-SN": ("II/366/catv2021", "ASASSN-V,Type,Per", "Type", "Per", None),
         "ZTF": ("J/ApJS/249/18/table2", "ID,Type,Per", "Type", "Per", None),
         "ATLAS": ("J/AJ/156/241/table4", "ATOID,Class,fp-period", "Class", "fp-period", None)}


class Incomplete(RuntimeError):
    pass


# ------------------------------------------------------------------------------------------------ class maps (§3)
_ECL = re.compile(r"^(E|EA|EB|EW|EC|ED|ESD|ELL|E-.*)$")


def vsx_kind(t):
    p = [x.strip() for x in re.split(r"[/|+]", str(t).replace(":", "")) if x.strip()]
    return "planet" if "EP" in p else "ecl" if any(_ECL.match(x) for x in p) else "var"


def kind(cat, t):
    """→ ecl | planet | var | None (not a usable class)."""
    t = "" if t is None else str(t).strip()
    if cat in TABLES or cat in ("Gaia EB", "Gaia orbit"):
        return "ecl"
    if cat in ("VSX", "ASAS-SN"):
        return vsx_kind(t)
    if cat == "Gaia class":
        return {"ECL": "ecl", "EP": "planet", "GALAXY": None, "AGN": None}.get(t, "var")
    if cat == "ZTF":
        return "ecl" if t in ("EA", "EW") else "var"
    if cat == "ATLAS":                                     # CBF/CBH close, DBF/DBH distant binary (H: half the period)
        return "ecl" if t in ("CBF", "CBH", "DBF", "DBH") else None if t == "dubious" else "var"
    raise KeyError(cat)


# ------------------------------------------------------------------------------------------------ asking
def send(body, host, timeout=60):
    with urllib.request.urlopen(host, data=body.encode(), timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def ask(body, tries=3, pause=5):
    """A complete answer below the row limit, or Incomplete. One request at a time."""
    last = "?"
    for host in HOSTS:
        for _ in range(tries):
            try:
                t = send(body, host)
                if not XM.complete(t):
                    last = "error page or incomplete answer"
                else:
                    d = XM.read_tsv(t)
                    if len(d) < LIMIT:
                        return d
                    raise Incomplete("row limit reached")
            except Incomplete:
                raise
            except Exception as e:
                last = f"{type(e).__name__}: {e}"[:120]
            time.sleep(pause)
    raise Incomplete(last)


def wait_memory(cap=900):
    import eb_run as R
    t0 = time.time()
    while (R.vm()[0] or 0) < MIN_MEM:
        if time.time() - t0 > cap:
            raise Incomplete("memory low for 15 min")
        time.sleep(20)


def cones(source, cols, pos, radius_arcmin, control):
    """pos: list of (ra, dec). control: a position known to hold an entry; no row there → the answer is not trusted.
    → one table per position."""
    out = []
    for i in range(0, len(pos), BATCH):
        P = list(pos[i:i + BATCH]) + [control]
        wait_memory()
        d = ask(f"-source={source}\n-c.rm={radius_arcmin:.3f}\n" + "".join(f"-out={c}\n" for c in cols.split(","))
                + f"-out.add=_q\n-out.add=_RAJ2000\n-out.add=_DEJ2000\n-out.max={LIMIT}\n-c=<<====\n"
                + "\n".join(f"{a:.6f} {b:+.6f}" for a, b in P) + "\n====\n")
        q = pd.to_numeric(d["_q"], errors="coerce") if len(d) else pd.Series(dtype=float)
        if not (q == len(P)).any():
            raise Incomplete("control position empty")
        out += [d[q == k + 1] for k in range(len(P) - 1)]
        time.sleep(1)
    return out


def sep(ra1, de1, ra2, de2):
    a1, d1, a2, d2 = map(np.radians, (ra1, de1, np.asarray(ra2, float), np.asarray(de2, float)))
    h = np.sin((d2 - d1) / 2) ** 2 + np.cos(d1) * np.cos(d2) * np.sin((a2 - a1) / 2) ** 2
    return np.degrees(2 * np.arcsin(np.sqrt(np.clip(h, 0, 1)))) * 3600


def moved(ra, de, pmra, pmde, years):
    return ra + pmra * years / 3.6e6 / max(np.cos(np.radians(de)), 1e-6), de + pmde * years / 3.6e6


# ------------------------------------------------------------------------------------------------ tables
def tables():
    d = os.path.join(OUT, "tables_" + time.strftime("%Y-%m-%d")); os.makedirs(d, exist_ok=True)
    for name, (src, per, tic, least) in TABLES.items():
        f = os.path.join(d, name.replace(" ", "_") + ".csv")
        if os.path.exists(f):
            continue
        x = ask(f"-source={src}\n-out={per}\n" + (f"-out={tic}\n" if tic else "")
                + f"-out.add=_RAJ2000\n-out.add=_DEJ2000\n-out.max={LIMIT}\n")
        if len(x) < least:
            raise Incomplete(f"{name}: only {len(x)} rows")
        x.to_csv(f, index=False); print(name, len(x), "rows")
    for k, u in XM.EXOFOP.items():
        f = os.path.join(d, k + ".csv")
        if not os.path.exists(f):
            t = XM.fetch(u, 60); n = len(pd.read_csv(io.StringIO(t), low_memory=False))
            if n < 3000:
                raise Incomplete(f"{k}: only {n} rows")
            open(f, "w").write(t); print(k, n, "rows")


def load_tables():
    d = sorted(glob.glob(os.path.join(OUT, "tables_*")))[-1]
    T = {}
    for name, (src, per, tic, least) in TABLES.items():
        x = pd.read_csv(os.path.join(d, name.replace(" ", "_") + ".csv"))
        T[name] = pd.DataFrame(dict(P=pd.to_numeric(x[per], errors="coerce"), ra=x["_RAJ2000"], dec=x["_DEJ2000"],
                                    tic=pd.to_numeric(x[tic], errors="coerce") if tic else -1))
        assert len(T[name]) >= least
    for k in ("toi", "ctoi"):
        x = pd.read_csv(os.path.join(d, k + ".csv"), low_memory=False)
        T[k] = set(pd.to_numeric(x[[c for c in x.columns if c.lower().startswith("tic")][0]], errors="coerce").dropna().astype(int))
    return T


# ------------------------------------------------------------------------------------------------ matching
def lookup(S, T, controls, tic_join=True):
    """S: table with tic, ra, dec, P. → (matches per signal, catalogues that failed)."""
    stars = S.drop_duplicates(["ra", "dec"])[["tic", "ra", "dec"]].reset_index(drop=True)
    pos, failed = list(zip(stars["ra"], stars["dec"])), []
    pm = [(0.0, 0.0)] * len(pos)
    try:
        for i, d in enumerate(cones("IV/39/tic82", "TIC,pmRA,pmDE", pos, 0.5, controls["TIC"])):
            r = d[pd.to_numeric(d["TIC"], errors="coerce") == stars["tic"][i]] if len(d) else d
            if len(r):
                v = [pd.to_numeric(r.iloc[0][c], errors="coerce") for c in ("pmRA", "pmDE")]
                pm[i] = tuple(float(x) if np.isfinite(x) else 0.0 for x in v)
    except Incomplete as e:
        failed.append(f"TIC motions ({e})")
    hits = [[] for _ in pos]                              # (cat, kind, type, period, separation) per star

    def add(i, cat, k, typ, per, ra, de, epoch):
        a16 = sep(*moved(*pos[i], *pm[i], 16.0), ra, de)
        s = a16 if epoch == 2016 else np.minimum(a16, sep(*pos[i], ra, de))       # ground surveys give no epoch
        if k is not None and s <= NEAR:
            hits[i].append(dict(cat=cat, kind=k, type=typ, P=per, sep=float(s)))

    for name in TABLES:
        t = T[name]
        for i in range(len(pos)):
            near = t[(abs(t["dec"] - pos[i][1]) < 0.1)]
            near = near[sep(*pos[i], near["ra"], near["dec"]) < 300]
            for r in near.itertuples():
                add(i, name, "ecl", "", r.P, r.ra, r.dec, None)
            if tic_join:
                for r in t[t["tic"] == stars["tic"][i]].itertuples():
                    hits[i].append(dict(cat=name, kind="ecl", type="", P=r.P, sep=0.0, by="TIC"))
    extra = max([np.hypot(*p) * 16 / 6e4 for p in pm] + [0]) + 0.1                 # arcmin a star moves by 2016
    for name, (src, cols, tc, pc, epoch) in CONES.items():
        try:
            for i, d in enumerate(cones(src, cols, pos, NEAR / 60 + extra, controls[name])):
                for _, r in d.iterrows():
                    per = pd.to_numeric(r[pc], errors="coerce") if pc else np.nan
                    if pc == "Freq":
                        per = 1 / per if per and per > 0 else np.nan
                    typ = r[tc] if tc else ""
                    add(i, name, kind(name, typ), typ, per, float(r["_RAJ2000"]), float(r["_DEJ2000"]), epoch)
        except Incomplete as e:
            failed.append(f"{name} ({e})")
    at = {p: i for i, p in enumerate(pos)}
    return [[dict(h, pmatch=pmatch(s.P, h["P"])) for h in hits[at[(s.ra, s.dec)]]] for s in S.itertuples()], failed


OUTCOMES = {1: "look-up incomplete", 2: "planet host or TOI/CTOI", 3: "known binary, same period", 4: "known binary, other period",
            5: "nearby binary", 6: "known variable, not listed as eclipsing", 7: "nearby variable", 8: "no match in any catalogue"}


def outcome(m, is_toi, failed):
    """§5: the first line that fits."""
    on, off = [x for x in m if x["sep"] <= ON], [x for x in m if ON < x["sep"] <= NEAR and x["pmatch"]]
    if failed:
        return 1
    if is_toi or any(x["kind"] == "planet" for x in on):
        return 2
    if any(x["kind"] == "ecl" for x in on):
        return 3 if any(x["kind"] == "ecl" and x["pmatch"] for x in on) else 4
    if any(x["kind"] == "ecl" for x in off):
        return 5
    if any(x["kind"] == "var" for x in on):
        return 6
    return 7 if off else 8


def controls():
    """One known entry per catalogue: written by the test script (positions of ordinary catalogue entries, not candidates)."""
    return {k: tuple(v) for k, v in json.load(open(os.path.join(PUB, "controls.json"))).items()}


# ------------------------------------------------------------------------------------------------ rounds
def bad_lookup(stage, st):
    return any(os.path.exists(p) and not XM.complete(open(p).read()) for p in
               (os.path.join(PRIV, stage, "xmatch_cache", f"{n}_{st['ra']:.5f}_{st['dec']:.5f}.tsv") for n in ("I_358_veb", "B_vsx_vsx")))


def loose_type(cat, matches):
    """"known binary" only through a VSX type that is not eclipsing (fault 2)?"""
    if not cat.startswith("known binary"):
        return False
    r = [m for m in matches if m["on_target"] and m["cat"] in ("TESS EB", "Gaia DR3 EB", "VSX")
         and (m["pmatch"] or cat != "known binary, recovered")]
    return bool(r) and all(m["cat"] == "VSX" and vsx_kind(m["vsx_type"]) != "ecl" for m in r)


def signals():
    rows = []
    for stage in ("A", "B", "B2", "B3", "B4"):
        for f in sorted(glob.glob(os.path.join(PRIV, stage, "stars", "*.json"))):
            if "first_network" in f:
                continue
            j = json.load(open(f)); st = j.get("star") or {}
            for k, q in enumerate((j.get("search") or {}).get("detections", [])):
                c = q.get("category")
                if not c or not q.get("xmatch"):
                    continue
                bad, loose = bad_lookup(stage, st), loose_type(c, q["xmatch"]["matches"])
                new = c in ("new binary candidate", "new, source not checked")
                if new or bad or loose:
                    rows.append(dict(stage=stage, tic=int(j["tic"]), k=k, ra=st["ra"], dec=st["dec"], P=q["cls"]["P_adopt"],
                                     cls=q["cls"]["cls"], before=c, group=1 if new else 2 if bad else 3, bad_lookup=bad,
                                     loose_type=loose, pixel=(q.get("pixel") or {}).get("status")))
    return pd.DataFrame(rows)


def round_():
    os.makedirs(OUT, exist_ok=True); res = os.path.join(OUT, "outcomes.csv")
    S = signals(); key = ["stage", "tic", "k"]
    old = pd.read_csv(res) if os.path.exists(res) else None
    if old is not None:
        done = set(map(tuple, old.loc[old["outcome"] != OUTCOMES[1], key].values))
        S = S[[tuple(x) not in done for x in S[key].values]]
    S = S.reset_index(drop=True); tag = time.strftime("%Y-%m-%d_%H%M")
    lst = os.path.join(OUT, f"list_{tag}.csv"); S.to_csv(lst, index=False)
    line = f"{tag}: {len(S)} signals, list md5 {hashlib.md5(open(lst, 'rb').read()).hexdigest()}"
    open(os.path.join(PUB, "rounds.log"), "a").write(line + "\n"); print(line, flush=True)
    if not len(S):
        return
    T = load_tables(); M, failed = lookup(S, T, controls())
    S["outcome"] = [OUTCOMES[outcome(m, t in T["toi"] or t in T["ctoi"], failed)] for m, t in zip(M, S["tic"])]
    S["period_match"] = [any(x["pmatch"] and x["sep"] <= ON for x in m) for m in M]
    S["same_star"] = [any(x["sep"] <= SAME for x in m) for m in M]
    S["matches"] = [json.dumps(m, default=float) for m in M]
    S["needs_pixel"] = [r.cls in BINARY and pd.isna(r.pixel) and r.outcome == OUTCOMES[8] for r in S.itertuples()]
    S["round"] = tag
    if old is not None:
        gone = set(map(tuple, S[key].values)); S = pd.concat([old[[tuple(x) not in gone for x in old[key].values]], S])
    S.to_csv(res + ".new", index=False); os.replace(res + ".new", res)
    print("failed catalogues:", failed); counts(S)


def counts(S):
    L = ["# Cross-check counts " + time.strftime("%Y-%m-%d %H:%M") + " (counts only)", ""]
    for s in ("A", "B", "B2", "B3", "B4"):
        d = S[S["stage"] == s]
        if len(d):
            t = pd.crosstab(d["before"], d["outcome"])
            L += [f"## {s}: {len(d)} signals", "", "| before | " + " | ".join(t.columns) + " |", "|" + "---|" * (len(t.columns) + 1)]
            L += [f"| {i} | " + " | ".join(map(str, r)) + " |" for i, r in zip(t.index, t.values)] + [""]
    open(os.path.join(PUB, "COUNTS.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    {"tables": tables, "round": round_}[sys.argv[1]]()
