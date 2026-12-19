"""Period-drift diagnostic (2026-12-19; Julien: "diagnostic only, from stored records, never open data/blind_v3*").
Nothing is re-run. Question: how often did a refit's period differ from the catalogue period by enough that the
transits slide across the fitted data span (fold smeared), and which verdicts sit on those fits?

    For each sector the fit used (its start and its end), the true transit nearest that time (catalogue epoch and
    period) is compared with the fit's nearest predicted transit: offset δ, wrapped to ±P/2. A whole-cycle alias
    across a data gap gives δ ≈ 0 and is NOT counted as smear.
    smear = circular spread of δ over the fit's data / T14:  smeared > 1, partly 0.5–1, fine ≤ 0.5.
    offset = circular mean of δ / T14 (> 1: the fit sits on a different event than the catalogue transit).
    "catalogue too uncertain": the catalogue's propagated epoch error at some used sector > T14/3.
    Sector times are approximate (start BTJD ≈ 1325.3 + 27.3 (s − 1), 27.3 d long); a few days' error changes δ by
    only ΔP × (days / P).

Sources (stored records only):
  dev (448 stars; dev_set.py lists: dev_v2, fp_sample_v1, dev_v3, blind_v2 — not blind_v3):
      v3 16-sector fit P, sectors, SNR   results/allsectors_dev_rerun_2026-12-01/detect.csv
      v2 2-sector fit P                  results/allsectors_download_2026-11-30/pixel_inputs.csv
      sectors available (v2 = the first n_sectors, 1 or 2, from the v2 dev results; MAST order is ascending)
      v3 class                           results/allsectors_dev_rerun_2026-12-06/verdicts.csv (final baseline)
  v3 hunt (lists A, B, C): private/v3_hunt_*/raw/stars/*.json — the 16-sector fit's period is NOT stored, only its
      SNR (exactly 0 = the fit's model has no transit); the v2 2-sector fit period and v2's sectors (first 2 in MAST
      order) are stored.
  frozen v2 hunt (paper 1): results/hunt_v2_2026-11-25.csv (v2 period and n_sectors; v2's sectors = the first
      n_sectors in the v3 hunt record's MAST order for the same TOI).
  Catalogue: data/toi_2026-12-08.csv (period, period error, duration). Dev stars without a TOI row use the
      dev_set period and the v2 fit's T14.
Writes counts only to results/period_drift_diagnostic_2026-12-19.md; per-target table to private/period_drift/.
"""
import glob, json, os, sys
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT); sys.path.insert(0, ROOT)
SECTOR_D = 27.4
OUT_MD = "results/period_drift_diagnostic_2026-12-19.md"
OUT_PRIV = "private/period_drift"

toi = pd.read_csv("data/toi_2026-12-08.csv", comment="#")
toi = toi.rename(columns={"Period (days)": "Pcat", "Period (days) err": "Pcat_err", "Duration (hours)": "dur_h",
                          "TIC ID": "tic", "Epoch (BJD)": "E", "Epoch (BJD) err": "E_err"})
toi["E"] = toi.E - 2457000.0          # BJD → BTJD (the light curves' time)
toi = toi[["TOI", "tic", "Pcat", "Pcat_err", "dur_h", "E", "E_err"]]


def secs(x):
    return [int(v) for v in str(x).replace(",", " ").replace("[", " ").replace("]", " ").split() if v.strip().isdigit()]


def span_d(sl):
    return (max(sl) - min(sl) + 1) * SECTOR_D if sl else np.nan


def sector_times(sl):
    t = []
    for x in sl:
        a = 1325.3 + 27.3 * (x - 1); t += [a + 0.5, a + 26.8]
    return np.array(t)


def smear(t0f, Pf, t0c, Pc, sl, T14, t0c_err=np.nan, Pc_err=np.nan):
    """→ (smear, offset, catalogue_bad) in transit durations; NaN if missing inputs."""
    if not (np.isfinite(t0f) and np.isfinite(Pf) and np.isfinite(t0c) and np.isfinite(Pc) and sl and T14 > 0):
        return np.nan, np.nan, False
    t = sector_times(sl)
    n = np.round((t - t0c) / Pc)
    Ttrue = t0c + n * Pc
    m = np.round((Ttrue - t0f) / Pf)
    ph = 2 * np.pi * ((Ttrue - (t0f + m * Pf)) / Pf)
    ang = np.sort(np.mod(ph, 2 * np.pi))
    gaps = np.diff(np.r_[ang, ang[0] + 2 * np.pi])
    spread = (2 * np.pi - gaps.max()) / (2 * np.pi) * Pf
    off = abs(np.angle(np.mean(np.exp(1j * ph)))) / (2 * np.pi) * Pf
    cerr = np.sqrt(np.nan_to_num(t0c_err) ** 2 + (np.abs(n) * np.nan_to_num(Pc_err)) ** 2).max()
    r = Pf / Pc
    if min(abs(r - k) for k in (2, 3, 4)) < 0.01 * r or min(abs(1 / r - k) for k in (2, 3, 4)) < 0.01 / r:
        return -1.0, off / T14, False                     # fit at 2×, 3×, 4× or ½, ⅓, ¼ of the catalogue period
    return spread / T14, off / T14, bool(cerr > T14 / 3)


