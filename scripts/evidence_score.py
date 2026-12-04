"""Evidence score — design: docs/design_evidence_score.md. NOT ADOPTED: the baseline (e) version 3 verdict
(scripts/v3_verdict.py) is unchanged and is not modified by this module.

Replaces only the baseline rule "≥ 2 flags → needs follow-up". Likely false positive (any strong failure) and the
other follow-up reasons (tier/SNR, secondary or odd/even could not run, Gaia brown-dwarf orbit) are kept exactly.

LESSON BUILT IN (Julien 2026-12-01, docs/design_evidence_score_notes.md Note 1): correlated flags must not
double-count. "Transit density too uncertain" and "pixel check could not run / WEAK" mostly mean one fact, a faint
signal. Here every item's likelihood ratio is measured *within an SNR bin*, so faintness is not counted at all by
the flags (and the SNR itself is handled once, by the baseline's tier/SNR rules). The training simulation shows the
pixel and density flags are nearly independent once SNR is fixed (P(both) ≈ P(pixel)·P(density) in every bin;
`python scripts/evidence_score.py correlations`), which is what allows summing their log likelihood ratios.

Works from one star's *record* (record_from_row): pixel status, density status, odd/even band, SNR, the flags the
simulation can't measure, the strong failures and the baseline's other follow-up reasons. Records are built from the
stored result strings ("strong", "followup", "flags", separated by "; "), so the same code reads the verdict
simulation CSV and the dev re-run verdicts.csv.

    python scripts/evidence_score.py correlations   → pixel × density flag table by SNR bin (training sim, look only)
    python scripts/evidence_score.py fit            → results/evidence_score_fit_2026-12-02.json (+ training report)
    python scripts/evidence_score.py fitB           → variant B (one SNR term added): results/evidence_score_fit_B_2026-12-02.json
Test steps (rules in docs/design_evidence_score.md §6, PROPOSED — not run until Julien approves them):
    compare_sim(csv) / compare_dev(csv)             → T1–T3 / D1–D2 counts and PASS/FAIL
"""
import os, sys, re, json, time
sys.path[:0] = [".", "scripts"]
import numpy as np
import pandas as pd

TRAIN = "results/verdict_v3_sim_2026-11-30.csv"          # seeds 180,000,000+; looked at 2026-12-01 (training only)
FIT = "results/evidence_score_fit_2026-12-02.json"            # variant A (design §3: flags only)
FIT_B = "results/evidence_score_fit_B_2026-12-02.json"        # variant B (flags + one SNR term; design §8)
SNR_EDGES = (25.0, 75.0, 250.0)                           # fixed before the fit (design §3)
BINS = ("<25", "25-75", "75-250", ">=250")
MIN_BIN = 30                                              # fewer stars in either group → no evidence from that bin
SMOOTH = 0.5
V2_LEVEL, Z_OE_STRONG = 3.0, 4.47                         # as scripts/v3_verdict.py
ITEMS = {"pixel": ("PASS", "WEAK", "CANNOT_RUN"),
         "density": ("PASS", "WEAK"),
         "oddeven": ("below 3σ", "3σ to 4.47σ")}
SIM_FLAG_PREFIXES = ("pixel check WEAK", "pixel check could not run", "transit density too uncertain", "odd/even ")
CLASSES = ("planet candidate", "needs follow-up", "likely false positive")


# ---------------------------------------------------------------------------------------------- records
def _split(x):
    if not isinstance(x, str) or not x.strip():
        return []
    return [p.strip() for p in x.split("; ") if p.strip()]


def snr_bin(snr):
    try:
        v = float(snr)
    except (TypeError, ValueError):
        return None
    if not np.isfinite(v):
        return None
    return BINS[int(np.searchsorted(SNR_EDGES, v, side="right"))]


def record_from_row(r):
    """One star → record. r: a row (dict / Series) with pix_status, dens_status, oe_status, snr and the stored
    'strong', 'followup', 'flags' strings of the baseline verdict (version 3)."""
    flags = _split(r.get("flags"))
    pix = r.get("pix_status") if r.get("pix_status") in ITEMS["pixel"] else None
    dens = r.get("dens_status") if r.get("dens_status") in ITEMS["density"] else None
    oe = None
    if r.get("oe_status") == "PASS":
        oe = "3σ to 4.47σ" if any(f.startswith("odd/even ") for f in flags) else "below 3σ"
    return dict(pixel=pix, density=dens, oddeven=oe, bin=snr_bin(r.get("snr")),
                unsim=[f for f in flags if not f.startswith(SIM_FLAG_PREFIXES)],
                strong=_split(r.get("strong")),
                base_fu=[x for x in _split(r.get("followup")) if not re.fullmatch(r"\d+ flags", x)],
                base_class=r.get("v3_class"))


