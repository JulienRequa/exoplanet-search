"""v3 (e) three-way verdict and (f) false-positive type labels. NOT RUN on dev stars yet (Julien's OK needed).
Design: docs/design_v3_vetting.md (e), (f). Pre-registered rules: sims/verdict_v3_rules.md.

Pure functions on one star's check results (a dict, see STAR_KEYS), so the same code serves the
simulation, the dev rerun (scripts/v3_dev_rerun.py), blind_v3 and the hunt.

  verdict(s)          → (class, strong_reasons, followup_reasons)
  flags(s)            → soft warnings for the report (never change the class)
                         class ∈ "planet candidate" / "needs follow-up" / "likely false positive"
  fp_label(s)         → (label, why)          for needs-follow-up and likely-FP stars only
  companion(s)        → companion temperature and radii (measured quantities for labelled stars)
  eb_list_status(...) → "known EB" / "possibly new EB" (catalogue cross-match, labels 1–3)
  lc_measures(...)    → light-curve quantities used by labels 4–5 (periodogram, single sector/event)

Version 2 of (e) (Julien, 2026-11-29, before any verdict run): only a strong failure makes a likely FP;
"needs follow-up" = secondary or odd/even could not run, v2 grazing / neighbour-depth FAIL, or SNR / tier
below the candidate level. WEAK results from pixel, density, RUWE (and the other soft warnings) and a pixel
"could not run" are flags(s) on the report: they never block a planet candidate and never make a likely FP.
Pixel: only a FAIL (off target in ≥ 2 usable sectors that agree) is strong. Unit tests: tests/test_v3_verdict.py.

Version 3 of (e) (Julien, 2026-11-30; designed using the dev diagnostics of 2026-11-30; DEFAULT):
  likely FP     = any v3 check FAILs, except detection SNR: (b) secondary, (a) odd/even, (c) pixel, (d) Gaia
                  orbit, density, size (any FAIL, no strong-level or b condition), v2 grazing, v2 neighbour depth;
  needs follow-up = tier/SNR below the candidate level, secondary or odd/even could not run, a Gaia brown-dwarf
                  orbit at the period, or ≥ 2 flags (flags_v3);
  planet candidate = everything else. A pixel WEAK is a flag: never a likely FP by itself.
"""
import os
import numpy as np

# ---- (e) levels -----------------------------------------------------------------------------------
V2_LEVEL = 3.0              # v2's failure level (σ); failures between this and the strong level → follow-up
Z_OE_STRONG = 4.47          # (a) version 3 cut (adopted; sims/oddeven_v3c_sim.py)
DENS_STRONG = 3.29          # density: 0.1% two-sided Gaussian (D3); density's σ is analytic, not simulated
DENS_STRONG_SOURCES = ("v2 (header/TIC)", "Gaia FLAME", "v2 radius; density from Gaia FLAME")
SIZE_RJ, B_WELL = 2.5, 0.9  # size > 2.5 R_Jup with 95% upper limit on b < 0.9
SNR_NORMAL, SNR_STRICT, SNR_FOLLOW = 11.6, 25.5, 10.0     # docs/v3_rules.md R2
DEFAULT_VERSION = 3         # (e) version used when none is given (version 2: results of 2026-11-29)
N_FLAGS_FOLLOW = 2          # version 3: this many flags or more → needs follow-up

# ---- (f) levels -----------------------------------------------------------------------------------
HARM = (0.5, 1.0, 2.0)
PER_TOL = 0.01              # catalogue / Gaia period within 1% of P, 2P or P/2
TESS_ORBIT = 13.7           # d; systematics: P within 2% of 13.7, 13.7/2 or 27.4 d
ORB_TOL = 0.02
BLEND_R = 1.5               # blended EB: MS radius of the eclipsing body (from its temperature) > 1.5× the transit radius
STAR_KEYS = """sec_status sec_z sec_depth_ppm sec_sigma_ppm sec_limit_ppm oe_status oe_z oe_D oe_sigma oe_var_flag
pix_status pix_classes pix_match_tic tic ruwe_status g2_status g2_label g3_status dens_status dens_sigma
stellar_source size_status rp_jup b_upper grazing centroid neighbor tier snr v2_sec v2_oe P depth k teff
R_star cat_rows ls_ratio single_sector single_event""".split()