def grade(s, bad):
    if not np.isfinite(s): return "no fit / no data"
    if s == -1.0: return "other period (×k or ÷k)"
    if bad and s > 0.5: return "catalogue too uncertain"
    return "smeared (>1)" if s > 1 else ("partly (0.5–1)" if s > 0.5 else "fine (≤0.5)")


GRADES = ["fine (≤0.5)", "partly (0.5–1)", "smeared (>1)", "other period (×k or ÷k)", "catalogue too uncertain",
          "no fit / no data"]


def cat_row(tic, P):
    c = toi[toi.tic == tic]
    if c.empty: return None
    c = c.iloc[(c.Pcat - P).abs().argsort()[:1]]
    r = c.iloc[0]
    return r if abs(r.Pcat / P - 1) < 0.01 else None


rows = []
# ---------------- dev ----------------
import dev_set
hint = {s: (P, k) for s, P, k, *_ in dev_set.targets() + dev_set.dev3_targets() + dev_set.blind_targets()}
det = pd.read_csv("results/allsectors_dev_rerun_2026-12-01/detect.csv").drop_duplicates("star", keep="last")
pix = pd.read_csv("results/allsectors_download_2026-11-30/pixel_inputs.csv").drop_duplicates("star", keep="last")
cen = pd.read_csv("results/allsectors_download_2026-11-30/sector_census.csv").drop_duplicates("star", keep="last")
ver = pd.read_csv("results/allsectors_dev_rerun_2026-12-06/verdicts.csv").drop_duplicates("star", keep="last")
nsec2 = {}                                  # sectors frozen v2 actually fitted (1 or 2), from the v2 dev results
for f in ("results/devfull93_multistart_2026-11-25.csv", "results/devfull200_multistart_2026-11-25.csv",
          "results/blind_v2_results_2026-11-25.csv"):
    for _, x in pd.read_csv(f).iterrows():
        if x.n_sectors == x.n_sectors: nsec2[x.star] = int(x.n_sectors)
d = det.merge(pix[["star", "t0", "P", "T14"]].rename(columns={"t0": "t0_2", "P": "P2", "T14": "T14_2"}), on="star", how="left") \
       .merge(cen[["star", "tic", "sectors"]], on="star", how="left") \
       .merge(ver[["star", "is_planet", "v2_verdict", "v3_class", "strong", "dens_status", "snr"]]
              .rename(columns={"snr": "snr_v"}), on="star", how="left")
for _, r in d.iterrows():
    Ph = hint.get(r.star, (np.nan, None))[0]
    c = cat_row(int(r.tic), Ph) if np.isfinite(Ph) and r.tic == r.tic else None
    if c is None:
        E = Pc = Ee = Pe = np.nan; T14 = r.T14_2
    else:
        E, Pc, Ee, Pe = c.E, c.Pcat, c.E_err, c.Pcat_err
        T14 = c.dur_h / 24 if c.dur_h == c.dur_h and c.dur_h > 0 else r.T14_2
    s16 = secs(r.sectors_used); s2 = sorted(secs(r.sectors))[:nsec2.get(r.star, 2)]
    ok16 = r.status == "ok" and np.isfinite(r.P)
    sm16, of16, b16 = smear(r.t0, r.P, E, Pc, s16, T14, Ee, Pe) if ok16 else (np.nan, np.nan, False)
    sm2, of2, b2 = smear(r.t0_2, r.P2, E, Pc, s2, T14, Ee, Pe)
    rows.append(dict(set="dev", star=r.star, kind=r.kind, is_planet=r.is_planet, has_cat=c is not None,
                     v3_class=r.v3_class, strong=r.strong, dens_status=r.dens_status, v2_verdict=r.v2_verdict,
                     snr16=r.snr if ok16 else np.nan, sm16=sm16, off16=of16, bad16=b16,
                     sm2=sm2, off2=of2, bad2=b2))