def eligible(rec):
    """No strong failure and no other follow-up reason: the only stars the score can affect."""
    return not rec["strong"] and not rec["base_fu"]


# ---------------------------------------------------------------------------------------------- fit
def fit_table(records, is_planet, snr_term=False):
    """records: list of records (not likely FP); is_planet: matching bools. → {bin: {item: {state: ln LR}}}.
    snr_term (variant B, added 2026-12-02 after the training fit, see design §8): also tab[bin]["_snr"] =
    ln P(bin | planet) / P(bin | FP), so signal strength is counted exactly once."""
    tab = {}
    nb_pl = {b: sum(1 for r, p in zip(records, is_planet) if p and r["bin"] == b) for b in BINS}
    nb_fp = {b: sum(1 for r, p in zip(records, is_planet) if not p and r["bin"] == b) for b in BINS}
    for b in BINS:
        tab[b] = {}
        for item, states in ITEMS.items():
            pl = [r[item] for r, p in zip(records, is_planet) if p and r["bin"] == b and r[item] in states]
            fp = [r[item] for r, p in zip(records, is_planet) if not p and r["bin"] == b and r[item] in states]
            if len(pl) < MIN_BIN or len(fp) < MIN_BIN:
                tab[b][item] = {s: 0.0 for s in states}
                continue
            K = len(states)
            tab[b][item] = {s: float(np.log((pl.count(s) + SMOOTH) / (len(pl) + SMOOTH * K))
                                     - np.log((fp.count(s) + SMOOTH) / (len(fp) + SMOOTH * K))) for s in states}
        if snr_term:
            Npl, Nfp = sum(nb_pl.values()), sum(nb_fp.values())
            tab[b]["_snr"] = float(np.log((nb_pl[b] + SMOOTH) / (Npl + SMOOTH * len(BINS)))
                                   - np.log((nb_fp[b] + SMOOTH) / (Nfp + SMOOTH * len(BINS))))
    return tab


def score(rec, tab):
    """S = Σ ln LR over the simulated items present (unseen state or missing bin → 0)."""
    if rec["bin"] is None:
        return 0.0
    t = tab[rec["bin"]]
    return float(t.get("_snr", 0.0) + sum(t[it].get(rec[it], 0.0) for it in ITEMS if rec[it] is not None))


def decide(rec, tab, cut):
    """→ (class, S, why). Design §5."""
    if rec["strong"]:
        return "likely false positive", np.nan, "strong failure"
    S = score(rec, tab)
    if rec["base_fu"]:
        return "needs follow-up", S, "baseline follow-up reason"
    nu = len(rec["unsim"])
    if S < cut:
        return "needs follow-up", S, f"evidence score {S:.2f} < cut {cut:.2f}"
    if nu >= 2:
        return "needs follow-up", S, f"{nu} flags the simulation can't measure"
    if nu >= 1 and S < 0:
        return "needs follow-up", S, f"1 unmeasured flag and evidence score {S:.2f} < 0"
    return "planet candidate", S, ""


def choose_cut(records, is_planet, tab):
    """Most planets as candidate with FPs passed as candidate ≤ the baseline's count on the same stars; ties → higher
    (stricter) cut. Candidate cuts: the distinct S values of eligible stars (a cut equal to a star's S keeps it)."""
    base_fp = sum(1 for r, p in zip(records, is_planet) if not p and r["base_class"] == "planet candidate")
    el = [(r, p) for r, p in zip(records, is_planet) if eligible(r)]
    cuts = sorted({round(score(r, tab), 10) for r, _ in el}) + [np.inf]
    best = None
    for c in cuts:
        cls = [decide(r, tab, c)[0] for r, _ in el]
        n_pl = sum(1 for k, (_, p) in zip(cls, el) if p and k == "planet candidate")
        n_fp = sum(1 for k, (_, p) in zip(cls, el) if not p and k == "planet candidate")
        if n_fp <= base_fp and (best is None or n_pl >= best[1]):
            best = (c, n_pl, n_fp)
    return dict(cut=float(best[0]), train_planets_cand=best[1], train_fp_cand=best[2], baseline_fp_cand=base_fp)


