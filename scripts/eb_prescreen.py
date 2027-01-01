"""Paper 2 step (c): pre-screen sheets for the later hand review (docs/design_eb_paper2_background_2026-12-31.md).
Sorts signals, decides nothing. Reads finished records, the saved cross-check and kept light curves; writes only
private/eb_search/prescreen/ and counts in results/eb_paper2_background_2026-12-31/.

    python scripts/eb_prescreen.py paths            find the kept light curves (SSD)
    python scripts/eb_prescreen.py extract I N      copy the light curves' points to the Mac, share I of N (SSD)
    python scripts/eb_prescreen.py neighbours       TIC stars bright enough to cause the 449 unchecked signals
    python scripts/eb_prescreen.py table            groups and order
    python scripts/eb_prescreen.py sheets I N       one sheet per signal, share I of N
"""
import os, sys, json, glob, time, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eb_crosscheck as C

PRIV = os.path.join(C.PRIV, "prescreen")
PUB = os.path.join(C.ROOT, "results/eb_paper2_background_2026-12-31")
LC = os.path.join(PRIV, "lc")
VAR, HOST, NOM = C.OUTCOMES[6], C.OUTCOMES[2], C.OUTCOMES[8]
GROUPS = ("period agrees", "period disagrees", "no catalogue period")
HARM = ((1, "same"), (.5, "ours = 1/2"), (2, "ours = 2x"), (1 / 3, "ours = 1/3"), (3, "ours = 3x"))


def outcomes():
    return pd.read_csv(os.path.join(C.OUT, "outcomes.csv"))


def review():
    o = outcomes()
    return o[o["outcome"].isin([VAR, HOST])].reset_index(drop=True)


def record(stage, tic):
    return json.load(open(os.path.join(C.PRIV, stage, "stars", f"{tic}.json")))


def ratio(P, Pc):
    """Which of the five allowed ratios agrees (the 0.5 % rule itself is C.pmatch)."""
    if not C.pmatch(P, Pc):
        return ""
    return min(HARM, key=lambda h: abs(P / (h[0] * float(Pc)) - 1))[1]


def group(P, periods):
    ok = [p for p in periods if p is not None and np.isfinite(p) and p > 0]
    return GROUPS[0] if any(C.pmatch(P, p) for p in ok) else GROUPS[1] if ok else GROUPS[2]


def listed():
    d = sorted(glob.glob(os.path.join(C.OUT, "tables_*")))[-1]
    out = []
    for k in ("toi", "ctoi"):
        x = pd.read_csv(os.path.join(d, k + ".csv"), low_memory=False)
        out.append(pd.DataFrame(dict(tic=pd.to_numeric(x["TIC ID"], errors="coerce"), name=k.upper() + " " + x[k.upper()].astype(str),
                                     P=pd.to_numeric(x["Period (days)"], errors="coerce"))))
    return pd.concat(out)


# ------------------------------------------------------------------------------------------------ light curves
def paths():
    import eb_run as R
    import sibling_search as S
    s, out = review(), {}
    rows = {st: {int(r["tic"]): r for r in R.rows(st)} for st in s["stage"].unique() if st != "A"}
    for st, tic in sorted(set(zip(s["stage"], s["tic"]))):
        if st == "A":
            f = S.star_files(int(tic), R.roots())[:6]
        else:
            f = [(int(x.split("-")[1][1:]), R.find_existing(x)) for x in str(rows[st][tic]["lc_files"]).split()]
        out[f"{st}_{tic}"] = [[int(a), b] for a, b in f if b]
    os.makedirs(LC, exist_ok=True)
    json.dump(out, open(os.path.join(PRIV, "paths.json"), "w"))
    print(len(out), "stars,", sum(map(len, out.values())), "files;", sum(not v for v in out.values()), "stars with none")


def extract(i, n):
    import sibling_search as S
    done = bad = 0
    for key, files in sorted(json.load(open(os.path.join(PRIV, "paths.json"))).items())[i::n]:
        f = os.path.join(LC, key + ".npz")
        if os.path.exists(f):
            continue
        try:
            raw = S.load([tuple(x) for x in files])           # the search's own reader
            np.savez_compressed(f + ".part.npz", sec=np.concatenate([np.full(r["t"].size, r["sector"]) for r in raw]),
                                **{k: np.concatenate([r[k] for r in raw]) for k in ("t", "f", "e")})
            os.replace(f + ".part.npz", f); done += 1
        except Exception as e:
            bad += 1; print("not read:", type(e).__name__, str(e)[:100], flush=True)
    print(f"share {i}: {done} stars copied, {bad} not read", flush=True)


