"""Apply a v3 light-curve check to the prepared dev light curves (scripts/v3_dev_prep.py) and
compare with v2. Dev data only (incl. blind_v2, D1); blind_v3 never touched.

    python scripts/v3_dev_checks.py secondary PREPDIR   → results/v3_dev_secondary_2026-11-28/
    python scripts/v3_dev_checks.py secondary2 PREPDIR  → (b) version 2 (needs nothing extra)
    python scripts/v3_dev_checks.py oddeven2 PREPDIR    → (a) version 2 (PREPDIR from v3_dev_prep.py --raw)
    python scripts/v3_dev_checks.py oddeven3 PREPDIR    → (a) version 3 (final; same data)

Verdict-level comparison: each dev row keeps all its stored v2 check statuses (the frozen v2 results
files) except the check under test, which is replaced by the v3 status (CANNOT_RUN counts as not a
FAIL). Planet lost = any FAIL; FP caught = any FAIL. Planets that v2 could not test (errors) stay
out, as in dev_set.summary. The v2 status of the tested check is also recomputed on the prepared
light curve, to show the prepared data reproduce the stored v2 run.
Named only: the 13 known planets. Others by kind and counts (blind_v2 stars are never named).
"""
import os, sys, io, contextlib, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "."); sys.path.insert(0, "scripts")
import numpy as np
import pandas as pd

DATE = "2026-11-28"
RESULTS = ["results/devfull93_multistart_2026-11-25.csv", "results/devfull200_multistart_2026-11-25.csv",
           "results/blind_v2_results_2026-11-25.csv"]
PLANETS = {"known planet", "dev planet", "dev3 planet", "blind planet"}
COL = {"secondary": "check: Secondary eclipse", "oddeven": "check: Odd/even depths",
       "secondary2": "check: Secondary eclipse", "oddeven2": "check: Odd/even depths",
       "oddeven3": "check: Odd/even depths"}
MUST_PASS = {"secondary": ["WASP-18", "KELT-9", "WASP-33"], "oddeven": [],
             "secondary2": ["WASP-18", "KELT-9", "WASP-33"], "oddeven2": [], "oddeven3": []}
PARTNER = {"oddeven": "secondary", "oddeven2": "secondary2", "oddeven3": "secondary2"}


def stored():
    d = pd.concat([pd.read_csv(f, keep_default_na=False, na_values=[""]) for f in RESULTS], ignore_index=True)
    b3 = set(pd.read_csv("data/blind_v3.csv")["TIC ID"].astype(int))
    tics = d["star"].astype(str).str.extract(r"^TIC (\d+)$")[0].dropna().astype(int)
    assert not (set(tics) & b3), "blind_v3 star in dev rows — stopping"
    return d


def load(prep, star):
    f = os.path.join(prep, star.replace(" ", "_") + ".npz")
    return np.load(f, allow_pickle=False) if os.path.exists(f) else None


def run_check(name, z):
    import pipeline as pl
    import lightkurve as lk
    from v3_lc_checks import secondary_v3
    t, f, popt = z["t"], z["f"], z["popt"]
    lc = lk.LightCurve(time=t, flux=f, flux_err=np.full(t.size, np.nan))
    if name in ("secondary", "secondary2"):
        with contextlib.redirect_stdout(io.StringIO()):
            d2, e2, s2, r2 = pl.secondary_eclipse(lc, popt)
        v2 = "FAIL" if (s2 > 3 and r2 > 0.1) else "PASS"
        if name == "secondary2":
            from v3_lc_checks import secondary_v3b
            r = secondary_v3b(t, f, popt, float(z["teff"]))
        else:
            r = secondary_v3(t, f, popt, float(z["teff"]))
        return v2, r["status"], r["detail"], r
    if name in ("oddeven2", "oddeven3"):
        from v3_lc_checks import oddeven_v3b, oddeven_v3c
        lc["sector"] = z["sector"]
        with contextlib.redirect_stdout(io.StringIO()):
            _, _, s2 = pl.odd_even(lc, popt)
        v2 = "N/A" if s2 is None else ("FAIL" if s2 >= 3 else "PASS")
        rs = z["raw_sec"]
        _, first = np.unique(rs, return_index=True)
        raw = [(z["raw_t"][rs == s], z["raw_f"][rs == s], z["raw_fe"][rs == s], int(s)) for s in rs[np.sort(first)]]
        fn = oddeven_v3c if name == "oddeven3" else oddeven_v3b
        r = fn(raw, tuple(z["clean_par"]), popt, stitch=bool(z["stitch"]), fmt=str(z["time_format"]))
        return v2, r["status"], r["detail"], r
    if name == "oddeven":
        from v3_lc_checks import oddeven_v3
        sec = z["sector"]
        lc["sector"] = sec
        with contextlib.redirect_stdout(io.StringIO()):
            _, _, s2 = pl.odd_even(lc, popt)
        v2 = "N/A" if s2 is None else ("FAIL" if s2 >= 3 else "PASS")
        r = oddeven_v3(t, f, sec, popt)
        return v2, r["status"], r["detail"], r
    raise ValueError(name)


