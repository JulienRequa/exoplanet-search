"""Draw order for the phase-1b re-test stars (docs/design_sibling_B3_2026-12-19.md §3; Julien 2026-12-19: the 100
test stars come from the 731 search stars and stay in the search set).

    python scripts/sibling_split_1b.py   → data/sibling_retest_1b_order_2026-12-19.csv (+ md5 printed for the lock)

- Eligible: search-set stars (data/sibling_search_set_2026-12-09.csv; calibration stars are already excluded, blind_v2
  and blind_v3 stars were excluded when the pool was built) that are NOT dev stars: the dev re-run list
  (results/allsectors_dev_rerun_2026-12-06/verdicts.csv, its 13 named hosts via sampling.KNOWN_TICS), data/dev_v2.csv,
  data/dev_v3.csv, data/fp_sample_v1.csv.
- Strata: downloaded sectors (6–9, 10–19, ≥ 20) × host type (CP/KP vs PC-only), the calibration set's strata.
  Quotas: proportional to the eligible stars, 100 in all (largest remainder).
- Every eligible star gets a rank within its stratum (random order, numpy default_rng(20261219)). The re-test takes,
  in each stratum, the first `quota` stars in rank order whose noise tier is not 3 (tier-3 stars are skipped and the
  next rank is taken, as in phase 1). Only lists are read here; no light curve is opened.
- search_row = the star's 0-based row in the search-set file (injection seeds 1,000,000 + search_row × 100 + n).
"""
import os, re, sys, hashlib
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
SEED, N = 20261219, 100
OUT = "data/sibling_retest_1b_order_2026-12-19.csv"


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def dev_tics():
    from sampling import KNOWN_TICS
    v = pd.read_csv(os.path.join(ROOT, "results/allsectors_dev_rerun_2026-12-06/verdicts.csv"))["star"].astype(str)
    out = set()
    for x in v:
        m = re.search(r"TIC\s*(\d+)", x)
        if m:
            out.add(int(m.group(1)))
        elif x in KNOWN_TICS:
            out.add(int(KNOWN_TICS[x]))
        else:
            raise SystemExit(f"unmapped dev star name: {x}")
    for f in ("data/dev_v2.csv", "data/dev_v3.csv", "data/fp_sample_v1.csv"):
        out |= set(pd.to_numeric(pd.read_csv(os.path.join(ROOT, f))["TIC ID"], errors="coerce").dropna().astype(int))
    return out


def main():
    s = pd.read_csv(os.path.join(ROOT, "data/sibling_search_set_2026-12-09.csv"))
    s["search_row"] = np.arange(len(s))
    dev = dev_tics()
    e = s[~s["TIC ID"].isin(dev)].sort_values("TIC ID").reset_index(drop=True)
    strata = e.groupby(["sec_bin", "host_type"]).size()
    quota = strata / strata.sum() * N
    alloc = np.floor(quota).astype(int)
    for k in (quota - alloc).sort_values(ascending=False).index[: N - alloc.sum()]:
        alloc[k] += 1
    rng = np.random.default_rng(SEED)
    parts = []
    for (sb, ht), q in alloc.items():
        g = e[(e.sec_bin == sb) & (e.host_type == ht)].copy()
        g = g.iloc[rng.permutation(len(g))].copy()
        g["rank"] = np.arange(len(g))
        g["quota"] = int(q)
        parts.append(g)
    o = pd.concat(parts)[["TIC ID", "search_row", "n_sectors", "sec_bin", "host_type", "multi", "rank", "quota"]]
    o.to_csv(os.path.join(ROOT, OUT), index=False)
    print(f"search set {len(s)}; dev stars excluded {len(s) - len(e)}; eligible {len(e)}")
    print("quotas:\n" + alloc.to_string())
    print(f"{OUT} {md5(os.path.join(ROOT, OUT))}")


if __name__ == "__main__":
    main()
