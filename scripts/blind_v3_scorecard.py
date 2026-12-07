"""blind_v3 scorecard: frozen v2 (tag v2-freeze) vs frozen v3, with the dev numbers next to them.

Written 2026-12-06 BEFORE any blind_v3 result existed (Julien's plan, DEVLOG 2026-12-06). Same definitions as the
dev scorecard (allsectors_dev_rerun.scorecard): planets called likely FP, fakes caught, fakes passed as candidate,
planets as candidate, reliability, follow-up rate — each with a 95% Wilson interval (v3_dev_rerun._rate).
  * v3 scored stars: v3_class is planet candidate / needs follow-up / likely false positive.
  * v2 scored stars: the v2 row has no error (the dev scorecard's v2_testable); "LIKELY FALSE POSITIVE" → FP, any
    other verdict → candidate. v2 has no follow-up class.
  * Each version is scored on its own scored stars, and both on the stars scored by both.
Prints only counts — never star names.

    python scripts/blind_v3_scorecard.py V3_DIR V2_CSV OUT.md
"""
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from v3_dev_rerun import _rate  # noqa: E402  (Wilson interval; does not open any data)

CL = ["planet candidate", "needs follow-up", "likely false positive"]
DEV = os.path.join(ROOT, "results/allsectors_dev_rerun_2026-12-06/verdicts.csv")


def card(cls, is_planet, v2):
    cls, is_planet = cls.reset_index(drop=True), is_planet.reset_index(drop=True).astype(bool)
    pl_, fp = cls[is_planet], cls[~is_planet]
    cand, lfp = ("candidate", "FP") if v2 else ("planet candidate", "likely false positive")
    cp, cf = int((pl_ == cand).sum()), int((fp == cand).sum())
    return {"stars scored (planets / FPs)": f"{len(cls)} ({len(pl_)} / {len(fp)})",
            "planets called fake (likely FP)": _rate(int((pl_ == lfp).sum()), len(pl_)),
            "fakes caught (likely FP)": _rate(int((fp == lfp).sum()), len(fp)),
            "fakes passed as candidate": _rate(cf, len(fp)),
            "planets as candidate": _rate(cp, len(pl_)),
            "reliability (candidates that are planets)": _rate(cp, cp + cf),
            "needs follow-up rate": "— (v2 has no follow-up class)" if v2 else
            _rate(int((cls == "needs follow-up").sum()), len(cls))}


def v2_of(d):
    return d.v2_verdict.map(lambda v: "FP" if v == "LIKELY FALSE POSITIVE" else "candidate")


def main(v3dir, v2csv, out):
    v3 = pd.read_csv(os.path.join(v3dir, "verdicts.csv"), keep_default_na=False, na_values=[""])
    v3s = v3[v3.v3_class.isin(CL)]
    v2 = pd.read_csv(v2csv, keep_default_na=False, na_values=[""])
    if "error" not in v2:
        v2["error"] = pd.NA
    v2["is_planet"] = v2.kind.eq("blind planet")
    v2["v2_verdict"] = v2["verdict"] if "verdict" in v2 else pd.NA
    v2s = v2[v2.error.isna()]
    both = sorted(set(v3s.star) & set(v2s.star))
    a = v3s.set_index("star").loc[both]
    b = v2s.drop_duplicates("star").set_index("star").loc[both]
    dev = pd.read_csv(DEV, keep_default_na=False, na_values=[""])
    devs = dev[dev.v3_class.isin(CL)]
    devv2 = devs[devs.v2_testable.astype(bool)]
    sc = pd.DataFrame({
        "blind_v3: v2 (tag v2-freeze)": card(v2_of(v2s), v2s.is_planet, True),
        "blind_v3: v3 (tag v3-freeze)": card(v3s.v3_class, v3s.is_planet, False),
        "blind_v3, both scored: v2": card(v2_of(b), b.is_planet, True),
        "blind_v3, both scored: v3": card(a.v3_class, a.is_planet, False),
        "dev (final, 2026-12-06): v2": card(v2_of(devv2), devv2.is_planet, True),
        "dev (final, 2026-12-06): v3": card(devs.v3_class, devs.is_planet, False)}).T
    L = ["# blind_v3 scorecard — frozen v2 vs frozen v3 (run once each; recorded as it came out)", "",
         f"v2: {len(v2)} stars run, {len(v2s)} scored, {int(v2.error.notna().sum())} with an error "
         f"({int(v2.error.fillna('').str.contains('No TESS').sum())} no 2-minute data). "
         f"v3: {len(v3)} stars run, {len(v3s)} scored, {int((v3.v3_class == 'NOT_TESTABLE').sum())} not testable, "
         f"{int((v3.status != 'ok').sum()) if 'status' in v3 else 0} errors/timeouts. Scored by both: {len(both)}.", "",
         "Dev numbers are the final dev baseline (results/allsectors_dev_rerun_2026-12-06), for comparison only; "
         "the rules were developed on those stars.", ""]
    for name in sc.index:
        L += [f"## {name}", "", "| measure | value |", "|---|---|"]
        L += [f"| {k} | {v} |" for k, v in sc.loc[name].items()]
        L.append("")
    open(out, "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:4])
