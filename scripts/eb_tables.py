"""Paper 2 step (b): tables and figures (docs/design_eb_paper2_background_2026-12-31.md). Counts only in
results/eb_paper2_background_2026-12-31/; the per-signal table stays in private/.

    python scripts/eb_tables.py gather     read the finished records → private/eb_search/tables/
    python scripts/eb_tables.py make       tables T1-T3, figures F1-F5
"""
import os, sys, json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eb_crosscheck as C

PRIV = os.path.join(C.PRIV, "tables")
PUB = os.path.join(C.ROOT, "results/eb_paper2_background_2026-12-31")
STAGES = ("A", "B", "B2", "B3", "B4")
NAME = {"A": "A (known TOI hosts)", "B": "B", "B2": "batch 2", "B3": "batch 3", "B4": "top-up"}
CLS = ("EB-2", "EB-T", "EB-1", "EW-like")
NOM = C.OUTCOMES[8]
BLUE, INK, GREY = "#257de0", "#191919", "#666666"


def read(a):
    st, files = a; S, D = [], []
    for f in files:
        j = json.load(open(f)); s = j.get("star") or {}
        S.append((st, j["tic"], j["status"], s.get("ra"), s.get("dec")))
        for k, d in enumerate((j.get("search") or {}).get("detections", [])):
            D.append((st, j["tic"], k, d["cls"]["cls"], d["cls"].get("P_adopt"), d.get("category"), d.get("same_system_as") is not None))
    return S, D


def gather():
    jobs = []
    for st in STAGES:
        d = os.path.join(C.PRIV, st, "stars")
        f = sorted(os.path.join(d, x) for x in os.listdir(d) if x.endswith(".json") and "first_network" not in x)
        jobs += [(st, f[i:i + 2000]) for i in range(0, len(f), 2000)]
    with ProcessPoolExecutor(3) as ex:
        R = list(ex.map(read, jobs))
    os.makedirs(PRIV, exist_ok=True)
    s = pd.DataFrame([x for r in R for x in r[0]], columns=["stage", "tic", "status", "ra", "dec"])
    d = pd.DataFrame([x for r in R for x in r[1]], columns=["stage", "tic", "k", "cls", "P", "first_label", "same_system"])
    o = pd.read_csv(os.path.join(C.OUT, "outcomes.csv"))[["stage", "tic", "k", "outcome"]]
    d = d.merge(o, how="left", on=["stage", "tic", "k"]); d["final_label"] = d["outcome"].fillna(d["first_label"])
    assert d["outcome"].notna().sum() == len(o)
    s.to_csv(os.path.join(PRIV, "stars.csv"), index=False); d.to_csv(os.path.join(PRIV, "signals.csv"), index=False)
    print(len(s), "stars;", s["status"].value_counts().to_dict(), len(d), "signals")
    c = json.load(open(os.path.join(C.ROOT, "results/eb_search/counts.json")))
    for st in STAGES:
        mine = d[(d["stage"] == st) & ~d["same_system"]]["cls"].value_counts().to_dict()
        print(st, "classes equal the run's own count:", mine == c[st]["detections_by_class"] if st in c else "not in counts.json", (s["stage"] == st).sum())


def poisson(n):
    from scipy.stats import chi2
    return (chi2.ppf(.1587, 2 * n) / 2 if n else 0.0), chi2.ppf(.8413, 2 * n + 2) / 2