# ---------------- v3 hunt ----------------
hunt3 = {}
for L in "ABC":
    for f in sorted(glob.glob(f"private/v3_hunt_{L}/raw/stars/*.json")):
        j = json.load(open(f)); hunt3[(L, j["TOI"])] = j
for (L, T), j in hunt3.items():
    c = toi[toi.TOI == T]
    c = c.iloc[0] if not c.empty else None
    if c is None or not (c.dur_h > 0): continue
    T14 = c.dur_h / 24
    n2 = j.get("v2:n_sectors")
    s2 = secs(j.get("lc_sectors_mast_order"))[:int(n2) if isinstance(n2, (int, float)) and n2 == n2 else 2]
    f = lambda k: float(j[k]) if j.get(k) not in (None, "") and j.get(k) == j.get(k) else np.nan
    P2, t02 = f("v2:period"), f("v2:t0")
    sm2, of2, b2 = smear(t02, P2, c.E, c.Pcat, s2, T14, c.E_err, c.Pcat_err)
    sm216, _, b216 = smear(t02, P2, c.E, c.Pcat, secs(j.get("det_sector_list")), T14, c.E_err, c.Pcat_err)
    smp, _, bp = smear(t02, P2, c.E, c.Pcat, secs(j.get("pix_sectors")), T14, c.E_err, c.Pcat_err)
    snr = j.get("snr")
    rows.append(dict(set=f"v3 hunt {L}", star=j["star"], TOI=T, v3_class=j.get("v3_class"), strong=j.get("strong"),
                     dens_status=j.get("dens_status"), followup=j.get("followup"), v2_verdict=j.get("v2_verdict"),
                     snr16=float(snr) if isinstance(snr, (int, float)) else np.nan,
                     det_ok=isinstance(j.get("det_sectors"), (int, float)),
                     sm2=sm2, off2=of2, bad2=b2, sm2_16=sm216, bad2_16=b216, smpix=smp, badpix=bp,
                     pix_status=j.get("pix_status")))
# ---------------- frozen v2 hunt (paper 1) ----------------
h2 = pd.read_csv("results/hunt_v2_2026-11-25.csv")
mast = {T: secs(j.get("lc_sectors_mast_order")) for (L, T), j in hunt3.items() if L == "A"}
for _, r in h2.iterrows():
    c = toi[toi.TOI == r.TOI]
    if c.empty or not (c.iloc[0].dur_h > 0): continue
    c = c.iloc[0]; T14 = c.dur_h / 24
    n2 = int(r.n_sectors) if r.n_sectors == r.n_sectors else 2
    sm2, of2, b2 = smear(r.t0, r.period, c.E, c.Pcat, mast.get(r.TOI, [])[:n2], T14, c.E_err, c.Pcat_err)
    rows.append(dict(set="v2 hunt (paper 1)", star=r.star, TOI=r.TOI, v2_verdict=r.verdict,
                     v2_density=r["check: Density"], snr2=r.snr, sm2=sm2, off2=of2, bad2=b2))

R = pd.DataFrame(rows)
os.makedirs(OUT_PRIV, exist_ok=True)
R.to_csv(os.path.join(OUT_PRIV, "per_target_2026-12-19.csv"), index=False)


def tab(df, col, catcol, by=None):
    df = df.assign(g=[grade(s, bool(c) if c == c else False) for s, c in zip(df[col], df[catcol])])
    if by is None:
        cnt = df.g.value_counts()
        return "| " + " | ".join(GRADES) + " | total |\n|" + "---|" * (len(GRADES) + 1) + "\n| " + \
               " | ".join(str(int(cnt.get(g, 0))) for g in GRADES) + f" | {len(df)} |"
    ct = pd.crosstab(df[by].fillna("(none)"), df.g).reindex(columns=GRADES, fill_value=0)
    lines = [f"| {by} | " + " | ".join(GRADES) + " |", "|---|" + "---|" * len(GRADES)]
    for k, v in ct.iterrows():
        lines.append(f"| {k} | " + " | ".join(str(int(x)) for x in v) + " |")
    return "\n".join(lines)


def simple_class(x):
    x = str(x)
    for k in ("likely false positive", "needs follow-up", "planet candidate", "NOT_TESTABLE"):
        if x.startswith(k): return k
    return x