def _st(s, k):
    v = s.get(k)
    return v if v in ("PASS", "WEAK", "FAIL", "CANNOT_RUN") else "CANNOT_RUN"


def _num(s, k):
    try:
        v = float(s.get(k))
        return v if np.isfinite(v) else np.nan
    except (TypeError, ValueError):
        return np.nan


def at_period(p, P, tol=PER_TOL):
    return bool(np.isfinite(p) and np.isfinite(P) and any(abs(p / (m * P) - 1) < tol for m in HARM))


# ================================== (e) three-way verdict ==========================================
def strong_failures(s):
    out = []
    if _st(s, "sec_status") == "FAIL":
        out.append("secondary too deep for a planet (0.1% level)")
    if _st(s, "oe_status") == "FAIL":
        out.append("odd/even depths differ (0.1% level)")
    if _st(s, "pix_status") == "FAIL":
        out.append("pixel check: off target in ≥ 2 sectors that agree")
    if _st(s, "g2_status") == "FAIL":
        out.append("Gaia EB or stellar-mass orbit at P, 2P or P/2")
    if _st(s, "size_status") == "FAIL" and _num(s, "rp_jup") > SIZE_RJ and _num(s, "b_upper") < B_WELL:
        out.append(f"size {_num(s, 'rp_jup'):.1f} R_Jup > 2.5 with b well measured")
    if (_st(s, "dens_status") == "FAIL" and _num(s, "dens_sigma") >= DENS_STRONG
            and s.get("stellar_source") in DENS_STRONG_SOURCES):
        out.append(f"density mismatch {_num(s, 'dens_sigma'):.1f}σ (0.1% level, TIC/FLAME star)")
    return out


def gaia_brown_dwarf(s):
    """(d) G2 version 2: Gaia SB1 orbit at P, 2P or P/2 whose 3σ lower bound on M2 sin i is 13–80 M_Jup."""
    return _st(s, "g2_status") == "WEAK" and "brown dwarf" in str(s.get("g2_label") or "")


def followup_reasons(s):
    """Reasons that block "planet candidate" (Julien, 2026-11-29, version 2 of (e)): the secondary or odd/even
    check could not run; an old v2 check FAILs (grazing, neighbour depth); a Gaia orbit at the period with a
    brown-dwarf minimum mass (Julien, 2026-11-29, before the run); SNR / noise tier below the candidate level (normal-tier 10.0–11.6 band or below, strict tier below 25.5, tier 3, tier not measured)."""
    out = []
    for k, nm in (("sec", "secondary eclipse"), ("oe", "odd/even")):
        if _st(s, f"{k}_status") == "CANNOT_RUN":
            out.append(f"{nm} could not run")
    for k, nm in (("grazing", "grazing"), ("neighbor", "neighbour depth")):
        if s.get(k) == "FAIL":
            out.append(f"{nm} FAIL (v2 check, not a strong failure in v3)")
    if gaia_brown_dwarf(s):
        out.append("Gaia orbit at the transit period, minimum companion mass 13–80 M_Jup (brown dwarf): rules out a planet")
    tier, snr = s.get("tier"), _num(s, "snr")
    if tier == "tier3":
        out.append("tier 3 (too noisy): low confidence, never claimed")
    elif tier == "strict" and not snr >= SNR_STRICT:
        out.append(f"strict tier, SNR {snr:.1f} < 25.5")
    elif tier == "normal" and not snr >= SNR_NORMAL:
        out.append(f"normal tier, SNR {snr:.1f} < 11.6" + (" (10.0–11.6 band)" if snr >= SNR_FOLLOW else ""))
    elif tier not in ("normal", "strict", "tier3"):
        out.append("noise tier not measured")
    return out