def load_sim(path):
    d = pd.read_csv(path, low_memory=False)
    d = d[d.error.isna()] if "error" in d else d
    return d


# ---------------------------------------------------------------------------------------------- comparisons
def classes(records, tab, cut):
    return [decide(r, tab, cut)[0] for r in records]


def counts(cls, is_planet):
    cls, ip = np.asarray(cls), np.asarray(is_planet, bool)
    return dict(planets=int(ip.sum()), fps=int((~ip).sum()),
                planets_cand=int(((cls == "planet candidate") & ip).sum()),
                fps_cand=int(((cls == "planet candidate") & ~ip).sum()),
                planets_fp=int(((cls == "likely false positive") & ip).sum()))


def mcnemar_one_sided(new_ok, old_ok):
    """Exact one-sided McNemar: P(≥ b of the b + c discordant pairs favour the new method | p = 1/2)."""
    from scipy.stats import binomtest
    new_ok, old_ok = np.asarray(new_ok, bool), np.asarray(old_ok, bool)
    b, c = int((new_ok & ~old_ok).sum()), int((~new_ok & old_ok).sum())
    p = binomtest(b, b + c, 0.5, alternative="greater").pvalue if b + c else 1.0
    return b, c, float(p)


def compare(records, is_planet, tab, cut):
    """Score vs baseline on the same stars → dict of counts (rules are applied by the caller)."""
    new = np.asarray(classes(records, tab, cut))
    old = np.asarray([r["base_class"] for r in records])
    ip = np.asarray(is_planet, bool)
    b, c, p = mcnemar_one_sided((new == "planet candidate")[ip], (old == "planet candidate")[ip])
    return dict(score=counts(new, ip), baseline=counts(old, ip), mcnemar_b=b, mcnemar_c=c, mcnemar_p=p)


def sim_rules(cmp):
    s, o = cmp["score"], cmp["baseline"]
    return {"T1 planets as candidate: score > baseline, McNemar one-sided p < 0.05":
                (s["planets_cand"] > o["planets_cand"] and cmp["mcnemar_p"] < 0.05),
            "T2 FPs passed as candidate: score ≤ baseline": s["fps_cand"] <= o["fps_cand"],
            "T3 planets → likely FP identical": s["planets_fp"] == o["planets_fp"]}


def dev_rules(cmp):
    s, o = cmp["score"], cmp["baseline"]
    return {"D1 planets as candidate: score > baseline": s["planets_cand"] > o["planets_cand"],
            "D2 FPs passed as candidate: score ≤ baseline": s["fps_cand"] <= o["fps_cand"]}


def load_fit(path=FIT):
    f = json.load(open(path))
    return f["table"], f["cut"]["cut"]


def compare_sim(csv, fit=FIT):
    tab, cut = load_fit(fit)
    d = load_sim(csv)
    recs = [record_from_row(r) for _, r in d.iterrows()]
    cmp = compare(recs, (d.cls == "planet").to_numpy(), tab, cut)
    return cmp, sim_rules(cmp)


def compare_dev(csv, fit=FIT):
    tab, cut = load_fit(fit)
    d = pd.read_csv(csv)
    d = d[d.v3_class.isin(CLASSES)]
    recs = [record_from_row(r) for _, r in d.iterrows()]
    cmp = compare(recs, d.is_planet.astype(bool).to_numpy(), tab, cut)
    return cmp, dev_rules(cmp)


# ---------------------------------------------------------------------------------------------- CLI
def correlations(path=TRAIN):
    d = load_sim(path)
    d = d[d.v3_class != "likely false positive"].copy()
    d["bin"] = [snr_bin(x) for x in d.snr]
    d["grp"] = np.where(d.cls == "planet", "planet", "false positive")
    d["pix_flag"] = d.pix_status.isin(["WEAK", "CANNOT_RUN"])
    d["dens_flag"] = d.dens_status.eq("WEAK")
    rows = []
    for (g, b), x in d.groupby(["grp", "bin"]):
        pa, pb, pab = x.pix_flag.mean(), x.dens_flag.mean(), (x.pix_flag & x.dens_flag).mean()
        rows.append(dict(group=g, snr_bin=b, n=len(x), p_pixel=round(pa, 3), p_density=round(pb, 3),
                         p_both=round(pab, 3), p_pixel_x_p_density=round(pa * pb, 3)))
    t = pd.DataFrame(rows)
    print(t.to_string(index=False))
    return t


