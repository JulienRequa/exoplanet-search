"""False-positive fraction f among the v2 hunt's planet candidates (paper 1, Section 5; PAPER_NOTES R4).
Analysis only: reads the frozen blind_v2 and hunt v2 results, changes nothing.

Model: the observed rejection rate r mixes real false positives caught and real planets lost:
    r = f·c + (1 − f)·(1 − k)   →   f = (r − (1 − k)) / (c − (1 − k))
    c = blind_v2 false positives caught (LIKELY FALSE POSITIVE only), k = blind_v2 planets kept
    (any verdict other than LIKELY FALSE POSITIVE), both on testable stars (dev_set.summary rule:
    no download error, and the catalogue period found: P match in yes / ½× / 2×).
Uncertainty: 200,000 draws, seed 0, each rate from Beta(k + 1, n − k + 1) (uniform prior), drawn
in the order r, c, k; f computed per draw; median and central 68% / 95% ranges reported.

Two versions of r:
  "blind-test rule" (used in the paper, Julien 2026-12-01): hunt stars counted like the blind
      sample: the 23 stars where v2 found a different period are left out → 401/2,374.
  "as first recorded" (PAPER_NOTES R4, 2026-11-26): every star that ran → 414/2,397.

    python scripts/fp_fraction.py
"""
import numpy as np
import pandas as pd

BLIND = "results/blind_v2_results_2026-11-25.csv"
HUNT = "results/hunt_v2_2026-11-25.csv"
N_DRAWS, SEED = 200_000, 0
P_OK = ["yes", "½×", "2×"]


def is_fp_verdict(v):
    return v.fillna("").str.startswith("LIKELY FALSE")


def blind_rates():
    d = pd.read_csv(BLIND, keep_default_na=False, na_values=[""])
    t = d[d["error"].isna() & d["P match"].isin(P_OK)]
    pl, fp = t[t.kind == "blind planet"], t[t.kind == "blind FP"]
    return (int((~is_fp_verdict(pl.verdict)).sum()), len(pl)), (int(is_fp_verdict(fp.verdict).sum()), len(fp))


def hunt_counts():
    d = pd.read_csv(HUNT, low_memory=False)
    ran = d[d["error"].isna()]
    testable = ran[ran["P match"].isin(P_OK)]
    return {"blind-test rule (paper)": (int(is_fp_verdict(testable.verdict).sum()), len(testable)),
            "as first recorded (R4, 2026-11-26)": (int(is_fp_verdict(ran.verdict).sum()), len(ran))}


def estimate(r, c, k):
    (kr, nr), (kc, nc), (kk, nk) = r, c, k
    point = lambda r_, c_, k_: (r_ - (1 - k_)) / (c_ - (1 - k_))
    rng = np.random.default_rng(SEED)
    R = rng.beta(kr + 1, nr - kr + 1, N_DRAWS)
    C = rng.beta(kc + 1, nc - kc + 1, N_DRAWS)
    K = rng.beta(kk + 1, nk - kk + 1, N_DRAWS)
    q = np.percentile(point(R, C, K), [2.5, 16, 50, 84, 97.5])
    return point(kr / nr, kc / nc, kk / nk), q


def main():
    k, c = blind_rates()
    print(f"blind_v2: planets kept k = {k[0]}/{k[1]} = {k[0]/k[1]:.3f}; "
          f"false positives caught c = {c[0]}/{c[1]} = {c[0]/c[1]:.3f}   ({BLIND})")
    for label, r in hunt_counts().items():
        f, q = estimate(r, c, k)
        print(f"{label}: r = {r[0]}/{r[1]} = {r[0]/r[1]:.3f} → f = {f:.3f}; "
              f"median {q[2]:.3f}, 68% {q[1]:.3f}–{q[3]:.3f}, 95% {q[0]:.3f}–{q[4]:.3f}   ({HUNT})")


if __name__ == "__main__":
    main()