def cells(ra, dec):
    """72 equal-area cells: 30° of RA by 1/3 in sin(dec)."""
    i = np.clip((np.asarray(ra, float) % 360 // 30).astype(int), 0, 11)
    j = np.clip(((np.sin(np.radians(np.asarray(dec, float))) + 1) * 3).astype(int), 0, 5)
    g = np.zeros((6, 12), int); np.add.at(g, (j, i), 1)
    return g


def hide(n):
    return "0" if n == 0 else "1–4" if n < 5 else f"{n:,}"


def make():
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap, LogNorm
    plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": GREY, "xtick.color": GREY, "ytick.color": GREY,
                         "axes.edgecolor": "#cccccc", "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 160, "savefig.bbox": "tight"})
    os.makedirs(PUB, exist_ok=True)
    s, d = (pd.read_csv(os.path.join(PRIV, f)) for f in ("stars.csv", "signals.csv")); N = s["stage"].value_counts()
    one = d[~d["same_system"]]; T1 = pd.crosstab(one["cls"], one["stage"], margins=True); T1.to_csv(os.path.join(PUB, "T1_class_by_stage.csv")); print(T1)
    b = d[d["first_label"].notna()]                              # binary classes and EW-like, one row per system
    T2 = pd.crosstab([b["stage"].map(NAME), b["first_label"]], b["final_label"]); T2.to_csv(os.path.join(PUB, "T2_first_by_final_label.csv"))
    F = pd.crosstab(b["final_label"], b["cls"])[list(CLS)]; print(F)
    what = {"binary classes, all": b["cls"].isin(C.BINARY), "EW-like, all": b["cls"] == "EW-like",
            "no catalogue match, source check passed or weak": (b["final_label"] == NOM) & (b["first_label"] == "new binary candidate"),
            "no catalogue match, source not checked": (b["final_label"] == NOM) & (b["first_label"] == "new, source not checked")}
    rows = []
    for st in STAGES:
        for w, m in what.items():
            n = int((m & (b["stage"] == st)).sum()); lo, hi = poisson(n); q = 1e4 / N[st]
            rows.append(dict(stage=NAME[st], stars=N[st], what=w, signals=n, per_10000=round(n * q, 1), low_68=round(lo * q, 1), high_68=round(hi * q, 1)))
    T3 = pd.DataFrame(rows); T3.to_csv(os.path.join(PUB, "T3_rates.csv"), index=False); print(T3.to_string())
    r = b[b["stage"] != "A"]

    fig, ax = plt.subplots(2, 2, figsize=(9, 6), sharex=True); e = np.geomspace(.2, 54, 29)
    for a, c in zip(ax.flat, CLS):
        x = r[r["cls"] == c]["P"]; assert x.between(e[0], e[-1]).all(), (c, x.min(), x.max())
        a.hist(x, e, color=BLUE, edgecolor="white", lw=1); a.set_xscale("log"); a.set_title(f"{c} ({len(x):,} signals)", loc="left", fontsize=10)
        a.set_xticks([.2, .5, 1, 2, 5, 10, 20, 50], ["0.2", "0.5", "1", "2", "5", "10", "20", "50"]); a.minorticks_off(); a.grid(axis="y", alpha=.25); a.set_axisbelow(True)
    for a in ax[1]: a.set_xlabel("Period (days)")
    for a in ax[:, 0]: a.set_ylabel("Signals")
    fig.suptitle("Periods of the signals found, by class (stage A left out; periods may be half or double the true one)", x=.07, ha="left"); fig.tight_layout()
    fig.savefig(os.path.join(PUB, "F1_periods.png")); plt.close(fig)

    fig, ax = plt.subplots(1, 4, figsize=(12, 3.4))
    for a, w in zip(ax, what):
        t = T3[(T3["what"] == w) & T3["stage"].isin(["B", "batch 2", "batch 3"])]
        a.errorbar(range(3), t["per_10000"], [t["per_10000"] - t["low_68"], t["high_68"] - t["per_10000"]], fmt="o", ms=8, lw=2, color=BLUE)
        for i, v in enumerate(t["per_10000"]): a.annotate(f"{v:g}", (i, v), xytext=(9, -3), textcoords="offset points", fontsize=9)
        a.set_xticks(range(3), t["stage"]); a.set_xlim(-.5, 2.7); a.set_ylim(0, t["high_68"].max() * 1.15); a.set_title(w.replace(", ", ",\n", 1), loc="left", fontsize=9); a.grid(axis="y", alpha=.25)
    ax[0].set_ylabel("Signals per 10,000 stars searched")
    fig.suptitle("Signals found per 10,000 stars, by batch (68 % ranges; found rates, not true rates)", x=.05, ha="left"); fig.tight_layout()
    fig.savefig(os.path.join(PUB, "F2_rates.png")); plt.close(fig)

    cm = LinearSegmentedColormap.from_list("b", ["#e3eefb", "#257de0", "#0d3a70"]); q = s[s["stage"] != "A"].dropna(subset=["ra"])
    pos = r.merge(s[["stage", "tic", "ra", "dec"]], on=["stage", "tic"])
    for f, g, ti in (("F3_sky_searched", cells(q["ra"], q["dec"]), f"Stars searched ({len(q):,}; stage A left out)"),
                     ("F4_sky_signals", cells(pos["ra"], pos["dec"]), f"Binary-class and EW-like signals ({len(pos):,}; stage A left out)")):
        pd.DataFrame([[hide(n) for n in row] for row in g[::-1]], columns=[f"RA {30 * i}-{30 * i + 30}" for i in range(12)],
                     index=[f"sin(dec) {(5 - j) / 3 - 1:.2f} to {(6 - j) / 3 - 1:.2f}" for j in range(6)]).to_csv(os.path.join(PUB, f + ".csv"))
        lo = 2.5 if g.min() < 5 else g.min(); v = np.where(g == 0, np.nan, np.where(g < 5, 2.5, g)); fig, a = plt.subplots(figsize=(10, 4.2))
        a.pcolormesh(np.arange(13) * 30, np.linspace(-1, 1, 7), v, cmap=cm, norm=LogNorm(lo, g.max()), edgecolor="white", lw=2)
        for (j, i), n in np.ndenumerate(g):
            a.text(30 * i + 15, (j + .5) / 3 - 1, hide(n), ha="center", va="center", fontsize=9, color="white" if n > np.sqrt(lo * g.max()) else INK)
        t = [-90, -60, -30, 0, 30, 60, 90]; a.set_yticks(np.sin(np.radians(t)), [f"{x}°" for x in t]); a.set_xticks(range(0, 361, 60), [f"{x}°" for x in range(0, 361, 60)])
        a.set_xlabel("Right ascension"); a.set_ylabel("Declination (equal-area)"); a.set_title(ti, loc="left", fontsize=10); fig.savefig(os.path.join(PUB, f + ".png")); plt.close(fig)

    F = pd.crosstab(r["final_label"], r["cls"])[list(CLS)]; F = F.loc[F.sum(axis=1).sort_values().index]; fig, ax = plt.subplots(1, 4, figsize=(13, 5), sharey=True)
    for a, c in zip(ax, CLS):
        a.barh(F.index, F[c], color=BLUE, height=.7); a.set_title(f"{c} ({F[c].sum():,})", loc="left", fontsize=10); a.set_xlim(0, F[c].max() * 1.2)
        for i, v in enumerate(F[c]): a.text(v, i, f" {v}", va="center", fontsize=9)
        a.tick_params(length=0); a.set_xticks([])
    fig.suptitle("Final label of every signal, by class (stage A left out)", x=.02, ha="left"); fig.tight_layout(); fig.savefig(os.path.join(PUB, "F5_final_labels.png")); plt.close(fig)


if __name__ == "__main__":
    {"gather": gather, "make": make}[sys.argv[1]]()
