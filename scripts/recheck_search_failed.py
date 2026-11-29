"""Re-run the MAST search (no downloads) for the sibling-pool stars whose search failed during the
2026-11-27/28 prefetch (status "search_failed" = the search raised an error 3 times; NOT "no data").
Same query as scripts/prefetch_sibling_pool.py (TESS, SPOC, 120 s). Records the number of distinct
2-min sectors and any error text.

    python scripts/recheck_search_failed.py
→ results/sibling_pool_prefetch_2026-11-27/recheck_search_failed.csv
"""
import os, time, socket
socket.setdefaulttimeout(120)
import pandas as pd

D = "results/sibling_pool_prefetch_2026-11-27"
OUT = f"{D}/recheck_search_failed.csv"


def main():
    import lightkurve as lk
    s = pd.read_csv(f"{D}/status.csv")
    todo = s.loc[s.status == "search_failed", "TIC ID"].astype(int).tolist()
    done = set(pd.read_csv(OUT)["TIC ID"]) if os.path.exists(OUT) else set()
    for i, tic in enumerate(t for t in todo if t not in done):
        rec = {"TIC ID": tic, "n2min": None, "error": ""}
        for a in range(3):
            try:
                sr = lk.search_lightcurve(f"TIC {tic}", mission="TESS", author="SPOC", exptime=120)
                rec["n2min"] = len(set(str(m) for m in sr.table["mission"])) if len(sr) else 0
                rec["error"] = ""
                break
            except Exception as e:
                rec["error"] = f"{type(e).__name__}: {e}"[:200]
                time.sleep((20, 60, 0)[a])
        pd.DataFrame([rec]).to_csv(OUT, mode="a", header=not os.path.exists(OUT), index=False)
        if (i + 1) % 25 == 0:
            print(time.strftime("%H:%M"), i + 1, flush=True)
    r = pd.read_csv(OUT)
    ok = r.n2min.notna()
    print(f"searched {len(r)}: search worked {ok.sum()} (≥ 6 sectors {(r.n2min >= 6).sum()}, 1–5 "
          f"{((r.n2min >= 1) & (r.n2min < 6)).sum()}, 0 {(r.n2min == 0).sum()}); still failing {(~ok).sum()}")


if __name__ == "__main__":
    main()
