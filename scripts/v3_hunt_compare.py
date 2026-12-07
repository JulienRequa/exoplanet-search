"""v3 hunt scoring: docs/v3_hunt_plan.md sections 4–5, written and committed BEFORE the hunt started (2026-12-06).

    python scripts/v3_hunt_compare.py A      → results/v3_hunt_A/COMPARISON.md (counts only), private/v3_hunt_A/*.csv
    python scripts/v3_hunt_compare.py C      → results/v3_hunt_C/COMPARISON.md (FP fraction, classes; no v2 hunt to compare)
    python scripts/v3_hunt_compare.py T      → dev-test check on list T (v2 side = the blind_v2 run), counts only

Summaries show counts only. Per-target lists (new flags) go to private/ (gitignored) until the expert check.
Nothing here changes a verdict; it only counts.
"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
BLIND3 = "results/v3_blind_2026-12-06/verdicts.csv"
V2_HUNT = "results/hunt_v2_2026-11-25.csv"
V2_BLIND = "results/blind_v2_results_2026-11-25.csv"            # stand-in v2 side for the dev test (list T)
CMP = "results/hunt_v2_compare_2026-11-26"
CL = ["planet candidate", "needs follow-up", "likely false positive"]
N_DRAWS, SEED = 200_000, 0
P_OK = ["yes", "½×", "2×"]
# v2 check → the v3 field that holds the same check's v3 result
V2_TO_V3 = {"Odd/even depths": "oe_status", "Secondary eclipse": "sec_status", "Density": "dens_status",
            "Planet size": "size_status", "Grazing": "grazing", "Centroid": "pix_status",
            "Neighbor depth": "neighbor", "Detection SNR": "tier"}


def v2_class(verdict, error):
    if isinstance(error, str) and error:
        return "not testable"
    if not isinstance(verdict, str):
        return "not testable"
    return "FP" if verdict.startswith("LIKELY FALSE") else "candidate"


def v3_class(d):
    c = d["v3_class"].where(d["status"] == "ok", d["status"])
    return c.fillna("no result")


def blind_rates():
    b = pd.read_csv(BLIND3)
    b = b[b.v3_class.isin(CL)]
    pl, fp = b[b.is_planet.astype(bool)], b[~b.is_planet.astype(bool)]
    n = lambda g, c: (int((g.v3_class == c).sum()), len(g))
    r = dict(c=n(fp, "likely false positive"), lost=n(pl, "likely false positive"),
             q_pc=n(fp, "planet candidate"), p_pc=n(pl, "planet candidate"),
             q_fu=n(fp, "needs follow-up"), p_fu=n(pl, "needs follow-up"))
    assert r["c"] == (43, 79) and r["lost"] == (9, 98) and r["p_pc"] == (72, 98) and r["q_pc"] == (12, 79), r
    return r


def fp_fraction(n_lfp, n_scored, R):
    """PAPER_NOTES R4 model with v3's blind_v3 rates: f = (r − (1 − k)) / (c − (1 − k)); 1 − k = planets called
    likely FP. Beta(k+1, n−k+1) draws in the order r, c, k (k = planets kept), then q_pc, p_pc, q_fu, p_fu."""
    kept = (R["lost"][1] - R["lost"][0], R["lost"][1])
    point = lambda r_, c_, k_: (r_ - (1 - k_)) / (c_ - (1 - k_))
    rng = np.random.default_rng(SEED)
    beta = lambda kn: rng.beta(kn[0] + 1, kn[1] - kn[0] + 1, N_DRAWS)
    Rr, C, K = beta((n_lfp, n_scored)), beta(R["c"]), beta(kept)
    Q, P, QF, PF = beta(R["q_pc"]), beta(R["p_pc"]), beta(R["q_fu"]), beta(R["p_fu"])
    f_draw = point(Rr, C, K)
    f_pt = point(n_lfp / n_scored, R["c"][0] / R["c"][1], kept[0] / kept[1])
    fc = np.clip(f_draw, 0, 1)                                     # a share must lie in [0, 1] for the purity step
    share = lambda q, p: fc * q / (fc * q + (1 - fc) * p)
    pct = lambda x: np.percentile(x, [2.5, 16, 50, 84, 97.5])
    fpt = min(max(f_pt, 0), 1)
    sh_pt = lambda q, p: fpt * q / (fpt * q + (1 - fpt) * p)
    rt = lambda kn: kn[0] / kn[1]
    return dict(f=(f_pt, pct(f_draw)),
                fp_among_pc=(sh_pt(rt(R["q_pc"]), rt(R["p_pc"])), pct(share(Q, P))),
                fp_among_fu=(sh_pt(rt(R["q_fu"]), rt(R["p_fu"])), pct(share(QF, PF))))


def reason(x):
    """Follow-up reason without its numbers (SNR values, masses), so equal reasons count together."""
    x = str(x).strip()
    if x.endswith(" flags"):
        return "2 or more flags"
    if " tier, SNR " in x:
        return x.split(",")[0] + ": SNR below the tier's level"
    if x.startswith("Gaia orbit at the transit period"):
        return "Gaia orbit: brown-dwarf mass"
    return x


def fmt(x):
    pt, q = x
    return f"{pt:.3f} (median {q[2]:.3f}; 68% {q[1]:.3f}–{q[3]:.3f}; 95% {q[0]:.3f}–{q[4]:.3f})"


def table(rows, cols):
    t = pd.crosstab(rows, cols, margins=True, margins_name="total")
    return ["```", t.to_string(), "```", ""]


def main(L):
    out = f"results/v3_hunt_{L}"
    priv = f"private/v3_hunt_{L}"
    d = pd.read_csv(os.path.join(out, "verdicts.csv"), low_memory=False)
    d["v3"] = v3_class(d)
    R = blind_rates()
    M = [f"# v3 hunt, list {L} — comparison and false-positive fraction (docs/v3_hunt_plan.md §4–5)", "",
         f"Targets {len(d)}. v3 classes: {d['v3'].value_counts().to_dict()}.", ""]
    scored = d[d.v3.isin(CL)]
    n_lfp = int((scored.v3 == "likely false positive").sum())
    ff = fp_fraction(n_lfp, len(scored), R)
    M += ["## False-positive fraction (blind_v3 rates; same model as paper 1 R4)", "",
          f"r = {n_lfp}/{len(scored)} scored targets called likely FP; c = {R['c'][0]}/{R['c'][1]}; "
          f"planets called likely FP = {R['lost'][0]}/{R['lost'][1]}.", "",
          f"- f (false-positive fraction of the list) = {fmt(ff['f'])}",
          f"- expected false-positive share among v3 planet candidates = {fmt(ff['fp_among_pc'])}",
          f"- expected false-positive share among needs follow-up = {fmt(ff['fp_among_fu'])}", "",
          "Assumption: blind_v3's planets and fakes are TOIs TFOPWG already resolved; open"
          + (" and ambiguous (APC)" if L == "C" else "") + " candidates may be harder, so these rates may not carry"
          " over" + (" — for list C this is the least certain estimate." if L == "C" else "."), ""]
    os.makedirs(priv, exist_ok=True)
    if L in ("A", "T"):
        if L == "A":
            v2 = pd.read_csv(V2_HUNT, low_memory=False)
        else:
            v2 = pd.read_csv(V2_BLIND, low_memory=False)
            v2 = v2[v2.star.isin(d.star)]
        v2 = v2.drop_duplicates("TOI")
        v2["v2"] = [v2_class(v, e) for v, e in zip(v2.verdict, v2.error)]
        v2["TOI"] = v2.TOI.round(2)
        d["TOI"] = d.TOI.round(2)
        m = d.merge(v2, on="TOI", how="left", suffixes=("", "_v2hunt"))
        m["v2"] = m["v2"].fillna("missing in v2 hunt")
        chk = [c for c in v2.columns if c.startswith("check: ")]
        for label, g in (("every target that ran", m),
                         ("blind-test rule (v2 period mismatches left out)", m[(m.v2 == "not testable") | m["P match"].isin(P_OK)])):
            M += [f"## Table 1 — v2 hunt class × v3 class ({label})", ""] + table(g.v2, g.v3)
        a = m[(m.v2 == "candidate") & (m.v3 == "likely false positive")]
        s = a["strong"].fillna("").str.split("; ")
        M += [f"## Table 2a — v2 candidate → v3 likely FP ({len(a)}): v3 strong FAILs", ""]
        cnt = s.explode().str.split(":").str[0].str.strip().value_counts()
        only = s[s.str.len() == 1].explode().str.split(":").str[0].str.strip().value_counts()
        M += ["| check | targets | only this check |", "|---|---|---|"]
        M += [f"| {k} | {v} | {int(only.get(k, 0))} |" for k, v in cnt.items() if k] + [""]
        b = m[(m.v2 == "FP") & m.v3.isin(["planet candidate", "needs follow-up"])]
        M += [f"## Table 2b — v2 FP → v3 planet candidate or needs follow-up ({len(b)}): v2 FAIL check → v3 status", ""]
        M += ["| v2 FAIL check | targets | v3 status of that check |", "|---|---|---|"]
        for c in chk:
            name = c[len("check: "):]
            g = b[b[c] == "FAIL"]
            if len(g):
                v3c = V2_TO_V3.get(name)
                st = g[v3c].astype(str).value_counts().to_dict() if v3c in g else {}
                M.append(f"| {name} | {len(g)} | {st} |")
        M.append("")
        fu = m[m.v3 == "needs follow-up"]
        M += [f"## Table 2c — needs follow-up ({len(fu)}): reasons", ""]
        r = fu["followup"].fillna("").str.split("; ").explode().map(reason).value_counts()
        M += ["| reason | targets |", "|---|---|"] + [f"| {k} | {v} |" for k, v in r.items() if k] + [""]
        if L == "A":
            M += ["## Pre-named subgroups — v3 classes", ""]
            for name, f in (("v2 odd/even-only FAILs (95)", "oddeven_only"), ("v2 strong fakes (105)", "strong_fakes"),
                            ("v2 clean candidates (854)", "clean_candidates")):
                t = set(pd.read_csv(os.path.join(CMP, f + ".csv")).TOI.round(2))
                M.append(f"- {name}: {m[m.TOI.isin(t)].v3.value_counts().to_dict()}")
            M.append(f"- v2 no-data ({int((m.v2 == 'not testable').sum())}): "
                     f"{m[m.v2 == 'not testable'].v3.value_counts().to_dict()}")
            M.append("")
        same = m["v2_verdict"].fillna("—") == m["verdict"].fillna("—")
        M += ["## Consistency — v2 verdict recomputed by the runner (first 2 sectors, MAST order today) vs the v2 hunt", "",
              f"Same verdict {int(same.sum())} of {len(m)}; different {int((~same).sum())} (expected only where MAST's sector "
              "list changed since 2026-11-25; listed in the private table with both sector counts; reported, never fixed).", ""]
        a[["TOI", "star", "v2", "v3", "strong"]].to_csv(os.path.join(priv, "new_likely_fp.csv"), index=False)
        b[["TOI", "star", "v2", "v3", "followup"]].to_csv(os.path.join(priv, "v2fp_now_kept.csv"), index=False)
        m.loc[~same, ["TOI", "star", "verdict", "v2_verdict", "lc_sectors_mast_order", "n_sectors"]].to_csv(
            os.path.join(priv, "v2_consistency_diffs.csv"), index=False)
    d.loc[d.v3 == "needs follow-up", ["TOI", "star", "v3", "followup"]].to_csv(os.path.join(priv, "needs_followup.csv"), index=False)
    d.loc[d.v3 == "likely false positive", ["TOI", "star", "v3", "strong"]].to_csv(os.path.join(priv, "likely_fp.csv"), index=False)
    open(os.path.join(out, "COMPARISON.md"), "w").write("\n".join(M) + "\n")
    print("\n".join(M))


if __name__ == "__main__":
    main(sys.argv[1])
