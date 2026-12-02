"""v3 design (c): the pixel (difference-image) check as a full vetting step, 0.19 px floor.
Design: docs/design_v3_vetting.md section (c). Written 2026-11-28/29 (night); NOT run on dev stars,
no pixel files downloaded (that needs Julien's OK, D4).

Measurement = scripts/diffimage_check.sector_result, UNCHANGED. The 0.19 px (4″) floor was measured
on dev data with exactly that function (go/no-go, M9), so the windows (in-transit |dt| < 0.35·T14,
local out-of-transit 0.75–1.75·T14), the Gaussian PSF fit (σ 0.75 px) and the target position
(TIC RA/Dec moved for proper motion) stay as they were. (The design text says "1–3 × T14" for the
out-of-transit window; changing it would mean the floor no longer applies, so it is kept.)

Decision layer added here (from the design):
  usable sector : sector_result ran (≥ 3 transits) and difference-image S/N ≥ 5, stamp not crowded
  off target    : offset > 0.19 px AND > 3σ_stat
  on target     : offset ≤ 0.19 px
  unclear       : offset > 0.19 px but ≤ 3σ_stat (or σ_stat could not be measured)
  FAIL          : off target in ≥ 2 usable sectors, or 1 of 1 usable sector with offset ≥ 0.5 px
  WEAK          : any other result with an off-target or unclear sector (one off-target sector of
                  ≥ 2 is the design's WEAK; "unclear" is not defined in the design and is put in WEAK
                  here because "on target" cannot be shown — flagged for Julien)
  PASS          : on target in every usable sector
  CANNOT_RUN    : no usable sector; reason "no TPF", "< 3 transits", "S/N < 5" or "crowded stamp"
Crowded stamp (definition added here, physics): another catalogue star at least as bright as the
target within the 0.19 px floor of it. The method cannot tell those two apart, so "on target" would
mean nothing.
Source match (feeds (f)): among catalogue stars (target included), those bright enough to make the
observed depth, δ_obs / f_n ≤ 1, where f_n is the star's share of the flux inside the SPOC aperture
(Gaussian PSF σ 0.75 px, pixel-integrated); the one nearest the measured source is reported.

Version 3 (2026-12-01; Julien approved ONE multi-sector attempt after version 2 failed P1 at 4, 8 and 16 sectors,
DEVLOG 2026-12-01): combine_v3. Same per-sector measurement (sector_result, unchanged) and the same "usable" test
(≥ 3 transits, S/N ≥ 5, stamp not crowded). Physics: an eclipsing neighbour sits at ONE fixed place on the sky, so
its offset points the same way in every sector, while random and per-sector systematic errors do not. Instead of
counting sectors that each say "off", all usable sectors are combined into one sky-frame offset:
  per sector k : v_k = source − target on the sky (tangent plane, in TESS pixels of 21″), from the sector's WCS
                 (sectors are rotated relative to each other);
                 σ_k² per axis = (off_err_k / √2)² + σ_sys², σ_sys = FLOOR / √(−2 ln 0.05) = 0.078 px
                 (the 0.19 px floor is the 95th percentile of real planets' offsets per sector; for a 2-D
                 Gaussian that is 2.448 σ per axis). Sectors whose off_err could not be measured are not combined.
  combined     : m = Σ w_k v_k / Σ w_k, w_k = 1/σ_k²; σ_m = 1/√Σw; χ²_off = |m|²/σ_m² (2 dof);
                 consistency χ²_cons = Σ w_k |v_k − m|² (2(n − 1) dof).
  FAIL         : ≥ 2 combined sectors AND |m| > FLOOR AND p(χ²_off) < 0.001 AND p(χ²_cons) ≥ 0.001
                 (beyond the resolution floor, significant at a 0.1% false-fail level, one consistent source).
  PASS         : |m| ≤ FLOOR, p(χ²_cons) ≥ 0.001, and no uncombined usable sector beyond the floor
                 (if no sector has an error: every usable sector within the floor).
  WEAK         : anything else (beyond the floor but not significant, sectors inconsistent, one sector only,
                 or an uncombined sector beyond the floor).
  CANNOT_RUN   : no usable sector (as version 2).
  Source match : from the most precise combined sector (largest w_k), as version 2 uses one sector's match.
The 0.19 px floor is NOT divided down by combining: it is a resolution limit (a star within 4″ cannot be told apart),
not a random error.
"""
import os, sys
sys.path.insert(0, "."); sys.path.insert(0, "scripts")
import numpy as np
from scipy.special import erf

FLOOR = 0.19            # px; dev go/no-go 95th percentile (M9)
BIG = 0.5               # px; single-sector FAIL needs this offset
SNR_MIN = 5.0
Z_OFF = 3.0
PSF_SIG = 0.75          # same as diffimage_check.SIG
SIG_SYS = FLOOR / np.sqrt(-2 * np.log(0.05))   # version 3: per-sector systematic, per axis (0.078 px)
P_V3 = 0.001            # version 3: false-fail level for the combined offset and the consistency test
TESS_PX_ARCSEC = 21.0


