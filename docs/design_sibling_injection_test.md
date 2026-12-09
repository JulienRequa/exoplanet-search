# Sibling-search injection test — phase 1 (0.5–10 d): LOCKED RULES, 2026-12-09

Status: rules locked after the timing pilot (Julien 2026-12-09: "Run a short timing pilot tonight (calibration
stars only), then lock the rules and show me the final version before any full run"). **Nothing below has run
except the pilot**, which saved timings only. No full run starts without Julien's go. Any change after today is a
new, dated version committed before it is used. History: draft 7407f06, Julien's decisions 7edbc52 (§0 of that
version), split ff6375a, code 067dd52, pilot results/sibling_pilot_2026-12-09/.

## 0. Julien's decisions (2026-12-09)
"150 calibration stars; false-alarm target 0.1%; pass-rule limits as proposed; search 0.5–10 days first, with
10–50 days as a separate later phase marked "vetting incomplete."" Phase 2 (10–50 d) gets its own test and rules
later; nothing here covers it.

## 1. Why the search needs its own test
- v3's thresholds (SNR 11.6 / 25.5) were set for a search that knows the period (±2% window). A blind 0.5–10 d search
  over all sectors tries far more periods, so its biggest noise peak is larger (look-elsewhere effect). The
  threshold is measured again here.
- v3's vetting was blind-tested on deep signals only (> 2,000 ppm); siblings are mostly shallower.
- Masking the known planets removes data; the loss is measured, not assumed.

## 2. Stars (locked: data/sibling_split.lock, ff6375a)
- Pool: the 881 sibling-pool stars with ≥ 6 sectors of 2-min SPOC light curves downloaded.
- **Calibration set: 150 stars** (data/sibling_calibration_2026-12-09.csv, md5 5b4e584b…): 30 multi-planet hosts
  (≥ 2 TOIs with TFOPWG CP/KP/PC) drawn first, then 120 stratified by sectors (6–9, 10–19, ≥ 20) × host type
  (CP/KP vs PC-only); seed 20261209. Noise tier was not a stratum (it needs the data opened); tiers are reported.
- **Search set: 731 stars** (data/sibling_search_set_2026-12-09.csv, md5 a1d66c22…). No search output from them is
  looked at before every rule in §5 passes. Post-freeze injections on them are for reporting only.

## 3. The search (scripts/sibling_search.py; md5 at lock in docs/sibling_injection_test.lock)
1. Each sector's SPOC 2-min light curve (one file per sector, lightkurve's default quality mask), normalised.
2. Each sector cleaned with pipeline.clean's steps (trim 0.25 d at gaps, remove high outliers > 4σ, flatten with a
   721-point window), with the flatten mask covering **every TOI on the star** (any disposition), mask half-width
   T14 + 3σ of the propagated ephemeris (capped at P/4); masked points removed.
3. Sectors stitched; BLS (astropy, likelihood) on 10-min bins; periods 0.5–10 d on a grid uniform in log frequency
   with step 0.05 d / (3 · span); durations 0.05, 0.08, 0.10, 0.15, 0.20 d.
4. The 5 highest distinct dip peaks (peaks within 1% of an earlier one or of its ½, ⅓, 2, 3 multiples skipped) are
   measured on the unbinned data: box depth, **SNR = depth / (σ_out / √n_in)**, transits with data (epochs with
   ≥ 3 in-transit points). Each peak is replaced by the same transits at m·P (m = 2–10, every phase) or P/n
   (n = 2–10) if that gives a higher SNR (BLS sometimes ranks a multiple or sub-multiple first; found on dev stars).
5. **Qualifies** if ≥ 3 transits with data and the **two-halves test** passes: sectors split in time order into two
   equal groups; each half's depth ≥ 3σ; the two depths agree within 3σ **or within 25% of their mean**. (The 25%
   floor was added on dev stars: a 2,586 ppm injection at SNR 886 failed because its halves differed by 2%, which is
   normal for real TESS depths between sectors.)
