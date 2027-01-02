# Paper notes — running list of paper-worthy findings

Separate from DEVLOG (which records *what we did*). Each entry: the finding, key numbers,
where the evidence lives, and the paper section it fits. Newest at the bottom of each
section. Numbers from the **development sets are for method development only**; the
headline performance numbers will come from the frozen v2 blind test (blind_v2).

**Paper 1 uses v2 hunt numbers only (rule, Julien, 2026-12-27).** Every candidate significance, depth, ratio, verdict and count
quoted in paper 1 comes from the frozen v2 hunt (results/hunt_v2_2026-11-25.csv). Follow-up checks on v2's flagged candidates (report
cards, extra sectors, difference images) may be quoted if labelled as diagnostics. **v3 numbers belong elsewhere** (v3, the
sibling search and the eclipsing-binary search are paper 2); where they appear in this file they are marked v3 and must not be
quoted in paper 1.

**Names (rule, Julien, 2026-12-27; replaces the labels-only rule of earlier that evening).** TOI numbers may appear in repo files. Until the
expert check there is still no ExoFOP posting and no public announcement of the four candidates. This file keeps the labels Candidate
A, B, C and D for now (key in private/); other files need no scrubbing.

---

## Methods

### M1. Development / blind / freeze design (pre-registration)
**Finding.** Vetting rules are developed only on development samples; a blind sample is
drawn and locked *before* any v2 change, never run or inspected until the rules are frozen,
and the lock is publicly timestamped on GitHub.
**Numbers.** v1 official blind test: 20 TFOPWG FP TOIs (random_state=1). blind_v2: 100 FP +
100 CP/KP (random_state=2) from a dated ExoFOP snapshot (8175 TOIs, 2026-11-24); cuts
P = 0.5–10 d, depth > 2000 ppm; one TOI per star; excludes v1 and the 13 regression hosts.
Dev samples: dev_v2 (40 FP + 20 CP/KP, rs=3), dev_v3 "dev sample 2" (100 + 100, rs=4).
After dev_v3, 367 unused matching FPs remain for a v3 blind sample.
**Evidence.** data/toi_2026-11-24.csv, data/blind_v2.csv (lock commit 0217ed9, pushed in
v2-vetting at dce7e0b on 2026-11-24), sampling.py, data/dev_v2.csv, data/dev_v3.csv, DEVLOG.
**Section.** methods.

### M2. Red-noise-aware odd/even test
**Finding.** The standard odd/even depth test assumes white noise; on stars with correlated
("red") noise it falsely rejects most real planets. Inflating the errors by a red-noise
factor measured from ~300 fake transits *outside* transit (so the signal cannot leak in),
and using only fully covered transits, removes the false rejections while still catching
eclipsing binaries.
**Numbers.** Simulations (2 sectors, Rp/Rs 0.1, 1000 ppm white noise; red noise AR(1), 1 h,
1000 ppm): planets in red noise falsely failed **56.7% → 0%**; planets in white noise 0% → 0%;
EBs (odd eclipses 15% shallower) caught 100% → 100% (white), 100% → 63.3% (red; honest
loss of power). An earlier variant (β from scatter *between* transits) was rejected: it
hid 7 of 9 dev FPs. Dev set: rescues HATS-55 b and TOI-2364 b; costs one FP (TOI 2554.01,
correlated noise).
**Evidence.** commit 927087a; sims/oddeven_sim.py, sims/oddeven_sim_results_2026-11-24.md,
sims/oddeven_prototypes.py; DEVLOG "Diagnosis results".
**Section.** methods (+ results for the dev-set effect).

### M3. Physical limb darkening + theoretical priors un-stick the impact parameter
**Finding.** Fitting limb darkening freely lets b pin at 0, which inflates a/Rs and hence
the transit-derived stellar density ∝ (a/Rs)³, so real planets can fail the density check.
Kipping (2013) q1, q2 (physical profiles only) plus Gaussian priors from Claret (2017)
TESS tables (σ = 0.1) fix this.
**Numbers.** TOI-2416 b: b 0 → 0.64, a/Rs 17.4 → 13.6 (published 14.4), density
2.78× catalog (5.1σ, FAIL) → 1.32× (0.5σ, PASS). Dev set: planets kept 28/32 → 29/32;
FPs caught 19/46 → 22/46 (density becomes a working check). 70 of 93 dev targets got a
prior (10 no Teff/log g, 1 outside the table, 12 no data).
**Evidence.** commits 7b463b2 (q1/q2), 51edd55 (priors);
data/claret2017_tess_quadratic_2026-11-24.csv (ATLAS table25, Z = 0, ξ = 2 km/s, from the
VizieR mirror vizier.cfa.harvard.edu); results/devset93_baseline_2026-11-24.csv vs
results/devset93_c_priors_2026-11-24.csv.
**Section.** methods (+ results).

