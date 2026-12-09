"""Split the sibling pool into a calibration set (150 stars) and a search set — before any sibling search runs.

    python scripts/sibling_split.py          → data/sibling_calibration_2026-12-09.csv, data/sibling_search_set_2026-12-09.csv,
                                               data/sibling_split.lock (md5s)

docs/design_sibling_injection_test.md §0/§2 (Julien 2026-12-09: 150 calibration stars).
- Eligible: pool stars (data/sibling_pool_2026-11-27.csv) whose download finished with ≥ 6 sectors of 2-min SPOC
  light curves (results/sibling_pool_prefetch_2026-11-27/status.csv: done or partial) — 881 stars.
- Multi-planet hosts (≥ 2 TOIs with TFOPWG CP, KP or PC in the pool's snapshot data/toi_2026-11-26.csv): 30 drawn
  first, for test M.
- The other 120 drawn from the remaining stars, stratified by downloaded sectors (6–9, 10–19, ≥ 20) × host type
  (CP/KP host vs PC-only), proportional allocation (largest remainder).
- Noise tier is NOT a stratum (the design suggested it): a star's tier needs its light curves processed, and no
  light curve is opened before the split is locked. Tiers are reported for the calibration set afterwards.
- Seed 20261209; the draw uses numpy's default_rng. Only the pool list, the download status and the TOI snapshot are
  read; no light curve.
"""
import os, hashlib
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED, N_CAL, N_MULTI = 20261209, 150, 30
DATE = "2026-12-09"


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def main():
    pool = pd.read_csv(os.path.join(ROOT, "data/sibling_pool_2026-11-27.csv"))
    st = pd.read_csv(os.path.join(ROOT, "results/sibling_pool_prefetch_2026-11-27/status.csv"))
    toi = pd.read_csv(os.path.join(ROOT, "data/toi_2026-11-26.csv"))
    ok = st[st.status.isin(["done", "partial"])][["TIC ID", "ok"]].rename(columns={"ok": "n_sectors"})
    p = pool.merge(ok, on="TIC ID")
    assert len(p) == 881, len(p)
    good = toi[toi["TFOPWG Disposition"].isin(["CP", "KP", "PC"])].groupby("TIC ID").size()
    p["multi"] = p["TIC ID"].map(good).fillna(0).astype(int) >= 2
    p["sec_bin"] = pd.cut(p.n_sectors, [5, 9, 19, 10**6], labels=["6-9", "10-19", ">=20"]).astype(str)
    p["host_type"] = np.where(p.confirmed, "CP/KP", "PC-only")
    p = p.sort_values("TIC ID").reset_index(drop=True)          # fixed order before drawing
    rng = np.random.default_rng(SEED)

    multi = p[p.multi]
    m_idx = rng.choice(multi.index.values, size=min(N_MULTI, len(multi)), replace=False)
    rest = p.drop(index=m_idx)
    n_rest = N_CAL - len(m_idx)
    strata = rest.groupby(["sec_bin", "host_type"]).size()
    quota = strata / strata.sum() * n_rest
    alloc = np.floor(quota).astype(int)
    for k in (quota - alloc).sort_values(ascending=False).index[: n_rest - alloc.sum()]:
        alloc[k] += 1
    r_idx = []
    for (sb, ht), n in alloc.items():
        g = rest[(rest.sec_bin == sb) & (rest.host_type == ht)]
        r_idx += list(rng.choice(g.index.values, size=n, replace=False))

    cal = p.loc[list(m_idx) + r_idx].copy()
    cal["drawn_as"] = ["multi-planet host"] * len(m_idx) + ["stratified"] * len(r_idx)
    cal = cal.sort_values("TIC ID")
    search = p.drop(index=cal.index).sort_values("TIC ID")
    cols = ["TIC ID", "n_sectors", "host_type", "multi", "sec_bin"]
    fc = os.path.join(ROOT, f"data/sibling_calibration_{DATE}.csv")
    fs = os.path.join(ROOT, f"data/sibling_search_set_{DATE}.csv")
    cal[cols + ["drawn_as"]].to_csv(fc, index=False)
    search[cols].to_csv(fs, index=False)
    lock = os.path.join(ROOT, "data/sibling_split.lock")
    with open(lock, "w") as f:
        f.write(f"# sibling-search split, {DATE}, seed {SEED}; written before any sibling light curve was searched\n")
        f.write(f"calibration {os.path.relpath(fc, ROOT)} md5 {md5(fc)} rows {len(cal)}\n")
        f.write(f"search {os.path.relpath(fs, ROOT)} md5 {md5(fs)} rows {len(search)}\n")
    print(open(lock).read())
    print("calibration by stratum:\n", cal.groupby(["sec_bin", "host_type"]).size().to_string())
    print("multi-planet hosts: in pool", int(p.multi.sum()), "drawn", len(m_idx))


if __name__ == "__main__":
    main()
