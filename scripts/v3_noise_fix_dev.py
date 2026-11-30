"""Re-measure dev stars' noise tiers with the hot-Jupiter noise fix (report only; the baseline verdict is not
changed). Same prepared light curves and fitted ephemerides as the dev rerun (scripts/v3_dev_rerun.py).

    python scripts/v3_noise_fix_dev.py PREPDIR   → results/noise_fix_dev_2026-11-30/tiers.csv, SUMMARY.md
Printed names: only the 13 known planets.
"""
import os, sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "."); sys.path.insert(0, "scripts"); sys.path.insert(0, "sims")
import numpy as np
import pandas as pd

OUT = "results/noise_fix_dev_2026-11-30"
HJ = ["WASP-18", "WASP-19", "KELT-9", "WASP-33"]


def main(prep):
    from v3_lc_checks import t14_of
    from two_tier_threshold_sim import beta2h, tier_of
    from v3_noise_fix import beta2h_pc
    import v3_dev_rerun as R
    v2, _ = R.tables()
    base = pd.read_csv("results/v3_dev_verdict_2026-11-30_e3/verdicts.csv")
    rows = []
    for _, r in base.iterrows():
        f = os.path.join(prep, r.star.replace(" ", "_") + ".npz")
        if not os.path.exists(f):
            continue
        z = np.load(f)
        p = z["popt"]; T14 = t14_of(p)
        rec = dict(kind=r.kind, star=r.star, is_planet=r.is_planet, baseline_class=r.v3_class, snr=r.snr)
        try:
            bo, Mo = beta2h(z["t"], z["f"], p[0], p[1], T14)
        except (IndexError, ValueError):
            bo, Mo = np.nan, 0
        try:
            bf, Mf, amp = beta2h_pc(z["t"], z["f"], p[0], p[1], T14)
        except (IndexError, ValueError):
            bf, Mf, amp = np.nan, 0, {}
        rec.update(beta_old=bo, beta_fix=bf, tier_old=tier_of(bo, Mo), tier_fix=tier_of(bf, Mf), **amp)
        rows.append(rec)
    d = pd.DataFrame(rows)
    os.makedirs(OUT, exist_ok=True)
    d.to_csv(os.path.join(OUT, "tiers.csv"), index=False)
    ch = d[d.tier_old != d.tier_fix]
    L = ["# Dev stars: noise tiers with the hot-Jupiter noise fix (report only), 2026-11-30", "",
         f"Stars: {len(d)}. Tier changes: {len(ch)}.", "", "```", pd.crosstab(d.tier_old, d.tier_fix).to_string(), "```", "",
         "Tier changes by kind:", "```", pd.crosstab(ch.kind, ch.tier_old + " → " + ch.tier_fix).to_string() if len(ch) else "none", "```", "",
         "Known planets that change tier: " + (", ".join(f"{s} ({a} → {b})" for s, a, b in
                                                  ch[ch.kind == "known planet"][["star", "tier_old", "tier_fix"]].values) or "none"),
         "", "The 4 hot Jupiters in tier 3 under the baseline:"]
    for s in HJ:
        x = d[d.star == s]
        if len(x):
            x = x.iloc[0]
            L.append(f"- {s}: beta {x.beta_old:.2f} → {x.beta_fix:.2f}, tier {x.tier_old} → {x.tier_fix}; "
                     f"phase-curve amplitudes A1 {x.get('A1_ppm', np.nan):.0f} ppm, A2 {x.get('A2_ppm', np.nan):.0f} ppm")
    L += ["", "Median beta_fix/beta_old: planets {:.3f}, FPs {:.3f}".format(
        (d[d.is_planet].beta_fix / d[d.is_planet].beta_old).median(), (d[~d.is_planet].beta_fix / d[~d.is_planet].beta_old).median())]
    open(os.path.join(OUT, "SUMMARY.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1])