### M4. Ephemeris drift across multi-year sector gaps
**Finding.** Refining a period from one sector inside a narrow window fails when sectors
are years apart: small period errors accumulate to hours and later transits are missed
(then odd/even compares real transits with empty windows). Measuring a transit time per
sector and fitting one straight-line ephemeris fixes it.
**Numbers.** TOI-2207 b (P = 8.0 d, sectors 27 → 67, 136 orbits): fitted P off by 0.0014 d →
4.7–9.5 h drift, sector-67 transits missed, false odd/even FAIL. Simulation, hard case
(P 6–9 d, Rp/Rs 0.067, red noise, 1100 d gap): correct period 33% → 70% (prototype),
median |ΔP| **126 s → 0.7 s**; EBs at 2× catalog caught 95%/100% → 100%/100%.
Earlier stand-in: sector-2 transits lost 40% → 0%. (The remaining 30% still to be split
into "missed transits" vs "error bar too small" before the fix goes in.)
**Evidence.** docs/design_ephemeris.md; sims/ephemeris_sim.py + results (106b3f3);
prototype simulation sims/ephemeris_proto_sim.py (to be committed with the fix).
**Status.** prototype; enters v2 only if the criteria are met.
**Section.** methods.

### M5. Proper motion must be applied before comparing centroids with the target position
**Finding.** Using the catalog (J2000) position for fast-moving nearby stars makes the
target look offset from its own light, so the centroid check wrongly blames a neighbour.
**Numbers.** GJ 436 (1.21″/yr): moved 1.16 px by TESS sector 22; centroid − J2000 position
1.18 px vs centroid − propagated position 0.15 px. LTT 1445 A: 0.65 → 0.36 px. WASP-18
(control): 0.03 px of motion.
**Evidence.** DEVLOG 2026-11-24 (night); results/devset_v3sample_2026-11-24.csv.
**Status.** bug found in dev sample 2; fix pending approval.
**Section.** methods (+ a caution for other TESS vetting pipelines).

### M6. Period window with a catalog hint: always use 1×
**Finding.** When vetting a known TOI, searching only near the catalog period (not ½× or 2×)
keeps the analysis on the signal that was actually reported.
**Numbers.** Simulations: safe but neutral — quiet stars: final period correct 100% under both
rules, EBs at 2× catalog caught 100% under both; spotted stars: 43% → 53%. Real dev data:
rescues LTT 1445 A b and TOI-2266 (both had been analysed at 2× / ½×). Faint planets
(Kepler-44 b, TOI-4306, K2-415 b) are NOT rescued: too weak to find in one sector.
**Evidence.** sims/period_window_sim*.py/md, sims/period_window_ordinary_sim*.py/md;
results/devset_v3sample_window_rerun_2026-11-24.csv; DEVLOG.
**Section.** methods (honest: benefit shown on real data, not in simulation).

### M7. Multi-start fit against the b = 0 local minimum
**Finding.** Transit fits can stick at impact parameter b = 0 (b–a/Rs degeneracy), inflating
a/Rs and the transit density; LD priors (M3) reduce but do not remove it. Fitting from a
second start (b = 0.6) and keeping the lower-χ² solution fixes the remaining cases.
**Numbers.** HATS-28 b: b 0.00 → 0.57, a/Rs 12.65 → 10.37, density 2.38× (4.3σ, FAIL) →
1.31× (0.7σ, PASS). Same pattern earlier: TOI-2416 b, pi Men c. 13-planet regression: no
verdict change. Full dev rerun: planets kept unchanged (121/124); cost: Kepler-74 b (faint) jumps
to a grazing solution at the b bound (Rp 5 R_Jup → size FAIL), and 3 borderline FPs pass
(69 → 67/127 caught). Honest trade-off: multi-start finds the lower χ², which on noisy data can
be the grazing branch of the b–Rp/Rs degeneracy.
**Evidence.** commit e216703; DEVLOG 2026-11-24/25.
**Section.** methods.

### M8. Strong-fake listing rule: written after the hunt, cutoffs from dev + blind only
**Finding.** The rule that turns hunt rejections into a short "strong fake" list (and the
"clean candidate" list) was written on 2026-11-26, *after* the hunt verdicts existed. To keep it
from being tuned on hunt results, every cutoff comes only from the dev (124 planets) and blind
(99 planets) samples: a "clear" FAIL is one no known planet ever received — secondary eclipse,
centroid, neighbour depth, odd/even ≥ 6σ (largest known-planet loss 5.2σ, TOI-837 b), and planet
size only when b < 1.15 (both size losses had b = 1.2). The rule only sorts and filters; no
vetting threshold changed. ExoFOP comment filter: a keyword list (EB, V-shape, odd/even,
secondary, centroid/offset, NEB, crowded, ...) applied to the TOI-table public comment.
**Evidence.** scripts/hunt_compare.py (header); DEVLOG 2026-11-26.
**Section.** methods (hunt).