def flags(s):
    """Soft warnings: listed on the star's report, never block "planet candidate", never make a likely FP."""
    out = []
    strong = strong_failures(s)
    if _st(s, "pix_status") == "WEAK":
        out.append("pixel check WEAK (one off-target or unclear sector)")
    if _st(s, "pix_status") == "CANNOT_RUN":
        out.append("pixel check could not run")
    oz = _num(s, "oe_z")
    if _st(s, "oe_status") == "PASS" and abs(oz) >= V2_LEVEL:
        out.append(f"odd/even {oz:+.1f}σ: between v2's 3σ and the 0.1% level")
    if _st(s, "ruwe_status") == "WEAK":
        out.append("RUWE > 1.4 (possible unresolved companion)")
    if _st(s, "g2_status") == "WEAK" and not gaia_brown_dwarf(s):
        out.append("Gaia orbit: " + (s.get("g2_label") or "binary solution, period unrelated"))
    if _st(s, "g3_status") == "WEAK":
        out.append("TIC and Gaia radii disagree")
    d = _st(s, "dens_status")
    if d == "WEAK":
        out.append("transit density too uncertain")
    elif d == "FAIL" and not any(x.startswith("density") for x in strong):
        out.append(f"density mismatch {_num(s, 'dens_sigma'):.1f}σ below the strong level, or stellar values from GSP-Phot")
    z = _st(s, "size_status")
    if z == "WEAK" or (z == "FAIL" and not any(x.startswith("size") for x in strong)):
        out.append("size large but b poorly measured (or Rp/Rs at its cap)")
    for k, nm in (("grazing", "grazing"), ("neighbor", "neighbour depth")):
        if s.get(k) == "WEAK":
            out.append(f"{nm} WEAK (v2 check)")
    if s.get("centroid") in ("WEAK", "FAIL"):
        out.append(f"v2 centroid {s.get('centroid')} (replaced by the pixel check in v3)")
    return out


def strong_v3(s):
    """Version 3: any FAIL of a v3 check except detection SNR."""
    out = []
    for k, nm in (("sec_status", "secondary eclipse"), ("oe_status", "odd/even"), ("pix_status", "pixel check"),
                  ("g2_status", "Gaia orbit at the period"), ("dens_status", "density"), ("size_status", "size")):
        if _st(s, k) == "FAIL":
            out.append(f"{nm} FAIL")
    for k, nm in (("grazing", "grazing (v2)"), ("neighbor", "neighbour depth (v2)")):
        if s.get(k) == "FAIL":
            out.append(f"{nm} FAIL")
    return out


def flags_v3(s):
    """Version 3 flags: the soft warnings that are not FAILs (FAILs are strong in version 3)."""
    out = []
    if _st(s, "pix_status") == "WEAK":
        out.append("pixel check WEAK (one off-target or unclear sector)")
    if _st(s, "pix_status") == "CANNOT_RUN":
        out.append("pixel check could not run")
    oz = _num(s, "oe_z")
    if _st(s, "oe_status") == "PASS" and abs(oz) >= V2_LEVEL:
        out.append(f"odd/even {oz:+.1f}σ: between v2's 3σ and the 0.1% level")
    if _st(s, "ruwe_status") == "WEAK":
        out.append("RUWE > 1.4 (possible unresolved companion)")
    if _st(s, "g2_status") == "WEAK" and not gaia_brown_dwarf(s):
        out.append("Gaia orbit: " + (s.get("g2_label") or "binary solution, period unrelated"))
    if _st(s, "g3_status") == "WEAK":
        out.append("TIC and Gaia radii disagree")
    if _st(s, "dens_status") == "WEAK":
        out.append("transit density too uncertain")
    if _st(s, "size_status") == "WEAK":
        out.append("size uncertain (Rp/Rs at its cap)")
    for k, nm in (("grazing", "grazing"), ("neighbor", "neighbour depth")):
        if s.get(k) == "WEAK":
            out.append(f"{nm} WEAK (v2 check)")
    if s.get("centroid") in ("WEAK", "FAIL"):
        out.append(f"v2 centroid {s.get('centroid')} (replaced by the pixel check in v3)")
    return out


def followup_v3(s):
    out = [x for x in followup_reasons(s) if not x.startswith(("grazing", "neighbour depth"))]   # those are strong in v3
    fl = flags_v3(s)
    if len(fl) >= N_FLAGS_FOLLOW:
        out.append(f"{len(fl)} flags")
    return out