def _job(a):
    name, prep, star = a
    try:
        return run_check(name, load(prep, star))
    except Exception as e:
        return "?", "CANNOT_RUN", f"error: {type(e).__name__}: {e}"[:150], {}


def main(name, prep, workers=6):
    from multiprocessing import Pool
    out = f"results/v3_dev_{name}_{DATE}"
    os.makedirs(out, exist_ok=True)
    d = stored()
    chk = [c for c in d.columns if c.startswith("check:")]
    ok = lambda r: (not (isinstance(r.get("error"), str) and r["error"].strip() != "")
                    and r.get("P match") in ("yes", "½×", "2×") and load(prep, r["star"]) is not None)
    todo = [r["star"] for _, r in d.iterrows() if ok(r)]
    with Pool(workers) as p:
        res = dict(zip(todo, p.map(_job, [(name, prep, s) for s in todo], chunksize=1)))
    rows = []
    for _, r in d.iterrows():
        o = {"kind": r["kind"], "star": r["star"], "is_planet": r["kind"] in PLANETS,
             "v2 stored": r.get(COL[name], ""), "v2 verdict": r.get("verdict", "")}
        err = isinstance(r.get("error"), str) and r["error"].strip() != ""
        # period mismatch rows are not testable, exactly as in dev_set.summary (added 2026-11-28 after
        # the v1 comparisons counted one blind_v2 period-mismatch planet as a loss: 9 vs 8)
        mism = (not err) and r.get("P match") not in ("yes", "½×", "2×")
        o["period mismatch"] = mism
        z = load(prep, r["star"])
        if err or mism or z is None:
            o.update(testable=False, v3="CANNOT_RUN", v3_detail="no v2 result / period mismatch / no prepared light curve")
        else:
            v2r, s3, det, extra = res[r["star"]]
            o.update(testable=True, **{"v2 recomputed": v2r, "v3": s3, "v3_detail": det},
                     **{k: v for k, v in extra.items() if k not in ("status", "detail")})
        others = [c for c in chk if c != COL[name]]
        o["other FAIL"] = bool((r[others] == "FAIL").any()) if not err else False
        o["v2 any FAIL"] = bool((r[chk] == "FAIL").any()) if not err else False
        o["v3 any FAIL"] = o["other FAIL"] or o["v3"] == "FAIL"
        o["_both_others"] = bool((r[[x for x in chk if x not in COL.values()]] == "FAIL").any()) if not err else False
        o["v2 failing checks"] = ", ".join(c[7:] for c in chk if r.get(c) == "FAIL") if not err else ""
        rows.append(o)
    c = pd.DataFrame(rows)
    c.to_csv(f"{out}/checks.csv", index=False)
    report(name, c, out)