def fit(path=TRAIN, out=FIT, snr_term=False):
    d = load_sim(path)
    recs = [record_from_row(r) for _, r in d.iterrows()]
    ip = (d.cls == "planet").to_numpy()
    keep = [i for i, r in enumerate(recs) if not r["strong"]]
    R, P = [recs[i] for i in keep], ip[keep]
    tab = fit_table(R, P, snr_term=snr_term)
    cut = choose_cut(R, P, tab)
    cmp = compare(recs, ip, tab, cut["cut"])
    res = dict(design="docs/design_evidence_score.md", variant="B (flags + SNR term)" if snr_term else "A (flags only)",
               training=path, n_training=len(d), snr_edges=SNR_EDGES,
               min_bin=MIN_BIN, smooth=SMOOTH, table=tab, cut=cut,
               training_comparison_NOT_A_TEST=cmp)
    json.dump(res, open(out, "w"), indent=1, default=float)
    print(json.dumps(res, indent=1, default=float))
    return res


TEST_SIM = "results/verdict_v3_sim_evtest_2026-12-03.csv"
TEST_DEV = "results/allsectors_dev_rerun_2026-12-02/verdicts.csv"
TEST_MD5 = {FIT_B: "24f1a429e29ecc2369b413523d577279", TEST_DEV: "6e3bb87da6e314478f1658bd3c46a373"}
TEST_OUT = "results/evidence_score_test_2026-12-03"


def test():
    """The one test run (design §6, FINAL in 40021e8; Julien 2026-12-03: "Run the test once ... Nothing changes after
    seeing results."). Refuses if a result already exists or if the fit / dev files differ from the committed md5s."""
    import hashlib
    if os.path.exists(TEST_OUT + ".md"):
        sys.exit(f"Refusing: the test was already run ({TEST_OUT}.md).")
    for f, m in TEST_MD5.items():
        got = hashlib.md5(open(f, "rb").read()).hexdigest()
        if got != m:
            sys.exit(f"Refusing: {f} md5 {got} != committed {m}")
    if not os.path.exists(TEST_SIM):
        sys.exit(f"Refusing: test simulation not finished ({TEST_SIM} missing)")
    cs, rs = compare_sim(TEST_SIM, FIT_B)
    cd, rd = compare_dev(TEST_DEV, FIT_B)
    rules = {**rs, **rd}
    adopt = all(rules.values())
    L = ["# Evidence score — TEST result (variant B; run once, " + time.strftime("%Y-%m-%d %H:%M") + ")", "",
         "Rules: docs/design_evidence_score.md §6 (final, 40021e8). Fit " + FIT_B + " (md5 checked). Nothing is changed "
         "after this result; a failed rule is recorded as is.", "",
         f"Test simulation: {TEST_SIM}", f"Dev stars: {TEST_DEV}", "",
         "| | stars | baseline: planets as candidate | score | baseline: FPs as candidate | score | baseline: planets → likely FP | score |",
         "|---|---|---|---|---|---|---|---|"]
    for name, c in (("simulation (new seeds)", cs), ("dev stars", cd)):
        o, n = c["baseline"], c["score"]
        L.append(f"| {name} | {o['planets']} planets / {o['fps']} FPs | {o['planets_cand']} | {n['planets_cand']} | "
                 f"{o['fps_cand']} | {n['fps_cand']} | {o['planets_fp']} | {n['planets_fp']} |")
    L += ["", f"McNemar (simulation, planets as candidate): {cs['mcnemar_b']} gained vs {cs['mcnemar_c']} lost, "
          f"one-sided p = {cs['mcnemar_p']:.4g}", ""]
    L += [f"- {'PASS' if ok else 'FAIL'} — {k}" for k, ok in rules.items()]
    L += ["", f"**Verdict: {'ADOPT (all rules pass)' if adopt else 'NOT ADOPTED (a rule failed)'}**"]
    os.makedirs(os.path.dirname(TEST_OUT), exist_ok=True)
    json.dump(dict(sim=cs, dev=cd, rules=rules, adopt=adopt), open(TEST_OUT + ".json", "w"), indent=1, default=float)
    open(TEST_OUT + ".md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "correlations":
        correlations()
    elif what == "fit":
        fit()
    elif what == "fitB":
        fit(out=FIT_B, snr_term=True)
    elif what == "test":
        test()
    else:
        print(__doc__)