def verdict(s, version=None):
    """→ (class, strong, followup). Likely FP needs ≥ 1 strong failure; candidate needs no follow-up reason.
    Soft warnings: flags(s) (version 2) / flags_v3(s) (version 3)."""
    if (version or DEFAULT_VERSION) == 3:
        strong, fu = strong_v3(s), followup_v3(s)
    else:
        strong, fu = strong_failures(s), followup_reasons(s)
    if strong:
        return "likely false positive", strong, fu
    if fu:
        return "needs follow-up", strong, fu
    return "planet candidate", strong, fu


# ================================== (f) labels =====================================================
def _cat_hits(s, eb_only=True, exclude_target=True):
    """Catalogue rows (dicts: cat, name, type, period, sep_arcsec, needed_depth) at the period."""
    out = []
    for r in s.get("cat_rows") or []:
        if exclude_target and not (r.get("sep_arcsec", 0) >= 10):
            continue
        if eb_only and not is_eb_type(r.get("type", "")):
            continue
        if at_period(_num(r, "period"), _num(s, "P")):
            out.append(r)
    return out


def is_eb_type(t):
    return any(w in str(t) for w in ("EA", "EB", "EW", "ELL"))


def pixel_off(s):
    return _st(s, "pix_status") == "FAIL"


def fp_label(s, version=None):
    """First matching rule wins (design (f) 1–6). Only for needs-follow-up / likely-FP stars. Suggested type,
    not a validated claim ((f) dev rule 5 failed, 2026-11-29)."""
    cls, strong, _ = verdict(s, version)
    if cls == "planet candidate":
        return None, "planet candidate: not labelled"
    # 1 neighbour EB
    if pixel_off(s) and s.get("pix_match_tic") not in (None, "", s.get("tic")) and not _isnan(s.get("pix_match_tic")):
        return "neighbour EB", f"pixel check off target; source matches TIC {int(float(s['pix_match_tic']))}"
    near = [r for r in _cat_hits(s, eb_only=False) if _num(r, "needed_depth") <= 1]
    if near:
        r = near[0]
        return "neighbour EB", f"catalogued {r.get('type')} {r.get('name')} at {r.get('sep_arcsec'):.0f}″, P {r.get('period'):.4f} d, bright enough"
    # 2 EB on target (dimming on target or not localised: pixel not off)
    sig = []
    if _st(s, "sec_status") == "FAIL": sig.append("too-deep secondary")
    if _st(s, "oe_status") == "FAIL": sig.append("odd/even")
    if _st(s, "g2_status") == "FAIL": sig.append("Gaia EB/SB orbit at the period")
    if any(x.startswith("size") for x in strong): sig.append("size > 2.5 R_Jup")
    if sig:
        where = "on target" if _st(s, "pix_status") == "PASS" else "position not confirmed by the pixel check"
        return "EB on target", ", ".join(sig) + f" ({where})"
    # 3 blended EB
    c = companion(s)
    if _st(s, "dens_status") == "FAIL" and _num(s, "dens_sigma") >= V2_LEVEL:
        return "blended EB", f"transit density inconsistent with the host ({_num(s, 'dens_sigma'):.1f}σ)"
    if c["R_ms"] > BLEND_R * c["R_transit"] and _num(s, "sec_z") >= V2_LEVEL:
        return "blended EB", (f"secondary too bright: companion {c['T2']:.0f} K needs ~{c['R_ms']:.2f} R_sun, "
                              f"transit allows {c['R_transit']:.2f} R_sun")
    if _st(s, "ruwe_status") == "WEAK" and (_st(s, "g2_status") == "WEAK" or s.get("grazing") in ("WEAK", "FAIL")
                                            or _st(s, "size_status") in ("WEAK", "FAIL")):
        return "blended EB", "RUWE > 1.4 (close companion) with a grazing/large/orbit signature"
    # 4 variability
    if _num(s, "ls_ratio") >= 1:
        return "variability", f"periodogram peak at P, 2P or P/2 with amplitude {_num(s, 'ls_ratio'):.1f}× the depth"
    if s.get("oe_var_flag") is True:
        return "variability", "(a) variability flag near the orbital period"
    coll = [n for k, n in (("sec", "secondary"), ("oe", "odd/even"))
            if s.get(f"v2_{k}") == "FAIL" and _st(s, f"{k}_status") == "PASS"]
    if coll:
        return "variability", " and ".join(coll) + ": v2 (wide-baseline) FAIL collapses in the local-baseline v3 test"
    # 5 systematic
    if s.get("single_sector") is True:
        return "systematic", "signal in a single sector only"
    if s.get("single_event") is True:
        return "systematic", "signal from a single orbit only"
    P = _num(s, "P")
    if any(np.isfinite(P) and abs(P / h - 1) < ORB_TOL for h in (TESS_ORBIT / 2, TESS_ORBIT, 2 * TESS_ORBIT)):
        return "systematic", f"period {P:.2f} d within 2% of a TESS orbit harmonic"
    return "unclassified", "no rule matched"


