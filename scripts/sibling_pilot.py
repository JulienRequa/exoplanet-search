"""Timing pilot for the sibling injection test (Julien 2026-12-09: "Run a short timing pilot tonight (calibration
stars only)"; exception for today: may start before 18:00).

    python scripts/sibling_pilot.py        → results/sibling_pilot_2026-12-09/timing.csv (timing columns only)

Stars (fixed before running): from data/sibling_calibration_2026-12-09.csv (md5-checked against
data/sibling_split.lock), in file order, the first star of each sector bin (6-9, 10-19, >=20), then the next two
stars in file order not yet taken → 5 stars.
Per star: 1 inverted and 1 scrambled noise-only run, and 2 injections (threshold 10, so the repeat-after-detection
step is timed too). Light curves are read from ExoData (read only). Only timings and sizes are written: no SNR,
no detection, no recovery result is saved or printed — the pilot sets the cost, not any rule.
"""
import os, sys, csv, time, hashlib
import numpy as np
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]
import sibling_search as S

CAL = "data/sibling_calibration_2026-12-09.csv"
OUT = os.path.join(ROOT, "results/sibling_pilot_2026-12-09")


def main():
    lock = open(os.path.join(ROOT, "data/sibling_split.lock")).read().split()
    m = lock[lock.index(CAL) + 2]
    assert hashlib.md5(open(os.path.join(ROOT, CAL), "rb").read()).hexdigest() == m, "calibration list ≠ lock"
    cal = pd.read_csv(os.path.join(ROOT, CAL))
    pick = [cal[cal.sec_bin == b].index[0] for b in ("6-9", "10-19", ">=20")]
    pick += [i for i in cal.index if i not in pick][:2]
    toi = pd.read_csv(os.path.join(ROOT, "data/toi_2026-11-26.csv"))
    os.makedirs(OUT, exist_ok=True)
    f = open(os.path.join(OUT, "timing.csv"), "w", newline="")
    w = csv.writer(f)
    w.writerow(["star_n", "sec_bin", "run", "seconds", "n_passes", "bls_s_total", "prep_s_total", "n_sectors",
                "n_points", "n_binned", "n_periods", "span_d", "load_s"])
    for n, i in enumerate(pick):
        tic = int(cal.loc[i, "TIC ID"])
        t1 = time.time()
        raw = S.load(S.star_files(tic))
        load_s = time.time() - t1
        kn = S.known_from_toi(tic, toi)
        row = toi[toi["TIC ID"] == tic].iloc[0]
        star = dict(R=row["Stellar Radius (R_Sun)"], M=row["Stellar Mass (M_Sun)"], Teff=row["Stellar Eff Temp (K)"],
                    logg=row["Stellar log(g) (cm/s^2)"])
        rng = np.random.default_rng(1000 + n)
        runs = [("invert", dict(transform="invert")), ("scramble", dict(transform="scramble", seed=2000 + n))]
        runs += [(f"inject{j}", dict(inject=S.draw_injection(rng, star, raw[0]["t"][0]), threshold=10.0)) for j in (1, 2)]
        for name, kw in runs:
            tm = {}
            t1 = time.time()
            S.run(raw, kn, timing=tm, **kw)
            w.writerow([n, cal.loc[i, "sec_bin"], name, round(time.time() - t1, 2), len(tm.get("bls_s", [])),
                        round(sum(tm.get("bls_s", [])), 2), round(sum(tm.get("prep_s", [])), 2), tm.get("n_sectors"),
                        tm.get("n_points"), tm.get("n_binned"), tm.get("n_periods"), round(tm.get("span_d", 0), 1),
                        round(load_s, 2)])
            f.flush()
        print(f"star {n + 1}/5 done", flush=True)
    f.close()


if __name__ == "__main__":
    main()