6. The run's statistic **S\*** = largest SNR of a qualifying peak (0 if none). A detection is S\* ≥ the tier's
   threshold. After a detection, the data are re-cleaned with it masked too and searched again (up to 3 detections).
7. Noise tier per star: v3's beta_2h on the real cleaned data, v3's tier cuts (normal ≤ 1.15, strict ≤ 2.0, above:
   tier 3). Tier 3: searched, signals reported only as low-confidence (as in v3); no threshold is set for it.

## 4. Runs on the calibration set
**Noise-only (false alarms).** Real data with any real signal destroyed (as for Kepler DR25's reliability,
Thompson et al. 2018, ApJS 235, 38), known planets masked first:
- inverted: cleaned flux → 2 − flux;
- scrambled: each sector's times shifted by its own random offset, uniform 0–10 d (not whole days, which would keep
  0.5, 1 and 2 d signals in phase).
Per star: 1 inverted + 20 scrambled runs for the **threshold** (seeds 1–20 per star), and 20 more scrambled runs
for **validation** (seeds 101–120), never used to set the threshold. First pass only; statistic S\*.
**Minimum runs per tier** (added at the lock: with 0 false alarms in n runs the 95% upper bound is ≈ 3.84 / n, so
S1's 0.2% needs n ≥ ~1,900, and a 0.1% threshold needs ≥ 1,000 runs): the stars' tiers are computed first (cheap, no
search); a tier with fewer stars gets more scrambled runs per star, the same number for each of its stars, so that
every tier has **≥ 2,000 threshold runs** (extra seeds 21, 22, …) and **≥ 2,500 validation runs** (extra seeds 121,
122, …).

**Injections (completeness, vetting loss).** 60 per star (9,000 in all), one planet per run, multiplied into the raw
PDCSAP flux before cleaning (batman via pipeline.transit_model; Claret 2017 TESS limb darkening at the star's TOI-table
Teff/logg, fallback u = 0.40, 0.20; a/R★ from the star's TOI-table mass and radius, fallback solar; circular).
P log-uniform 0.5–10 d; depth log-uniform 150–3,000 ppm (Rp/R★ from depth, b and limb darkening); b uniform 0–0.9;
epoch uniform over one period. Seeds: star index × 1000 + injection number.
- **Recovered**: a detection with P within 1% and mid-transit within T14/2 at the middle of the data. A detection
  at 2×, 3× or P/n (n = 2–10) is "alias" (reported, not recovered). Other detections in an injected run count toward
  nothing (they may be real).
- **Expected SNR** of each injection (for S2): the same SNR formula on the injected model at the injected ephemeris,
  with σ_out from the star's uninjected cleaned data.

**Test M (masking).** For each of the 30 multi-planet hosts: mask only the TOI with the largest catalog depth, search
the real data with the threshold; record whether each other CP/KP/PC TOI is detected (P within 1%).

**Test L (leakage).** Every calibration star, all TOIs masked, real data, threshold applied: record whether any
detection is at a masked TOI's period, 2× or ½× (within 1%).

**Vetting of recovered injections.** The frozen v3 light-curve checks (scripts/v3_lc_checks.py, pipeline.py;
v3-freeze, unchanged) on a transit fit at the detection: secondary eclipse, odd/even, density, size, grazing, plus the
SNR tier — combined by the frozen v3_verdict rules. The pixel check, centroid, neighbour depth, RUWE and Gaia orbit
checks **cannot** be tested by light-curve injections (they need pixel-level or catalog data); S3 measures the
light-curve checks only, and the paper says so. The adapter that calls these frozen functions is built and tested
on dev stars before the full run; it changes no frozen code and no rule here.

## 5. Pass/fail rules (Julien: limits as proposed; all must pass before the search set is searched)
| rule | test | limit |
|---|---|---|
| **T threshold** | threshold runs, per tier (normal, strict) | the lowest SNR at which ≤ **0.1%** of runs have S\* ≥ SNR, rounded up to 0.1 |
| **S1 false alarms** (changed from the draft; approved by Julien 2026-12-09) | validation runs (≥ 2,500 per tier), at T's threshold | measured false-alarm rate ≤ 0.2% (2 × target) per tier; 95% Wilson interval reported |
| **S2 strong signals found** | injections with expected SNR ≥ 1.5 × the star's tier threshold and ≥ 3 transits outside the masks | recovered ≥ 90% |
| **S3 vetting loss** | recovered injections (light-curve checks, §4) | "likely false positive" ≤ 10% overall and ≤ 15% in every depth bin below 2,000 ppm |
| **M masking** | other known planets with expected SNR ≥ 1.5 × threshold | detected in ≥ 80% |
| **L leakage** | calibration stars | a masked TOI re-detected in ≤ 1% of stars |

**Why S1 changed from the draft (approved by Julien 2026-12-09).** The draft asked for the 95% *upper bound*
of the false-alarm rate to be ≤ 0.2%. That cannot be met by a correct threshold: if the true rate is exactly the 0.1%
target, 2,500 validation runs give about 2–3 false alarms, and the upper bound is then ≈ 0.25–0.3%, so a right
threshold would fail most of the time (with 0 false alarms the bound needs ≥ 1,900 runs just to reach 0.2%). The
locked rule tests the measured rate against 2 × target, like v3's threshold validation (a measured rate, not a
bound): with a correct threshold it passes ≈ 96% of the time (Poisson mean 2.5, at most 5 allowed); with a threshold
whose true rate is 0.3% it fails ≈ 76% of the time. The alternative that keeps the draft's wording is ~10,000
validation runs per tier (≈ +100 CPU hours).

Depth bins for S3 and the map: 150–250, 250–400, 400–600, 600–1,000, 1,000–1,500, 1,500–2,000, 2,000–3,000 ppm.
Period bins: 0.5–1, 1–2, 2–3.5, 3.5–5.5, 5.5–7.5, 7.5–10 d.
- With the minimum run counts (§4) every tier has ≥ 2,000 threshold runs, so the 0.1% level is at least 2 runs deep.
- If any rule fails, the search set is not searched. A change is a new, dated version committed before it is
  re-tested on new seeds. S3 is never fixed by changing a frozen v3 check: a failure is reported and Julien decides
  whether that check is advisory for shallow signals.

## 6. Cost (pilot, results/sibling_pilot_2026-12-09/timing.csv)
5 calibration stars (6–44 sectors), 20 runs. One BLS pass takes ≈ 1.2 × 10⁻⁹ s × (binned points × trial periods)
(within 15% median, 39% worst), plus ≈ 2 s; injections need 1.6 passes on average. For the 150 calibration stars
(median 15 sectors, span ≈ 2,000 d): 20 s per pass median, 71 s worst.

| part | CPU hours |
|---|---|
| threshold runs (21/star) | 25 |
| validation runs (20/star) | 24 |
| injections (60/star) | 114 |
| tests M and L | 4 |
| extra noise-only runs for small tiers (§4) | ≈ 10–40, depending on the tier split |
| **total** | **≈ 180–210** → ≈ 90–105 h with 2 workers |

In run hours (weeknights 13 h, weekends) about 1–1.5 weeks. Storage: none new (light curves already on ExoData, read
only); outputs are small tables in private/.

## 7. Order of work (each step needs Julien's go)
1. Build the vetting adapter (§4) and the run driver (one child process per star, time limit, resume, 2 workers,
   run hours, ExoData read only); test both on dev stars.
2. Threshold runs → T; validation runs → S1.
3. Injections and tests M, L → S2, S3, M, L.
4. Report all rules. If all pass, ask Julien before searching the search set.

## 8. Privacy
Per-star results stay in private/ (gitignored); summaries show counts only. Any new signal stays private, not posted
to ExoFOP, until the expert check and Julien's approval.