def _isnan(x):
    try:
        return np.isnan(float(x))
    except (TypeError, ValueError):
        return False


# ---- measured quantities ------------------------------------------------------------------------
# Main-sequence radius vs temperature: Mamajek, "A Modern Mean Dwarf Stellar Color and Effective Temperature
# Sequence", version 2022.04.16 (downloaded 2026-11-29 from the author's page, md5 afa3e0c8…; its header asks
# that Pecaut & Mamajek 2013, ApJS 208, 9 be cited). Columns Teff and R_Rsun; rows without a radius are skipped.
MS_TABLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "mamajek_2026-11-29",
                        "EEM_dwarf_UBVIJHK_colors_Teff.txt")


def _load_ms(path=MS_TABLE):
    T, R, cols, seen = [], [], None, False
    for line in open(path):
        if line.startswith("#SpT"):
            if seen:
                break                          # second header line closes the table
            cols, seen = line[1:].split(), True
            continue
        if not seen or line.startswith("#") or not line.strip():
            continue
        x = line.split()
        if len(x) < len(cols) - 1:
            continue
        try:
            t_, r_ = float(x[cols.index("Teff")]), float(x[cols.index("R_Rsun")])
        except ValueError:
            continue
        T.append(t_); R.append(r_)
    o = np.argsort(T)
    return np.array(T)[o], np.array(R)[o]


MS_TEFF, MS_R = _load_ms()


def sb_ratio(t2, t1):
    """TESS-band (600–1000 nm) Planck surface-brightness ratio (as scripts/review_checks.py)."""
    hP, kB, c = 6.626e-34, 1.381e-23, 3e8
    lam = np.linspace(600e-9, 1000e-9, 200)
    B = lambda T: 1 / np.expm1(hP * c / (lam * kB * T)) / lam ** 5
    return np.trapz(B(t2), lam) / np.trapz(B(t1), lam)


def temp_from_ratio(ratio, t1):
    """Companion temperature whose TESS-band surface brightness ratio to the host equals `ratio`."""
    if not (np.isfinite(ratio) and ratio > 0 and np.isfinite(t1)):
        return np.nan
    lo, hi = 300.0, 50000.0
    if sb_ratio(hi, t1) < ratio:
        return hi
    for _ in range(60):
        mid = np.sqrt(lo * hi)
        lo, hi = (mid, hi) if sb_ratio(mid, t1) < ratio else (lo, mid)
    return np.sqrt(lo * hi)


def companion(s, dilution=1.0):
    """Companion temperature from secondary/primary depth = SB ratio (full occultation), its main-sequence
    radius, and the transit-depth radius (R_star · sqrt(depth / dilution)). dilution: flux share of the
    eclipsing star (1 on target; f_n if the source is a neighbour)."""
    d1, d2, T1, R = _num(s, "depth"), _num(s, "sec_depth_ppm") * 1e-6, _num(s, "teff"), _num(s, "R_star")
    T2 = temp_from_ratio(d2 / d1, T1) if d2 > 0 and d1 > 0 else np.nan
    R_ms = float(np.interp(T2, MS_TEFF, MS_R, left=np.nan, right=np.nan)) if np.isfinite(T2) else np.nan
    R_tr = R * np.sqrt(d1 / dilution) if d1 > 0 and np.isfinite(R) else np.nan
    return dict(T2=T2, R_ms=R_ms, R_transit=R_tr)


