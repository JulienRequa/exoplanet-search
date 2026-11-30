"""Full v3 dev rerun: (e) three-way verdict and (f) labels + new-EB list on every dev star. NOT RUN YET —
needs Julien's OK; refuses to start without --approved. Dev data only (incl. blind_v2, D1); blind_v3 never touched.

    python scripts/v3_dev_rerun.py PREPDIR [--date YYYY-MM-DD] --approved
        → results/v3_dev_verdict_<date>/  (verdicts.csv, SUMMARY.md, eb_list.csv)
          data/v3_eb_xmatch_<date>/       (dated catalogue snapshots, one JSON per star queried)

Inputs per star (all frozen v3 check results already on disk; nothing is re-tuned):
  (b) version 2  results/v3_dev_secondary2_2026-11-28/checks.csv   (adopted)
  (a) version 3  results/v3_dev_oddeven3_2026-11-28/checks.csv     (adopted)
  (c) version 2  results/v3_dev_pixel_2026-11-29/pixel_v3.csv      (status_v2)
  (d)            results/gaia_v3_dev_2026-11-28_g2v2/checks.csv    (RUWE, Gaia orbits, radius, density, size)
  v2 stored      SNR, b upper limit, grazing / centroid / neighbour-depth statuses, ExoFOP comments
  light curves   PREPDIR (scripts/v3_dev_prep.py --raw): noise tier (beta_2h, docs/v3_rules.md R2) and
                 the label 4–5 measures (scripts/v3_verdict.lc_measures)
  catalogues     scripts/v3_eb_xmatch.py (VizieR VSX, Gaia DR3 EBs, TESS EB cat.; TIC), only for stars that
                 are not planet candidates (labels need them); saved snapshots are reused on restart.
Rules scored: sims/verdict_v3_rules.md, (e) dev rules 4–6 and (f) dev rule 5. Names printed: only the 13
known planets.
"""
import os, sys, re, argparse, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, "."); sys.path.insert(0, "scripts"); sys.path.insert(0, "sims")
import numpy as np
import pandas as pd

IN = dict(sec="results/v3_dev_secondary2_2026-11-28/checks.csv", oe="results/v3_dev_oddeven3_2026-11-28/checks.csv",
          pix="results/v3_dev_pixel_2026-11-29/pixel_v3.csv", gaia="results/gaia_v3_dev_2026-11-28_g2v2/checks.csv")
PLANETS = {"known planet", "dev planet", "dev3 planet", "blind planet"}
V2_FP = "LIKELY FALSE POSITIVE"   # v2's only false-positive verdict (pipeline.vet_star: any FAIL). Its candidate verdicts:
                                  # "PLANET CANDIDATE", "PLANET CANDIDATE (some checks weak or not run)", "CANDIDATE WITH WARNINGS"
V2MAP = {"PASS": "PASS", "WEAK": "WEAK", "FAIL": "FAIL", "N/A": "CANNOT_RUN"}
# ExoFOP comment words → (f) label, checked in this order (word match, case-insensitive)
COMMENT_LABELS = [(r"\bNEB\b|nearby EB|nearby eclipsing", "neighbour EB"), (r"\bBEB\b|blend", "blended EB"),
                  (r"\bSB2\b|\bSB1\b|\bEB\b|eclipsing binary", "EB on target"),
                  (r"systematic", "systematic"), (r"variab", "variability")]


def comment_label(c):
    for pat, lab in COMMENT_LABELS:
        if re.search(pat, str(c), flags=re.I):
            return lab
    return None


def sigma_from(detail):
    m = re.search(r"\(([\d.]+)σ\)", str(detail))
    return float(m.group(1)) if m else np.nan


def rp_from(detail):
    m = re.search(r"Rp [=≥] ([\d.]+) R_Jup", str(detail))
    return float(m.group(1)) if m else np.nan


