"""Analysis only (Julien 2026-12-01): for planets that went to "needs follow-up", which rule sent each one
there? Simulated planets (results/verdict_v3_sim_2026-11-30.csv) and dev planets
(results/v3_dev_verdict_2026-11-30_e3/verdicts.csv, is_planet). Reads only those two files; changes no rule.

Reason groups, read from the stored `followup` text (scripts/v3_verdict.followup_v3):
  flags       "N flags" (N ≥ N_FLAGS_FOLLOW soft warnings)
  noisy tier  "tier 3 (too noisy)"
  strict SNR  "strict tier, SNR x < 25.5"
  SNR band    "normal tier, SNR x < 11.6" (incl. the 10.0–11.6 follow-up band)
  could not   "... could not run"
  other       anything else
Table A: each planet counted once per reason it has. Table B: the planet's only reason (or "several").
Table C: which soft flags make up the "N flags" reason (flag text up to the first ':' or digit).
    python scripts/followup_reasons_breakdown.py   → prints, and writes results/followup_reasons_2026-12-01.md
"""
import re
import pandas as pd

GROUPS = [("2+ flags", r"\b\d+ flags\b"), ("noisy tier (tier 3)", r"tier 3 \(too noisy\)"),
          ("strict tier SNR < 25.5", r"strict tier, SNR"), ("SNR below 11.6 (normal tier)", r"normal tier, SNR"),
          ("a check could not run", r"could not run")]


def groups(txt):
    parts = [p.strip() for p in str(txt).split(";") if p.strip()]
    out = set()
    for p in parts:
        g = next((name for name, pat in GROUPS if re.search(pat, p)), "other")
        out.add(g)
    return out


def flag_kind(f):
    f = f.strip()
    f = re.split(r"[:(]", f)[0]
    f = re.sub(r"[-+]?\d+(\.\d+)?σ?", "#", f)
    return f.strip()


def tables(df, title):
    n = len(df)
    g = df.followup.map(groups)
    names = [x for x, _ in GROUPS] + ["other"]
    A = pd.DataFrame({"planets": [int(g.map(lambda s: k in s).sum()) for k in names]}, index=names)
    A["share"] = (A.planets / n * 100).round(1).astype(str) + "%"
    only = g.map(lambda s: next(iter(s)) if len(s) == 1 else "several reasons")
    B = only.value_counts().rename("planets").to_frame()
    B["share"] = (B.planets / n * 100).round(1).astype(str) + "%"
    fl = df[g.map(lambda s: "2+ flags" in s)]["flags"].dropna().astype(str)
    kinds = fl.map(lambda t: sorted({flag_kind(x) for x in t.split(";") if x.strip()}))
    C = pd.Series([k for ks in kinds for k in ks]).value_counts().rename("planets with this flag").to_frame()
    pairs = kinds.map(lambda ks: " + ".join(ks)).value_counts().head(8).rename("planets").to_frame()
    L = [f"## {title}: {n} planets in needs follow-up", "",
         "A. Every reason each planet has (a planet can count in several rows)", "```", A.to_string(), "```",
         "B. Only reason", "```", B.to_string(), "```",
         f"C. Flags behind '2+ flags' ({len(fl)} planets)", "```", C.to_string(), "```",
         "Most common flag combinations", "```", pairs.to_string(), "```", ""]
    return L


def main():
    sim = pd.read_csv("results/verdict_v3_sim_2026-11-30.csv")
    sp = sim[(sim.cls == "planet") & (sim.v3_class == "needs follow-up")]
    dev = pd.read_csv("results/v3_dev_verdict_2026-11-30_e3/verdicts.csv")
    dp = dev[(dev.is_planet == True) & (dev.v3_class == "needs follow-up")]
    L = ["# Why planets went to 'needs follow-up' (analysis only, no rule changed) — 2026-12-01", "",
         "Sources: results/verdict_v3_sim_2026-11-30.csv (simulation), results/v3_dev_verdict_2026-11-30_e3/verdicts.csv (dev).", ""]
    L += tables(sp, "Simulated planets") + tables(dp, "Dev planets")
    txt = "\n".join(L) + "\n"
    open("results/followup_reasons_2026-12-01.md", "w").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