def report(name, c, out):
    t = c[c.testable]
    pl_, fp = t[t.is_planet], t[~t.is_planet]
    L = [f"# v3 ({'b' if name.startswith('secondary') else 'a'}) {name} check on dev data — {DATE}", "",
         f"Rows {len(c)}; testable (v2 result and prepared light curve) {len(t)}: {len(pl_)} planets, {len(fp)} FPs.",
         f"Prepared data reproduce the stored v2 {name} status on {(t['v2 recomputed'] == t['v2 stored']).mean():.1%} of testable rows.", "",
         "## This check alone", "| | v2 FAIL | v3 FAIL | v3 CANNOT_RUN |", "|---|---|---|---|"]
    for lab, g in (("planets", pl_), ("FPs", fp)):
        L.append(f"| {lab} | {int((g['v2 stored'] == 'FAIL').sum())} | {int((g['v3'] == 'FAIL').sum())} | {int((g['v3'] == 'CANNOT_RUN').sum())} |")
    newly = pl_[(pl_.kind == "known planet") & (pl_.v3 == "FAIL") & (pl_["v2 stored"] != "FAIL")]
    must = MUST_PASS[name]
    mp = {s: t.loc[t.star == s, "v3"].iloc[0] if (t.star == s).any() else "missing" for s in must}
    r4 = len(newly) == 0 and all(v == "PASS" for v in mp.values())
    L += ["", f"## Rule 4 (dev): {'PASS' if r4 else 'FAIL'}",
          f"Known planets newly FAILed by v3: {len(newly)}" + (": " + ", ".join(newly.star) if len(newly) else ""),
          ("Must PASS: " + ", ".join(f"{s} {v}" for s, v in mp.items())) if must else "", "",
          "## Verdict level (all other v2 checks kept)", "| | v2 | v3 |", "|---|---|---|",
          f"| planets lost | {int(pl_['v2 any FAIL'].sum())}/{len(pl_)} | {int(pl_['v3 any FAIL'].sum())}/{len(pl_)} |",
          f"| FPs caught | {int(fp['v2 any FAIL'].sum())}/{len(fp)} | {int(fp['v3 any FAIL'].sum())}/{len(fp)} |", ""]
    for lab, g in (("planets", pl_), ("FPs", fp)):
        a = g[g['v2 any FAIL'] & ~g['v3 any FAIL']]
        b = g[~g['v2 any FAIL'] & g['v3 any FAIL']]
        L.append(f"- {lab}: FAIL under v2 only {len(a)} ({', '.join(f'{k} {n}' for k, n in a.kind.value_counts().items())}); "
                 f"under v3 only {len(b)} ({', '.join(f'{k} {n}' for k, n in b.kind.value_counts().items())})")
    bl = pl_[(pl_.kind == "blind planet") & pl_["v2 any FAIL"]]
    L += ["", f"## The {len(bl)} blind_v2 planet losses (no names)", "| # | v2 failing checks | v2 this check | v3 this check | still lost under v3 |", "|---|---|---|---|---|"]
    for i, (_, r) in enumerate(bl.iterrows(), 1):
        L.append(f"| {i} | {r['v2 failing checks']} | {r['v2 stored']} | {r['v3']} | {'yes' if r['v3 any FAIL'] else 'no'} |")
    sec_f = f"results/v3_dev_{PARTNER.get(name, 'none')}_{DATE}/checks.csv"
    if name in PARTNER and os.path.exists(sec_f):
        sc = pd.read_csv(sec_f)[["star", "v3"]].rename(columns={"v3": "v3 secondary"})
        tt = t.merge(sc, on="star", how="left")
        tt["both"] = tt["_both_others"] | (tt["v3"] == "FAIL") | (tt["v3 secondary"] == "FAIL")
        p2, f2 = tt[tt.is_planet], tt[~tt.is_planet]
        L += ["## (b) and (a) together (v2 secondary and odd/even both replaced by v3)", "| | v2 | v3 (a)+(b) |", "|---|---|---|",
              f"| planets lost | {int(p2['v2 any FAIL'].sum())}/{len(p2)} | {int(p2['both'].sum())}/{len(p2)} |",
              f"| FPs caught | {int(f2['v2 any FAIL'].sum())}/{len(f2)} | {int(f2['both'].sum())}/{len(f2)} |"]
        bl2 = p2[(p2.kind == "blind planet") & p2["v2 any FAIL"]]
        L.append(f"- blind_v2 planet losses still lost with (a)+(b): {int(bl2['both'].sum())}/{len(bl2)}")
        L.append("")
    kp = t[t.kind == "known planet"]
    L += ["", "## Known planets", "| star | v2 | v3 | detail |", "|---|---|---|---|"]
    L += [f"| {r.star} | {r['v2 stored']} | {r.v3} | {r.v3_detail} |" for _, r in kp.iterrows()]
    open(f"{out}/SUMMARY.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 6)