def tables():
    from v3_dev_checks import stored
    v2 = stored().drop_duplicates(["kind", "star"])
    t = {k: pd.read_csv(f, keep_default_na=False, na_values=[""]).drop_duplicates(["kind", "star"]) for k, f in IN.items()}
    return v2, t


def _get(df, kind, star):
    r = df[(df.kind == kind) & (df.star == star)]
    return r.iloc[0].to_dict() if len(r) else {}


def assemble(v2row, sec, oe, pix, gaia, z=None):
    """One star's input dict for v3_verdict (STAR_KEYS) from its result rows and prepared light curve z."""
    from v3_verdict import _num
    m = re.match(r"TIC (\d+)", str(pix.get("match", "")))
    s = dict(sec_status=sec.get("v3"), sec_z=sec.get("z"), sec_depth_ppm=sec.get("depth_ppm"),
             sec_sigma_ppm=sec.get("sigma_ppm"), sec_limit_ppm=sec.get("limit_ppm"),
             oe_status=oe.get("v3"), oe_z=oe.get("z"), oe_D=oe.get("D"), oe_sigma=oe.get("sigma"),
             oe_var_flag=str(oe.get("var_flag")) == "True",
             pix_status=pix.get("status_v2"), pix_match_tic=int(m.group(1)) if m else None,
             ruwe_status=gaia.get("G1 RUWE"), g2_status=gaia.get("G2 binary"),
             g2_label=gaia.get("G2 label") if isinstance(gaia.get("G2 label"), str) else None,
             g3_status=gaia.get("G3 radius"), dens_status=gaia.get("v3 density"),
             dens_sigma=sigma_from(gaia.get("v3 density detail")), stellar_source=gaia.get("stellar_source"),
             size_status=gaia.get("v3 size"), rp_jup=rp_from(gaia.get("v3 size detail")),
             b_upper=v2row.get("b_upper"), snr=v2row.get("snr"), P=v2row.get("period"),
             grazing=V2MAP.get(v2row.get("check: Grazing")), centroid=V2MAP.get(v2row.get("check: Centroid")),
             neighbor=V2MAP.get(v2row.get("check: Neighbor depth")),
             v2_sec=V2MAP.get(v2row.get("check: Secondary eclipse")), v2_oe=V2MAP.get(v2row.get("check: Odd/even depths")),
             tier=None, cat_rows=[])
    if z is not None:
        import pipeline as pl
        from v3_lc_checks import t14_of
        from two_tier_threshold_sim import beta2h, tier_of
        from v3_verdict import lc_measures
        p = z["popt"]
        T14 = t14_of(p)
        depth = float(1 - pl.transit_model(np.array([p[0]]), *p)[0])
        try:
            beta, M = beta2h(z["t"], z["f"], p[0], p[1], T14)
        except (IndexError, ValueError):           # no out-of-transit data left: beta not measurable → tier 3 (A1)
            beta, M = np.nan, 0
        s.update(P=float(p[1]), k=float(p[2]), depth=depth, teff=float(z["teff"]), R_star=float(z["rad"]),
                 beta_2h=beta, n_bins=M, tier=tier_of(beta, M))
        s.update(lc_measures(z["t"], z["f"], z["sector"], z["raw_t"], z["raw_f"], p[0], p[1], T14, depth))
    s["P"] = _num(s, "P")
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prep"); ap.add_argument("--date", default="2026-11-30")
    ap.add_argument("--approved", action="store_true")
    ap.add_argument("--version", type=int, default=3, help="(e) version (2: results of 2026-11-29)")
    a = ap.parse_args()
    if not a.approved:
        sys.exit("Refusing to run: the v3 dev rerun needs Julien's OK. Add --approved.")
    import v3_verdict as V
    from v3_eb_xmatch import rows_for
    out = f"results/v3_dev_verdict_{a.date}" + ("" if a.version == 2 else f"_e{a.version}")
    snap = f"data/v3_eb_xmatch_{a.date}"
    os.makedirs(out, exist_ok=True)
    v2, t = tables()
    known = set(v2[v2.kind == "known planet"].star)
    recs = []
    for _, r in v2.iterrows():
        v2row = r.to_dict()
        kind, star = v2row["kind"], v2row["star"]
        f = os.path.join(a.prep, star.replace(" ", "_") + ".npz")
        rec = dict(kind=kind, star=star, TOI=v2row.get("TOI"), is_planet=kind in PLANETS, v2_verdict=v2row.get("verdict"),
                   v2_testable=not (isinstance(v2row.get("error"), str) and v2row.get("error")))
        if not os.path.exists(f):
            rec.update(v3_class="NOT_TESTABLE", why="no prepared light curve (no fit / no 2-min data)")
            recs.append(rec); continue
        try:
            z = np.load(f, allow_pickle=False)
            s = assemble(v2row, *(_get(t[k], kind, star) for k in ("sec", "oe", "pix", "gaia")), z=z)
            cls, strong, fu = V.verdict(s, a.version)
            if cls != "planet candidate":
                s["cat_rows"], tg, errs = rows_for(star, s["depth"], snap)
                rec["xmatch_errors"] = "; ".join(errs)
            lab, why = V.fp_label(s, a.version)
            rec.update({k: s.get(k) for k in ("sec_status", "oe_status", "oe_z", "pix_status", "ruwe_status", "g2_status",
                                              "dens_status", "dens_sigma", "size_status", "rp_jup", "tier", "beta_2h",
                                              "snr", "ls_ratio", "single_sector", "single_event")})
            rec.update(v3_class=cls, strong="; ".join(strong), followup="; ".join(fu), flags="; ".join(V.flags_v3(s) if a.version == 3 else V.flags(s)),
                       label=lab, label_why=why,
                       eb_list=V.eb_list_status(lab, s["P"], s["cat_rows"]), comment_label=comment_label(v2row.get("Comments")),
                       **(V.measured(s) if lab else {}))
        except Exception as e:
            rec.update(v3_class="ERROR", why=f"{type(e).__name__}: {e}"[:200])
        recs.append(rec)
        print(star if star in known else f"({kind})", rec["v3_class"], rec.get("label") or "", flush=True)
    d = pd.DataFrame(recs)
    d.to_csv(os.path.join(out, "verdicts.csv"), index=False)
    d[d.eb_list.notna()].to_csv(os.path.join(out, "eb_list.csv"), index=False) if "eb_list" in d else None
    open(os.path.join(out, "SUMMARY.md"), "w").write(summary(d, a.version))
    print(open(os.path.join(out, "SUMMARY.md")).read())