def pix_frac(x0, y0, shape, sig=PSF_SIG):
    """Fraction of a star's light in each pixel (Gaussian PSF integrated over pixels; pixel i spans
    i − 0.5 … i + 0.5, as in the WCS pixel convention used by sector_result)."""
    ny, nx = shape
    ex = np.diff(0.5 * (1 + erf((np.arange(nx + 1) - 0.5 - x0) / (np.sqrt(2) * sig))))
    ey = np.diff(0.5 * (1 + erf((np.arange(ny + 1) - 0.5 - y0) / (np.sqrt(2) * sig))))
    return np.outer(ey, ex)


def flux_of(tmag):
    return 10 ** (-0.4 * (tmag - 10.0))


def classify_sector(r):
    """r: dict from sector_result (or None). Returns (class, reason)."""
    if r is None:
        return "unusable", "< 3 transits"
    if r.get("crowded"):
        return "unusable", "crowded stamp"
    if not (np.isfinite(r["diff_snr"]) and r["diff_snr"] >= SNR_MIN):
        return "unusable", "S/N < 5"
    off, z = r["off_px"], r["off_sigma"]
    if off <= FLOOR:
        return "on", ""
    if np.isfinite(z) and z > Z_OFF:
        return "off", ""
    return "unclear", ""


def combine(sectors, single_fail=True):
    """sectors: list of sector_result dicts (or None). Returns (status, detail, per-sector classes).
    single_fail=False is version 2 (2026-11-29): a star with only one usable sector is at most WEAK;
    FAIL needs off target in ≥ 2 usable sectors."""
    if not sectors:
        return "CANNOT_RUN", "no TPF", []
    cls = [classify_sector(r) for r in sectors]
    use = [(c, r) for (c, _), r in zip(cls, sectors) if c != "unusable"]
    if not use:
        reasons = sorted(set(why for _, why in cls))
        return "CANNOT_RUN", "no usable sector (" + ", ".join(reasons) + ")", cls
    n_off = sum(c == "off" for c, _ in use)
    n_unc = sum(c == "unclear" for c, _ in use)
    if n_off >= 2 or (single_fail and len(use) == 1 and n_off == 1 and use[0][1]["off_px"] >= BIG):
        st = "FAIL"
    elif n_off or n_unc:
        st = "WEAK"
    else:
        st = "PASS"
    det = "; ".join(f"S{r['sector']}: {c}, {r['off_px']:.2f} px ({r['off_sigma']:.1f}σ), S/N {r['diff_snr']:.0f}"
                    for c, r in use)
    return st, det, cls


def sky_offset(tpf, r):
    """Version 3: source − target as a sky-frame vector (east, north) in TESS pixels (21″), via the sector's WCS."""
    src = tpf.wcs.pixel_to_world(*r["src"])
    tgt = tpf.wcs.pixel_to_world(*r["tgt"])
    de, dn = tgt.spherical_offsets_to(src)
    return float(de.to_value("arcsec")) / TESS_PX_ARCSEC, float(dn.to_value("arcsec")) / TESS_PX_ARCSEC


def combine_v3(sectors):
    """Version 3 (see module docstring). sectors: sector_result dicts (with 'off_sky' and 'crowded') or None.
    Returns (status, detail, per-sector classes, info dict)."""
    from scipy.stats import chi2
    if not sectors:
        return "CANNOT_RUN", "no TPF", [], {}
    cls = [classify_sector(r) for r in sectors]
    use = [r for (c, _), r in zip(cls, sectors) if c != "unusable"]
    if not use:
        return "CANNOT_RUN", "no usable sector (" + ", ".join(sorted(set(w for _, w in cls))) + ")", cls, {}
    comb = [r for r in use if np.isfinite(r.get("off_err", np.nan)) and r.get("off_sky") is not None]
    loose_off = any(r["off_px"] > FLOOR for r in use if r not in comb)
    info = dict(n_usable=len(use), n_comb=len(comb))
    if not comb:
        st = "PASS" if all(r["off_px"] <= FLOOR for r in use) else "WEAK"
        return st, f"{len(use)} usable sector(s), none with a measured error", cls, info
    v = np.array([r["off_sky"] for r in comb], float)
    w = 1.0 / ((np.array([r["off_err"] for r in comb], float) / np.sqrt(2)) ** 2 + SIG_SYS ** 2)
    m = (w[:, None] * v).sum(0) / w.sum()
    off = float(np.hypot(*m))
    chi_off = off ** 2 * w.sum()
    p_off = float(chi2.sf(chi_off, 2))
    chi_cons = float((w * ((v - m) ** 2).sum(1)).sum())
    p_cons = float(chi2.sf(chi_cons, 2 * (len(comb) - 1))) if len(comb) > 1 else 1.0
    consistent = p_cons >= P_V3
    if len(comb) >= 2 and off > FLOOR and p_off < P_V3 and consistent:
        st = "FAIL"
    elif off <= FLOOR and consistent and not loose_off:
        st = "PASS"
    else:
        st = "WEAK"
    best = comb[int(np.argmax(w))]
    info.update(off_px=off, off_err=float(1 / np.sqrt(w.sum())), p_off=p_off, p_cons=p_cons, match=best.get("match"))
    det = (f"combined {off:.2f} ± {info['off_err']:.2f} px over {len(comb)} sector(s), p_off {p_off:.1e}, "
           f"p_consistency {p_cons:.2f}")
    return st, det, cls, info