# ------------------------------------------------------------------------------------------------ neighbours
def capable(dtmag, depth):
    """Could the star's light, if it vanished completely, make this depth in the target's light?"""
    return 10 ** (-0.4 * dtmag) >= depth


def tic_cone(ra, dec, tries=5):
    """TIC stars within 60″. An empty or unfinished answer is asked again: the target itself must be there."""
    q = json.dumps(dict(service="Mast.Catalogs.Tic.Cone", format="json", params=dict(ra=float(ra), dec=float(dec), radius=60 / 3600)))
    for k in range(tries):
        try:
            with urllib.request.urlopen("https://mast.stsci.edu/api/v0/invoke?request=" + urllib.parse.quote(q), timeout=40) as r:
                j = json.load(r)
            if j["status"] == "COMPLETE" and j["data"]:
                return pd.DataFrame(j["data"])[["ID", "Tmag", "ra", "dec"]]
        except (OSError, ValueError):
            pass
        time.sleep(5)
    raise RuntimeError("TIC look-up failed")


def neighbours():
    o = outcomes()
    s = o[(o["outcome"] == NOM) & (o["before"] == "new, source not checked")].reset_index(drop=True)
    st = s.drop_duplicates("tic")
    with ThreadPoolExecutor(4) as ex:                         # MAST's own TIC 8.2 (VizieR's copy took 15 s per star today)
        near = dict(zip(st["tic"], ex.map(tic_cone, st["ra"], st["dec"])))
    L, N = [], []
    for r in s.itertuples():
        c = record(r.stage, r.tic)["search"]["detections"][r.k]["cls"]
        d = near[r.tic]; tic, mag = (pd.to_numeric(d[x], errors="coerce") for x in ("ID", "Tmag"))
        me = mag[tic == r.tic]
        m0 = float(me.iloc[0]) if len(me) and np.isfinite(me.iloc[0]) else np.nan
        k = 0
        for t, m, a, b in zip(tic, mag, d["ra"], d["dec"]):
            if t != r.tic and np.isfinite(m) and np.isfinite(m0) and capable(m - m0, c["depth1"]):
                k += 1
                L.append(dict(stage=r.stage, tic=r.tic, k=r.k, depth=c["depth1"], tmag=m0, near_tic=int(t), near_tmag=m,
                              sep_arcsec=round(float(C.sep(r.ra, r.dec, float(a), float(b))), 2)))
        N.append(dict(stage=r.stage, tic=r.tic, k=r.k, n_tic_60arcsec=len(d) - len(me), target_in_tic=bool(len(me)), n_bright_enough=k))
    os.makedirs(PRIV, exist_ok=True)
    pd.DataFrame(L).to_csv(os.path.join(PRIV, "neighbours.csv"), index=False)
    N = pd.DataFrame(N); N.to_csv(os.path.join(PRIV, "neighbour_counts.csv"), index=False)
    print(len(N), "signals;", int((N.n_bright_enough > 0).sum()), "with at least one;", int((~N.target_in_tic).sum()), "targets not found in the TIC")


# ------------------------------------------------------------------------------------------------ groups
def table():
    s, T, rows = review(), listed(), []
    for r in s.itertuples():
        d = record(r.stage, r.tic)["search"]["detections"][r.k]; c = d["cls"]
        on = [m for m in json.loads(r.matches) if m["sep"] <= C.ON]
        if r.outcome == HOST:
            t = T[T["tic"] == r.tic]
            ent = list(zip(t["name"], t["P"])) + [(m["cat"] + " " + m["type"], m["P"]) for m in on if m["kind"] == "planet"]
        else:
            ent = [(m["cat"] + " " + m["type"], m["P"]) for m in on]
        txt = "; ".join(f"{a} P={b:.5g} d{' [' + ratio(r.P, b) + ']' if C.pmatch(r.P, b) else ''}" if b == b and b else f"{a} no period" for a, b in ent)
        rows.append(dict(part="planet host" if r.outcome == HOST else "known variable", group=group(r.P, [b for _, b in ent]),
                         stage=r.stage, tic=r.tic, k=r.k, cls=r.cls, P=r.P, snr=d["snr"], depth=c["depth1"], t0=c["t0"],
                         catalogue=txt, first_label=r.before,
                         has_lc=os.path.exists(os.path.join(LC, f"{r.stage}_{r.tic}.npz"))))
    x = pd.DataFrame(rows); x["g"] = x["group"].map(GROUPS.index)
    x = x.sort_values(["part", "g", "snr"], ascending=[False, True, False], kind="stable").drop(columns="g").reset_index(drop=True)
    x.insert(0, "n", x.index + 1)
    x["sheet"] = [f"{r.part.replace(' ', '_')}__{r.group.replace(' ', '_')}/{r.n:04d}_{r.tic}_{r.k}.png" for r in x.itertuples()]
    x["julien"] = np.where(x["part"] == "planet host", "manual review", "")
    assert len(x) == len(s)
    x.to_csv(os.path.join(PRIV, "review_list.csv"), index=False)
    os.makedirs(PUB, exist_ok=True)
    t = pd.crosstab([x["part"], x["group"]], x["cls"], margins=True); t.to_csv(os.path.join(PUB, "T5_prescreen_groups.csv"))
    print(t); print("without a light curve:", int((~x["has_lc"]).sum()))
    for g, d in x.groupby(x["sheet"].str.split("/").str[0]):
        os.makedirs(os.path.join(PRIV, "sheets", g), exist_ok=True)
        h = "".join(f"<h3>{r.n}. TIC {r.tic} signal {r.k}</h3><img loading=lazy src='{os.path.basename(r.sheet)}' width=1100>" for r in d.itertuples())
        open(os.path.join(PRIV, "sheets", g, "index.html"), "w").write(f"<meta charset=utf-8><body style='font-family:sans-serif'><h2>{g.replace('_', ' ')}: {len(d)} signals, strongest first</h2>{h}")