def _rate(k, n):
    if n:
        p, zz = k / n, 1.96
        c, h = (p + zz ** 2 / (2 * n)) / (1 + zz ** 2 / n), zz * np.sqrt(p * (1 - p) / n + zz ** 2 / (4 * n * n)) / (1 + zz ** 2 / n)
        lo, hi = max(c - h, 0), min(c + h, 1)                                   # Wilson interval
    return f"{k}/{n} = {k / n:.1%} (95% {lo:.1%}–{hi:.1%})" if n else "0/0"


def summary(d, version=2):
    L = [f"# v3 dev rerun: three-way verdict (e) version {version} and labels (f)\n",
         "Rules: sims/verdict_v3_rules.md (committed before this run). Dev data only; blind_v3 untouched.\n"]
    ok = d[d.v3_class.isin(["planet candidate", "needs follow-up", "likely false positive"])]
    L.append(f"Stars: {len(d)}; scored {len(ok)}; not testable {int((d.v3_class == 'NOT_TESTABLE').sum())}; "
             f"errors {int((d.v3_class == 'ERROR').sum())}.\n")
    L.append("## Classes by kind\n```\n" + pd.crosstab(ok.kind, ok.v3_class).to_string() + "\n```\n")
    pl_, fp = ok[ok.is_planet], ok[~ok.is_planet]
    v2t = d[d.v2_testable & d.v3_class.isin(ok.v3_class.unique())]
    v2fp = v2t[~v2t.is_planet]
    v2_catch = (v2fp.v2_verdict == V2_FP).mean() if len(v2fp) else np.nan        # v2 FP = any FAIL
    n4 = int((pl_.v3_class == "likely false positive").sum())
    r4 = n4 / len(pl_) <= 0.03 if len(pl_) else False
    n5 = int((fp.v3_class == "likely false positive").sum())
    bar5 = 0.478 if version == 3 else v2_catch - 0.05          # version 3: fixed bar 47.8% (Julien, 2026-11-30)
    r5 = n5 / len(fp) >= bar5 if len(fp) else False
    n6 = int((ok.v3_class == "needs follow-up").sum())
    r6 = n6 / len(ok) <= 0.35 if len(ok) else False
    L.append("## (e) dev rules\n")
    L.append(f"4. Known planets → likely FP ≤ 3%: {_rate(n4, len(pl_))} → {'PASS' if r4 else 'FAIL'}")
    L.append(f"5. Dev FPs → likely FP ≥ v2 catch rate − 5 pp (v2 {v2_catch:.1%} → bar {bar5:.1%}): "
             f"{_rate(n5, len(fp))} → {'PASS' if r5 else 'FAIL'}")
    L.append(f"6. Needs follow-up ≤ 35% of all dev stars: {_rate(n6, len(ok))} → {'PASS' if r6 else 'FAIL'}")
    L.append(f"(reported) planets → planet candidate: {_rate(int((pl_.v3_class == 'planet candidate').sum()), len(pl_))}")
    if version == 3:
        v2pl = int((v2t.is_planet & (v2t.v2_verdict == V2_FP)).sum()); v2fc = int((~v2t.is_planet & (v2t.v2_verdict != V2_FP)).sum())
        n7a = int((pl_.v3_class == "likely false positive").sum()); n7b = int((fp.v3_class == "planet candidate").sum())
        r7 = n7a < v2pl and n7b < v2fc
        L.append(f"7. Upgrade over v2 (same stars): planets called likely FP {n7a} vs v2 {v2pl}, AND FPs passed as planet "
                 f"candidate {n7b} vs v2 {v2fc} — both fewer → {'PASS' if r7 else 'FAIL'}")
        L.append(f"(e) version 3 dev rules 4–7: {'PASS' if r4 and r5 and r6 and r7 else 'FAIL'}")
    L.append("")
    lost = pl_[(pl_.v3_class == "likely false positive") & (pl_.v2_verdict != V2_FP)]
    L.append(f"Planets v2 passed but v3 calls likely FP: {len(lost)}" +
             (" — known planets: " + ", ".join(lost[lost.kind == "known planet"].star) if (lost.kind == "known planet").any() else "") + "\n")
    lab = ok[ok.label.notna()] if "label" in ok else ok.iloc[:0]
    L.append("## (f) labels\n```\n" + (pd.crosstab(lab.kind, lab.label).to_string() if len(lab) else "none") + "\n```\n")
    c = lab[(~lab.is_planet) & lab.comment_label.notna()]
    k = int((c.label == c.comment_label).sum())
    nolab = fp[fp.comment_label.notna() & fp.label.isna()]
    L.append(f"(f) dev rule 5: label matches the ExoFOP comment type ≥ 60% (labelled dev FPs with a typed comment): "
             f"{_rate(k, len(c))} → {'PASS' if len(c) and k / len(c) >= 0.6 else 'FAIL'}; "
             f"typed-comment FPs left unlabelled (planet candidate): {len(nolab)}")
    if len(c):
        L.append("```\n" + pd.crosstab(c.comment_label, c.label).to_string() + "\n```")
    eb = d[d.get("eb_list").notna()] if "eb_list" in d else d.iloc[:0]
    L.append(f"\nNew-EB list (labels 1–3): known EB {int((eb.eb_list == 'known EB').sum())}, "
             f"possibly new EB {int((eb.eb_list == 'possibly new EB').sum())} (eb_list.csv).\n")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    main()