### M9. Difference-image positional accuracy on real data (v3 go/no-go)
**Finding.** A per-transit difference image (local out-of-transit − in-transit, Gaussian-PSF fit)
locates the dimming source very accurately on real TESS 2-min data, but its formal errors are
too small, so an empirical floor must be used.
**Numbers.** Dev sample 2 only (blind_v2 untouched); 92 known planets, 79 detected (S/N ≥ 5):
100% within 0.5 px, median offset 0.09 px, 95th percentile **0.19 px (≈ 4″)**; 29% beyond 3σ
(errors underestimated). Pre-registered rule (committed dfec5cf, 22:20 UTC 2026-11-26, before
the run; pushed during the run) → **PARTIAL GO: use the 0.19 px floor**. NEB controls (dev FPs
retired as NEB/offset): 20 detected, 90% beyond the floor.
**Applied.** All 4 strong candidates: within the floor in every sector (dimming within ~4″).
Two centroid-flag survivors (6490.01 0.38 px; 6045.01 0.21 px) are beyond the floor, consistent
with v2's centroid flag; 5460.01 is within it.
**Evidence.** scripts/diffimage_gonogo.py; results/diffimage_gonogo_2026-11-26/ (GONOGO.md,
gonogo.csv); results/diffimage_2026-11-26/floor_applied.csv.
**Section.** methods (v3) / results (flagged candidates).

---

## Results

### R1. Light-curve-only false-positive catch rate
**Finding.** With checks that use only the light curve and its centroids, a bit under half of
deep, short-period TESS false positives are caught.
**Numbers.** v1 official blind: 5/12 testable (≈42%). Development: 19/45 (42%) baseline →
22/46 (48%) with priors (dev, not a reported result). Planets kept on dev: 88% → 91%.
The v2 blind number will replace these.
**Evidence.** results/fp_test_v1.csv; results/devset93_*_2026-11-24.csv; dev_set.py summary.
**Section.** results.

### R2. Timing drift is the main cause of false odd/even rejections in multi-year data
**Finding.** In dev sample 2, most real planets rejected by odd/even were bright, clean hot
Jupiters whose sectors are years apart; a slightly wrong period misaligns later transits.
**Numbers.** 16 planets wrongly rejected; per-sector ephemeris rescues 8 (odd/even 3.3–9.7σ →
PASS), e.g. HATS-59 b (period 0.06% off). Remaining: 5 period-search, 2 proper-motion bug, 1 open.
**Evidence.** results/devset_v3sample_2026-11-24.csv;
results/devset_v3sample_lost_rerun_timingfix_2026-11-24.csv; DEVLOG.
**Section.** results (development) / methods motivation.

### R3. Hunt v2: 2,896 open TESS planet candidates (frozen v2)
**Finding.** v2 run once, as-is, on every open PC TOI in the tested range except two (171.01 and 6969.02), left out
because another TOI on the same star was in a development sample (corrected 2027-01-01; it said every one).
**Numbers.** 2,896 TOIs (2,891 stars); no 2-minute data 499 (17%); tested 2,397; crashes 0.
Verdicts: PLANET CANDIDATE 998, PC with weak / not-run checks 984, LIKELY FALSE POSITIVE 414
(17.3% of tested), with warnings 1. Failed only odd/even (v3 recheck list): 95. Strong fakes
(rule M8, no matching ExoFOP comment): 105; clean candidates: 854 (96 of them > 1.8 R_Jup,
flagged as possible brown dwarfs / low-mass stars).
**Which total (added 2027-01-01).** The counts above are for all 2,397 that ran. For the 2,374 where v2 recovered the catalogue
period (the basis for R4) the verdicts are 998 / 974 / 401 / 1, and 94 failed only odd/even. Do not mix the two totals.
**Evidence.** results/hunt_v2_2026-11-25.csv (md5 e492196843d641460e50569919ae1e7d), target list
md5 684506ef9e006f93f19e50b695e3986f (pushed before the run), results/hunt_v2_compare_2026-11-26/,
ExoFOP snapshot data/toi_2026-11-26.csv; DEVLOG.
**Section.** results.