def measured(s):
    c = companion(s)
    return dict(period=_num(s, "P"), sec_depth_ppm=_num(s, "sec_depth_ppm"), sec_err_ppm=_num(s, "sec_sigma_ppm"),
                sec_phase=0.5, oddeven_diff=_num(s, "oe_D"), oddeven_err=_num(s, "oe_sigma"),
                companion_T=c["T2"], companion_R_ms=c["R_ms"], companion_R_transit=c["R_transit"])


# ---- new-EB list ----------------------------------------------------------------------------------
def eb_list_status(label, P, cat_rows):
    """Labels 1–3 only. Any catalogue row within 2′ (target included) at P, 2P or P/2 → known EB."""
    if label not in ("neighbour EB", "EB on target", "blended EB"):
        return None
    for r in cat_rows or []:
        if r.get("sep_arcsec", np.inf) <= 120 and at_period(_num(r, "period"), P):
            return "known EB"
    return "possibly new EB"


# ---- light-curve measures for labels 4–5 -----------------------------------------------------------
def lc_measures(t, f, sector, raw_t, raw_f, t0, P, T14, depth):
    """ls_ratio: Lomb–Scargle amplitude at the strongest of P, 2P, P/2 (un-flattened raw flux, transits and
    phase 0.5 masked) divided by the transit depth. single_sector: ≥ 2 sectors with transits, exactly one
    has the dip at ≥ 3σ, and the others together are below a third of its depth and ≥ 3σ below it. single_event: one transit
    carries > 50% of the summed in-transit signal (≥ 3 transits)."""
    from astropy.timeseries import LombScargle
    out = dict(ls_ratio=np.nan, single_sector=False, single_event=False)
    t, f, sector = np.asarray(t, float), np.asarray(f, float), np.asarray(sector)
    rt, rf = np.asarray(raw_t, float), np.asarray(raw_f, float)
    ok = np.isfinite(rt) & np.isfinite(rf)
    rt, rf = rt[ok], rf[ok] / np.nanmedian(rf[ok])
    ph = ((rt - t0) / P + 0.5) % 1 - 0.5
    away = (np.abs(ph) * P > T14) & (np.abs(np.abs(ph) - 0.5) * P > T14)
    if away.sum() > 100 and depth > 0:
        ls = LombScargle(rt[away], rf[away])
        amps = []
        for m in HARM:
            fr = 1 / (m * P)
            p = ls.model_parameters(fr)
            amps.append(np.hypot(p[1], p[2]))
        out["ls_ratio"] = float(max(amps) / depth)
    ph = ((t - t0) / P + 0.5) % 1 - 0.5
    intr = np.abs(ph) * P < T14 / 2
    oot = (np.abs(ph) * P > T14) & (np.abs(ph) * P < 3 * T14)
    rows = []
    for sec in np.unique(sector):
        m = sector == sec
        if intr[m].sum() >= 3 and oot[m].sum() >= 10:
            sc = np.std(f[m & oot])
            rows.append((np.mean(f[m & oot]) - np.mean(f[m & intr]),
                         sc * np.sqrt(1 / intr[m].sum() + 1 / oot[m].sum())))
    if len(rows) >= 2:
        d = np.array(rows)
        z = d[:, 0] / d[:, 1]
        i = int(np.argmax(z))
        rest = np.delete(d, i, 0)
        w = 1 / rest[:, 1] ** 2
        dr, er = (rest[:, 0] * w).sum() / w.sum(), w.sum() ** -0.5
        out["single_sector"] = bool(z[i] >= 3 and dr < d[i, 0] / 3 and (d[i, 0] - dr) / np.hypot(d[i, 1], er) >= 3)
    n = np.round((t - t0) / P)
    ev = [np.sum(1 - f[intr & (n == e)]) for e in np.unique(n[intr])]
    ev = np.array([x for x in ev if np.isfinite(x)])
    if ev.size >= 3 and ev.sum() > 0:
        out["single_event"] = bool(ev.max() / ev.sum() > 0.5)
    return out