def is_crowded(nb, target_tic, tpx):
    """nb: neighbour dicts with 'tic', 'tmag', 'px' (pixel position). tpx: target pixel position."""
    t = [s for s in nb if s["tic"] == target_tic]
    ft = flux_of(t[0]["tmag"]) if t and np.isfinite(t[0]["tmag"]) else None
    if ft is None:
        return False
    for s in nb:
        if s["tic"] == target_tic or not np.isfinite(s.get("tmag", np.nan)) or "px" not in s:
            continue
        if np.hypot(s["px"][0] - tpx[0], s["px"][1] - tpx[1]) <= FLOOR and flux_of(s["tmag"]) >= ft:
            return True
    return False


def source_match(src, nb, aperture, depth_obs):
    """Nearest catalogue star to the measured source that is bright enough for the observed depth.
    nb entries need 'tic', 'tmag', 'px'. aperture: boolean mask (SPOC pipeline aperture).
    Returns dict(tic, dist_px, f_n, depth_needed) or None."""
    ok = [s for s in nb if np.isfinite(s.get("tmag", np.nan)) and "px" in s]
    if not ok or aperture is None or not np.any(aperture):
        return None
    share = np.array([flux_of(s["tmag"]) * pix_frac(*s["px"], aperture.shape)[aperture].sum() for s in ok])
    tot = share.sum()
    if tot <= 0:
        return None
    best = None
    for s, sh in zip(ok, share):
        f_n = sh / tot
        if f_n <= 0 or depth_obs / f_n > 1:
            continue
        d = float(np.hypot(s["px"][0] - src[0], s["px"][1] - src[1]))
        if best is None or d < best["dist_px"]:
            best = dict(tic=s["tic"], dist_px=d, f_n=float(f_n), depth_needed=float(depth_obs / f_n))
    return best


def pixel_v3(tpfs, tic, t0, P, T14, depth_obs, nb, version=1):
    """Full check on a star. tpfs: list of TPF-like objects (≤ 2 sectors for vetting), may be empty.
    nb: catalogue stars (dicts tic, ra, dec, tmag) around the target, the target included.
    Returns dict(status, detail, sectors=[...], match)."""
    from diffimage_check import sector_result
    secs = []
    for tpf in tpfs:
        nbs = [dict(s) for s in nb]
        r = sector_result(tpf, tic, t0, P, T14, nbs)       # fills s["px"] for every neighbour
        if r is not None:
            r["crowded"] = is_crowded(nbs, tic, r["tgt"])
            ap = getattr(tpf, "pipeline_mask", None)
            r["match"] = source_match(r["src"], nbs, None if ap is None else np.asarray(ap, bool), depth_obs)
            try:                                            # version 3 input; versions 1 and 2 ignore it
                r["off_sky"] = sky_offset(tpf, r)
            except Exception:
                r["off_sky"] = None
        secs.append(r)
    if version == 3:
        st, det, cls, info = combine_v3(secs)
        return dict(status=st, detail=det, sectors=secs, classes=cls, match=info.get("match") if st == "FAIL" else None,
                    v3=info)
    st, det, cls = combine(secs, single_fail=(version == 1))
    off = [r for (c, _), r in zip(cls, secs) if c == "off"]
    match = off[0]["match"] if off else None
    return dict(status=st, detail=det, sectors=secs, classes=cls, match=match)


def sector_rows(res):
    """Raw per-sector measurements from a pixel_v3 result, so any version of the rules can be re-scored
    later without the pixel files."""
    out = []
    for (c, why), r in zip(res["classes"], res["sectors"]):
        row = dict(usable=c != "unusable", sector_class=c, reason=why)
        if r is not None:
            m = r.get("match") or {}
            row.update(sector=r["sector"], n_transits=r["n_transits"], diff_snr=r["diff_snr"], off_px=r["off_px"],
                       off_err=r["off_err"], off_sigma=r["off_sigma"], rel_oot_px=r["rel_oot_px"],
                       crowded=r.get("crowded"), src_x=r["src"][0], src_y=r["src"][1], tgt_x=r["tgt"][0],
                       tgt_y=r["tgt"][1], match_tic=m.get("tic"), match_dist_px=m.get("dist_px"),
                       match_f_n=m.get("f_n"),
                       off_east_px=(r.get("off_sky") or (np.nan, np.nan))[0],
                       off_north_px=(r.get("off_sky") or (np.nan, np.nan))[1])
        out.append(row)
    return out
