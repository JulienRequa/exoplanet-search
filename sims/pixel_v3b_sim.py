"""Validation simulation for the v3 pixel check (c), VERSION 2 (final attempt).
Committed before any version-2 result (Julien 2026-11-29: "Make one version 2 with one change: a star
with only one usable sector can be at most WEAK, never FAIL. FAIL needs at least 2 usable sectors that
agree. Before running, commit: the change, the reason, the same 3 rules with the same limits, the same
jitter setting, new seeds, and this line").

    if v2 fails any rule, the pixel check is left out of the v3 verdict and appears only as supporting evidence on candidate reports; no further attempts.

    python sims/pixel_v3b_sim.py run [WORKERS]   → results/pixel_v3b_sim_2026-11-29.csv
    python sims/pixel_v3b_sim.py summary         → sims/pixel_v3b_sim_results_2026-11-29.md

=== THE CHANGE (the only one) ===
scripts/v3_pixel_check.pixel_v3(..., version=2) → combine(single_fail=False): the version-1 path
"off target in 1 of 1 usable sector with offset ≥ 0.5 px → FAIL" is removed. A star with one usable
sector is at most WEAK. FAIL = off target in ≥ 2 usable sectors (the sectors agree: each is off target,
offset > 0.19 px and > 3σ). Everything else (measurement, floor, S/N ≥ 5, WEAK, PASS, CANNOT_RUN,
crowding, source match) is unchanged.

=== WHY ===
Version 1 failed rule 1 (2919317): 38/1,000 simulated planets FAILed (3.8%; limit ≤ 1%); 34 of the 38
had one sector below S/N 5, i.e. they failed by the single-usable-sector rule. One faint sector's
position is not reliable enough on its own; requiring two independent sectors to agree is the
design's own main FAIL rule.

=== PRE-REGISTERED RULES: the same 3 as version 1, same limits (sims/pixel_v3_sim.py header) ===
  1. Planets on the target: FAIL ≤ 1% (of all simulated planets).
  2. NEBs with true separation ≥ 0.4 px and difference-image S/N ≥ 10 in both sectors: FAIL ≥ 85%.
  3. Source match: the eclipsing neighbour is the matched star in ≥ 80% of NEBs that FAIL.
PASS requires 1–3.

Simulated stars: exactly the version-1 star model and settings (sims/pixel_v3_sim.py), the SAME
jitter setting (U(0.01, 0.05) px per 2-min cadence), 1,000 planets and 1,000 NEBs, NEW seeds starting
at 170,000,000 (version 1: 150,000,000; smoke tests: 990,000,000).
"""
import sys
sys.path.insert(0, "."); sys.path.insert(0, "scripts"); sys.path.insert(0, "sims")
import pixel_v3_sim as sim

SEED0 = 170_000_000
DATE = "2026-11-29"
OUT = f"results/pixel_v3b_sim_{DATE}.csv"
MD = f"sims/pixel_v3b_sim_results_{DATE}.md"
LINE = ("if v2 fails any rule, the pixel check is left out of the v3 verdict and appears only as supporting "
        "evidence on candidate reports; no further attempts.")

if __name__ == "__main__":
    if sys.argv[1] == "run":
        sim.run(int(sys.argv[2]) if len(sys.argv) > 2 else 4, sim.N_PL, sim.N_NEB, SEED0, OUT, version=2)
    elif sys.argv[1] == "summary":
        sim.summary(OUT, MD, f"# v3 (c) pixel check simulation, VERSION 2 (final) — {DATE}")
        open(MD, "a").write(f"\nRules: sims/pixel_v3b_sim.py header (same 3 rules as version 1). {LINE}\n")
