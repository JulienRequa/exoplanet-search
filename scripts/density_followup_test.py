"""Density → follow-up test (docs/design_density_followup.md, rules FINAL 2026-12-06). Run once.

    python scripts/density_followup_test.py run   → results/density_followup_test_2026-12-06.md / .json

Uses stored results only (no new simulation, no drive): the step-1 dev baseline verdicts and the (e) evtest
simulation. A star changes class only if it is a likely false positive whose only strong failure is "density FAIL"
(→ needs follow-up). Never opens data/blind_v3*.
"""
import json
import os
import sys

import pandas as pd

sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "sims")]

DEV = os.environ.get("DFU_DEV", "results/allsectors_dev_rerun_2026-12-06/verdicts.csv")
SIM = "results/verdict_v3_sim_evtest_2026-12-03.csv"
OUT = os.environ.get("DFU_OUT", "results/density_followup_test_2026-12-06")
LFP, FU, CAND = "likely false positive", "needs follow-up", "planet candidate"
SCORED = [CAND, FU, LFP]


def only_density(strong):
    parts = [x.strip() for x in str(strong).split(";") if x.strip() and str(strong) != "nan"]
    return len(parts) > 0 and all(x == "density FAIL" for x in parts)


def new_class(d):
    return d.v3_class.where(~((d.v3_class == LFP) & d.strong.map(only_density)), FU)


def run():
    if os.path.exists(OUT + ".md"):
        sys.exit(f"Refusing: already run ({OUT}.md)")
    from verdict_v3_sim import strong_signature
    v = pd.read_csv(DEV)
    v = v[v.v3_class.isin(SCORED)].copy()
    v["new"] = new_class(v)
    pl_, fp = v[v.is_planet.astype(bool)], v[~v.is_planet.astype(bool)]
    b_pl_lfp, n_pl_lfp = int((pl_.v3_class == LFP).sum()), int((pl_.new == LFP).sum())
    b_fp_c, n_fp_c = int((fp.v3_class == CAND).sum()), int((fp.new == CAND).sum())
    b_fp_lfp, n_fp_lfp = int((fp.v3_class == LFP).sum()), int((fp.new == LFP).sum())
    drop_pts = 100 * (b_fp_lfp - n_fp_lfp) / len(fp)
    d1, d2, d3 = n_pl_lfp < b_pl_lfp, n_fp_c <= b_fp_c, drop_pts <= 3.0

    s = pd.read_csv(SIM)
    s = s[s.v3_class.notna()].copy()
    s["new"] = new_class(s)
    sp = s[s.cls == "planet"]
    c_sp, n_sp = int((sp.v3_class == LFP).sum()), int((sp.new == LFP).sum())
    ss = s[strong_signature(s)]
    c_ss, n_ss = int((ss.v3_class == LFP).sum()), int((ss.new == LFP).sum())
    s1, s2 = n_sp <= c_sp, len(ss) > 0 and n_ss >= 0.85 * len(ss)
    adopt = all([d1, d2, d3, s1, s2])
    P = lambda x: "PASS" if x else "FAIL"
    moved_dev = int((v.new != v.v3_class).sum())
    L = ["# Density → follow-up — test result (run once, 2026-12-06)", "",
         "Rules: docs/design_density_followup.md (FINAL, committed before any run). Nothing changed after seeing results.",
         "", f"Dev baseline: {DEV} — {len(v)} scored ({len(pl_)} planets, {len(fp)} false positives); "
         f"{moved_dev} stars move likely FP → needs follow-up.",
         f"Simulation: {SIM} — {len(s)} stars; {int((s.new != s.v3_class).sum())} move.", "",
         "| rule | baseline / current | density → follow-up | limit | result |", "|---|---|---|---|---|",
         f"| D1 dev planets → likely FP | {b_pl_lfp}/{len(pl_)} | {n_pl_lfp}/{len(pl_)} | strictly fewer | {P(d1)} |",
         f"| D2 dev FPs passed as candidate | {b_fp_c}/{len(fp)} | {n_fp_c}/{len(fp)} | no more | {P(d2)} |",
         f"| D3 dev fakes caught (likely FP) | {b_fp_lfp}/{len(fp)} = {100 * b_fp_lfp / len(fp):.1f}% | "
         f"{n_fp_lfp}/{len(fp)} = {100 * n_fp_lfp / len(fp):.1f}% | drop ≤ 3.0 points (drop {drop_pts:.1f}) | {P(d3)} |",
         f"| S1 sim planets → likely FP | {c_sp}/{len(sp)} | {n_sp}/{len(sp)} | no more | {P(s1)} |",
         f"| S2 sim obvious EBs → likely FP | {c_ss}/{len(ss)} = {100 * c_ss / max(len(ss), 1):.1f}% | "
         f"{n_ss}/{len(ss)} = {100 * n_ss / max(len(ss), 1):.1f}% | ≥ 85% | {P(s2)} |", "",
         f"**Decision: {'ADOPT density → follow-up (v3_verdict version 4)' if adopt else 'NOT adopted — v3 keeps version 3'}**"]
    open(OUT + ".md", "w").write("\n".join(L) + "\n")
    json.dump(dict(D1=d1, D2=d2, D3=d3, S1=s1, S2=s2, adopt=adopt, dev_planets_lfp=[b_pl_lfp, n_pl_lfp],
                   dev_fp_cand=[b_fp_c, n_fp_c], dev_fp_lfp=[b_fp_lfp, n_fp_lfp], dev_n=[len(pl_), len(fp)],
                   sim_planets_lfp=[c_sp, n_sp], sim_obvious_eb_lfp=[c_ss, n_ss, len(ss)]),
              open(OUT + ".json", "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    if sys.argv[1:] == ["run"]:
        run()