### R4. Estimated false-positive fraction among the hunt's planet candidates: ~21% (f = 0.207)
**Finding.** The fraction of rejected targets is a mix of real FPs caught and real planets lost.
Correcting with the blind-test rates gives the underlying FP fraction f.
**Formula.** Observed rejection rate r = f·c + (1 − f)·(1 − k), so
f = (r − (1 − k)) / (c − (1 − k)), where c = blind FP catch rate, k = blind planet keep rate.
**Paper version (Julien 2026-12-01): blind-test rule.** Hunt stars are counted like the blind sample, so the
23 stars where v2 found a different period are left out: r = 401/2374 = 0.169 → **f = 0.207**; median 0.20,
68% range 0.13–0.25, 95% range 0.04–0.31. Reproduced by scripts/fp_fraction.py (prints both versions).
**As first recorded (2026-11-26, kept for the record).** r = 414/2397 = 0.173, c = 43/85 = 0.506, k = 91/99 = 0.919 → f = 0.216.
Uncertainty of that first version (Beta(k+1, n−k+1) draws on r, c, k; 200,000 draws, seed 0): median 0.21, 68% range
0.14–0.26, 95% range 0.06–0.32 — dominated by the blind sample sizes (85 FPs, 99 planets).
**Assumptions.** (1) c and k measured on blind_v2 apply to the hunt targets — i.e. the hunt's
real FPs are like TFOPWG-dispositioned FPs (which may be the easier, already-resolved kinds) and
its real planets are like confirmed/known planets (often bright hot Jupiters; hunt stars are
fainter, many from the faint-star QLP search); (2) only testable targets count (no-data and
period-mismatch excluded, as in the blind rates); (3) "weak / not run" verdicts count as not
rejected; (4) targets are independent. If (1) fails the estimate is biased; treat ~21% as a
rough estimate, not a measurement.
**Caveat (2026-11-26).** The 401 rejections (414 counting every star that ran) include secondary-eclipse flags, and the report cards
(L5) show many of those are false alarms on variable stars (10 of 13 in the first 21
flagged; 21 of 31 over all 51 report cards; corrected 2027-01-01, see L5).
If hunt stars are more variable than the blind sample, r is inflated by false alarms that the
blind rates do not capture, so ~21% may overestimate the true FP fraction.
**Evidence.** results/hunt_v2_2026-11-25.csv; results/blind_v2_results_2026-11-25.csv; scripts/fp_fraction.py.
**Section.** results / discussion.

### R5. Flagged candidates: tiers after diagnostics (2026-11-26; diagnostic, frozen v2 unchanged)
The four strong candidates are labelled A–D until the expert check (Julien, 2026-12-21); the name key is in private/.
**Finding.** Of the 105 strong fakes, 51 were checked (11 with no ground follow-up + 44 "new"
minus overlap). Report cards (variability, nearby EBs) → 22 survivors; difference images →
7 secondary-eclipse survivors with dimming on target, + 1 size case. After literature (ADS),
ExoFOP companions, independent TESS sectors and caveat checks, the current tiers are:
strong = **Candidates A, B, C, D**; moderate = 3395.01, 3709.01; weak = 4855.01.
Dropped: 4273.01 (radius straddles 2.5 R_Jup with Gaia vs TIC radii; hot star; no secondary).
**Key evidence (independent sectors, not used by v2; local baseline, red-noise null).**
Secondary eclipse: Candidate A 1,693 ± 238 ppm (7.1σ, 6/6 sectors positive); Candidate B 767 ± 203
(3.8σ, 4/4); Candidate C 487 ± 171 (2.8σ, 4/4; all sectors 690 ± 135, 5.1σ); Candidate D 1,481 ± 801
(1.8σ; all 2,447 ± 576, 4.3σ).
**Against the largest secondary a planet could make (corrected 2026-12-27; it said every depth is "far above" the limit).**
Limit = albedo 1 plus dayside-only thermal emission, 600–1000 nm. The fits barely measure a/Rs, so two versions are given:

| | v2 secondary (ppm) | Limit, fitted a/Rs | Limit, a/Rs from stellar density | v2 depth ÷ limit |
|---|---|---|---|---|
| Candidate A | 1,297 ± 270 | 74 | 158 (density assumed) | 8–18 |
| Candidate B | 936 ± 187 | 19 | 77 | 12–50 |
| Candidate C | 913 ± 212 | 6 | 83 | 11–165 |
| Candidate D | 3,034 ± 555 | 1,072 | 1,618 | **1.9–2.8** |