out = ["# Period-drift diagnostic — stored records only (2026-12-19)", "",
       "Diagnostic only: nothing re-run, no rule changed, data/blind_v3* not opened. Counts only; per-target table in "
       "private/period_drift/. Method and sources: scripts/period_drift_diagnostic.py header.", "",
       "smear = how far apart (in transit durations) the real transits land in the fit's fold, across the sectors the "
       "fit used. > 1: the real transits no longer line up in the fold (smeared). A period off by a whole cycle across "
       "a data gap lines up again and is not counted.", ""]
dev = R[R.set == "dev"].copy()
dev["cls"] = dev.v3_class.map(simple_class)
out += ["## Dev stars (448)", "", "### v3's 16-sector refit (the fit used for detection SNR, noise tier and density)", "",
        tab(dev, "sm16", "bad16"), "",
        f"16-sector fits with SNR exactly 0 (model has no transit): {int((dev.snr16 == 0).sum())}.", "",
        tab(dev, "sm16", "bad16", by="cls"), "",
        "By truth (is_planet):", "", tab(dev.assign(truth=dev.is_planet.map({True: 'planet', False: 'false positive'})),
                                         "sm16", "bad16", by="truth"), "",
        "16-sector smeared fits by truth and v3 class:", "",
        tab(dev[dev.sm16 > 1].assign(tc=lambda x: x.is_planet.map({True: "planet", False: "FP"}) + " / " + x.cls),
            "sm16", "bad16", by="tc"), "",
        "### v2's 2-sector refit, over its own 2 sectors (what frozen v2's checks see)", "",
        tab(dev, "sm2", "bad2"), "",
        "By dev group (blind planet / blind FP = the blind_v2 sample used in paper 1):", "",
        tab(dev, "sm2", "bad2", by="kind"), "",
        "blind_v2 only, by frozen v2 verdict:", "",
        tab(dev[dev.kind.astype(str).str.startswith("blind")].assign(
            gv=lambda x: x.kind.astype(str) + " / " + x.v2_verdict.astype(str).str.split(" \\(").str[0]),
            "sm2", "bad2", by="gv"), ""]
for L in "ABC":
    h = R[R.set == f"v3 hunt {L}"].copy()
    if h.empty: continue
    h["cls"] = h.v3_class.map(simple_class)
    z = h[h.snr16 == 0]
    out += [f"## v3 hunt list {L} ({len(h)} targets with a catalogue duration)", "",
            "The 16-sector fit's period is not stored for the hunt, so its smear cannot be measured; what is stored "
            "is its SNR. SNR exactly 0 means the 16-sector fit has no transit in its model (fully smeared or lost).", "",
            f"- 16-sector fits with SNR 0: **{len(z)}** of {int(h.det_ok.sum())} with a 16-sector fit "
            f"({len(h) - int(h.det_ok.sum())} fell back to the 2-sector fit).",
            f"- v3 class of those {len(z)}: " + ", ".join(f"{k} {v}" for k, v in z.cls.value_counts().items()) + ".",
            f"- of them, density FAIL: {int((z.dens_status == 'FAIL').sum())}; likely false positive with density as "
            f"the only strong failure: {int(((z.cls == 'likely false positive') & (z.strong.astype(str).str.strip() == 'density FAIL')).sum())}; "
            f"needs follow-up because of 'SNR 0.0 <' threshold: {int(z.followup.astype(str).str.contains('SNR 0.0 <').sum())}.",
            f"- all hunt targets, v3 class: " + ", ".join(f"{k} {v}" for k, v in h.cls.value_counts().items()) + ".", "",
            "v2's 2-sector refit, over its own 2 sectors:", "", tab(h, "sm2", "bad2"), "",
            "v2's 2-sector refit period carried over the 16-sector span (v3 uses it to pick sectors):", "",
            tab(h, "sm2_16", "bad2_16"), "",
            "v2's 2-sector ephemeris over the pixel-check sectors (v3's pixel check uses it to find the transits), by "
            "pixel status:", "", tab(h, "smpix", "badpix", by="pix_status"), ""]
h2r = R[R.set == "v2 hunt (paper 1)"].copy()
h2r["v2v"] = h2r.v2_verdict.astype(str).str.split(" \\(").str[0]
out += [f"## Frozen v2 hunt — paper 1 ({len(h2r)} targets with a catalogue duration)", "",
        "v2's own fit over its own 2 sectors (sectors from the v3 hunt record of the same TOI):", "",
        tab(h2r, "sm2", "bad2"), "", tab(h2r, "sm2", "bad2", by="v2v"), "",
        f"v2 fits with SNR exactly 0: {int((h2r.snr2 == 0).sum())}.", ""]
open(OUT_MD, "w").write("\n".join(out) + "\n")
print("\n".join(out))