# ------------------------------------------------------------------------------------------------ sheets
def binned(ph, f, n=400):
    i = np.clip(((ph + .5) * n).astype(int), 0, n - 1)
    return np.array([np.median(f[i == j]) if (i == j).sum() >= 5 else np.nan for j in range(n)])


def sheets(i, n):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import eb_search as E
    x = pd.read_csv(os.path.join(PRIV, "review_list.csv"), keep_default_na=False); done = 0
    for r in list(x.itertuples())[i::n]:
        out = os.path.join(PRIV, "sheets", r.sheet)
        if os.path.exists(out) or str(r.has_lc) != "True":
            continue
        z = np.load(os.path.join(LC, f"{r.stage}_{r.tic}.npz")); det = record(r.stage, r.tic)["search"]["detections"][r.k]
        raw = [dict(sector=int(s), **{k: z[k][z["sec"] == s] for k in ("t", "f", "e")}) for s in np.unique(z["sec"])]
        flat = E.prepare(raw, E.mask_of(det), keep_masked=True)
        fig, ax = plt.subplots(2, 3, figsize=(13, 6.6), sharey="row")
        for row, (src, lab) in enumerate(((raw, "as measured (each sector ÷ its median)"), (flat, "slow changes removed, eclipses kept"))):
            if not src:
                continue
            t, f = (np.concatenate([s[k] for s in src]) for k in ("t", "f"))
            for a, (m, nm) in zip(ax[row], ((.5, "P/2"), (1, "P"), (2, "2P"))):
                P = r.P * m; ph = ((t - r.t0) / P + .25) % 1 - .25; q = np.linspace(0, len(t) - 1, min(len(t), 6000)).astype(int)
                a.plot(ph[q], f[q], ".", ms=1.2, color="#b8b7b0", rasterized=True)
                c = (np.arange(400) + .5) / 400 - .25; b = binned((ph - .25), f)
                a.plot(c, b, "-", lw=1.2, color="#257de0")
                a.set_xlim(-.25, .75); a.set_title(f"folded at {nm} = {P:.5g} d", fontsize=10); a.grid(alpha=.2)
            lo, hi = np.nanpercentile(f, [.2, 99.8]); pad = .1 * (hi - lo) + 1e-6
            ax[row][0].set_ylim(min(lo, 1 - 1.15 * r.depth) - pad, hi + pad); ax[row][0].set_ylabel(lab, fontsize=8)
        for a in ax[1]:
            a.set_xlabel("phase")
        cat = r.catalogue if len(r.catalogue) < 330 else r.catalogue[:330] + " …"
        fig.suptitle(f"{r.n}. TIC {r.tic} signal {r.k} · {r.part}, {r.group} · {r.cls} · P = {r.P:.6g} d · depth {100 * r.depth:.3g} % · S/N {r.snr:.0f}"
                     f" · {len(raw)} sectors\n" + "\n".join(cat[j:j + 165] for j in range(0, len(cat), 165)), fontsize=9, x=.01, ha="left")
        fig.tight_layout(rect=(0, 0, 1, .97)); fig.savefig(out + ".part", dpi=85, format="png"); os.replace(out + ".part", out); plt.close(fig); done += 1
    print(f"share {i}: {done} sheets", flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    {"paths": paths, "extract": extract, "neighbours": neighbours, "table": table, "sheets": sheets}[a[0]](*map(int, a[1:]))