For A, B and C the secondary is about 10 times or more deeper than a planet could make (A: at least 8); quote the low end. **For
Candidate D it is only 2–3 times the limit** (1.5 times for the all-sector depth), because the fit sits at the grazing bound with
Rp/Rs = 0.36. Do not call D "far deeper than a planet allows". D is also not confirmed in independent sectors (1.8σ).
**Caveats.** Close speckle companions (ExoFOP): Candidate A 0.18″ Δ0; Candidate B 0.18″ Δ2.2; 3395.01
0.09″; 3709.01 0.52″ — the eclipsing star may be the companion (still not a planet on the
target). Candidate C: depth in QLP sectors ~half of SPOC's. "On target" results pending the
difference-image go/no-go (M9).
**Physical consistency (review checks).** Candidate C: transit density ≥ 0.34 g/cm³ at any impact
parameter vs ~0.05–0.13 for the giant host; no ellipsoidal signal (< 400 ppm vs ≥ 1,160 expected for
a stellar companion of the giant); secondary needs a ~4,300 K companion but only ~0.1 R☉ fits →
blended EB. Candidate A: secondary likewise too bright for a companion of the allowed size → blended
EB (equal-brightness 0.18″ companion). Candidate B: consistent with an M dwarf (~0.2 R☉, ~3,100 K)
eclipsing the target (predicted ~750 vs 824 ppm); Gaia RUWE 15.6. Candidate D: density 1.5–2× high;
ellipsoidal 1.7σ (not counted). results/review_checks_2026-11-26/.
**Evidence.** results/report_cards_2026-11-26/, results/diffimage_2026-11-26/,
results/extra_sectors_2026-11-26_r2/, results/caveat_checks_2026-11-26/; DEVLOG.
**Section.** results (flagged candidates).


### R6. Flagged candidates: catalogue context as of 2026-12-21 (no verdict, number or flag changed)
Names are withheld here until the expert check (Julien, 2026-12-21); the per-candidate version is in private/.
**Status.** All four strong candidates are still PC in the TESS and TFOPWG dispositions (ExoFOP TOI table of
2026-12-21) and in the NASA Exoplanet Archive; none changed since the 2026-11-26 snapshot, and none has a new
ExoFOP observing note.
**Public doubts (corrected 2026-12-27; it said no public comment calls any of them a false positive).** Candidate B has two public
ExoFOP entries by one user, both from 2026-05-31: an observing note leaning to "brown dwarf or stellar remnant" (a temperature argument),
and uploaded planet parameters with the disposition **FP**. Neither mentions a secondary eclipse, and the TFOPWG disposition is
still PC. Paper 1 must not claim that nobody has publicly doubted B. We found no such entry for A, C or D.
**Follow-up on record.** Ground-based time series on ExoFOP: 4, 3, 2 and 0 observations (the newest, a 2026 multi-colour
transit and a 2026 single-band transit, have no public result summary). One candidate has no ground-based light curves or spectra
(it does have one speckle image, with no companion listed).
**Speckle companions.** One candidate: 0.18″, ΔI = 0.0 (near-equal brightness); another: 0.19″, Δmag 2.2.
**Catalogues.** None of the four targets is listed as an eclipsing binary in VSX, the Gaia DR3 eclipsing-binary table or the TESS EB
catalogue (corrected 2026-12-27; it said none is in VSX). One target is in VSX as a rotational variable (from Gaia DR3), with no period
in VSX or in Gaia's rotation table (re-checked 2026-12-27), so no rotation period should be quoted. Read-only check: 300–700 ppm half-amplitude, period changing by
sector (2.7–9.0 d), never at P or P/2, on day timescales much longer than the eclipse, so it cannot create the
phase-0.5 signal. One candidate has a catalogued eclipsing binary 53″ away (P = 0.379 d; no period match with the
candidate's period, ratio 14.08); it is ≈ 2.5 TESS pixels away, outside the 0.19 px difference-image floor (M9).
**Ephemeris.** For one candidate the SPOC 2-min transits of its last sector arrive ≈ 18 h before the ExoFOP
ephemeris; one period fits the QLP and SPOC transits, so the catalogue period appears slightly too long.
**Secondary-eclipse strength (corrected 2026-12-27: the frozen v2 hunt's values, for paper 1).**

| | Significance | Secondary (ppm) | Transit (ppm) | Ratio |
|---|---|---|---|---|
| Candidate D | 5.5σ | 3,034 ± 555 | 15,015 | 0.20 |
| Candidate B | 5.0σ | 936 ± 187 | 8,057 | 0.12 |
| Candidate A | 4.8σ | 1,297 ± 270 | 6,814 | 0.19 |
| Candidate C | 4.3σ | 913 ± 212 | 3,193 | 0.29 |

The order depends on the method: with all sectors combined (R5) it is A 8.0σ, B 5.3σ, C 5.1σ, D 4.3σ. State the method with any ranking.
v2's errors assume white noise. The ratio does not depend on dilution. The values that stood here before (6.7σ, 6.3σ, 6.2σ, 5.5σ;
ratios 0.34, 0.26, 0.21, 0.13) are v3 fits: **not for paper 1.**
**Evidence.** private/catalog_check_2026-12-21/ (TOI table, ExoFOP target records, notes);
private/evidence_2026-11-26/onepagers/strong_candidates_review_v4.pdf.
**Section.** 6 (flagged candidates).

---

## Limitations

### L1. Neighbours closer than ~1 TESS pixel (21″)
**Finding.** Most contaminating neighbours in our dev sample are inside 1 pixel, where the
light-curve (moment) centroid cannot separate them; moment centroids also underestimate
offsets of sources at the aperture edge.
**Numbers.** 4 dev FPs with neighbour Comments: neighbours at 0.60, 0.47, 1.22, ~0.5–0.6 px
(3 of 4 < 1 px); measured source offsets 0.28, 0.09, 0.53, 0.66 px (the 1.22 px one at
0.53 px); centroid shifts 2.8σ, 1.5σ, 3.2σ, 7.8σ. Known planets: shifts up to 13σ but
source ≤ 0.39 px from target. Difference-image prototype on simulated pixels: 0.5 px
neighbours found 96–100%, 0.3 px 34%, 0% false alarms (idealised; real-data floor unknown).
**Evidence.** commit 3058d01 (centroid check); results/devset_v2draft_2026-11-24.csv;
sims/diffimage_sim.py + results (dfcfffb); DEVLOG.
**Section.** limitations (→ v3 difference-image work).

### L2. Very active, fast-rotating stars
**Finding.** With a ~1-day detrending window, spot residuals on fast rotators can be larger
than the transit, and BLS locks onto them even when restricted to ±2% of the catalog
period. Mostly a detrending problem, not a window-choice problem.
**Numbers.** 60 simulated spotted-star planets (P_rot 0.5–5 d, 0.5–3% amplitude): fitted
period within 1% of truth — max-power window 43%, always-1× 53%. Window choice: 75% → 100%
keep 1×. Real case: HIP 67522 b (untestable in dev, wrong period).
**Evidence.** docs/design_period_window.md; sims/period_window_sim.py + results (7f54085);
fitted-period simulation sims/period_window_fit_sim.py (prototype checkout, to be committed).
**Section.** limitations (→ v3 detrending).

### L3. Shallow transits with b at 0: weak density test
**Finding.** pi Men c (Rp/Rs ≈ 0.017): even with the LD prior, a/Rs is poorly constrained
(± 5.2), so the density check is WEAK.
**Evidence.** results/devset93_c_priors_2026-11-24.csv; DEVLOG.
**Section.** limitations.

### L4. Planets with strong transit-timing variations (TTVs)
**Finding.** The pipeline fits one straight-line ephemeris (fixed period). Planets whose
transit times wander (gravitational tugs from a neighbour planet) are not modelled, which can
misalign transits and push the odd/even test over its threshold.
**Numbers.** K2-19 b (near 3:2 resonance with K2-19 c; TTVs of hours over years): odd/even
3.0σ → FAIL in the full v2 dev rerun (honest threshold loss, threshold unchanged). Sectors
45/46 times agree with the linear ephemeris within errors, so the effect here is small/
borderline. Related: HATS-64 b also lost at 3.1σ (no TTVs known; statistical/systematic).
**Evidence.** results/devfull200_v2final_2026-11-24.csv; DEVLOG 2026-11-24/25.
**Section.** limitations (→ future: per-transit times, which also feed the sibling search).

### L5. v2's secondary-eclipse check is fragile against stellar variability
**Finding.** The v2 secondary-eclipse test uses white-noise errors and a wide baseline
(|phase − 0.5| < 0.25). Variability or a phase curve at P or P/2 can produce a "secondary" that
disappears when the depth is measured against a local baseline with a red-noise null.
**Numbers.** Report cards (first 21 flagged): 10 of 13 secondary-eclipse flags not robust
(local red-noise significance < 3σ), e.g. TOI 5684.01: v2 36.9σ → 1.4σ; the target is a VSX
RS CVn variable with a 1.084 d periodicity (P = 1.100 d). Implication: some v2 FP catches by
secondary eclipse (blind: 14) may be right for the wrong reason; to be examined as v3 work
(blind_v2 would then become v3 dev data, per the 2026-11-25 rule).
All 51 report cards: of 31 secondary-eclipse flags, 21 fell below 3σ, 9 held up (≥ 3σ) and 1 could not be measured
(7594.01). The four strong candidates (A–D) are all among the 9.
**Correction (2027-01-01).** This entry and R4 said 9 of 13. That counted only the cards labelled "variability" and missed
4802.01 (1.7σ), which is labelled "contamination". Recounted from sec_local_sigma in report_cards.csv; no result or verdict changed.
**Evidence.** results/report_cards_2026-11-26/ (SUMMARY.md, report_cards.csv); scripts/report_cards.py.
**Section.** limitations (→ v3: secondary check robust to phase curves and variability).

### L6. v2's detection SNR assumes white noise
**Finding.** v2's detection SNR is depth ÷ (out-of-transit point scatter / √N in-transit points).
This assumes the noise averages down like white noise. Time-correlated ("red") noise on
transit-duration timescales does not, so the SNR is inflated on stars with red noise, the same
weakness the v2 odd/even fix (M2) addressed for that test.
**Numbers.** Threshold simulation (sims/multisector_threshold_sim_results_2026-11-27.md; assumed
red noise AR(1), 1 h, 50% of white): pure noise exceeds SNR 7.1 in 17–18% of stars with white
noise and in 100% with white + red noise (assumed level). The SNR 7.1 check therefore rejects
fewer false alarms on red-noise stars than its number suggests.
**Measured level (2026-11-27).** Red noise measured on 250 dev-set light curves (never blind_v2;
results/rednoise_dev_2026-11-27/SUMMARY.md), as beta = scatter of 2-hour bin means ÷ the
white-noise expectation: median 1.00, 90th percentile 1.61 (a heavy tail: 95th 2.8). In the
simulation these match red noise of 9% (typical) and 29% (90th percentile) of the white noise;
the assumed 50% was stronger than 90% of real dev stars. At these levels pure noise exceeds SNR
7.1 in 39–43% of stars (typical) and 99.5–99.9% (90th percentile)
(sims/rednoise_threshold_measured_levels_2026-11-27.md). A red-noise-aware SNR was tried for v3
and failed its pre-registered validation (docs/PAPER2_NOTES.md R1).
**Implication for paper 1.** v2 numbers are unchanged (frozen); the SNR check should be described
as a white-noise SNR, and its pass rate not read as a false-alarm rate.
**Evidence.** pipeline.py vet_star (SNR line); sims/multisector_threshold_sim.py; results/multisector_threshold_sim_2026-11-27.csv;
results/rednoise_dev_2026-11-27/; sims/rednoise_threshold_measured_levels_2026-11-27.md.
**Section.** limitations (→ v3: threshold calibrated at the measured level, two-tier for noisy stars; docs/v3_list.md).

### L7. v2's density check wrongly fails eccentric planets under realistic catalogue errors
**Finding.** The density check (v2 rule, also used unchanged by v3) compares the transit-derived stellar density,
which assumes a circular orbit, with the catalogue density using a fixed 30% catalogue error. With realistic
catalogue errors and realistic planet eccentricities it wrongly fails far more planets than the 0.2% limit every
other light-curve check meets.
**Numbers.** Density v3b simulation (results/density_v3b_sim_results_2026-12-04.md, rule R3; 1,000 simulated planets
per sector count; catalogue errors from the dev calibration, σ_lnρ 0.19; eccentricities from Kipping 2013, circular
below 3 d): the current rule FAILs 6.8% (2 sectors), 7.9% (4), 7.6% (8) and 8.6% (16) of planets; for planets with
e > 0.2, 19.7–25.2%. On blind_v2 (results/blind_v2_results_2026-11-25.csv), v2 lost 8 of 99 period-matched planets
(9 of 100; one period mismatch excluded, as in the blind rates); 2 of the 8 failed the density check and nothing
else. This is consistent with the simulated rate (≈ 7–9% of planets × the share whose other checks pass), though
2 events is too few to confirm it.
**What was tried.** Density v3b (catalogue-error-aware window with an eccentricity prior; docs/design_density_v3b.md)
was NOT adopted (2026-12-06): it almost never fails an eclipsing binary (EB density FAIL 0.1–0.4% vs 8.6–12.0%,
rule R4) and dev fakes caught fell 123 → 89. Density → follow-up (a density FAIL sends a star to needs follow-up;
docs/design_density_followup.md) was NOT adopted either: planets called fake on dev fell 8 → 4 of 230, but fakes
caught fell 125 → 113 of 218 (5.5 points, limit 3). So the density check, with its planet losses, catches about
12 of 218 dev fakes that nothing else catches (results/density_followup_test_2026-12-06.md).
**Implication for paper 1.** v2 numbers are unchanged (frozen). The density check should be described as a check
that assumes circular orbits and catches EBs at the cost of ~7–9% of planets under realistic catalogue errors;
2 of the 8 blind-test planet losses are attributable to it.
**Related (v3 chain, not v2; added 2026-12-19).** In the sibling injection test (phase 1; circular orbits,
150–3,000 ppm), the same density formula, run inside v3's 16-sector vetting, was the only strong failure for 425 of
5,545 recovered injections (7.7%), rising to about 16% below 400 ppm. 341 of the 442 density failures came from
multi-sector fits that had lost the transit (period drift; see L8), not from the check itself
(results/sibling_injtest/S3_DIAGNOSTIC.md). These are v3-chain numbers and must not be quoted as v2's loss rate.
**Evidence.** sims/density_v3b_sim.py; results/density_v3b_sim_results_2026-12-04.md; results/blind_v2_results_2026-11-25.csv;
results/density_v3b_dev_2026-12-04/ADOPTION.md; DEVLOG 2026-12-06.
**Section.** limitations (density check, eccentricity); results (blind-test planet losses by check).

### L8. v2 refits the period from a one-sector search (period drift)
**Finding (added 2026-12-19).** v2 finds the period by searching ±2% around the catalogue period in one sector, then
times the transits sector by sector. For shallow or noisy transits that timing can fail, and the fitted period stays
slightly wrong. Across v2's two sectors (which can be years apart), the catalogue transits then no longer line up in
the fold, and the shape checks on that fit (odd/even, density, secondary eclipse) are less reliable.
**Numbers.** Measured from stored records only (scripts/period_drift_diagnostic.py; whole-cycle aliases across data
gaps not counted; cases where the catalogue's own epoch error is too large to judge counted separately). Frozen v2
hunt: 66 of 2,892 targets smeared (about 3% of the 2,397 fits that ran; verdicts 31 likely false positive,
35 planet candidate). blind_v2: 7 of 187 (2 planets, 5 false positives). Of the 9 blind planets v2 called likely
false positive, 2 sit on smeared fits: the period-mismatch case already excluded from the blind rates, and one
borderline case (smear 1.06) that failed odd/even. The 2 density-only losses counted in L7 are on well-aligned fits.
**Implication for paper 1.** Limitations only. v2's numbers are frozen and recorded as is. At most 1 of the 8 counted
blind-test planet losses is touched. The same weakness exists in v3's refits; it drives most of the false calls in
the sibling injection test (paper 2).
**Evidence.** results/period_drift_diagnostic_2026-12-19.md; docs/period_drift_and_B_options_2026-12-19.md;
results/blind_v2_results_2026-11-25.csv; DEVLOG 2026-12-19.
**Section.** limitations (period refit); results (blind-test planet losses by check).

---

## Paper 2 — sibling search (results)

### P2-R1. Completeness and what the sibling null result rules out (2026-12-23; counts and limits only)
**Finding.** 731 stars hosting a known TOI were searched for a second transiting planet at 0.5–10 d with frozen v3
+ B3b vetting (2026-12-22): 726 searched, 706 on tier-1/2 stars. Result: **0 planet candidates**; 6 "needs
follow-up only" flags, which the diagnostics (DEVLOG 2026-12-23) find non-planetary: 1 is the host's own
catalogued eclipsing binary (P_EB/3), 5 are short-period signals longer than any transit the star allows.
**Completeness** (phase-1c injection re-test, 100 other stars × 60 injections, P log-uniform 0.5–10 d; "candidate" =
recovered and B3b PC/NFU with ≥ 3 transits; the halves test and the vetting match rule were not recorded per
injection, so these are slight overestimates):

| depth (ppm) | 0.5–1 d | 1–3 d | 3–10 d | all P |
|---|---|---|---|---|
| 150–250 | 0.29 | 0.19 | 0.05 | 0.16 |
| 250–400 | 0.48 | 0.26 | 0.19 | 0.28 |
| 400–600 | 0.65 | 0.48 | 0.30 | 0.45 |
| 600–1000 | 0.81 | 0.65 | 0.47 | 0.62 |
| 1000–1500 | 0.88 | 0.83 | 0.63 | 0.76 |
| 1500–2000 | 0.97 | 0.86 | 0.77 | 0.84 |
| 2000–3000 | 0.96 | 0.92 | 0.85 | 0.90 |

**Limits** (95% Poisson, f < 3.00 / (c × 706) with 0 real candidates; in brackets, the conservative version
counting all 6 flags, f < 11.84 / (c × 706)): the fraction of these stars with a *transiting* sibling at 0.5–10 d is
< 0.5% [1.9%] for depths ≥ 2,000 ppm, < 0.5% [2.0%] for ≥ 1,000 ppm, < 0.6% [2.4%] for ≥ 400 ppm, < 1.5% [6.0%]
at 250–400 ppm and < 2.6% [10.3%] at 150–250 ppm. Each depth band is a separate statement.
**Caveats.** Limits are on transiting, detectable siblings (no correction for transit geometry or mutual
inclination); completeness was measured on 100 different stars of the same kind; depth, not radius; P ≥ 0.5 d only.
**Evidence.** results/sibling_completeness_2026-12-23/ (COMPLETENESS.md, completeness.json); results/sibling_search/;
results/sibling_injtest_1c/; DEVLOG 2026-12-22, 2026-12-23.
**Section.** paper 2 results (sibling search null result).
