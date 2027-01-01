# Development log

## 2026-11-24 — False-positive test v1 (official blind result, rules frozen 2026-11-24)

Sample: 20 TFOPWG "FP" TOIs (period 0.5–10 d, depth > 2000 ppm, `random_state=1`).

- 3 had no 2-min data; 2 crashed; 3 search found a different signal (period mismatch)
- 12 testable → 5 caught as LIKELY FALSE POSITIVE (≈42%), 7 passed as planet candidates

**Do NOT re-score this sample with new code and report it as an improvement.**
Improvements are evaluated only on a fresh sample.

### Bugs found (fixes are bug fixes, not threshold changes)

1. Crash "Initial guess is outside of provided bounds" in `fit_transit`: for very deep
   eclipses, the guess Rp/Rs = sqrt(depth) exceeds the upper bound 0.30. Fix: raise the
   Rp/Rs upper bound to 1.0 (eclipsing binaries can be star-sized) and clip every initial
   guess to lie inside its bounds. One TIC also hit exactly Rp/Rs = 0.3000, the cap.
2. Missing stellar radius: some targets have no RADIUS/LOGG in the light-curve header, so
   the size and density checks become N/A. Fix: fall back to the TIC catalog (radius,
   log g, Teff) only when header values are missing; record which source was used.
3. Period hint: optional `period_hint` for `analyze_star` (and batch targets). When given,
   restrict BLS to ±2% of the hint (also try ½× and 2×, report which matched), so we vet
   the TOI's actual signal instead of a different one.

### Next

- Proposed (not yet approved): grazing / V-shape check (b + Rp/Rs > 1).
- Rerun 13 known-planet regression (n_sectors=2): expect 13/13, same verdicts.
- Freeze vetting rules v2 (VETTING_RULES.md), snapshot ExoFOP TOI table, then blind test
  on a fresh sample (`random_state=2`, excluding v1): 100 FP + 100 CP/KP TOIs.

## 2026-11-24 — Review of v1 misses (from TOI Comments)

Of the 7 FPs that passed as planet candidates in v1:
- 4 nearby-star contamination (centroid offset / signal on a neighbor)
- 2 V-shaped
- 1 needed a stellar radius and more sectors
- 1 unknown

### Decisions
- Bug 1 accepted, including its side effect: the "at a boundary" margin for Rp/Rs grows
  from 0.0029 to 0.0099 (1% of the new 0.01–1.0 range). `profile_b`'s Rp/Rs cap is also
  raised to 1.0 to match `fit_transit`.
- Bug 2: NaN header values count as missing (a NaN radius used to make the size check
  FAIL and a NaN log g made the density check PASS).
- Bug 3: with a period hint, BLS is run within ±2% of 1×, ½× and 2× the hint; the one with
  the highest BLS power wins and is recorded. Candidates longer than half the span are skipped.
- Grazing check APPROVED as a WARNING (never a FAIL): grazing if g = b + Rp/Rs − 1 > 0 by
  more than 3σ, σ_g from the fit covariance (including the b–Rp/Rs covariance term).
  T14/T23 shape comparison skipped for now.
- Verdict becomes three levels: PLANET CANDIDATE (all pass) / CANDIDATE WITH WARNINGS
  (no FAIL, ≥1 warning) / LIKELY FALSE POSITIVE (any FAIL).
- Edge case: white-dwarf hosts can give Rp/Rs >> 0.3; the size check must report this sensibly.
- Centroid check (target pixel files, in- vs out-of-transit centroid shift): design to be
  shown before building.
- Order: setup → baseline → bug fixes (one commit each) → regression → grazing + 3-level
  verdict → regression → centroid design (approval) → freeze v2 → blind test
  (100 FP + 100 CP/KP, random_state=2, excluding the 20 v1 TICs).

### v1 sample (exclude from all future samples)
TIC (TOI): 29336129 (2933.01), 269450900 (1127.01), 263203229 (6741.01), 55390413 (6994.01),
290348382 (1113.01), 28873762 (3684.01), 68322189 (5016.01), 66356824 (315.01),
308396509 (2625.01), 144043410 (2554.01), 686072378 (2438.01), 146846569 (734.01),
441738827 (2084.02), 231076038 (2618.01), 285233023 (6298.01), 294315741 (4985.01),
146261607 (591.01), 140706664 (1020.01), 306547699 (3216.01), 279769094 (4047.01)

## 2026-11-24 — Moving out of Colab
- Cloned the GitHub repo to ~/code/exoplanet-search; working on branch `v2-vetting`.
- Added `pipeline.py` (Colab export of pipeline.ipynb + the v1 FP-test cells) and CLAUDE.md.

## 2026-11-24 — Environment, baseline, bug fixes, regression
- conda env `exoplanet` (environment.yml; exact versions in environment.lock.yml).
- pipeline.py made importable (no function changed). `regression.py run/compare` added.
- Local baseline (pre-fix code): 14/14 PLANET CANDIDATE, all periods match; WASP-18 and
  WASP-121 match Colab within 0.25σ. pi Men density PASS (σρ/ρ = 41%) vs WEAK in Colab.
- Bug fixes committed separately: (1) Rp/Rs cap 1.0 + guess clipping, also in profile_b;
  (2) TIC fallback for missing/NaN Teff, log g, radius (`star_source` recorded);
  (3) `period_hint` → `search_near` (±2% of 1×/½×/2×, highest BLS power, `period_choice`).
- Regression after fixes: 13/13 recovered, every period matches; 12 planets 5/5, pi Men 4/4
  with density WEAK — identical to the Colab regression. Largest change in any fitted value
  that is not at a bound: 0.015σ. WASP-18 (4 sectors) unchanged.
- Note for the paper: pi Men's fit has b, u1, u2 at bounds, so its covariance is nearly
  singular. Best-fit values don't move, but the a/Rs error swings (±2.2 → ±6.3) with
  microscopic changes in where the fit lands; its density WEAK/PASS status is fragile.
  Bug fix 1's side effect also flags pi Men's Rp/Rs (0.0166, within 0.0099 of the 0.01 floor).

## 2026-11-24 — Grazing check, v1 record, GitHub sync
- Grazing check + three-level verdict added. Regression: 13/13, all fitted values identical,
  no grazing warnings on known planets (b + Rp/Rs between 0.02 and 0.85).
- **Grazing check has almost no power** (simulations, 3 seeds × 2 noise levels): 0/6
  simulated grazing transits (b = 1.02, Rp/Rs = 0.15) were flagged, even at 200 ppm. With free
  limb darkening, a high-b non-grazing solution fits as well or better (χ² 19143.5 vs 19146.7
  for the truth), sometimes with confident-looking but wrong errors (b+k = 0.993 ± 0.010).
  Kept as tests/test_fixes.py::test_grazing_transit_flagged (xfail). Decide before v2 freeze.
- results/fp_test_v1.csv committed as the official v1 record (from Colab).
- Pulled final Colab pipeline.ipynb (commit 3ed189d): only adds the FP-test v1 cells, no
  function changes. Its saved outputs record the v1 TOI table: 8175 TOIs, 627 FPs passing
  the cuts. fp_test_v1() in pipeline.py now also merges in the Comments, as the notebook does.
- WD 1856+534 b (white-dwarf host, P = 1.4079 d, hint → 1×): Rp/Rs hit the 1.0 cap; TIC has
  no Teff/log g/radius (all NaN) → size and density N/A; verdict PLANET CANDIDATE (some checks
  weak). Note: fit gave u1 = u2 = 1.0 (u1 + u2 = 2, physically impossible limb darkening →
  model depth 103.9%); current LD bounds allow it — for Julien to decide.
- Centroid-check design written: docs/centroid_check_design.md (awaiting approval).

## 2026-11-24 — Limb darkening (q1/q2 + priors) and centroid check
- Decisions (Julien): Kipping q1, q2 + Claret Gaussian priors (σ = 0.1); size lower-limit
  rule approved; centroid check approved (FAIL if shift > 3σ AND source > 1 px).
- Implemented q1/q2 in fit_transit and profile_b. Priors enter curve_fit as two extra
  residuals (u − u_table)/σ, flux points weighted by their scatter; profile_b's χ² includes
  them. Claret (2017) TESS table NOT yet downloaded: CDS (VizieR/FTP/TAP) was down all
  session → every star currently runs with free q1, q2 (`ld_source` = "free (no LD table)").
- Regression (q1/q2, no prior): 13/13, largest change 0.9σ (WASP-33: old fit had
  unphysical u2 = −0.33). pi Men: a/Rs error 6.3 → 2.5, density WEAK → PASS; still at an LD
  corner (u1 = 0, u2 = 0.99) — needs the prior to judge whether it stabilizes.
- Grazing simulations (b + k = 1.17; 2 noise levels × 3 seeds):
  covariance σ (approved rule): free 0/6, prior 0/6 (best +2.5σ).
  Profile-likelihood σ (refit with b + k ≤ 1, σ = √Δχ²; prototype, NOT in pipeline):
  free 2/6, prior 4/6 (all three at 200 ppm, 5–7σ), table off by 0.1: same 4/6.
  No false alarms in any setup (b = 0.3). → proposal for Julien.
- Centroid check built as approved (light-curve centroid columns, null from 200 fake
  transits, source offset vs the target's WCS position). WCS-vs-centroid systematic ≈ 0.3–0.4 px.
  Dev FPs with neighbour Comments: shifts 2.8σ, 1.5σ, 3.2σ, 7.8σ, but the named neighbours
  are at 0.60, 0.47, 1.22, ~0.5–0.6 px → 3 of 4 are inside the 1 px limit by construction;
  the 1.22 px one is measured at 0.53 px (aperture truncation biases moment centroids low).

## 2026-11-24 — Dev set (13 known planets + 20 v1 FPs), draft v2 rules, no LD prior yet
DEVELOPMENT ONLY — v1 is not re-scored as an improvement. All runs with period_hint.
- Known planets: 13/13 kept (12 PLANET CANDIDATE, pi Men PC with Density + Centroid WEAK).
  No grazing WARN, no centroid FAIL. Centroid shifts on planets are often highly significant
  (up to 13σ, HD 189733) but the implied source stays within 0.39 px of the target.
- v1 FPs: 3 no 2-min data, 1 error (TIC 146846569, 23% deep: curve_fit max evaluations
  exceeded), 1 period mismatch (TIC 441738827), 15 testable → 6 caught (40%).
  FAILs: odd/even 3, size 3, SNR 1, secondary 1, centroid 1 (TIC 269450900, 1.24 px).
- Density is WEAK for 9 of 15 testable FPs (free LD → large a/Rs errors): the LD prior
  should matter a lot here.
- 4 neighbour-contaminated dev FPs: none FAIL the centroid check (3 neighbours < 1 px;
  measured 0.28–0.66 px vs planets ≤ 0.39 px). Two V-shaped FPs: no grazing WARN.
- TIC has no log g / radius for 4 FPs (so size/density N/A) — the fallback worked; the TIC
  simply lacks them. TOI 2438.01 (Comment: Jupiter around a WD?) hits Rp/Rs = 1.0, no radius.
- data/fp_sample_v1.csv: v1 sample TOI periods/depths from pipeline.ipynb's saved output.

## 2026-11-24 — Plan change: improve v2 before the freeze
- Blind sample LOCKED first (data/blind_v2.csv, 100 FP + 100 CP/KP, random_state=2, from
  data/toi_2026-11-24.csv; excludes v1 + 13 known hosts by TIC; not run or inspected).
- Dev extension data/dev_v2.csv (40 FP + 20 CP/KP, random_state=3; excludes blind + v1).
  Full dev set = 93 targets (13 known + 20 v1 FP + 60 new).
- Baseline (code 35797d7, no LD prior): planets 28/32 kept, FPs 19/45 caught (42%).
  4 dev planets lost: 3 to odd/even, 1 to density. 32 testable planets (1 period mismatch).
- Fixes committed separately: (2a) grazing → profile likelihood; (2b) curve_fit
  maxfev 20000; (2c) Claret priors (VizieR mirror vizier.cfa.harvard.edu; CDS down).
- Design notes (not built): docs/design_difference_image.md, design_neighbor_depth.md,
  design_per_transit_depth.md.
- Mac note: the "restarts" were automatic log-outs after 5 min idle (setting now off).
  dev_set.py now saves after every star and resumes.

### Diagnosis plan for the 4 lost planets (before any fix)
1. Per planet: detected vs catalog period; odd and even depths ± errors; number of transits
   in each group; sectors used; for the density loss, which numbers drove it. Explain why
   32 planets were testable, not 33.
2. Test causes: (a) period alias (½× / 2×); (b) underestimated depth errors (odd_even's
   white-noise error vs transit-to-transit scatter / red noise); (c) depth differences
   between sectors (crowding/dilution); (d) detrending distortion near data gaps.
   Report which cause explains each case.
3. Any fix: physically justified, checked on simulated planets, and its effect on the 19
   currently caught FPs reported. No threshold tuning.
4. Report how many of the 93 dev targets get Claret priors vs fall back to free LD.

### "Ready for blind test" bar (set by Julien, 2026-11-24)
- ≥ 95% of real dev planets kept, with every loss explained
- 0 crashes
- each new check behaves as its design note predicts on simulations
- FP catch rate clearly above the 42% baseline (no fixed target)

### Push plan (later, not yet)
After the freeze: set up GitHub login, confirm commits use the no-reply email, and push
the frozen rules BEFORE running the blind sample (public timestamp). Nothing pushed yet.

### Diagnosis results (baseline code; per-transit depths from the cleaned light curve)
- 32 not 33: HIP 67522 b (TIC 166527623, TOI 6551.01, KP, P = 6.959 d). With the hint, BLS chose
  the ½× window and found 3.545 d (1.9% off ½×, at the window edge) — not the planet. Very
  young, spotted star: variability beats the transit in BLS → period mismatch, untestable.
- HATS-55 b (TIC 114299824, odd/even 3.0σ) → cause (b) + (c). Single-transit depths scatter
  8.8× (reduced χ²) more than odd_even's white-noise errors; scatter-based error gives 1.3σ.
  Sector 61 is 29% deeper than sector 34 (19 600 vs 15 200 ppm) in a very crowded aperture
  (CROWDSAP 0.39); Rp/Rs 0.135 vs published 0.114. Parity is balanced per sector, so (c)
  adds scatter rather than creating the difference. Not (a).
- TOI-2207 b (TIC 90850770, 11.4σ) → none of (a)–(d): NEW cause (e) ephemeris drift. The
  two sector-67 "transits" have negative depth (no transit at the predicted times). Fitted
  P = 7.99905 d vs TOI 8.00049 vs published 8.00197 d: over 136 cycles (S27 → S67) that is
  4.7–9.5 h, so the transits are missed; both S67 epochs are "even". The multi-sector
  refit's period window (5× the 1-sector error) did not contain the true period. Side
  effect: S67's real transits were not masked during flattening (d).
- TOI-2364 b (TIC 39414571, 3.5σ, 1 sector) → cause (d). Epoch 0 sits at a gap edge
  (0.00 d) and has negative depth (−2769 ppm): a partial transit distorted by trim/ramp.
  The other four transits agree (8548/9783 odd, 9322/9747 even).
- TOI-2416 b (TIC 237922465, density 2.78×, 5.1σ) → eccentricity (photoeccentric effect).
  Published e = 0.32; the density check assumes a circular orbit. ρ_obs/ρ_true =
  [(1 + e sinω)/√(1 − e²)]³ reaches 2.7 for e = 0.32; our a/Rs 17.4 vs published 14.4.
  (Published values from the NASA Exoplanet Archive pscomppars, 2026-11-24.)

### Odd/even prototypes (NOT in pipeline)
- v2: β from scatter of single-transit depths within each parity group + drop partial
  transits → rescues all 3 planets but un-catches 7/9 odd/even FPs (β up to 55: within-group
  scatter absorbs ephemeris failures and real depth variation). REJECTED.
- v3: β from ~300 fake transits outside transit (signal cannot leak in) + drop transits not
  fully covered → FPs: 7/9 still FAIL (loses TOI 1127.01, still caught by 2 other checks, and
  TOI 2554.01, β = 4.5, Comment "stellar variability…" — net 19 → 18 caught);
  planets: HATS-55 b 2.6σ PASS, TOI-2364 b 0.7σ PASS, TOI-2207 b 5.8σ still FAIL (needs (e)).
- Simulations (sims/oddeven_sim.py; 2 TESS-like sectors, Rp/Rs 0.1, 1000 ppm white noise;
  red noise = AR(1), 1 h correlation, same amplitude):
  | case | current FAIL | v3 FAIL |
  | planet, white (60) | 0% | 0% |
  | planet, red (60) | **57%** | 0% |
  | EB odd 15% shallower, white (30) | 100% | 100% |
  | EB odd 15% shallower, red (30) | 100% | 63% |
  → the current odd/even rule assumes white noise and falsely fails most planets on stars
  with correlated noise. v3 fixes this; the EB power lost in red noise is real (the data
  can't prove a 15% difference there), not a tuning effect.
- Density: the circular-orbit assumption can bias ρ by [(1 ± e)/√(1 − e²)]³ (0.37–2.7 for
  e = 0.32; 0.13–8 for e = 0.6), which covers the whole FAIL region (outside 0.5–2×).
  Baseline: density caught 0 of the 45 testable FPs on its own or otherwise.

### Dev-set runs after each fix (93 targets; each run from a clean checkout of its commit)
| run | planets kept | FPs caught | notes |
| baseline (35797d7) | 28/32 (88%) | 19/45 (42%) | 1 crash (TOI 734.01) |
| 2a grazing profile (ab9d789) | 28/32 | 19/45 | WARN on 3 FPs (all already caught), 0 planets |
| 2b maxfev 20000 (8d7b7b1) | 28/32 | 19/46 (41%) | 0 crashes; 80 converged fits bit-identical (max diff 0) |
| 2c Claret priors (51edd55) | 29/32 (91%) | 22/46 (48%) | density catches 3 FPs (2 only by density); grazing WARN on 6 FPs, 0 testable planets |
- Claret coverage (2c): 70 of 93 targets got a prior; 10 free (no Teff/log g); 1 free (outside
  table); 12 not fitted (no 2-min data).
- CORRECTION to the TOI-2416 b diagnosis: with priors b moves 0 → 0.64, a/Rs 17.4 → 13.6
  (published 14.4) and density PASSES (1.32, 0.5σ). The main cause was the b–a/Rs
  degeneracy with b pinned at 0 under free limb darkening; eccentricity (e = 0.32) is a
  smaller contributor. Proposal "density → WARN" WITHDRAWN (it would now cost 2 catches).
- pi Men did NOT stabilise with the prior: a/Rs ± 2.7 → ± 5.2, density still WEAK
  (b ≈ 0.02 at its bound; shallow transit).
- Remaining planet losses with 2c: HATS-55 b, TOI-2364 b (odd/even v3 proposal would rescue
  both), TOI-2207 b (needs the ephemeris fix (e)).

## 2026-11-24 — Odd/even v3 implemented (approved)
- pipeline.odd_even = prototype v3 exactly (β from 300 out-of-transit fake transits, seed 0;
  only fully covered transits). Pipeline σ = prototype σ to 4 decimals. Simulation script and
  results kept in sims/ (oddeven_sim.py, oddeven_sim_results_2026-11-24.md).
- **Honest loss:** TOI 2554.01 (TIC 144043410, v1 FP) was caught only by odd/even (9.5σ);
  v3 gives 2.2σ (β = 4.5: strong correlated noise; its Comment mentions stellar variability
  on short timescales). It is now expected to pass as a candidate. We accept this: the old
  9.5σ came from treating correlated noise as white.
- **Known limitation:** pi Men's density stays WEAK even with the LD prior (a/Rs ± 5.2):
  very shallow transit (Rp/Rs ≈ 0.017) and b stuck at 0, so a/Rs (and ρ ∝ (a/Rs)³) are
  poorly constrained. Density stays a FAIL-capable check (density → WARN withdrawn).

## 2026-11-24 — Designs + simulations for the remaining fixes (none in the pipeline yet)
- Ephemeris drift (docs/design_ephemeris.md, sims/ephemeris_sim*.py/md): per-sector transit
  times + straight-line ephemeris. Hard TOI-2207-like case (P 6–9 d, Rp/Rs 0.067, red noise,
  1100 d gap): sector-2 transits lost — current 40%, per-sector 0%. Easy case: 0% / 0%.
- Period window (docs/design_period_window.md, sims/period_window_sim*.py/md): pre-registered
  rule "1× unless alt/1× BLS power > R*", R* from simulated spotted-star planets, valid only if
  R* < 2 (a genuine alternative gives ≈ 2). Result R* = 3.73 → always use 1× with a hint.
  Spotted planets kept at 1×: current 75%, proposed 100%. EBs with true P = 2× catalog:
  caught 70% / 50% (secondary 60% / 90% depth) under both rules. Not tuned on HIP 67522 b.
- Difference-image centroid prototype (sims/diffimage_sim*.py/md, simulated pixels):
  first error estimate (per-transit scatter as exact χ²) gave 4–8% null false alarms →
  fixed (Hotelling T²; or stacked image with empirical pixel noise = method B). Method B in a
  hard case (Tmag 13, 0.2% dip, 3 transits, PSF 15% wrong): neighbour at 0.5 px detected
  96–100%, 0.3 px 34%, 0% false alarms; ~10% distance bias from the PSF error. Idealised:
  no jitter, PRF variation or WCS/Gaia error — the real-data systematic floor is unknown.

## 2026-11-24 (evening) — "dev sample 2" (data/dev_v3.csv)
- 100 FP + 100 CP/KP, random_state=4, same cuts; excludes blind_v2, v1, dev_v2 and the 13 known
  hosts by TIC (overlaps: 0). Purpose: FINDING PROBLEMS before the freeze — not for reporting.
- blind_v2 untouched: md5 unchanged, only commit = lock commit 0217ed9, none of its stars in
  any results file.
- Unused matching stars after dev_v3: 367 FP, 506 CP/KP (enough for a ~100 FP v3 blind sample).
- Code for the dev_v3 run: odd/even v3 + Claret priors (commit after 927087a); period-window and
  ephemeris fixes NOT included (known failure modes).

## 2026-11-24 (evening) — Decisions (Julien)
**v2 scope, final:** odd/even v3 (in); per-sector ephemeris fix (if its simulations meet the
criteria: injected planets at the correct period, EBs at 2× catalog still caught, 13-planet
regression unchanged); Gaia neighbour-depth check (validated on simulations; must not flag
real planets, including crowded fields like HATS-55 b). Then ONE full rerun of all dev sets
→ freeze → push → blind_v2. No other additions to v2.

**Period window: not in v2** — it's mostly a detrending problem. Known v2 limitation:
HIP 67522 b and other very active stars. With a ~1-day detrending window, spot residuals on
fast rotators (P_rot 0.5–5 d, 0.5–3% amplitude) can be larger than the transit, and BLS locks
onto them even inside the ±2% 1× window. Simulation (60 spotted planets): fitted period
within 1% of the truth — current max-power rule 43%, always-1× 53%.

**v3 plan (after the blind_v2 run, with its own fresh blind sample), in order:**
1. Difference-image centroid — go/no-go first: measure the real-data positional floor on the
   known planets (~½ day). Build the full check only if the floor is below ~0.3 px;
   otherwise stop and log the result.
2. Detrending for fast-rotating spotted stars (own design note + simulations; needs a full
   dev rerun because it changes cleaning for every star).
3. Per-transit depth, only if time allows (needs red-noise errors and crowding handling).
v2 hunting on open PC TOIs can start right after the blind run.

**GitHub:** gh CLI from the official release into ~/.local/bin; browser login. Check the
no-reply format; push v2-vetting as-is tonight (with OK) to publicly timestamp that blind_v2
was locked (commit 0217ed9) before the v2 improvements. Later pushes only at: the freeze
(tag v2-freeze), right after the blind run, and before hunting — each with Julien's OK.

## 2026-11-24 — GitHub
- gh 2.105.0 (official macOS arm64 release, SHA-256 verified against the release checksums,
  code-signed) in ~/.local/bin; config in ~/.local/share/gh because ~/.config is owned by
  root (fish install, Jul 2024). Logged in as JulienRequa via browser (device code).
- Account created 2026-11-16 → no-reply format 357599494+JulienRequa@users.noreply.github.com,
  set for FUTURE commits in this repo. Existing 38 commits keep JulienRequa@users.noreply.github.com
  (private, not rewritten, so 0217ed9 and all DEVLOG hashes stay valid).
- Pushed v2-vetting at dce7e0b (2026-11-24 17:56 PST): public record that blind_v2 was locked
  (0217ed9) before the v2 improvements. Next pushes only at: freeze (tag v2-freeze), right after
  the blind run, before hunting — each with Julien's OK.

## 2026-11-24 (evening) — Dev set (93) with odd/even v3 (commit 927087a + priors)
- Planets: 30/32 kept (94%) — up from 29/32. Rescued: TOI-2364 b (partial transit dropped).
  Still lost: TOI-2207 b (ephemeris drift → per-sector ephemeris fix) and HATS-55 b
  (odd/even 3.2σ; β ≈ 1.15 so red noise is small; likely cause (c): sector 61 is 29% deeper
  than sector 34 in a very crowded aperture, and with a partial transit dropped the odd and
  even groups are no longer balanced across sectors, so the sector depth difference leaks into
  odd/even). Possible physical fix for discussion: compare odd vs even within each sector.
  The prototype's 2.6σ for HATS-55 b was measured with the free-LD fit; with priors it is 3.2σ.
- FPs: 21/46 caught (46%), 12 of 60 no 2-min data, 2 period mismatches. Only change vs the
  priors run: TOI 2554.01 caught → missed (odd/even 9.6σ → 2.2σ), as predicted.
- Two planets (TOI 255.01, TOI 115.01) first hit MAST download timeouts (600 s) while several
  jobs ran at once; rerun → both PLANET CANDIDATE. Not code crashes; network.

## 2026-11-24 (evening) — Ephemeris prototype vs criteria (prototype checkout, not in pipeline)
- Bug found and fixed in the prototype: lightkurve BLS needs ≥ 2 trial periods; the per-sector
  step failed silently and fell back to the old method (identical numbers exposed it).
- Planets (hard case): correct period 33% → 70%; median |ΔP| 126 s → 0.7 s. Remaining 30% to be
  split into "missed transits" vs "error bar too small" before deciding.
- EBs at 2× catalog: caught 95%/100% → 100%/100% (secondary 60%/90%).
- 13-planet regression: 12 runs unchanged (< 0.1σ). WASP-62: current-code run hit a MAST
  timeout (rerun pending). WASP-33 b: ephemeris essentially identical (ΔP = 1e-6 d, Δt0 = 4 s)
  but the fit moved to a different solution (Rp/Rs 0.1026 → 0.1091, b 0.15 → 0.10) — a fit with
  more than one minimum on a pulsating (δ Scuti) host, like pi Men's fragility. Comparison with
  the published value pending (NASA Exoplanet Archive returned a bot check tonight).

## 2026-11-24 (evening) — WASP-33 b and WASP-62 resolved
- WASP-62: current-code regression row rerun after the MAST timeout → PLANET CANDIDATE.
- WASP-33 b multi-start (20 starts) on each cleaned light curve: the pipeline's own solution is
  the lowest-χ² one in BOTH (16/20 starts each). So not a local-minimum problem; multi-start
  not needed. The two versions have the same points (12 581 near transit) and noise (~480 ppm),
  and the prototype's fits 2.6× better (χ² 110 540 vs 283 659): with the old ephemeris some
  later-sector transits were likely not masked correctly during detrending (to confirm by
  checking the 1-sector ephemeris drift). Rp/Rs 0.1026 → 0.1091 is the ephemeris fix improving
  the cleaned data. Published-value comparison still to do as a check only.

## 2026-11-24 (night) — dev sample 2 (dev_v3, 200 stars) results — FOR FINDING PROBLEMS
Code: odd/even v3 + Claret priors (549e92e), no timing fix, max-power period window.
- Planets: 80/94 testable kept (85%); 3 no data, 3 period mismatches. FPs: 42/81 caught (52%);
  17 no data, 1 error (TIC 161223358, to check), 1 period mismatch.
- Combined with the 93-star set: planets 110/126 (87%); FPs 63/127 (≈50%).
- 16 dev_v3 planets ended LIKELY FALSE POSITIVE (14 testable + 2 period mismatches). Rerun with the
  timing-fix prototype (window rule unchanged): **8 rescued** — WASP-138 b, WASP-193 b, CoRoT-12 b,
  WASP-133 b, HAT-P-1 b, TOI-1921, HATS-59 b, TOI-1420 (odd/even 3.3–9.7σ → PASS; fitted periods
  had been slightly off, e.g. HATS-59 b by 0.06%, so years-apart sectors were misaligned).
  (results/devset_v3sample_lost_rerun_timingfix_2026-11-24.csv)
- Still lost after the timing fix (8):
  * Period search (5): Kepler-44 b (2× window), TOI-4306 (2×), TOI-2266 (½×), K2-415 b and
    HAT-P-37 b (wrong period at the edge of the 1× window → weak/odd fit). The window problem
    affects quiet stars too, not only spotted ones.
  * Centroid, BUG (2): GJ 436 b and LTT 1445 A b — the target position is the catalog J2000
    position without proper motion. GJ 436 moved 1.16 px by sector 22: centroid − J2000 position
    1.18 px, centroid − moved position 0.15 px. LTT 1445 A moved 0.42 px (centroid − J2000 0.65 px
    → 0.36 px after motion). Control WASP-18: 0.03 px. Fix = propagate RA/Dec with PMRA/PMDEC
    to the sector's epoch (needs approval: it changes a vetting check).
  * Unexplained (1): TOI-3023 b (odd/even 3.2σ) — diagnose like HATS-55 b.
- Projection (not measured): timing fix + motion fix → combined planets ≈ 120/126 (95%);
  plus an always-1× window ≈ 97–98%. The timing fix's effect on FPs is NOT measured yet.

## 2026-11-24 (night) — Approvals for Wednesday (Julien), adjusted timeline agreed
Priority order:
1. Timing fix (per-sector ephemeris): build.
2. Centroid proper-motion bug: approved — propagate the target position (Gaia/TIC) to each
   sector's epoch; confirm on GJ 436 b, LTT 1445 A b and the 13-planet regression.
3. **Period window: brought back into v2 — this REVERSES the earlier decision ("not in v2")
   because dev_v3 showed it costing 5 planets on ordinary (not just very active) stars.**
   Implement only if simulations on ordinary stars show injected planets recovered at the
   correct period and EBs at 2× catalog still caught.
4. Within-sector odd/even: simulate; build only if EBs are still caught.
5. Gaia neighbour check last; moves to v3 if Wednesday runs out.
Multi-start fitting: dropped (WASP-33 showed no local-minimum problem).
Hunting scope: the ~2,900 open PCs inside v2's tested range (P 0.5–10 d, depth > 2000 ppm);
the rest wait for the sibling/shallow work with injection tests.
Thursday: full ~300-star rerun (93 + 200) → bar check → freeze → push (tag v2-freeze) → blind_v2.

## 2026-11-24 (night) — Period window: evidence for the v2 decision
- Ordinary-star simulation (sims/period_window_ordinary_sim.py; 100 planets, Rp/Rs 0.05–0.10,
  1000–4000 ppm white noise; 30+30 EBs at 2× catalog): final period within 1% — current 100%,
  always-1× 100%; EBs caught 100% / 100% under both. → Criteria met (no harm), but the idealised
  simulation does NOT reproduce the dev_v3 failures (real systematics/crowding missing).
- Real dev_v3 planets with period-search problems, rerun with always-1× + timing fix
  (results/devset_v3sample_window_rerun_2026-11-24.csv): rescued LTT 1445 A b and TOI-2266;
  still lost Kepler-44 b, TOI-4306, K2-415 b (SNR 2–3: too faint to find in ONE sector, the
  search finds a wrong period even inside the 1× window) and HAT-P-37 b (crowded, same kind).
- These 4 are explained losses: the search uses only the first sector. Possible fix (NOT
  approved): search all sectors together with the hint.

- Timing fix committed (f8927e5). 13-planet regression (results/known_timingfix_2026-11-24.csv):
  all unchanged except WASP-33 b (better-cleaned data, as explained above); WASP-62 unchanged.
  Identical to the prototype's regression (largest difference 0.000σ): the port is faithful.

## 2026-11-24 (night) — Period window approved; overnight queue
- **Always-1× approved for v2** (when vetting known TOIs with a period hint). Honest record:
  simulations show it is SAFE (both criteria pass: planets at the correct period, EBs at 2×
  catalog caught) but NEUTRAL in simulation (the current rule also scored 100% on quiet stars;
  on spotted stars 43% → 53%). The evidence of benefit is real data: 2 dev_v3 planets
  (LTT 1445 A b, TOI-2266) rescued.
- Multi-sector search (for the 4 faint planets): design + simulation requested; not approved.
- Standing rule: approved changes are built right away; simulations/downloads run any time;
  rule changes wait for approval. Short summaries 2–3×/week during school weeks.
- Overnight queue: (1) proper-motion fix + GJ 436 b, LTT 1445 A b, 13-planet regression;
  (2) always-1× window + regression; (3) simulations: within-sector odd/even, multi-sector
  search, Gaia neighbour-depth; (4) pre-cache light curves for blind_v2 + hunting targets
  (download only; disk check first); plus a TOI-3023 b diagnosis.

## 2026-11-24 (night) — TOI-3023 b diagnosis (newest code: timing + motion + 1× window)
- Odd/even 3.2σ (even 8678 vs odd 8253 ppm, 6 + 6 full transits, β = 1.02). Sectors 64 and 65
  are consecutive (no timing drift). Per sector: S64 even 8662 ± 59 / odd 8538 ± 334 (agree);
  S65 even 8709 ± 137 / odd 8111 ± 130 → the difference is INSIDE sector 65 (2 even vs 4 odd
  transits). Sector means 8621 vs 8310 ppm (CROWDSAP 0.937 vs 0.915).
- Conclusion: borderline (3.2σ) and not caused by sector crowding, so within-sector odd/even
  would not rescue it. Most likely a chance fluctuation or systematics in a few S65 transits;
  ~1 such borderline case is expected by chance among ~130 planets at a 3σ threshold.
  Logged as an explained, unfixable loss (no rule change).

## 2026-11-24 (night) — Proper-motion fix and always-1× window: checks
- Proper-motion fix (c6a9298): GJ 436 b → PLANET CANDIDATE (source offset 1.15 → 0.17 px).
  13-planet regression identical to the timing-fix run (largest change 0.000σ).
- Always-1× window (609de6a): LTT 1445 A b → PLANET CANDIDATE at 1× (centroid offset 0.26 px
  once analysed at the right period), TOI-2266 → PLANET CANDIDATE, GJ 436 b still PC.
  13-planet regression identical (0.000σ) — expected: the regression runs without a hint.
  (results/check_pmfix_2026-11-24.csv, check_window_2026-11-24.csv,
  known_pmfix_2026-11-24.csv, known_window_2026-11-24.csv)

## 2026-11-24 (night) — Simulation results (no pipeline changes)
- Gaia neighbour-depth (sims/neighbor_depth_sim.py; model-based centroid prediction incl.
  aperture truncation): planets on target FAIL 0% in normal, crowded (HATS-55-like) and
  wrong-PSF cases (WEAK 0.5% in crowded). Eclipsing neighbour caught: 0.3 px 0%, 0.5 px
  10–22%, 1.0 px 86–94%, 2.0 px 96–100%. → Criteria met in simulation; closes the ~1 px gap,
  not the < 0.5 px one. Must still be checked on real known planets.
- Within-sector odd/even (sims/oddeven_within_sector_sim.py): crowded-field planets falsely
  failed 10% (v3) → 0%; EBs caught 100% / 100%. → Condition met. Building it was blocked by
  Claude Code's auto-mode safety check (vetting-rule change) → asked Julien to confirm.
- Multi-sector search (sims/multisector_search_sim.py): (1) simulated planets were not faint
  enough (single-sector search also 100%) → rerunning with fainter planets; (2) noise-only stars
  falsely passed the detection check 8% (2 sectors) / 18% (4 sectors) vs 0% for the
  single-sector search → FAILS the "FPs must not get easier to pass" criterion as designed
  (more data + finer grid = more chances for noise to look like a transit). Would need a
  stricter detection threshold (a rule change).

## 2026-11-24 (night) — Within-sector odd/even and neighbour-depth: built and checked
- Within-sector odd/even (229711a): 1-sector/untagged output identical to v3 (max |Δσ|
  8.9e-16 over 24 cases). 13-planet regression unchanged (0.000σ). HATS-55 b → PLANET
  CANDIDATE; TOI-3023 b → PLANET CANDIDATE (borderline: combining the per-sector differences
  with weights brings it just under 3σ — corrects my earlier "would not rescue").
- Gaia neighbour-depth check (dc94581): own check "Neighbor depth". 13-planet regression: all
  fitted values unchanged; 12 PASS, WASP-126 WEAK (target hypothesis rejected, no neighbour
  fits) → verdict "PLANET CANDIDATE (some checks weak or not run)"; no FAIL. Real smoke test:
  HATS-55 b WEAK; GJ 436 b PASS; three neighbour-contaminated dev FPs PASS (target and the
  ExoFOP-named neighbour both fit: light-curve centroids too weak to separate them).
- All approved v2 changes are now built: odd/even v3, timing fix, Claret priors, proper motion,
  always-1× window, within-sector odd/even, neighbour-depth, download retry.

## 2026-11-24/25 (night) — Full dev rerun (final v2 code 5df1d4b), crash fix, multi-start
- Full rerun, 93 + 200 stars (results/devfull93_v2final_2026-11-24.csv,
  results/devfull200_v2final_2026-11-24.csv). Testable planets kept 32/32 + 89/92 =
  121/124 (97.6%); testable FPs caught 24/44 + 45/81 = 69/125 (55%; v1 baseline 42%).
- 2 crashes (LinAlgError: TIC 1717732429 = TOI 1172.01, TIC 96246348). Cause: MAST listed
  sector 40 twice → "2 sectors" was one sector doubled → both transit times on orbit 0 →
  singular line fit. Fix deb681d: download each sector once; timing fit falls back to the
  1-sector period if all times share one orbit. 2 new tests (fail on old code). Scan of all
  dev stars for duplicate listings + 13-planet regression + rerun of affected stars queued.
- 3 lost planets (all kept by 549e92e):
  - HATS-28 b (TIC 6663331): density 2.38× catalog (4.3σ). Fit stuck at b = 0, a/Rs 12.65;
    a fit started at b ≈ 0.6 ends at b 0.57, a/Rs 10.37 with lower χ². Sector 13 alone
    prefers b ≈ 0, sector 67 alone b ≈ 0.73 (b–a/Rs degeneracy).
  - HATS-64 b (TIC 189625051): odd/even 3.1σ. Honest threshold loss. Timing now correct
    (both sectors within 1σ of the ephemeris); the old 1.4σ PASS used a period 0.0034 d off
    (≈ 0.6 d drift over sectors 35 → 62), i.e. misaligned transits. No threshold change.
  - K2-19 b (TIC 281885301): odd/even 3.0σ. Honest threshold loss; sectors 45/46 times within
    errors. K2-19 b has large known transit-timing variations (near 3:2 resonance with
    K2-19 c), which a straight-line ephemeris does not model. No threshold change.
- Multi-start fit (Julien approved 2026-11-25; e216703): every fit_transit also starts at
  b = 0.6, keeps the lower-χ² solution (b stuck at 0: TOI-2416 b, pi Men c, HATS-28 b).
  HATS-28 b → PLANET CANDIDATE (density 1.31×, 0.7σ). 27 tests pass. Queued: 13-planet
  regression (report every verdict change, both directions), then full 93 + 200 rerun.
- Duplicate-sector check (deb681d): scanned all 293 dev stars' MAST listings; only the 2
  crashed stars had a doubled sector (TIC 1717732429: S40 ×2; TIC 96246348: S33 ×2). Rerun with
  real sectors 40+41 / 33+34: TOI 1172.01 → PLANET CANDIDATE (some checks weak) (FP missed);
  TIC 96246348 → LIKELY FALSE POSITIVE (FP caught). 0 crashes. 13-planet regression unchanged
  (0.000σ; results/known_dupfix_2026-11-25.csv).

## 2026-11-25 (early) — Full dev rerun with multi-start (e216703)
- 13-planet regression (results/known_multistart_2026-11-25.csv): no verdict changes. pi Men c
  b 0.01 → 0.86 (both at/near bounds; shallow transit, b unconstrained, L3), density WEAK → PASS
  (0.27×, 2.3σ); largest change 1.5σ; all others < 0.1σ.
- Full rerun 93 + 200 (results/devfull93_multistart_2026-11-25.csv, devfull200_multistart_...):
  planets kept 32/32 + 89/92 = 121/124 (97.6%); FPs caught 23/45 + 44/82 = 67/127 (53%);
  0 crashes. (Pre-multi-start, with duplicate fix: 121/124 and 69/127.)
- Every verdict change vs the pre-multi-start run:
  - HATS-28 b: FP → PC (intended; b 0 → 0.57, density PASS).
  - Kepler-74 b (TIC 137903329, Tmag 13.9): PC → FP. The b = 0.6 start found a grazing
    solution with lower χ²: b 0.07 → 1.20 (at the upper bound), Rp/Rs 0.10 → 0.35 → Rp 5.05 R_Jup
    → Planet size FAIL. Grazing profile only 0.8σ, i.e. the data cannot tell grazing from
    central (noisy faint star). Known degeneracy; published Kepler-74 b is not grazing.
  - 3 FPs no longer caught, all borderline single-check catches before: TIC 4999813 (SNR 6 → 8),
    TIC 271439193 (SNR ≈ 7.1 either side), TIC 175180796 (odd/even 3.7σ → 2.7σ). Better fits move
    near-threshold cases; no threshold changed.
- Bar: planets ≥ 95% ✓ (3 losses explained: HATS-64 b, K2-19 b threshold; Kepler-74 b grazing
  degeneracy), 0 crashes ✓, FP catch 53% vs 42% baseline ✓.

## 2026-11-25 — v2 FREEZE
- Julien: keep multi-start as is, no b-bound guard. Kepler-74 b logged as an explained loss
  (grazing/non-grazing degeneracy on a faint, noisy star); "degeneracy-aware size check" added
  to the v3 list.
- VETTING_RULES.md v2 written (every check, threshold and fit setting; frozen).
- Final dev results (code e216703, unchanged since except the blind runner and docs):
  121/124 planets kept (97.6%), 67/127 FPs caught (53%), 0 crashes. Final 13-planet regression:
  results/known_multistart_2026-11-25.csv (no verdict change).
- Known limitations: listed in VETTING_RULES.md and PAPER_NOTES (L1–L4 + Kepler-74 b).
- Added `python dev_set.py blind OUT.csv` (same code path as the dev runs) before the freeze;
  blind_v2.csv md5 66805c4c73b34c6cef991a2e3fc7d2f1 (unchanged since lock 0217ed9).

## 2026-11-25 — blind_v2 run (frozen code v2-freeze, 46b253d), reported as-is
- `python dev_set.py blind` from a clean worktree at v2-freeze; light curves from the pre-cache.
  blind_v2.csv md5 66805c4c73b34c6cef991a2e3fc7d2f1. Results: results/blind_v2_results_2026-11-25.csv.
- Real planets (100): no data 0, period mismatch 1, testable 99 → kept **91 (92%)**.
- False positives (100): no data 13, period mismatch 2, testable 85 → caught **43 (51%)**.
- Crashes: **0**.
- Planets lost (as reported; not investigated before this entry):
  - odd/even: HD 202772 A b 3.7σ, TOI-837 b 5.2σ (b at 1.20 bound), HAT-P-49 b 3.3σ,
    Qatar-8 b 3.4σ, TOI 1920.01 3.1σ
  - density: WASP-59 b 2.07× (3.0σ), WASP-136 b 2.33× (3.2σ)
  - planet size: TOI-1408 b 3.76 R_Jup (b at 1.20 bound)
- FP catches by check (testable): planet size 22, secondary eclipse 14, odd/even 8, density 8,
  neighbour depth 5, SNR 3, centroid 1.
- Compared with development (97.6% kept, 53% caught): FP catch rate held (51%); planets kept is
  lower (92%), below the 95% dev bar. No change to v2. Investigation of the 8 losses → v3 input.

## 2026-11-25 — Rule: blind_v2 after the blind run (Julien)
- The 8 blind_v2 planet losses are NOT investigated under v2; the blind results stay as reported.
- If they are investigated for v3, blind_v2 becomes v3 **development** data, and v3 gets a
  fresh blind sample (from the 367 unused matching FPs + unused planets, drawn and locked
  before any v3 change).

## 2026-11-25/26 — Hunt v2 run (frozen pipeline.py = v2-freeze), reported as-is
- Targets: data/hunt_v2_targets_2026-11-25.csv (2,896 PC TOIs, md5 684506ef9e006f93f19e50b695e3986f),
  pushed before the run (PR #3). Runner scripts/hunt.py at f6bf99b (refuses to run unless pipeline.py
  matches v2-freeze and the target md5 matches). Start 2026-11-25 09:36, done 2026-11-26 09:22.
- Output: results/hunt_v2_2026-11-25.csv (md5 e492196843d641460e50569919ae1e7d) + .jsonl
  (md5 a722304cd7df2de806e6a21aae36141e). Every check's status, text and numbers saved per target.
- Interruptions: MAST downloads hung with no timeout (open socket, no data). First hang
  14:40–20:19 (process alive, unnoticed). Then run under a watchdog that restarts the resumable
  runner when the CSV has not grown for 30 min: 8 more restarts (worst 01:00–06:00). A restart
  loses only the target in progress, which is redone from scratch; results are per-target and
  seeded, so unaffected. Watchdog bug fixed 07:27 (stall timer now starts at the restart).
- Results: tested 2,397; **no 2-minute data 499** (17%; download pass predicted 496 + 15 errors).
  None of the 499 has any cached 2-min file. Verdicts: PLANET CANDIDATE 998, PC (some checks weak
  or not run) 984, LIKELY FALSE POSITIVE 414, CANDIDATE WITH WARNINGS 1. Crashes 0.
- v3 recheck list (FAIL on odd/even only): **95** (3.0–15.9σ, median 3.7σ).
- ExoFOP comparison: scripts/hunt_compare.py against data/toi_2026-11-26.csv (fresh download,
  md5 03cf519fbb28cacc2cc205a0606e7e4b; dispositions and comments identical to 2026-11-24 for
  all TOIs; all 2,896 targets still PC). Uses the TOI-table public comment only (not per-target
  ExoFOP notes). Listing rules (not vetting thresholds) are in the script header: "clear" FAILs
  are ones no known planet in dev or blind ever got (secondary eclipse, centroid, neighbour
  depth, odd/even ≥ 6σ, size with b < 1.15). Strong fakes: **105**. Clean candidates (all checks
  PASS, no flag in the ExoFOP comment): **854**. Files: results/hunt_v2_compare_2026-11-26/.
- Next hunt: download first with per-download time limits, analyse offline, watchdog from the start.

## 2026-11-26 — Hunt follow-up: radius ranking, strong-fake follow-up and originality check
- PR #4 opened (hunt-v2-results). Results unchanged.
- Clean candidates, second ranking: smallest radius first (clean_candidates_by_radius.csv);
  96 of 854 have Rp > 1.8 R_Jup, flagged "large for a planet (possible brown dwarf / low-mass
  star)", not removed. Earlier lists regenerated byte-identical.
- Strong fakes (105), scripts/strong_fakes_check.py → strong_fakes_followup.csv. Sources
  downloaded 2026-11-26 (raw files not committed): ExoFOP target JSON, Observing Notes and the
  189 SG1 result text files for these stars; SPOC DV TCE statistics (133 sector / multi-sector
  CSVs, 462 TCE rows for these TICs); RAVEN catalog (Lafarga et al. 2026, Zenodo 19661443).
  - Ground follow-up (TFOP time series / spectra / observing note): 94; none: 11.
  - Follow-up findings read by hand from the notes (listed in the script): 14 already resolved
    (retired APC/BEB, SB2, EB, NEB on the same neighbour v2 found, event ruled out on target),
    5 partial.
  - SPOC DV: 100 have a matching TCE; 48 carry a DV flag (secondary MES ≥ 7.1, difference-image
    offset ≥ 3σ, or odd/even ≥ 3σ). QLP has no public DV reports.
  - RAVEN: 10 matched; 5 not passed by RAVEN, 5 judged planet-like by RAVEN (2 validated:
    TOI 4930.01, 941.01) — disagreements with v2 (941.01 is also ruled out on target by SG1).
  - Groups: already resolved 14; independently flagged 47 (DV 44, RAVEN 3, partial follow-up 5,
    overlapping); new 44 (40 of them already have ground follow-up without an FP finding).
  - Not covered: Lafarga et al. 2026 is the RAVEN catalog (one source); other papers were not
    searched systematically; ExoFOP comments are free text.
- No-data recheck (fresh MAST queries, 60–90 s timeout, retries): all 499 confirmed no 2-min
  SPOC data (327 first pass + 172 after MAST errors); 0 mismatches.
- PAPER_NOTES: M8 (listing rule written after the hunt, cutoffs from dev + blind only),
  R3 (hunt results), R4 (FP fraction ≈ 22%, formula and assumptions).

## 2026-11-26 — New direction (Julien): two papers, protect the record, check flagged candidates
**Goals.**
- Paper 1 (draft over winter break): the v2 tool, blind-test accuracy, the 2,896-TOI hunt, the
  false-positive fraction (~22%, 68% range 14–26%), and the headline: flagged candidates with
  strong false-positive evidence not reported publicly (survivors from the 11 no-follow-up +
  44 "new" strong fakes).
- Paper 2 (weekends → spring): sibling search for new planets, powered by v3.
- Paper 1 reports frozen v2 results exactly. v3 never changes paper 1's numbers; if v3 re-runs
  the hunt, that is a separate result.

**Priority 1 — protect the record (today).** Push 458dfd4 to PR #4 (Julien merges). After the
merge: GitHub Release "hunt-v2-results-2026-11-26" on main (frozen v2, 2,896 TOIs, target-list
fingerprint, results summary; strong-fake lists labelled "candidate false-positive flags,
diagnostics pending; not confirmed"). Connect the repo to Zenodo (Julien logs in) for a DOI;
add the DOI to the README.

**Priority 2 — check the flagged candidates.** Diagnostic report cards for the 21 (11
no-follow-up + top 10 "new"): folded transit, phase-0.5 secondary window, odd vs even,
variability periodogram (orbital period and multiples marked), nearby Gaia/TIC stars within
~2′ incl. known EBs; one-line assessment: survives (a) stellar variability / phase curve,
(b) nearby-EB contamination? Sort: survives both / variability / contamination / unclear.
Then the rest of the 55 in the background. For survivors only: targeted difference-image
check (a diagnostic on those stars, not a v2 change). Evidence summary per survivor.
Nothing is posted publicly until Julien approves.

**Priority 3 — paper 1 prep.** Keep PAPER_NOTES current; start docs/paper1_outline.md
(intro, related work, methods, validation, hunt results, flagged candidates, limitations,
AI-use disclosure) with key numbers and evidence locations.

**Background.** v3: difference-image go/no-go (real-data positional floor on known planets),
then the multi-sector search with a noise-derived threshold. Added to the v3 list:
secondary-eclipse check robust to phase curves; variability near the orbital period; nearby
EBs. Paper 2 prep: refine docs/design_sibling_search.md; start the injection-recovery plan.

**Rules (unchanged).** No tuning on test data; frozen v2 stays frozen; ask before installing,
deleting or pushing; private info never in the repo; commit each step. Short summary 2–3 times
a week during school, listing only the decisions Julien needs to make.

## 2026-11-26 — Report cards, first 21 flagged candidates (diagnostic; v2 unchanged)
- scripts/report_cards.py (rules in header, written before any card was run): local-baseline
  secondary and odd/even with a red-noise null (200 random phases, seed 0); Lomb–Scargle of the
  un-flattened light curve; phase-curve terms; TIC stars ≤ 2′; known EBs/variables ≤ 2′ (VSX,
  Gaia DR3 EBs, TESS EB catalog; VizieR CfA mirror).
- Result (rule): survives both 7, contamination 4, variability 9, unclear 1. Details and
  judgement notes: results/report_cards_2026-11-26/SUMMARY.md. Two rule outcomes are flagged for
  Julien's decision (3 "contamination" cases where the nearby EB has an unrelated period; 6435.01
  odd/even looks like a 2× period alias).
- v2 secondary-eclipse fragility recorded as PAPER_NOTES L5.
- docs/paper1_outline.md started. Remaining 30 "new" strong fakes running in the background
  (the 55 = 11 + 44 overlap by 4, so 51 unique).

## 2026-11-26 — Decisions on the first report cards (Julien)
1. 4842.01, 6569.01, 3115.01: keep the original "contamination" label in the record, and add a
   test: using the nearby binary's catalogued period and epoch, can its eclipses fall at our
   observed secondary times in both sectors? If not → "survives" (test documented); if yes →
   stays contamination. Same test for all similar cases in the remaining 30.
2. 6435.01 → unclear. Note: likely period alias (true period ~12.2 d); report to ExoFOP later as
   a period correction (only with Julien's approval).
3. PAPER_NOTES R4: the ~22% may include secondary-eclipse false alarms on variable hunt stars
   (added next to the estimate).
4. After survivors are final: difference-image check on each.
- Zenodo: author name "Julien Requa" OK. OK to push the three local commits on a new branch after
  PR #4 is merged.

## 2026-11-26 — All 51 report cards + nearby-EB timing test
- Remaining 30 cards done (same script/rules). Rule outcomes (all 51): survives both 21,
  variability 20, contamination 8, unclear 2 — kept as recorded in report_cards.csv.
- scripts/neb_timing_test.py (decision rule in header, written before running): 4842.01 and
  6569.01 → survives; 3115.01 stays contamination. 6435.01 → unclear (period alias note).
- Final (report_cards_final.csv): survives both 22, variability 20, contamination 6, unclear 3.
  Caveats in results/report_cards_2026-11-26/SUMMARY.md (wide Gaia eclipse widths make
  "can explain" permissive; size-flag cases not addressed by the phase-0.5 test).
- Next: difference-image check on the 22 survivors (diagnostic; needs TESS pixel files).

## 2026-11-26 — Release + difference images on the 22 survivors
- GitHub Release hunt-v2-results-2026-11-26 published on main at 36ec26c (merge of PR #4; checked
  before release: results and target md5 match, pipeline.py identical to v2-freeze).
- Zenodo: the repository webhook received the release; "created" was accepted (202), but
  "published"/"released" returned HTTP 500 from Zenodo. No Zenodo record found after ~15 min.
  Pending: Julien to check the Zenodo GitHub page for the release's status.
- Pushed b0bedc7, 99553a4, 9700e79 to new branch report-cards (with Julien's OK).
- scripts/diffimage_check.py on the 22 survivors → results/diffimage_2026-11-26/ (SUMMARY.md).
  Secondary-eclipse survivors with dimming on target: 7 (strongest group). Size: 4 on target (3
  near the grazing degeneracy). Centroid: 3 on target (disagree with v2 centroid; method floor
  unknown). Neighbour: unresolved or too weak.

## 2026-11-26 — Zenodo retry; evidence summaries (internal)
- Pushed 98b3285 and 2d22624 to report-cards (Julien's OK).
- Re-release hunt-v2-results-2026-11-26-r2 on the same commit 36ec26c ("identical content"
  line added). Zenodo webhook again: created 202, published/released HTTP 500; no Zenodo record
  after 10 min. Zenodo's page shows the repo switch on but no releases. → Option B (manual upload).
- Evidence summaries for 8 TOIs (4842.01, 4694.01, 3200.01, 3265.01, 3709.01, 3395.01, 4855.01,
  4273.01) written to private/evidence_2026-11-26/ — git-ignored (new `private/` rule), never
  pushed; nothing posted publicly without Julien's approval. Includes a planet-secondary upper
  limit (albedo 1 + dayside thermal) per target. Notable: 3709.01 has a 0.52″ speckle companion
  (source of the binary ambiguous); 3200.01 already has a public observing note doubting the
  planet; 4855.01 ExoFOP comment "slight depth aperture correlation".

## 2026-11-26 — README DOI PR; ADS literature search for the 8 (internal)
- Zenodo record published by Julien (manual upload): DOI 10.5281/zenodo.24571362; checked public
  record (title, author Requa Julien, MIT, version, isSupplementTo GitHub release, zip md5
  f7f5351c6d39d1b42d8e2abbfa58fcb4). PR #5 (readme-doi): DOI badge, archived-release paragraph,
  updated What's next, MIT LICENSE, `private/` in .gitignore.
- scripts/ads_search.py (token read from ~/.ads/dev_key, never printed/committed): full-text
  search for the 8 evidence-summary TOIs. No papers: 4842.01, 3709.01, 4694.01, 4855.01, 4273.01.
  SOAR TESS Survey III (speckle) lists 3265.01, 3395.01, 3200.01 as observed targets; Karim et al.
  2026 lists TIC 330014070 (3200.01) as a candidate solar-like oscillator. None mention a false
  positive.
- Found in ExoFOP (missed in the first draft): close speckle companions for 3265.01 (0.18″, Δ0),
  3200.01 (0.18″, Δ2.2), 3395.01 (0.09″, Δ1.5), 3709.01 (0.52″, Δ1.3–1.9). Difference images can't
  separate these; the planet-limit argument still holds but the eclipsing star is ambiguous.
  Details in private/ (not pushed).

## 2026-11-26 — Extra TESS sectors and caveat checks for the 8 (diagnostic; v2 unchanged)
- PR #5 merged (9e6e816). Pushed fab65fd to report-cards (this also pushed its parent 0cbf0de).
- scripts/extra_sector_secondary.py: every TESS sector of each star (SPOC 2-min > TESS-SPOC FFI >
  QLP), secondary measured per sector with the report-card method (local baseline, red-noise
  null). Two fixes after the first run, both documented in the script header: QLP's own quality
  flag (scattered-light glitches of 10⁴–10⁵ ppm in S34/S35), and a transit finder that searches
  ±0.45 P (ExoFOP ephemeris had drifted ~0.8 d for 4694.01). First-run output is in the untracked
  results/extra_sectors_2026-11-26/ (deletion was blocked by a safety check; superseded);
  final results: results/extra_sectors_2026-11-26_r2/ (combined.csv).
- Secondary in sectors NOT used by v2 (independent): 3265.01 1693 ± 238 ppm (7.1σ, 6/6 sectors
  positive); 3200.01 767 ± 203 (3.8σ, 4/4); 4842.01 487 ± 171 (2.8σ, 4/4); 3395.01 588 ± 253
  (2.3σ, 4/5); 4855.01 684 ± 293 (2.3σ, 4/5); 4694.01 1481 ± 801 (1.8σ, 2/2); 3709.01
  1198 ± 756 (1.6σ, 2/2). All extra-sector depths remain far above each planet limit.
  4273.01 (size flag) crashed after 3 QLP sectors (lightkurve table index error); its QLP
  secondaries are −0.5 to −1.8σ (none).
- scripts/caveat_checks.py → results/caveat_checks_2026-11-26/:
  - 4694.01: b grid — b ≥ 0.9 all within Δχ² ≤ 1.2 of the best (1.2); b ≤ 0.8 disfavoured
    (Δχ² ≥ 6.4). Planet limit 132 ppm at b = 0.9, 1,112 ppm at b = 1.2; combined secondary
    2,447 ± 576 ppm is above both.
  - 4855.01: depth vs aperture (corrected for expected dilution) rises from ~4.4k (1 px) to
    ~5.9k ppm (3 px) in S62 — consistent with the ExoFOP "depth aperture correlation" comment;
    could be contamination beyond ~1–2 px or the simple PSF model. Unresolved.
  - 4273.01: dilution-corrected depth in small apertures ≈ 13.5–14.5k ppm (SPOC crowding
    correction OK). Gaia DR3 radius 1.87 R☉ (GSP-Phot) / 2.18 (FLAME) vs TIC 2.23 → Rp 2.15–2.56
    R_Jup: the size flag holds only for the larger radii; hot (Teff ≈ 6,860 K), irradiated host.
    Not robust.

## 2026-11-26 — Final tiers (Julien); difference-image go/no-go pre-registered
- 4273.01 dropped from the strong list: "not robust: radius straddles the 2.5 R_Jup limit; hot
  star; no secondary".
- Tiers (diagnostic, for now): strong = 3265.01, 3200.01, 4842.01, 4694.01; moderate = 3395.01,
  3709.01; weak = 4855.01. Key evidence: the secondary eclipse in independent sectors
  (results/extra_sectors_2026-11-26_r2/combined.csv).
- Pushed a19db60 to report-cards.
- v3 difference-image go/no-go: scripts/diffimage_gonogo.py. Criteria written in its header
  BEFORE running: dev3 planets (92 testable) + dev3 NEB controls; GO if ≥ 90% of detected planets
  within 0.5 px AND ≤ 10% beyond 3σ; partial GO (empirical floor) if only accuracy passes;
  else NO-GO. Dev data only; blind_v2 untouched.

## 2026-11-26 — Difference-image go/no-go result (rule committed in dfec5cf before the run)
- dfec5cf pushed to report-cards during the run (commit made 22:20 UTC, before the run started;
  the criteria file was not changed after).
- Result (results/diffimage_gonogo_2026-11-26/GONOGO.md): 92 dev planets, 79 detected; accuracy
  100% within 0.5 px (≥ 90% ✓); error calibration 29.1% beyond 3σ (≤ 10% ✗) → **PARTIAL GO: use
  the empirical floor 0.19 px (4.0″)**. Median planet offset 0.09 px. NEB controls: 21 tried, 20
  detected, 90% beyond the floor.
- Floor applied to the 22 survivors (results/diffimage_2026-11-26/floor_applied.csv): the 4 strong
  candidates are within the floor in every sector. 6490.01 (0.38 px) and 6045.01 (0.21 px) are
  beyond it (consistent with their v2 centroid flags); 3333.01 / 2904.01 (neighbour flags) beyond
  it; 6569.01 0.37 px beyond it; 4855.01 S63 0.23 px beyond it.
- PAPER_NOTES M9 added. One-pagers updated (private).

## 2026-11-26 — Off-target check for 6490.01 / 6045.01 (diagnostic)
- Pushed 166fe68 to report-cards.
- Gaia DR3 stars near the difference-image source positions (results/diffimage_2026-11-26/
  offtarget_gaia.csv): no star at the measured offset (6490.01: 7.4″ NW; 6045.01: 4.0″ NE) is
  bright enough to produce the observed depth (needed eclipse depths 540–1,200%). Bright-enough
  neighbours lie 15–24″ away in other directions. → No "off-target source" category added; both
  remain unresolved (6045.01 is at the floor; SG1 rules out deep eclipses on its neighbours).

## 2026-11-26 — Expert-review checks for the 4 strong candidates (diagnostic; v2 unchanged)
- scripts/review_checks.py → results/review_checks_2026-11-26/ (method + catalogue densities in
  the header).
  - Density/duration (b grid, since v2's a/Rs–b covariance errors are huge; v2's own density
    check did not run for 3265.01/3200.01/4842.01 for lack of catalogue values, WEAK for 4694.01):
    4842.01 — transit ρ* ≥ 0.34 g/cm³ at any b (Δχ² ≤ 1.3 across b) vs catalogue 0.05–0.13
    (giant; TIC R 3.0, Gaia parallax → R ≈ 2.4); expected T14 ≈ 8.6 h vs 2.35 h → strong mismatch
    (Julien's numbers confirmed at b = 0: 3.98). 3200.01 — ρ* ≥ 0.88 vs 0.25–0.76 → mild (1.2–3.5×).
    4694.01 — ρ* ≥ 0.82 vs 0.41–0.55 → mild (1.5–2×). 3265.01 — consistent at b ≥ 0.95.
  - Ellipsoidal per sector (trend terms included): none significant. 4694.01 −667 ± 389 ppm (1.7σ,
    right phase); earlier ~900 ppm came from a fit without trends → not counted as support or
    caveat. 4842.01 +103 ± 147 vs ≥ 1,160 expected for a stellar companion of the giant → rules out
    a star orbiting the giant.
  - Secondary vs a companion of size k·R1 on the target: 4842.01 needs Teff ≈ 4,300 K (R ≈ 0.7) vs
    0.10–0.12 R☉ allowed → blended EB; 3265.01 likewise (≈ 4,200 K vs 0.09–0.12) → blended EB;
    3200.01 consistent with an M dwarf (~3,100 K, ~0.2 R☉; predicted ~750 vs observed 824 ppm) →
    EB on target; 4694.01 not applicable (grazing).
  - 4842.01 QLP vs SPOC secondary: 1.9σ difference (noise); dilution explanation withdrawn.
  - 3200.01 Gaia RUWE 15.6 (unresolved binary); 3265.01 no Gaia parallax solution.
  - 4694.01 neighbour TIC 50745125 (Tmag 10.94) 62″ = 3.1 px ESE; dimming on the target (0.06 px).
- report_cards.py: optional two-step label (final_label); the 4 cards regenerated in
  results/report_cards_2026-11-26_v2labels/ (numbers identical to the originals; only 4842.01's
  label changed: "Initial rule: CONTAMINATION → Final: SURVIVES (timing test)").
- Private: one-pager v2 texts and strong_candidates_review_v2.pdf (v1 kept).

## 2026-11-26 — v3 list doc
- Pushed 56fb856 to report-cards.
- docs/v3_list.md started (living v3 list; v2's frozen list + additions). New item (Julien):
  density check must report when it can't run (own status) and fall back to Gaia/TIC radius and
  mass. Finding: in the hunt, v2 left the density status blank with detail "no catalog data" for
  388 of 2,397 tested targets (16%); 324 of these ended as "PC (some checks weak or not run)".

## 2026-11-27 (night) — v3 multi-sector detection threshold simulation started
- sims/multisector_threshold_sim.py (committed before running): 2 and 4 sectors × white / white +
  red noise; 1,000 noise-only stars + 250 faint planets per configuration (fixed seeds). Measures
  the SNR the prototype multi-sector search returns on noise (false-alarm curve) and on faint
  planets. Reports thresholds at FAR 5% / 1% / 0.25%; which FAR to adopt is Julien's decision.
  (Nov 24 prototype: noise passes SNR 7.1 in 8% (2 sectors) / 18% (4 sectors), white noise only.)
- CPU only, no downloads (disk at 7.7 GB free, below the 8 GB floor).

## 2026-11-27 (morning) — multi-sector threshold simulation finished
- 5,000 simulated stars, no crashes. Results: sims/multisector_threshold_sim_results_2026-11-27.md;
  per-star CSV results/multisector_threshold_sim_2026-11-27.csv.
- White noise: SNR 7.1 → 17–18% false alarms. 1% FAR needs SNR 8.38 (2 sectors) / 8.15 (4);
  faint planets kept 93% / 99%.
- White + red noise (assumed level, not measured): 100% false alarms at 7.1; 1% FAR needs ~29;
  faint planets kept 18% / 44%. The v2-style SNR ignores correlated noise.
- No threshold adopted. Decision for Julien: measure real red noise on dev data, and/or make the
  v3 SNR red-noise aware, then re-run.

## 2026-11-27 — Julien's decisions: red noise, disk, branches, pushes
- Pushed c2580e5, c656611, b4f0add, b7af99a to report-cards (approved).
- Disk (approved): deleted 113 go/no-go pixel files (5.44 GB, dev controls only; survivors' 40
  files, 1.95 GB, kept; light curves untouched) and ran `conda clean --all` (~0.9 GB; the rest of
  pkgs/ is in use by environments and conda keeps it). Free: 7.7 → 14 GB.
- PAPER_NOTES L6 (limitation): v2's detection SNR assumes white noise.
- Red noise, step 1: scripts/rednoise_snr.py (Pont et al. 2006 / Winn et al. 2008 time-averaging
  beta from out-of-transit bins of 0.75–1.25 × T14; SNR_red = SNR_white / beta, beta ≥ 1).
  Validation sim sims/rednoise_snr_sim.py with pre-registered criteria V1–V3 (committed before
  running); running on the same 5,000 stars as the threshold simulation (alpha 0.5, tau 1 h).
- Red noise, step 2: scripts/measure_rednoise_dev.py on 251 dev stars (dev3 + dev2/v1/known; no
  blind_v2 star, asserted), plus sim alpha calibration; level choice pre-registered (median and
  90th-percentile beta at 2 h bins).
- Branch cleanup (approved): local report-cards created at the current commit, tracking
  origin/report-cards (4 local commits ahead, unpushed). Deleted locally and on GitHub:
  hunt-v2-results, hunt-prep, readme-doi, readme-v2, v2-vetting (all contained in main or
  report-cards; checked first). Kept: main, report-cards, tags v2-freeze (46b253d, in main) and
  hunt-v2-results-2026-11-26 / -r2 (36ec26c, in main). All 37 commit hashes named in DEVLOG are
  reachable from GitHub main or report-cards.

## 2026-11-27 (midday) — red-noise results
- Real red noise on 250 dev stars (results/rednoise_dev_2026-11-27/SUMMARY.md): beta at 2 h bins
  median 1.00, 90th percentile 1.61 → simulation alpha 0.091 (typical) / 0.292 (pessimistic), by
  the pre-registered mapping. The earlier assumed alpha 0.5 was stronger than the dev 90th pct.
- Red-noise-aware SNR validation (alpha 0.5; same 5,000 stars, snr_white reproduces the earlier
  run exactly): **FAIL** by the pre-registered rule. V1 pass (no white-noise penalty); V2 fail
  (FAR-1% threshold red vs white +83% / +79%; was +240%); V3 fail (30% / 37% false alarms at the
  white threshold). Not adopted. Likely cause (not tested): the search keeps the deepest dip over
  many trial phases, which red noise makes worse than the average-bin beta captures.
- Threshold at the measured levels (sims/rednoise_threshold_measured_levels_2026-11-27.md),
  FAR 1%, v2-style SNR: white 8.38 / 8.15 (2 / 4 sectors; faint planets kept 93% / 99%);
  typical 9.12 / 9.22 (91% / 98%); pessimistic 16.3 / 17.2 (60% / 74%). FAR choice: Julien.

## 2026-11-27 (afternoon) — Julien's decisions on the threshold and red noise
- Provisional v3 multi-sector threshold: FAR 1% (SNR ≈ 9.1–9.2 at the typical measured level).
  Target 0.25%, only after a larger noise-only run. Pre-registered and committed first (b7786d5):
  sims/large_noise_threshold_sim.py, 10,000 noise stars + 1,000 faint planets per setup
  (2 / 4 sectors × white / typical red alpha 0.091), new seeds ≥ 50,000,000. "Enough false alarms"
  at 0.25% = ≥ 20 noise stars above the threshold and bootstrap 95% interval ≤ 1.0 SNR wide; else
  extend by 10,000. Proposed number = higher of 2 / 4 sectors, rounded up to 0.1. Running
  overnight (6 CPU workers) → results/large_noise_threshold_2026-11-27.csv.
- Failed red-noise-aware SNR recorded as a result: docs/PAPER2_NOTES.md R1 (new file for paper 2
  notes): rules V1–V3, verdict FAIL (V1 pass, V2 +83% / +79%, V3 30% / 37%), what it fixed
  (gap +240% → ~+80%), likely causes (maximum over many trial phases; estimator reads ~0.90 on
  white noise). Not adopted.
- PAPER_NOTES L6 updated with the measured dev red noise (beta_2h median 1.00, 90th pct 1.61;
  FAR at SNR 7.1: 39–43% typical, 99.5–99.9% at the 90th pct).
- Two-tier threshold for noisy stars: design note docs/design_two_tier_threshold.md (NOT run;
  waiting for Julien). Proposes tiers by each star's beta_2h: ≤ 1.15 normal, 1.15–2.0 strict, > 2.0
  no claim (8% of dev stars; needs Julien's OK since it is a third bucket).

## 2026-11-27 (evening) — two-tier design frozen
- Julien approved the three buckets (beta_2h ≤ 1.15 normal, 1.15–2.0 strict, > 2.0 no claim) with
  two additions: A1 conservative assignment (tier by beta + sigma_beta, sigma_beta = beta·√(1.36/M);
  formula checked on the existing sim calibration: 5.0% predicted vs 4.2–5.7% measured); A2 tier-3
  stars searched, signals listed separately as low-confidence, never claimed.
- Design frozen (docs/design_two_tier_threshold.md) and rules committed in
  sims/two_tier_threshold_sim.py before any run (calibration 44,000 stars at edge alphas
  0.153 / 0.402; validation 28,000 on a dev-like mix; criteria T1–T3). Queued to run after the
  large threshold run, one CPU job at a time.

## 2026-11-27 (night) — large noise-only threshold run finished
- sims/large_noise_threshold_sim.py, 44,000 stars, 0 failed searches (4.0 h, 6 workers);
  results/large_noise_threshold_2026-11-27.csv, summary sims/large_noise_threshold_results_2026-11-27.md.
- Typical level (alpha 0.091), 2 / 4 sectors: FAR 1% at SNR 9.22 / 9.27 (faint planets kept
  90.8% / 98.3%); FAR 0.25% at 9.96 / 9.95 (87.3% / 97.3%; bootstrap 95% 9.70–10.17 / 9.74–10.19;
  25 noise stars above each). The pre-registered "enough false alarms" test for 0.25%: YES.
- Proposed (by the pre-registered rule, not adopted): FAR 1% → SNR 9.3; FAR 0.25% → SNR 10.0.
  Agrees with the 1,000-star run (9.12 / 9.22 at 1%). White-only reference: 8.47 / 8.45 at 1%.
- Two-tier calibration held (Julien: Mac restart tonight); not started.

## 2026-11-27 (after restart) — Julien: threshold adopted
- Pushed 5574053 to report-cards (approved).
- Decision (Julien): adopt the 0.25% false-alarm rate; v3 multi-sector detection threshold = SNR 10.0
  (normal tier). Recorded as docs/v3_rules.md R1 (new file for adopted v3 rules; v2 rules untouched).
- Flagged for Julien, not decided: the frozen two-tier design calibrates the normal tier at its edge
  (alpha 0.153), which will likely give a number above 10.0; which one applies is his call after
  the calibration.
- Queue resumed after this commit: two-tier calibration → validation → summary, one job at a time,
  Mac kept awake (caffeinate).

## 2026-11-28 (00:00) — two-tier calibration + validation finished: PASS
- Rules: 413f7bb (pushed before the run). Results: sims/two_tier_threshold_results_2026-11-27.md;
  results/two_tier_calibration_2026-11-27.csv (44,000), results/two_tier_validation_2026-11-27.csv (28,000).
- Calibration (edge alphas 0.153 / 0.402): tier thresholds normal 10.8 (FAR 1%) / 11.6 (0.25%); strict
  23.0 / 25.5. sigma_beta formula matches the measured spread (5.1% vs 5.3%, 3.6% vs 3.8%).
- Validation on a dev-like mix, tiers from each star's own measured beta: PASS (T1, T2, T3 everywhere).
  Overall false alarms 0.00–0.10% (well under the target: conservative). Faint planets claimed 61–80%
  vs 0–9% for one single threshold at the same false-alarm rate. Tier shares 69–71 / 21–23 / 8–9%.
  Planets that push their own star into a stricter tier: 4.7% (2 sectors), 2.5% (4). Tier-3 pure
  noise listed (low-confidence list): 3.7–5.0%.
- Post-hoc, for information only (not a gate): Julien's adopted 10.0 applied to the normal tier of the
  same validation stars gives normal-tier false alarms 0.33% (2 sectors) / 0.24% (4), planets kept
  89% / 97%; the edge-calibrated 11.6 gives 0.01% / 0.00%, planets kept 82% / 94%.
  Normal-tier number (10.0 vs 11.6): Julien's decision.

## 2026-11-28 — blind_v3 LOCKED (before any further v3 development)
- `python sampling.py blind3` (code 342a570): data/blind_v3.csv, 100 FP + 100 CP/KP, random_state=5,
  snapshot data/toi_2026-11-26.csv, same cuts as before (P 0.5–10 d, depth > 2000 ppm, one TOI per star).
- Excludes every star used so far (3,384 TICs: v1, 13 known hosts, blind_v2, dev_v2, dev_v3, the whole
  hunt list, and any star named in results/ or private/ tables). Not inspected, not printed, not run.
- Fingerprint: data/blind_v3.fingerprint.txt — md5 1cfefce0177c29f144b6cf3d08a256eb.
- Unused matching stars left: 267 FP, 406 CP/KP.
- Not pushed (Julien to approve).

## 2026-11-28 (night) — v3 design notes; sibling-pool download started
- docs/design_v3_vetting.md (15f143b): design notes (a) odd/even for variable stars, (b) secondary robust
  to variability, (c) pixel check as a vetting step (0.19 px floor), (d) Gaia upgrades + explicit
  CANNOT_RUN, (e) three-way verdict, (f) FP type labels + new-EB list. Each with physics, validation
  simulation and pass/fail rules. Not built, not run. Decisions D1–D4 for Julien.
- Sibling-pool download (docs/sibling_pool_definition.md, c1b3f11): 1,356 stars, CP/KP hosts first, most
  sectors first; download only, 2-min SPOC light curves; 120 s per-file limit, 3 attempts, watchdog,
  stop at < 20 GB free. Watchdog fix 00:12: stall now judged from the per-star status file (the log is
  written every 25 stars, which can exceed 30 min on 40-sector stars); restart was clean (resumable).

## 2026-11-28 (morning) — Julien's decisions
- Pushed the 7 commits (380549c … e0aec49) to report-cards, incl. the blind_v3 lock 3fea7cb (committed
  2026-11-27 23:52 PST), so its timestamp is public before further v3 development.
- v3 thresholds (docs/v3_rules.md R2; R1's 10.0 superseded for the normal tier): normal tier SNR 11.6
  (edge-calibrated, as the frozen design specified); strict tier 25.5 (FAR 0.25%); tier 3 listed only.
  Design (e): normal-tier signals with SNR 10.0–11.6 → "needs follow-up" (not claimed, not discarded).
- D1: blind_v2 is now v3 development data (its 8 losses may be studied; no accuracy claims from it).
  The rule "never use blind_v2 for v3 dev work" ends here; blind_v3 is the v3 blind test.
- D2: build order Gaia (d) → secondary (b) + odd/even (a) → pixel check (c) → (e), (f).
- D3: strong failure = ~5σ (0.1% false rate) per check.  D4: pixel files in batches, OK each time.
- Sibling download continues to its 20 GB floor. Gaia build starts tomorrow during the day.

## 2026-11-28 — v3 (d) Gaia checks built and validated on dev data (PASS)
- Julien's go-ahead (D2: Gaia first). Rules and code committed before any Gaia fetch (4dab440):
  scripts/gaia_v3.py, tests/test_gaia_v3.py. Snapshots: data/gaia_dev_2026-11-28/ (618559d, 300 KB).
  The ESA Gaia archive was down for maintenance; the same DR3 tables came from VizieR's CfA mirror.
  Fetch-only fixes after timeouts (one star per request, fewer columns, match distances in arcsec);
  no rule changed.
- 493 dev rows (233 planets, 260 FPs; incl. blind_v2 as dev data). blind_v3 asserted absent, never queried.
- Validation PASS (V1, V2, V5): TIC vs Gaia radius median |ln| 0.035, 90th pct 0.111 (TIC radii come
  from Gaia DR2, so not independent); planets lost to density/size 5 → 5; every check has a status
  and reason on every row.
- Coverage (V3): density runs on 87% → 92% of rows that have a fit (79% → 84% of all rows; the rest
  are 45 rows without a v2 fit and 26 faint stars without Gaia parameters). Design expected > 95%:
  not reached.
- Fallback effect: 8 more FPs fail density/size, 0 planets.
- Flags (V4), planets vs FPs: RUWE > 1.4 5.6% vs 27.7% (5×); Gaia binary at the period 0.4% vs
  5.4%; Gaia binary at another period 0.4% vs 6.5%; radius mismatch 0% vs 1.2%. All "useful".
- Problem found: the binary check FAILs WASP-18 b (known planet). Gaia DR3 has an SB1 orbit at the
  planet's period with K1 1.9 km/s — that is the planet's own pull (WASP-18 b is ~10 M_Jup). The
  pre-registered "K1 > 1 km/s = too large for a planet" is wrong for massive hot Jupiters. Not
  changed on the same data; a fix (e.g. companion minimum mass from K1, P and the stellar mass,
  FAIL only above the hydrogen-burning limit ~80 M_Jup) needs Julien's decision and a new
  committed version.

## 2026-11-28 — Gaia G2 version 2: companion-mass rule (Julien)
- Julien: replace "K1 > 1 km/s" with the minimum companion mass (Gaia K1, P, e, star mass; Monte Carlo
  3σ lower bound): > 80 M_Jup FAIL; > 13 M_Jup "likely brown dwarf: needs follow-up" (feeds (f));
  SB2 at the period FAIL (luminous companion). Rules committed before the re-run (6db21d2); extra
  orbit/mass columns fetched after (data/gaia_dev_2026-11-28/*_g2v2.csv).
- Re-run on all 493 dev rows (results/gaia_v3_dev_2026-11-28_g2v2/): validation still PASS (V1, V2, V5).
  - Planets lost to G2: 0 (v1: 1, WASP-18 b). Planets lost to G2/density/size: 5 (all density/size, as v2).
  - FPs caught by G2: 11 (9 stellar SB1 companions, 2 SB2); 7 of them not caught by v2. FPs caught by
    G2/density/size but not by v2: 12. Labelled "likely brown dwarf: needs follow-up": 3 FPs (M2 sin i
    medians 84–100 M_Jup, lower bounds 59–78 — probably low-mass stars, but not proven at 3σ).
  - WASP-18 b: M2 sin i 10.5 M_Jup (3σ lower bound 7.2) → PASS (published ≈ 10.4 M_Jup).
  - Other heavy hot Jupiters (KELT-9 b, WASP-33 b, HAT-P-7 b, WASP-121 b, WASP-19 b, WASP-43 b,
    WASP-100 b): no Gaia orbit solution → PASS. Only WASP-18 b's pull is large enough for Gaia.
- Pixel-file plan (Julien, D4 detail): process-and-delete in batches (~5 GB working space), 2 sectors
  per star for vetting; full pixel files kept only for flagged candidates; each batch needs Julien's OK.

## 2026-11-28 — Sibling-pool download FINISHED (12:54; not stopped by the 10 GB floor)
- All 1,356 pool stars checked: 881 with ≥ 6 sectors of 2-min SPOC data downloaded (880 complete, 1
  missing one file); 270 fewer than 6 sectors (nothing downloaded); 205 no 2-min SPOC data found
  (all PC-only hosts; some may be MAST overload glitches — a retry pass is cheap).
- CP/KP hosts: 266 complete + 1 partial, 21 below 6 sectors. PC-only: 614 complete, 249 below 6, 205 none.
- 17,166 files (~34 GB). ~/.lightkurve now 43 GB; 13.2 GB free.

## 2026-11-28 — v3 (b) secondary and (a) odd/even: built, validated — both NOT adopted as is
- Rules committed before results: (b) e2ebc9b, (a) cfed14a. Dev light curves re-prepared with the frozen
  v2 pipeline (scripts/v3_dev_prep.py; 448 testable rows, reproduce stored v2 statuses 100%).
- (b) sim (975ebb7): rule 1 PASS — planets falsely failed 0.2% (v2 4.0%; spotted P_rot < 2 d: 0% vs 16%).
  Rule 2 FAIL — strong circular EBs caught 75% (v2 25%; target 90%). Causes: (i) on orbits < ~2 d the
  null exclusion (4·T14/P around transit and phase 0.5) leaves no room → CANNOT_RUN for 23% of stars;
  (ii) rule 2's subset (≥ 2× limit, ≥ 5σ white) is unreachable with the 3σ FAIL margin chosen for D3.
- (a) sim (5fccd47): rule 1 FAIL — planets 1.5% (v2 5.1%); rule 2 FAIL — quiet EBs 74% (v2 89%); rule 3
  PASS (68%). Causes: same short-period null problem (10% CANNOT_RUN); planet z spread 1.5× the null's —
  likely because cleaning masks real transits but not the fake null positions (null too quiet).
- Dev (rule 4): (b) FAIL — 0 known planets newly failed, but WASP-18, KELT-9, WASP-33 CANNOT_RUN
  (short period). (a) PASS. Verdict level: planets lost 18 → 17 ((b)), 18 → 18 ((a)), 17 ((a)+(b));
  FPs caught 115 → 106 / 111 / 102 of 218. blind_v2 planet losses (9 rows with a FAIL in the stored
  file): 6 still lost with (a)+(b); the 3 "recovered" are odd/even losses, 2 of them only because v3
  could not run.

## 2026-11-28 — Julien's decisions on (b)/(a) v1; blind_v2 count reconciled; D3 corrected
- Julien: "Yes, write version-2 rules for (b) and (a), committed before any re-run, tested on new
  simulated stars (new seeds)": shorter windows on short orbits (as the report cards); (b) target from
  physics; (a) fake positions cleaned like the real transits. Also: D3 — "my error. Keep the 0.1%
  false-failure rate per check, measured in simulation; drop '5σ' from the record."
- **D3 corrected:** strong failure = 0.1% false-failure rate per check, measured in simulation. "~5σ"
  dropped (design note updated). 0.1% ≈ 3.09σ one-sided ((b)), 3.29σ two-sided ((a)).
- **(b) v1's rule 2 was unreachable, logged plainly:** it asked ≥ 90% catches of secondaries ≥ 2× the
  planet limit at ≥ 5σ (white), but v1 FAILs only if depth − 3σ > limit; at depth = 2× limit that needs
  ≥ 6σ even before noise. No method meeting v1's FAIL rule could pass that target.
- **blind_v2 planet losses: 8 is right.** The stored file has 9 blind planets with a FAIL; the 9th is
  the one period-mismatch planet (v2 found a different period, SNR 1.8 there), which dev_set.summary
  counts as not testable (as for every dev run). The v1 comparison script (v3_dev_checks.py) did not
  apply that exclusion; fixed (period-mismatch rows now excluded). Paper: 91/99 testable kept (92%),
  8 lost (5 odd/even, 2 density, 1 size), plus 1 period mismatch; strictly 91/100 (91%). Outline updated.
- Pushed the 6 local commits (e2ebc9b … b0621ea) with OK (Julien wrote "7"; there were 6).

## 2026-11-28 — (b) and (a) VERSION 2: method and rules committed before any v2 result
- Code: scripts/v3_lc_checks.py `secondary_v3b`, `oddeven_v3b` (v1 functions kept unchanged).
  Rules: sims/secondary_v3b_sim.py (seeds 130M+), sims/oddeven_v3b_sim.py (seeds 140M+); 5,000
  planets + 2,000 EBs each (5,000 needed to measure a 0.1% rate). Dev: scripts/v3_dev_checks.py
  secondary2 / oddeven2; prep scripts/v3_dev_prep.py --raw saves uncleaned light curves + the exact v2
  cleaning settings and checks re-cleaning reproduces the saved cleaned light curve bit for bit.
- Both: report-card window (2·T14) when T14 > P/20; events' own points dropped from other fits so
  fake positions need only 1.25·T14 clearance; on short orbits σ = max(fake-position spread,
  event-to-event scatter).
- (b): joint fit of baseline + eclipse shape (unbiased full depth); FAIL if depth − 3.09σ > limit.
  Rule 2 from physics: quiet circular EBs ≥ 2× limit and ≥ 10σ_true caught ≥ 90% (derivation in header).
- (a): each fake event set measured on a light curve re-cleaned with the fake events masked like the
  real transits; phase-0.5 exclusion dropped. Rule 2 from physics: quiet EBs Δ ≥ 6σ_true caught ≥ 90%.
- Rule 1 (both): planets falsely failed ≤ 0.2% of 5,000 overall (consistent with 0.1%), ≤ 0.5% per
  subgroup. New rule: CANNOT_RUN ≤ 5% (all and short orbits).
- Before this commit (development only, disclosed): (i) σ/σ_true checked on 48 old-seed (v1) simulated
  quiet planets to set the 10σ / 6σ derivations (σ̂ ≈ 0.8–1.2 σ_true for (b), 0.8–1.4 for (a));
  (ii) a code smoke test on WASP-18, HAT-P-7, KELT-9, WASP-33 (all PASS both checks). No rule was
  changed after (ii). Also fixed: v1 (a) printed D in flux units as "% of depth" (z unaffected).

## 2026-11-28/29 (night) — v2 dev results; pixel check (c) built, not run
- Pushed 8c2cd57, ea95ded, f19006f (approved). 205 'search_failed' stars re-checked: all searched cleanly, all 0
  two-minute sectors (no hidden MAST errors).
- Dev prep with uncleaned light curves: 448/448 stars re-clean exactly; 45 errors = no 2-min data (as before).
- (b) v2 dev (6ed1def): dev rule PASS, 0 known planets newly failed; WASP-18, KELT-9, WASP-33 PASS.
- (a) v2 dev (4a5921e): dev rule PASS, 0 known planets newly failed; verdict-level planet losses 11 → 4/223.
- Pixel check (c): code, tests (14 v3 tests pass), simulation with pre-registered rules and the dev
  driver (refuses to run without --approved) written. Choices made while building are listed in
  docs/design_v3_vetting.md (c). Code test: pointing jitter dominates position scatter (0.05 px/cadence →
  ~0.17 px); settings kept as designed. Full simulation and dev run wait for Julien's OK.
- D3 open-question text: "≈ 5σ" removed (Julien's correction).
- (a) v2 simulation (new seeds 140,000,000+; finished 00:19): rules 2–4 PASS, **rule 1 FAIL** — planets
  falsely failed 25/5000 = 0.5% (95% 0.3–0.7%; limit ≤ 0.2%; v2 pipeline 4.3%); quiet and spotted
  subgroups 0.6% (limit ≤ 0.5%). z spread on quiet planets 0.98 (calibrated core), so the excess is in the
  tails. Recorded as is: no rule, threshold or setting changed, no re-run (Julien's instruction). (a) v2 is
  therefore NOT adopted as is, although its dev rule passed (0 known planets newly failed).

## 2026-11-29 — Julien's decisions: (b) v2 adopted; (a) one final attempt; pixel simulation and dev run
- Pushed 6ed1def … 6fd1c70 (approved).
- **(b) secondary eclipse version 2 ADOPTED for v3** (all pre-registered rules passed). Trade-off, logged as
  asked: at verdict level (all other v2 checks kept) v3 (b) catches 104/212 dev false positives vs v2's
  110/212, with the same planets lost (11/223). On its own it fails 13 FPs vs v2's 26, because v2's
  secondary falsely fails ~4% of simulated planets and v3 (b) 0.06%.
- (a) v2 failed rule 1 (recorded 6fd1c70). Julien: one final version 3 aimed only at the rare large
  outliers, same 5 rules and limits, new seeds, committed before running; if v3 fails any rule, v3 freezes
  with v2's odd/even check and there are no further attempts.
- Pixel check (c): the 4 build choices approved. Full simulation run started 08:46. Dev-star run tonight,
  process-and-delete, batches of about 2–3 GB, at least 8 GB free.
- (a) version 3 committed before any run (sims/oddeven_v3c_sim.py, header has the fix, reason, rules, seeds):
  only change = FAIL cut |z| ≥ 4.47 instead of 3.29. Diagnosis on the version-2 (old-seed) stars: failures are not
  single bad transits and not only low σ (a perfect noise floor still leaves 0.26%); z has heavier tails than a
  Gaussian. D3 = 0.1% measured in simulation, so the cut is the 95% upper bound of the measured 99.9th percentile of
  |z| (4.04; bootstrap 3.68–4.47). Rejected: Student-t cut from independent fake windows (kills catches). Same 5 rules,
  same limits, new seeds 160,000,000+. "If v3 fails any rule, v3 freezes with v2's odd/even check and there are no
  further attempts." Code check on one old-seed star only (reproduces version-2 z exactly).
- Pixel dev run prepared: scripts/v3_pixel_dev_batches.sh (batches of 25 stars ≈ 2.4 GB of pixel files at
  ~49 MB/file, each star's files deleted before the next; 25-min stall watchdog; driver stops below 9 GB
  free). One-star test on WASP-18 (index 0, ~100 MB downloaded and deleted): PASS, 0.01 / 0.04 px from target,
  30 s. Full run scheduled to start 20:00 tonight (~4 h).
- Pixel check (c) simulation (rules committed in 22f647b; seeds 150,000,000+; finished ~09:20): **rule 1 FAIL** —
  planets falsely failed 38/1000 = 3.8% (limit ≤ 1%); rule 2 PASS (NEBs ≥ 0.4 px, S/N ≥ 10 in both sectors: 97.9% of
  240); rule 3 PASS (correct source 96.9% of 522 caught NEBs). 34 of the 38 planet FAILs had one sector below
  S/N 5, i.e. they failed by the "1 of 1 usable sector, offset ≥ 0.5 px" rule. Planets: 174 PASS, 396 WEAK, 392
  CANNOT_RUN. 1 NEB errored (PSF fit did not converge in the unchanged go/no-go measurement code). Recorded as is,
  nothing changed or re-run. Summary formatting: to_markdown needs the uninstalled 'tabulate' package, so the
  summary prints plain tables instead (formatting only).
- Julien (2026-11-29): pixel dev run tonight at 20:00 as planned, saving each sector's raw measurements
  (scripts/v3_pixel_dev.py now writes sectors.csv and scores version 1 and 2). Pixel check version 2 committed before
  any run (sims/pixel_v3b_sim.py): one change, single-usable-sector stars at most WEAK, FAIL needs ≥ 2 usable sectors
  off target; reason: 34/38 version-1 planet FAILs came from that path. Same 3 rules and limits, same jitter, new
  seeds 170,000,000+. "if v2 fails any rule, the pixel check is left out of the v3 verdict and appears only as
  supporting evidence on candidate reports; no further attempts." Code check: version-1 results reproduce exactly.
- Pixel check version 2 simulation (seeds 170,000,000+): **all 3 rules PASS** — planets FAIL 4/1000 = 0.4% (≤ 1%);
  NEBs ≥ 0.4 px with S/N ≥ 10 in both sectors caught 98.7% of 224 (≥ 85%); correct source 99.7% of 372 (≥ 80%).
  Cost of the change: all NEBs caught 37% (version 1: 52%); single-sector cases now WEAK. Planets: 193 PASS,
  431 WEAK, 372 CANNOT_RUN (mostly S/N < 5). Nothing changed after the result. Dev re-check (rule 4, reported
  only) runs tonight.
- (a) version 3 dev comparison (8a47b54): dev rule PASS. Simulation still running.
- (a) odd/even version 3 simulation (seeds 160,000,000+, 7,000 stars, 0 errors): **rules 1–4 PASS**; with the dev
  rule (8a47b54) **all 5 rules PASS → version 3 adopted for v3**. Planets falsely failed 2/5000 = 0.04% (≤ 0.2%);
  worst subgroup resonance 0.1% (≤ 0.5%). Quiet EBs Δ ≥ 6σ caught 98.9% (≥ 90%); spotted EBs Δ ≥ 20% caught 66.0%
  (≥ 50%); CANNOT_RUN 0.1%. Cost: overall EB catch rates are lower than v2's pipeline check (quiet 74% vs 89%,
  spotted 43% vs 57%), but v2's own check falsely fails 4.5% of planets. Nothing changed after the result.
- Julien (2026-11-29, 16:30): pixel dev run started now instead of 20:00 (same settings; 16:33, ~50 s per star,
  done ≈ 23:00). (e) three-way verdict and (f) labels written, NOT run on dev stars: scripts/v3_verdict.py,
  scripts/v3_eb_xmatch.py (catalogue snapshots), scripts/v3_dev_rerun.py (refuses without --approved),
  scripts/v3_overnight_rerun.sh (starts the rerun when the pixel run ends; only after Julien's OK); rules in
  sims/verdict_v3_rules.md, committed before any run; 10 unit tests, including an exhaustive check that a pixel
  WEAK never makes a likely false positive. Not yet built: the (e) and (f) simulations (rules 1–3 of each).
- (e) version 2 (Julien, 2026-11-29, before any verdict run): changed after seeing single-check WEAK rates on dev
  stars, before any verdict results. Likely FP still needs a strong failure. Needs follow-up = secondary or
  odd/even could not run, v2 grazing / neighbour-depth FAIL, or SNR / tier below the candidate level (normal
  < 11.6 incl. the 10.0–11.6 band, strict < 25.5, tier 3, tier not measured). Pixel WEAK and CANNOT_RUN, density
  WEAK, RUWE and the other soft warnings are flags on the report (verdict.flags) and never block a planet
  candidate. All pass/fail rules and limits unchanged (sims/verdict_v3_rules.md). Tests updated: exhaustive
  check that pixel WEAK / CANNOT_RUN never change the class, so never give "likely false positive".
- Main-sequence radius table: the from-memory table is replaced by Mamajek's "A Modern Mean Dwarf Stellar Color and
  Effective Temperature Sequence", version 2022.04.16, downloaded 2026-11-29 from
  https://www.pas.rochester.edu/~emamajek/EEM_dwarf_UBVIJHK_colors_Teff.txt (md5 afa3e0c8b249e8b9511b917c03aceb84),
  saved in data/mamajek_2026-11-29/; cite Pecaut & Mamajek (2013, ApJS 208, 9). 112 rows with a radius.
- (e) version 2, one more change before the run (Julien, 2026-11-29): a Gaia orbit at the transit period with a
  brown-dwarf minimum mass (3σ lower bound on M2 sin i 13–80 M_Jup, (d) G2 version 2 "likely brown dwarf") now gives
  "needs follow-up" instead of a flag, because the minimum mass already rules out a planet. Stellar-mass orbits stay
  a strong failure; Gaia binary solutions at unrelated periods stay a flag. Everything else unchanged. Tests updated
  (12 pass). The overnight launcher was stopped before the pixel run ended and restarted after this commit.
- Pixel dev run finished 21:35 (448 stars). Technical failure: 3 stars hit dropped network connections while
  downloading, and error rows were written with shifted columns (scripts/v3_pixel_dev.py). Fix: fixed column
  order; errored stars are retried. The 3 error rows were removed and the 3 stars re-run (same code and settings);
  0 errors remain. Rule 4 (reported only): known planets FAIL 2/230 = 0.9% (≤ 3%, met); NEB controls caught
  8/21 = 38% under version 2 (≥ 80%, not met; version 1: 15/21 = 71%, not met). Recorded as is
  (results/v3_dev_pixel_2026-11-29/SUMMARY.md).
- v3 dev rerun ((e) version 2 + (f), 2026-11-29 21:37, approved). Technical failure: 2 stars crashed in the noise-tier
  step (no out-of-transit points left, so beta could not be measured). Fix (scripts/v3_dev_rerun.py): beta not
  measurable → tier 3, which is the existing A1 rule. The whole rerun was repeated (catalogue snapshots reused);
  0 errors, 448 stars scored, 45 not testable. Results recorded as is (results/v3_dev_verdict_2026-11-30/):
  (e) rule 4 PASS (planets → likely FP 2/230 = 0.9%; both by pixel FAIL), rule 5 **FAIL** (dev FPs → likely FP
  76/218 = 34.9% vs bar 47.8% = v2 52.8% − 5 pp [corrected 2026-11-30: scoring bug, first reported as bar 82.2% = v2 87.2%]), rule 6 PASS (follow-up 18.3%); planets → candidate 88.3%.
  (f) rule 5 **FAIL** (label = ExoFOP comment type 34/64 = 53.1%, bar 60%). New-EB list: 26 known EB, 65 possibly
  new EB. Of the 66 FPs v2 caught that v3 does not, 31 are now planet candidates and 35 need follow-up
  [corrected 2026-11-30, first reported as 124 and 70]; 72 of all 85 FP candidates carry flags; the 66's v2 failures
  were mostly size (31), secondary (16), odd/even (12). WASP-18, WASP-19, KELT-9 and
  WASP-33 are tier 3 (beta_2h 2.0–3.4) → needs follow-up. Nothing changed after seeing results.
- (e)/(f) combined simulation built, NOT run (Julien: "build the (e) and (f) simulations and commit their rules,
  but don't run them"): sims/verdict_v3_sim.py, rules in its header (design limits unchanged; "strong signature"
  for (e) rule 3 and the (f) label denominators fixed there). One star model shared by the light-curve and
  pixel checks; 7,000 stars (planet 2,000; EB, BEB, NEB, variable, systematic 1,000 each); new seeds
  180,000,000+; real transit fit per star; Gaia, grazing, neighbour depth, centroid and catalogues not simulated
  (stated). Smoke test (seeds 995,000,000+, not results): ~10 s per star → ~5 h with 4 workers. Found in the smoke
  test and fixed before any run: spotted stars no longer also get dev-drawn red noise (double counting). Open
  for Julien: smoke planets still land in tier 3 more often than dev stars (5/16 vs 10% on dev), driven by the
  spot model (half the stars spotted, rotation 0.5–20 d, amplitude 0.1–3%). The run refuses without --approved.

## 2026-11-30
- Scoring bug (not a rule change): scripts/v3_dev_rerun.py counted any v2 verdict other than the exact text
  "PLANET CANDIDATE" as a v2 false-positive catch, so "PLANET CANDIDATE (some checks weak or not run)" and
  "CANDIDATE WITH WARNINGS" were counted as caught. v2's false-positive verdict is only "LIKELY FALSE POSITIVE"
  (any FAIL, pipeline.vet_star). Fixed; results/v3_dev_verdict_2026-11-30/SUMMARY.md regenerated from the same
  verdicts.csv (nothing re-run): v2 dev catch rate 52.8% (not 87.2%), so (e) rule 5's bar is 47.8% (not 82.2%);
  rule 5 still FAILs (34.9%). The 2026-11-29 entry's numbers corrected in place (marked). The (f) label score is
  unaffected (it compares v3 labels with ExoFOP comments only; SUMMARY unchanged there: 34/64 = 53.1%).
- (e) version 3 (Julien, 2026-11-30; called "version 2" of the redesign in his message; files use version 3 because
  version 2 is the 2026-11-29 flags change). **This design used the dev diagnostics** (fallback scoring, b = 0 sizes,
  flag counts), so the dev set is not an independent test of it. Likely FP = any v3 check FAILs except detection SNR;
  needs follow-up = SNR/tier below the candidate level, secondary or odd/even could not run, Gaia brown-dwarf orbit,
  or ≥ 2 flags; planet candidate = the rest. Dev rules 4–6 kept (rule 5 bar fixed at 47.8%), new rule 7: fewer
  planets called likely FP AND fewer FPs passed as candidate than v2 on the same dev stars. My reading: "SNR in
  the follow-up band" covers normal-tier SNR < 11.6 including below 10.0 (below R2's detection threshold, so not
  a candidate). (f) labels kept as "suggested type". Code: scripts/v3_verdict.py (DEFAULT_VERSION = 3, version 2
  kept for the 2026-11-29 results), scripts/v3_dev_rerun.py --version; rules: sims/verdict_v3_rules.md; 17 tests.
- (e) version 3 scored on dev stars (89f198c): rules 4–7 all PASS — planets → likely FP 6/230 = 2.6%, FPs → likely FP
  124/218 = 56.9% (bar 47.8%), follow-up 23.0%, upgrade over v2 (planets called FP 6 vs 18; FPs passed as candidate
  31 vs 103). Planets → candidate 80.0%. (f) dev rule 5 under version 3: 53/88 = 60.2% (labels stay "suggested type").
- Spot calibration for the (e)/(f) simulation (pre-declared grid, calibration seeds 996,000,000+,
  sims/verdict_v3_sim_spotcal_2026-11-30.md): closest spotted fraction 0.0, but even with no spots the simulated
  tier mix (normal 50%, strict 39%, tier 3 11%) does not match dev (64%, 25%, 10%); the dev-drawn red noise alone
  already gives more strict-tier stars. SPOT_FRAC = 0.0 committed. Simulation NOT started: Julien changed the plan
  (2026-11-30): v3 not frozen this week; this verdict is the baseline; next the hot-Jupiter noise fix (estimate
  first), then a combined evidence score, adopted only if it beats the baseline on simulation and dev stars.
- Hot-Jupiter noise fix (Julien 2026-11-30): scripts/v3_noise_fix.py removes the phase curve (harmonics at P and
  P/2, fitted out of transit and eclipse) before measuring beta_2h. Rules committed before any run in
  sims/noise_fix_sim.py: A1/A2 (does not hide real red noise on simulated noise stars at α 0, 0.091, 0.153,
  0.402: median ratio ≥ 0.98, ≤ 2% moved to a less strict tier), B1 (removes an injected phase curve: median
  ratio ≤ 1.05); new seeds 190,000,000+ and 191,000,000+. Dev tiers re-measured as a report only
  (scripts/v3_noise_fix_dev.py); the baseline verdict is not changed. 2 unit tests.
- Hot-Jupiter noise fix validation (sims/noise_fix_sim.py, 5,000 stars, 0 errors): **FAIL** — A1 PASS (median
  beta ratio 0.998–0.999 at every level), **A2 FAIL** (3.0–3.1% of red-noise stars moved to a less strict tier,
  limit 2%; about as many moved stricter, 2.3–3.3%: boundary jitter, not a bias), B1 PASS (1.001). Recorded as is.
  Also found: without the fix an injected phase curve raises beta by only 0.5% (median), because pipeline.clean_all
  already flattens most of it. Dev tiers with the fix (report only, results/noise_fix_dev_2026-11-30/): 14 stars
  change tier; of the 4 tier-3 hot Jupiters only WASP-18 leaves tier 3 (→ strict); WASP-19, KELT-9, WASP-33 stay.
  So phase curves are not the main cause of their high beta. The baseline verdict is unchanged.
- 2026-11-30 00:25 — stall: the dev sector count (planning, MAST metadata only) was too slow with lightkurve's search
  (~30 s per star) and was replaced by a direct MAST query (~1.4 s per star); that version saved only at the end and
  was stopped before finishing, so nothing was kept. Fix: it now saves after every star and resumes where it stopped
  (up to 3 automatic restarts). caffeinate started (it was not running) so the Mac stays awake overnight.
- Simulation tier-mix fix (Julien 2026-11-30), method committed before calibrating (sims/verdict_v3_sim.py header):
  the verdict simulation builds its own α → measured beta_2h table (calibrate_alpha, seeds 997,000,000+), quiet
  hosts get α from it at a random dev star's beta, then SPOT_FRAC is re-picked on the same grid (calibrate, seeds
  996,000,000+). Target: the baseline dev tier mix (64.3 / 25.2 / 10.5%); the noise-fixed tiers are not used because
  the noise fix failed its rule A2. Match reported, not gated.
- Sector count (planning, metadata only): 2,879 SPOC 2-min sectors exist for the 448 scored dev stars; we use 810
  (2 for 362 stars, 1 for 86). Plan: docs/plan_all_sectors_ephemeris.md (≈ 2 nights; chunks of ≤ 15 pixel files).
- Simulation tier-mix fix, calibrated (sims/verdict_v3_sim_alphacal_2026-11-30.csv, spotcal md): with the simulation's
  own α table and SPOT_FRAC 0.0 the simulated mix is normal 55.0%, strict 34.3%, tier 3 10.7% vs dev 64.3 / 25.2 /
  10.5% (distance 0.186; before: 0.279). Closer, not matched. Likely reason: matching the MEDIAN measured beta per α
  leaves each star's measured scatter on top, which widens the simulated beta spread and pushes more stars over
  1.15. Not changed further (method was fixed before calibrating).
- Ephemeris matching (Julien 2026-11-30), rules committed before any dev run: scripts/v3_ephem_match.py header.
  Sources within 5′: TOIs (NASA Exoplanet Archive TAP, dated snapshot; the target's own TOIs and blind_v3 stars
  excluded), VSX eclipsing types, Gaia DR3 EBs, TESS EB catalogue. Match = period ratio 1/2, 1 or 2 within 0.1%
  AND epoch within 0.02 in phase (else "period-only"). FAIL needs a neighbour bright enough to cause the signal (or a
  catalogued EB at the target's own position). Rules: EM1 chance FAIL rate ≤ 1% (epoch-shift and period-scale
  scrambles), EM2 no named known planet and ≤ 1% of dev planets newly FAILed. Extra check only; baseline unchanged.
  7 unit tests.
- Ephemeris matching on dev stars (results/v3_ephem_match_2026-11-30/): **FAIL** — EM1 PASS (chance FAIL rate 0.08% /
  0.12%), **EM2 FAIL** (7 named known planets newly FAILed: WASP-18, -19, -43, -33, -62, -100, -126; 26/230 dev planets,
  limit 1%). Recorded as is; baseline unchanged. Cause: 38 of the 51 FAILs come from the TESS EB catalogue
  (J/ApJS/258/16) listing the target itself at its ephemeris (21 planets, 17 FPs) — the catalogue includes transiting-
  planet hosts, so "catalogued as an EB at its own position" is not evidence of an EB. Neighbour matches alone: 11 FAILs
  (6 planets, 5 FPs; 4 FPs newly caught). Newly caught FPs overall: 11/218.
- Simulation tier-mix retry, "match the whole spread" (Julien 2026-11-30), method and adoption rule committed before
  fitting or running (a75c490): choose how often each red-noise α is used so the simulated measured beta_2h
  distribution matches the dev stars' (non-negative least squares over 18 beta bins, using the existing α table on
  calibration seeds 997M+), then re-pick SPOT_FRAC on seeds 996M+. Adopt only if the distance beats 0.186.
  Bug fix before the result (logged as a bug, not a rule change): the fit first used all 493 verdict rows, including 45
  NOT_TESTABLE rows with no tier; fixed to the 448 scored stars as the committed text says, then re-fitted.
  Result: SPOT_FRAC 0.0 → tier mix 67.7 / 24.3 / 8.0% vs dev 64.3 / 25.2 / 10.5%, distance **0.068** (before 0.186)
  → adoption rule PASS; ADOPT_ALPHA_W set True. Weights: α 0.05 (53%), 0.1 (26%), 0.2 (9%), 0 (5%), high α 1.5 (4%).
  Remaining gap: slightly too few tier 3 (8.0% vs 10.5%). No simulation run started; the (e)/(f) run still needs OK.
- Zero-sector stars (3 FPs in the sector count): no TESS products are filed under their own TIC IDs; the 2-min data
  at their positions is filed under a neighbouring/duplicate TIC (pixel run match_tic). The sector count undercounts
  them; the all-sectors download must look them up by position, not by TIC ID. Metadata only.
- (e)/(f) simulation run started 2026-11-30 ~10:20 with the whole-spread tier mix (Julien: "Run the (e)/(f) simulation
  now with the new tier mix"); 6 workers, caffeinate; resume-from-partial added first (infrastructure only, 5c66736).
- Pulsation filter for WASP-33 and KELT-9 added to docs/v3_list.md as a later-version idea (not built).
- **External drive incident, 2026-11-30 10:25 — copy to ExoData STOPPED.** The verified copy (scripts/exodata_copy.py)
  started at 10:25; within seconds of the first file, the Mac logged "AppleUSBHostPort::terminateDevice … (Extreme SSD):
  port is powering off", the drive vanished (I/O error, errno 5, while reading the first copied file back), then
  re-enumerated and re-mounted ~5 s later. On unmount macOS logged "FSOPS_SetDeviceAsDirty: Failed to write boot
  record, error: 5". The guard worked: the copy and verify steps stopped cleanly (exit 1 on the I/O error, exit 75 on
  "drive missing"); nothing was deleted on the Mac. Connection: direct USB-C port (no hub), 10 Gb/s, 896 mA. All
  drive work halted pending Julien's decision; all-sectors downloads NOT started. The simulation does not use the
  drive and kept running.
- **ExoData copy retry (old cable, laptop on a flat desk, Julien 2026-11-30):** 20-folder test clean (10:35); full copy
  10:35–10:52: 22,842 files (45.6 GB; 21,944 cache files + 898 prepared light curves), all copied and read back
  identical; independent verification 10:52–10:58: **22,842/22,842 identical, 0 problems**
  (results/exodata_copy_2026-11-30/VERIFY.md). Mac copy NOT deleted (needs Julien's second OK).
  **But: 5 USB resets during the verification** (10:53:12, 10:53:17, 10:56:44, 10:56:54, 10:57:27): stalled transfers
  aborted, then "AppleUSBHostPort::terminateDevice … (Extreme SSD): reset API call" and re-enumeration within ms; the
  volume did not unmount (no diskarbitration unmount events) and no read failed (kernel log in
  results/exodata_copy_2026-11-30/usb_resets.log). Julien's rule: downloads start only if "every file identical, no
  dropouts"; second dropout → "stop all drive work completely, don't retry". The resets are the device dropping off
  the USB bus, so they are counted as dropouts: **all-sectors downloads NOT started; all drive work stopped.**
  Space: ExoData uses 112 GB for 45.6 GB of data — exFAT 1 MB blocks for each file and folder, plus 44,754 '._'
  files macOS writes to hold the com.apple.provenance attribute it adds to every file created by a program.
- More-sector re-validation (rules 632d980, committed before any run; simulated stars only, no extra-sector data):
  Part P (pixel check v2 at N = 4, 8, 16 sectors; 1,000 planets + 1,000 NEBs each) started 11:01 with 2 workers;
  Part T (detection thresholds and tiers at N = 6, 10, 16; 10,000 noise stars each, ~40 CPU-h) queued to start with
  6 workers when the (e)/(f) simulation finishes. Smoke timing on seeds 999,000,000+ only.

## 2026-11-30 13:50–14:50 — all-sectors downloads, 1-hour gentle trial on the SanDisk

Gentle drive mode (3 files per write, sync, pause) with the USB reset watcher and automatic Mac fallback
(commit 20a0923). Trial hour: **0 USB resets** (no kernel lines about the drive at all), drive never stopped.
12 stars tried (the known planets come first in the list): 11 done, 133 pixel files + 24 light curves new,
6.6 GB (drive free 793.6 → 786.2 GB); 1 error (WASP-126: MAST search timeout after 600 s; retried on the next
pass). Speed ≈ 21 s per new pixel file including searches. Projection from the earlier sector census:
≈ 1,900 new pixel files left → ≈ 13–15 h, ≈ 100 GB on the drive (with exFAT overhead), which is more than the
86 GB left above the 700 GB stop line → the run would stop near the end unless the line is lowered (Julien's call).
Downloads continue in drive mode. Nothing used in any check.

## 2026-12-01 (evening) — more-sector re-validation results; pixel check: one multi-sector attempt (Julien)
- Detection thresholds (Part T, rules 632d980): T1 and T2 PASS at N = 6, 10, 16 → detection N_max = 16.
- Pixel check v2 (Part P): **P1 FAIL at every tested N** (planets wrongly FAIL, limit ≤ 1%): N = 4 2.40%, N = 8 8.60%,
  N = 16 21.30% (1,000 planets each); P2 (98.9 / 98.6 / 99.4%) and P3 (98.1 / 98.2 / 96.1%) PASS. Recorded as is;
  the pixel check stays at its validated 2 sectors. Cause: a real planet's usable sector is classed "off target"
  10.7% of the time at every N (offset > 0.19 px floor — the floor is the dev 95th percentile — and > 3σ_stat, with
  σ_stat from a few transits only), so "off in ≥ 2 sectors" grows like a binomial tail (predicted 1.2 / 5.9 / 20.5%
  for the mean 2.0 / 4.1 / 8.1 usable sectors).
- All-sectors dev re-run (a763ba4): detection at up to 16 sectors, pixel at 2, other checks at 2: 4 dev planets move
  from needs follow-up to planet candidate; no other class change.
- **Julien (2026-12-01): "Amending the 'no further attempts' rule for the pixel check: one attempt at a multi-sector
  design, decided after the P1 failure and before any result. If it fails any rule at any sector count (2, 4, 8, 16),
  the pixel check stays at the current 2-sector version."**
  Design (approved): combine all usable sectors into one sky-frame offset with a per-sector systematic term from the
  0.19 px floor; FAIL needs the combined offset beyond the floor, significant at a 0.1% false-fail level, and the
  sectors consistent with one fixed source. Same limits P1–P3, new seeds; rules committed before any run.

## 2026-12-02 (overnight) — pixel check version 3 FAILED (one attempt used); secondary/density re-validation
- **Pixel check version 3** (combined multi-sector offset; rules 48c236f, committed before any run;
  `sims/pixel_v3c_sim_results_2026-12-01.md`): **P1 FAIL at every N** (planets wrongly FAIL, limit ≤ 1%):
  N = 2 1.70%, N = 4 3.20%, N = 8 4.00%, N = 16 5.30% (1,000 planets each). P2 (99.5 / 99.2 / 97.2 / 90.9%) and
  P3 (99.3 / 98.3 / 98.6 / 99.4%) PASS. 8 of 8,000 stars errored (fit did not converge; counted as not FAIL).
  Recorded as is. Per the amendment, version 3 is not used: **the pixel check stays at version 2 with 2 sectors.
  No further attempt.** No dev pixel re-run was done; the scorecard (a763ba4) is unchanged.
  Look-only note (no rule): the planets that FAIL have a large, consistent combined offset (median 0.44–0.55 px from
  only 2–3 combined sectors), so the failure is not a small excess over the 0.19 px floor. Cause not diagnosed.
- **Secondary/density re-validation** (rules 2ba68ed; `sims/allsectors_lc_revalidation_results_2026-12-01.md`;
  21,000 stars, 0 errors): secondary N_max = 4 (S1 FAIL at N = 8: spotted P_rot 5–10 d subgroup 0.67%, short-orbit
  subgroup 0.52%; FAIL at N = 16: short-orbit subgroup 1.10%; limit ≤ 0.5% per subgroup). Density N_max = 16
  (D1, D2 PASS at 4, 8, 16). Recorded as is.
- Odd/even re-validation started 06:23 with 7 workers (pixel fix failed, so no dev re-run alongside).

## 2026-12-02 (evening) — dev scorecard with the new limits
Limits: detection 16, pixel 2, secondary 4, density 16, odd/even 2. Read-only from the drive; 445/445 light-curve
refits ok. Rules unchanged. results/allsectors_dev_rerun_2026-12-02/SUMMARY.md.
- Planets called fake 8/230 (3.5%; baseline 6, last night 6). Both new ones are dev planets whose density went
  PASS → FAIL with 16 sectors.
- Fakes caught 123/218 (56.4%; baseline 124). Fakes passed as candidate 31/218 (unchanged).
- Planets as candidate 190/230 (82.6%; baseline 184, last night 188). Reliability 86.0%. Follow-up 21.4%.
- Secondary: 10 CANNOT_RUN → PASS, 4 PASS → FAIL. Density: 19 WEAK → PASS, 4 PASS → FAIL.
- Note: the light-curve run finished at 16:47, but the scorecard and the odd/even switch to 7 workers waited until
  20:27 (my miss). Odd/even ran on 3 workers in that gap.

## 2026-12-03 (late evening) — order change: evidence-score test before odd/even's 16-sector stage (Julien)
Julien 2026-12-03: "finish odd/even's 8-sector stage, then pause it and run the evidence-score test (rules as
committed, once). Then report, and I'll decide whether to run the 16-sector stage. Record this order change in DEVLOG
before the 8-sector stage ends."
- Recorded at 22:40, when the 8-sector stage was at 1,867/7,000 stars (odd/even run 8,867/21,000).
- Why: odd/even with more sectors can change the dev scorecard only a little (look-only bound: at most +2 planets as
  candidate, 0 planets wrongly failed to recover). The 16-sector stage needs ~55–75 h, and the evidence-score test
  (~7 h) was waiting behind it.
- The rules are unchanged: odd/even's re-validation rules, and the evidence-score test rules (design §6, final in
  40021e8; variant B, fit md5 24f1a429…).
- Mechanism: scripts/oddeven_autostart.sh (launchd, every 5 min). When all 7,000 8-sector stars are saved, it pauses
  odd/even at a clean checkpoint and writes results/ODDEVEN_HOLD (odd/even is not restarted while it exists). Then it
  runs the test simulation in the same evening windows, and the comparison once.
  - Any 16-sector stars started before the pause stay saved and count toward that stage if it runs.
- 2026-12-03 (later), Julien: "if a stage ends overnight, start the next job straight away. The rule is: only run
  between 6 pm and 7 am on weekdays (any time on weekends)." The night-job script now uses that window for starting and
  pausing (e68091b's 18:00–23:59 start limit is removed). Also agreed: published stellar values are used only to
  calibrate catalogue errors, never inside the density check (design_density_v3b.md §2a). Q2–Q3 still open.

## 2026-12-04 (evening) — density v3b: rules final, calibration done, simulation queued
Julien: "Approve Q2: Kipping 2013, circular below 3 days. Approve Q3 as written, plus R4: on simulated eclipsing
binaries, v3b's density FAIL rate must be no more than 5 percentage points below the current rule's. Commit all rules
before any run. Do the calibration step, then queue the density v3b simulation to start right after the
evidence-score test ... Odd/even 16 sectors: hold."
- Rules FINAL in docs/design_density_v3b.md (bdbe7a1), before any run.
- Calibration (§2c; 0c760cf): on dev planets with a published host density, σ of ln(ρ_cat/ρ_pub) = 0.190 for TIC
  (n = 216) and 0.193 for Gaia FLAME (n = 163). FLAME is not more accurate than TIC on these stars, and both are
  smaller than the current rule's fixed 30%. A first run had a Gaia-id bug (only one reported number affected);
  kept in results/density_v3b_superseded/.
- Radius calibration for the size check (2941ae4), added before any simulation because the simulated stars all have
  R = 1 and S1's "R > 1.5" subgroup needs host radii: σ_lnR TIC 0.060, FLAME 0.050.
- sims/density_v3b_sim.py written; smoke-tested on smoke seeds only. ~0.3–0.9 s per star, so the whole run (8,000
  stars) should take well under an hour, not 6–10 h.
- Seen in the smoke test (not a result): with the Kipping prior's long tail of high eccentricities, v3b's allowed
  window can be very wide when the fit error is large. R4 is the rule that tests whether this costs EB catches.
- Queued in scripts/oddeven_autostart.sh: starts right after the evidence-score comparison; summary runs once when
  complete; nothing else starts. Odd/even stays held after its 8-sector stage.

## 2026-12-04 (late) — density v3b dev re-score made automatic
Julien: "fix the dev re-scoring so it runs automatically after the density simulation, following the committed rules.
Don't push. Keep running through the weekend until Monday 7 am."
- scripts/density_v3b_dev.py: the 2026-12-02 dev verdict call (allsectors_dev_rerun.verdict(16, 2, lc, 4, 16)) with
  only density and size swapped to v3b, using the same functions as the simulation. It writes
  results/density_v3b_dev_2026-12-04/ (verdicts, SUMMARY, ADOPTION.md with A1, R3, A2, A3 and the decision). It runs
  once and refuses without the simulation summary.
- A1 is read as written: the dev density fits use up to 16 sectors, so A1 needs the simulation's N_max ≥ 16.
- Input count (not a result): v3b stellar sources on the 448 dev stars are FLAME 313, TIC 96, none 39. The 39 get
  density "can't run" under the committed source order (FLAME → TIC → CANNOT_RUN).
- Tested blind on 6 stars (no errors; v3b hooks called on all 6), output deleted. Chained in
  scripts/oddeven_autostart.sh after the simulation summary; every step dry-run on a test copy.

## 2026-12-05 — odd/even approval rule for the held 16-sector stage (recorded before any 4/8-sector result is seen)
Julien: "Since the 16-sector stage is on hold, odd/even is approved up to the largest sector count (4 or 8) at which
every rule passed. The 16-sector stage stays on hold; if it runs later, it can only extend this, never undo it."
- Recorded and committed before the odd/even 4- and 8-sector summary was computed or read. The 8-sector stage
  finished 2026-12-05 14:48 (7,000/7,000); 27 stars of the 16-sector stage were saved before the hold took effect
  and are not used by this rule.
- Not applied to the dev scorecard yet: the evening chain (evidence-score test → density v3b) finishes first.
- Also checked 2026-12-05 00:05 (no change made): the 39 dev stars with no v3b stellar values have no light-curve
  header log g either; under the current density check 36 of them are CANNOT_RUN and 3 are WEAK via Gaia
  GSP-Phot + MS mass (a source v3b does not use). v3b's source order is unchanged.
- Result (computed after 5ad26c6, with oe_rules unchanged; 7,000 stars per N, 0 errors): every rule PASSES at both
  N = 4 and N = 8. N = 4: O1 1/5000 (0.02%, no subgroup over 0.5%), O2 478/485 (98.6%), O3 406/556 (73.0%),
  O4 6/7000 (0.09%; short 0/1049). N = 8: O1 0/5000, O2 559/566 (98.8%), O3 430/524 (82.1%), O4 0/7000 (short
  0/1086). Under the rule above, odd/even is approved up to 8 sectors. Not yet applied to the dev scorecard.

## 2026-12-06 — weekend chain results (all ran automatically, once, rules as committed)
- Evidence score (variant B, 00:04): simulation rules T1–T3 PASS (planets as candidate 1253 → 1282, McNemar
  p = 0.019; FPs passed 185 → 138; planets → likely FP 26 = 26); dev rules D1, D2 FAIL (planets as candidate
  190 → 160; FPs passed 31 → 33). NOT ADOPTED.
- Density v3b simulation (00:39): R2 and S1 pass at every N; R1 passes only at N = 8; R4 fails at every N (EB
  density FAIL current 8.6–12.0% vs v3b 0.1–0.4%: v3b's eccentricity-widened window almost never fails an EB).
  N_max = None, A1 FAIL. R3: the current rule fails R1 at every N (6.8–8.6% of simulated planets; 20–25% of
  planets with e > 0.2).
- Density v3b dev re-score (01:31): A2 PASS (planets → likely FP 4/230), A3 FAIL (planets as candidate 192, fakes
  caught 89 < 123). Decision: NOT adopted; v3 keeps the current density and size checks.
- Nothing else started. Odd/even 16 sectors stays on hold (Julien's decision). Dev scorecard not yet re-run with
  odd/even at 8 sectors.

## 2026-12-06 — odd/even 16-sector stage skipped (Julien's decision)
Julien: "Re-run the dev scorecard now with odd/even at 8 sectors and all other approved limits ... Skip odd/even's
16-sector stage (log the decision)."
- The 16-sector stage of sims/allsectors_lc_revalidation_sim.py is not run. Odd/even's approved limit is 8 sectors
  (rule 5ad26c6; all of O1–O4 pass at 4 and 8, b70ca20). The 27 16-sector stars saved before the hold are not used.
- Third dev re-run (results/allsectors_dev_rerun_2026-12-06/): odd/even on up to 8 sectors, chosen by coverage
  only as for the other checks; same odd/even function as the 2-sector baseline (v3_lc_checks.oddeven_v3c, version
  3, |z| ≥ 4.47) on the same inputs the baseline prep captured (uncleaned per-sector light curves and the frozen v2
  cleaning parameters of the fit on those sectors). Everything else as the 2026-12-02 scorecard (detection 16,
  pixel 2, secondary 4, density 16, current density/size rules). Rules and thresholds unchanged.

## 2026-12-06 — density → follow-up: rules FINAL (before any run, before the step-1 baseline was read)
Julien: "One last try: 'density → follow-up.' A density FAIL sends a star to 'needs follow-up' instead of 'likely
false positive.' Nothing else changes. Before any run, commit these rules ... Adopt only if all 5 pass. Run once,
change nothing after seeing results, and record the result as it is." Deadline: v3 freezes by 2026-12-10.
- Rules D1–D3 (dev, vs the step-1 baseline with odd/even at 8) and S1–S2 (the evtest simulation's stored results)
  in docs/design_density_followup.md; script scripts/density_followup_test.py (runs once; stored results only).
- Noted before any run: D2 and S1 cannot fail by construction; D1, D3 and S2 are the informative rules.
- Transform checked on made-up rows only (no real result seen).

## 2026-12-06 — final dev baseline (odd/even 8) and density → follow-up result
- Final baseline (abb1217; results/allsectors_dev_rerun_2026-12-06/): detection 16, pixel 2, secondary 4, density
  16, odd/even 8 sectors, v3_verdict version 3. Odd/even stage: 445/448 ok; 3 stars with no downloaded light
  curves keep their 2-sector odd/even. Scorecard vs v2 (frozen): planets called fake 8/230 (v2 18/230); fakes
  caught 125/218 (v2 115/218); fakes passed as candidate 31/218 (v2 103/218); planets as candidate 191/230
  (v2 212/230); needs follow-up 93/448. vs 2026-12-02: fakes caught 123 → 125, planets as candidate 190 → 191,
  planets called fake unchanged (8).
- Density → follow-up (run once, rules df9000f): D1 PASS (planets → likely FP 8 → 4), D2 PASS (31 → 31), D3 FAIL
  (fakes caught 125 → 113, drop 5.5 points > 3), S1 PASS (26 → 26), S2 PASS (obvious EBs 98.8% → 98.8%).
  NOT adopted; v3 keeps v3_verdict version 3. Result recorded as is: results/density_followup_test_2026-12-06.md.

## 2026-12-06 — freeze decisions (Julien)
Julien: "Freeze decisions: (1) confirm 11.6 as the normal-tier threshold; (2) the 39 stars with no stellar values:
note only, no change."
- R1's open point is closed: the normal-tier detection threshold is SNR 11.6 (R2); 10.0–11.6 → needs follow-up.
- The 39 dev stars with no stellar values: no rule change. Their density check stays CANNOT_RUN (36) or WEAK via
  GSP-Phot + MS mass (3), as in the final dev baseline; recorded as a note in docs/v3_rules.md.
- Next (Julien): build docs/v3_rules.md with every v3 setting, checked against the code; estimate blind_v3 disk
  space; write and dev-test the blind_v3 runner; stop before tagging (Julien approves the freeze).

## 2026-12-06 — v3_rules.md built and checked against the code; blind_v3 runner written and dev-tested
- docs/v3_rules.md R3–R6: freeze decisions, every setting (36, a block generated from the live code by
  scripts/v3_rules_check.py; tests/test_v3_rules.py fails if doc and code differ), the verdict logic as 34
  behaviour checks on made-up inputs, the runner's known differences from the dev scorecard, note N1 (39 stars).
  While writing the checks, one of my test expectations was wrong (sector tie → lower sector: [2, 9], not [5, 9]);
  the code was right, the test was fixed.
- scripts/v3_frozen.py: the one settings file the runner reads. scripts/v3_blind_run.py: per star fetch (MAST,
  timeouts, 3 attempts) → frozen v2 on the first 2 sectors → the dev re-run's detect/lc/oe functions at 16 / 4+16 / 8
  sectors → pixel v2 on 2 pixel files → per-star Gaia snapshot + gaia_v3 steps → assemble + v3_verdict version 3 →
  labels. Each star in its own process (killed after 45 min, retried once). Real mode refuses unless HEAD = tag
  v3-freeze, clean tree, blind_v3 md5 = lock, no earlier run (checked: refuses now, without opening blind_v3).
- Dev tests (dev stars only; an audit hook raises on any blind_v3 open): 8 blind_v2 stars 8/8, and 24 stars covering
  every failure type plus known planets up to 16 sectors 24/24 — same class and same individual check results as
  the final dev scorecard. One bug found and fixed: named stars (known planets) took the TIC from the name; the TIC
  now comes from the light-curve header for named stars (blind stars are all "TIC n", unaffected).
- Disk for blind_v3 (from measured dev file sizes): ≈ 22 GB on the Mac (~/exoplanet-data/v3_blind/), worst ≈ 25 GB.
- Stopped before hashes/tag/push: Julien approves the freeze.

## 2026-12-06 — blind_v3 plan (Julien, recorded before the run)
Julien: "On blind_v3, both frozen v2 (tag v2-freeze) and frozen v3 are run once each, on the same stars. Scoring uses
the same definitions as the dev scorecard: planets called likely false positive, fakes caught, fakes passed as
candidate, planets as candidate, reliability, follow-up rate, with 95% Wilson intervals. Results are recorded as they
come out; nothing changes afterward."
- v3: scripts/v3_blind_run.py (real mode) on the tag's commit. v2: the v2-freeze code itself (pipeline.py,
  regression.row_for, dev_set.run) from a git worktree of tag v2-freeze, driven by scripts/v2_on_blind_v3.py, which
  only supplies the blind_v3 star list (md5-checked) and notes the current star; v2 is not changed.
- Order: v3 first, then v2. scripts/blind_v3_driver.py runs both in Julien's hours (weekends; weeknights 18:00–07:00),
  stops at 07:00 on a weekday and resumes at 18:00 (progress kept), and restarts a v2 star that hangs for 45 min
  (twice → recorded as an error row). Detached with caffeinate so it keeps going if the app closes.
- Scoring: allsectors_dev_rerun.scorecard (the dev scorecard's function) for both, plus the dev numbers next to them.

## 2026-12-06 — v3 frozen (Julien approved: "Approved: freeze v3.")
- Settings: scripts/v3_frozen.py and docs/v3_rules.md R4 (36 settings, checked against the code by
  scripts/v3_rules_check.py; 34 behaviour checks): detection 16 sectors (normal tier SNR 11.6, 10.0–11.6 → needs
  follow-up), pixel v2 on 2 pixel files, secondary 4, density 16, odd/even 8, v2 fit on 2 sectors; v3_verdict
  version 3; labels version 3. Decisions 9123e77; rules and runner 9141d5c; this commit adds the blind_v3 plan, the
  v2-on-blind_v3 wrapper and the driver.
- Checks before the tag: pytest passes on this commit; final dev scorecard (results/allsectors_dev_rerun_2026-12-06,
  abb1217) reproduced byte for byte from a clean checkout of 9141d5c (no blind_v3 open, audit hook on); no ADS token
  or personal email in tracked files. The EB cross-match snapshot data/v3_eb_xmatch_2026-12-01 (6 public catalogue
  JSONs, dev stars only) was not committed; a clean checkout re-fetched 3 of them, identical to the local copies. It
  is committed now so the dev scorecard reproduces without the network.
- Hashes: results/v3_freeze/MANIFEST.md5; environment: results/v3_freeze/env.txt (conda list --explicit).
- Tag v3-freeze on this commit. blind_v3 opened only after the tag, by the runner and the v2 wrapper.

## 2026-12-06 19:00 — Mac froze during the blind run; resumed (same single run)
- The Mac stopped responding at about 18:57 and was force-restarted with the power button at 18:58 (macOS reset
  report: "btn_rst"). The system log stops at 18:57:34 with no memory-pressure, jetsam-kill or thermal messages in
  the hour before; the cause is not known. Only one blind process was running (frozen v2, one star at a time).
- State at the crash (counts only; no verdict looked at): freeze complete (MANIFEST.md5, tag v3-freeze 4396f61,
  branch and tag pushed). v3: finished before the crash (200/200 star files, report written 17:51). v2: 195/200 stars
  saved (each row is written atomically, so no half-written row); the star being worked on had no row yet.
- Resume = the same single run: frozen v2's own resume (dev_set.run skips stars already in the CSV), so only the 5
  unfinished stars run and the 195 saved rows are not re-run or changed. v3 is not restarted (nothing left; its
  run-once guard is untouched). Workers unchanged: v2 already runs one star at a time.

## 2026-12-06 19:10 — blind_v3 finished; raw results committed before scoring
- v3: 200/200 stars (17:51). v2 (tag v2-freeze): 200/200 rows (19:05, after the crash resume above).
- Scoring script scripts/blind_v3_scorecard.py: md5 834a757b… unchanged since it was saved at 16:08:04. Correction to
  results/blind_v3_scorecard_written.txt: it was saved 2 min after the first v3 star finished, and before saving it the
  launch check had shown the v3 class of 2 blind stars. Its definitions are the dev scorecard's; recorded as is.
- Raw results committed first (this commit); the scorecard is run and committed after.

## 2026-12-06 19:15 — blind_v3 scorecard (recorded as it came out)
scripts/blind_v3_scorecard.py (md5 834a757b…) on the raw results of ca4c8f6 → results/blind_v3_scorecard.md.
Same 177 stars scored by both (98 planets, 79 FPs; 23 had no 2-minute data, the same 23 for v2 and v3).
- Planets called likely FP: v2 14/98 = 14.3%, v3 9/98 = 9.2% (dev: 7.8% → 3.5%).
- Fakes caught: v2 39/79 = 49.4%, v3 43/79 = 54.4% (dev: 52.8% → 57.3%).
- Fakes passed as candidate: v2 40/79 = 50.6%, v3 12/79 = 15.2% (dev: 47.2% → 14.2%).
- Planets as candidate: v2 84/98 = 85.7%, v3 72/98 = 73.5% (dev: 92.2% → 83.0%).
- Reliability: v2 84/124 = 67.7%, v3 72/84 = 85.7% (dev: 67.3% → 86.0%). Follow-up rate v3 41/177 = 23.2% (dev 20.8%).

## 2026-12-06 — blind_v3 retired (Julien)
Julien: "blind_v3 is retired as a test set as of today. Any v4 work that looks at which blind_v3 stars v3 got wrong
makes them development data. v4 will need a new, separately locked blind sample for its honest test."

## 2026-12-06 — v3 hunt planned and lists locked (not run; waits for Julien's go)
Julien: three target lists (A = v2 hunt list as is, B = new open PC TOIs since 2026-11-24, C = APC), validated cuts,
every dev / blind_v2 / blind_v3 star excluded, frozen v3 once per list A → B → C, data on the SSD (ExoData writes
allowed again; gentle mode, USB reset watcher, Mac fallback; stop line 350 GB; Mac above 9 GB), plan written first.
- Snapshot data/toi_2026-12-06.csv. Lists locked in 92bef87: A 684506ef (2,896 TOIs; 0 disposition or comment
  changes since 2026-11-24), C 4319bd2e (306 APC TOIs). **B is empty as defined** (8 new TOIs since 2026-11-24, none
  with a TFOPWG disposition yet) — waits for Julien.
- scripts/v3_hunt_run.py (guards: frozen .py md5s = MANIFEST, list md5 = lock, not finished; refusals tested),
  v3_hunt_mover.py (one gentle writer; write-time reset and near-stop-line rules tested), v3_hunt_driver.py.
- Dev test, list T (8 dev stars, data/hunt_v3_devtest.csv): 8/8 same class and checks as the final dev scorecard;
  73 files written to ExoData/hunt_v3/T.
- Plan with the List A comparison and the FP-fraction method: docs/v3_hunt_plan.md.

## 2026-12-06 — v3 hunt: go (Julien)
- List B redefined (Julien): built after List A finishes from a fresh ExoFOP download — TOIs added since the
  2026-11-24 snapshot, same cuts, TFOPWG PC or no disposition yet, every dev / blind_v2 / blind_v3 star excluded;
  locked with its md5 and committed before it runs (scripts/hunt_v3_lists.py build_b; the runner reads B's lock
  line, so the runner is not edited mid-hunt). Dry run on today's snapshot gave 4 TOIs (undone; not locked).
- Scoring script scripts/v3_hunt_compare.py (plan §4–5) written and committed before the start; tested on list T.
- Started: lists A then C, 2 workers, ExoData gentle writes, weeknights 18:00–07:00 and weekends.

## 2026-12-06 23:19 — v3 hunt: drive stop lines lowered (Julien; storage only)
Julien: "pixel files switch to process-and-delete below 315 GB free, and copying stops below 300 GB free (instead of
365 and 351). This is a storage setting only; nothing about the analysis changes."
- Reason: the first 261 List A targets used ~145 MB each on the drive (estimate was 85–115 MB), so the old line
  would have been reached after ~2,000 targets.
- scripts/v3_hunt_mover.py: STOP_GB 350 → 300 (copying stops below 300 GB), pixel rule below 315 GB. The runner and
  the analysis are unchanged. The writer was restarted between two batches (phase idle) so it uses the new lines; the
  runner kept running (266 List A targets had results at the change; none re-run). The new mover md5 is recorded in
  RUN_STARTED at the runner's next start (07:00 pause / 18:00 resume).

## 2026-12-08 21:34 — v3 hunt: List A finished; List B built and locked
- List A finished 18:54: 2,896/2,896 ok (the 9 timeouts/MAST errors all succeeded on the retry). Raw results
  committed first (21:33, e72897f), then COMPARISON.md (21:33, 5a8e21c; counts only, per-target tables in private/).
  Those two commits were later rebuilt without the per-target files (see the 22:40 entry).
- The drive was unplugged 2026-12-07 08:05 until ~20:20; 152 targets (rows 1134–1285) ran in Mac
  process-and-delete mode: results kept, light curves / pixel files not saved. Recorded as is.
- Fresh ExoFOP download data/toi_2026-12-08.csv (md5 81b1f1ed…). Since 2026-12-06: no new TOIs; List A
  dispositions unchanged.
- List B built from it with Julien's definition (TOIs added since the 2026-11-24 snapshot, same cuts, TFOPWG PC or
  none, every dev/blind_v2/blind_v3 star excluded): data/hunt_v3B_new_2026-12-08.csv, 4 TOIs / 4 stars (PC 0, no
  disposition 4), md5 49839132…, appended to data/hunt_v3_lists.lock. The earlier "B not built" lock line is kept as
  history; the runner reads only the "B data/" line. Runs after C.

## 2026-12-08 22:40 — v3 hunt: per-target results kept private; unpushed commits rebuilt (Julien)
Julien: "move the per-target verdict files (List A raw results and any per-target comparison tables) into private/
(git-ignored), and push only the code, the locked target lists, and summary counts. Rewrite the three held commits if
needed so no per-target verdict ever appears in the public history."
- Why: the repo is public, and results/v3_hunt_A/verdicts.csv + stars/ hold every target's v3 verdict, i.e. the new
  flags that stay private until the expert check (plan §6).
- **Per-target hunt results (verdicts.csv, stars/, the comparison's per-target tables) will be released with paper 2
  or on Zenodo after the expert check.**
- Moved to private/v3_hunt_<L>/raw/ (gitignored) for A, B and C; .gitignore now also ignores
  results/v3_hunt_[ABC]/verdicts.csv and stars/. Each list's PRIVATE_RESULTS.md5 records the md5 of verdicts.csv and
  of its per-target files, so the private results can be shown unchanged later. A's verdicts.csv md5 (eec427a8…)
  equals the file in the original commit e72897f.
- The three unpushed commits e72897f (A raw results), 5a8e21c (A comparison), b681fe3 (List B lock) were rebuilt
  with the same content minus the per-target files and with their original author times; A's results and comparison
  are now one commit. The originals stay on this Mac only, under the local tag local-before-privacy-split (never
  pushed). List B's RUN_STARTED names b681fe3: that is the original of the List B lock commit; the lock line and
  B's md5 are unchanged.
- Lists C and B finished before this (C 22:11, 306/306 ok; B 22:14, 4/4 ok). Their run records, md5s and
  count-only comparisons are committed after this entry; their per-target files went straight to private/.

## 2026-12-09 01:29 — List A re-download of the 152 process-and-delete targets: done
Julien (2026-12-08): "re-download the data files for the 152 targets that ran in Mac-only mode, to ExoData in
gentle mode (results unchanged)". scripts/v3_hunt_refetch.py (052bed4; 0a40a87 added a 15-min per-target limit
and MAST rests after the first start hung on a failing MAST request at 23:36).
- 152/152 downloaded (1 MAST error, fine on the retry pass) and copied by the gentle writer to
  ExoData/hunt_v3/A/: 1,014 light-curve files and 287 pixel files. For all 152, the light-curve sectors equal the
  ones the hunt used.
- One USB reset at 00:35 while the writer was idle (logged only). Drive 339 GB free after.
- Files only: no analysis ran; no List A result, verdict or run record changed. Log: results/v3_hunt_A_refetch/.

## 2026-12-09 15:30 — sibling injection test: Julien's decisions; build starts
Julien: "150 calibration stars; false-alarm target 0.1%; pass-rule limits as proposed; search 0.5–10 days first,
with 10–50 days as a separate later phase marked "vetting incomplete." Run a short timing pilot tonight (calibration
stars only), then lock the rules and show me the final version before any full run." Later: "ok start early today"
(pilot may run before 18:00 today). Recorded in docs/design_sibling_injection_test.md §0.

## 2026-12-09 ~17:00 — sibling injection test: split locked, search built, timing pilot, rules locked
- Split (before any search): data/sibling_split.lock (ff6375a) — 150 calibration stars (30 multi-planet hosts +
  120 stratified by sectors × host type, seed 20261209), 731 search stars.
- scripts/sibling_search.py built and tested on dev stars (v3_blind_devtest data). Two fixes from those tests: the
  peak is also tried at m·P (all phases) and P/n (BLS ranked P/6 and 4·P above the true period), and the two-halves
  agreement has a 25% floor (a 2,586 ppm injection at SNR 886 failed on a 2% depth difference between halves).
  After both: 4/4 injections recovered at the right period on a 6-sector dev star.
- Timing pilot (Julien's exception: before 18:00 today), 5 calibration stars, timings only: 4–150 s per run.
  Full test ≈ 180–210 CPU h ≈ 90–105 h with 2 workers ≈ 1–1.5 weeks of run hours.
- Rules locked: docs/design_sibling_injection_test.md + docs/sibling_injection_test.lock. Two changes at the lock,
  both explained in the doc: (1) minimum runs per tier (≥ 2,000 threshold, ≥ 2,500 validation) — needed for a 0.1%
  threshold to be measurable; (2) S1 now tests the measured false-alarm rate ≤ 0.2% instead of its 95% upper bound,
  because the drafted bound fails a correct threshold most of the time — **needs Julien's OK**.
- Not built yet: the v3 light-curve vetting adapter for recovered injections and the run driver. Nothing runs
  without Julien's go.

## 2026-12-09 — S1 change approved; build and full injection test approved (Julien)
Julien: "Approve the S1 change (measured false-alarm rate ≤ 0.2%, as in v3's threshold validation). Push the 4
commits. Build the remaining pieces (v3 light-curve checks on found injections, overnight driver), test them on dev
stars, then start the full injection test in normal hours (weeknights 6 pm–7 am, weekends any time). Report each
morning. If any pass rule fails, stop and tell me; the search doesn't run."

## 2026-12-09 ~16:45 — sibling injection test: vetting step and driver built, dev-tested; full run queued
- scripts/sibling_vet.py: the frozen v3 per-star chain (v3_blind_run.star_one) run unchanged on copies of the light
  curves with the injection in PDCSAP_FLUX; pixel check gets no files (CANNOT_RUN), centroid / neighbour / RUWE /
  G2 / G3 held at PASS in-process (they can't be tested by light-curve injections). Dev check: 2 normal injections →
  planet candidate; an oversized one (k 0.28) → likely false positive (size FAIL). ~40–50 s per found injection.
- scripts/sibling_injtest.py: stages tier → plan → thr → rule T → val → rule S1 (STOP if FAIL) → inject (with tests
  L, M) → rules S2, S3, M, L (STOP if any FAIL). Child process per star and stage, items saved one by one, resume,
  2 workers, run hours, waits if ExoData is missing, Mac floor 9 GB; refuses to start if frozen or locked files
  changed. Dev test (2 dev stars, tiny counts, scratch folders): every stage ran; with 6 validation runs S1 failed
  and the driver stopped as designed; the inject stage run separately: 6/6 found, vetted, L and M ran.
- Cost update: the vetting step was not in the pilot; it adds ≈ 70 CPU h → total ≈ 250 CPU h ≈ 125 h with 2
  workers ≈ 1.5–2 weeks of run hours.
- Full test started; it waits for 18:00 (normal run hours).

## 2026-12-10 — injection test: one-day run-hours exception
Julien: "ok start running now, dont need to start at 6 today". The driver now reads private/sibling_injtest/EXTRA_DAYS
(one date per line); a listed date counts as run hours all day. Added 2026-12-10 only. Normal hours apply from
2026-12-11. Lock md5 for sibling_injtest.py updated (no rule changed). Driver restarted 16:17; 68 finished
threshold stars kept, 78 to go. Night 1: 0 errors.

## 2026-12-11/12 — injection test: S1 passed; 3 workers
- 2026-12-11 Julien: "ok start now, dont stop till monday 7 am" → 2026-12-11 added to private/sibling_injtest/EXTRA_DAYS
  (weekend + Monday before 07:00 are normal run hours).
- 2026-12-12 09:43 rule S1 PASS: normal 0 false alarms / 2,600 validation runs, strict 0 / 2,512 (limit ≤ 0.2%).
  Thresholds (rule T, 12-11): normal 13.2, strict 30.1.
- Injection stage started 09:43; ~0.9 h per star with 2 workers. Julien 2026-12-12: "ok switch to 3" → WORKERS 3
  (same per-item seeds, results unchanged); lock md5 updated; driver restarted 17:49 with 10 stars done, 136 to go.

## 2026-12-12 — injection test: new run-hours rule
Julien: "New hours rule: instead of 6 pm–7 am, run whenever the laptop is open, on power, and the SSD is connected,
any time of day. Pause cleanly at a checkpoint as soon as either the SSD or power is disconnected, and never leave a
half-written file. Keep the 7 am Thursday rule: pause and confirm safe to eject before I travel."
- scripts/sibling_injtest.py: runs when on AC power (pmset) and ExoData is present; the 6 pm–7 am window and EXTRA_DAYS
  are gone. Checked every 5 s. On a pause the driver sends SIGTERM; each unit stops at a checkpoint, marks its item
  "paused" (redone later; does not count toward TIMEOUT), removes its temporary FITS copies and any snapshot file the
  item had started, and exits. Results lines are written whole (fsync; a pause waits for a line to finish); summary
  and rule files are written to a temporary file and renamed. A unit that does not pause in 120 s is stopped and its
  file repaired. An SSD removed mid-item counts as a pause, not an ERROR. Time limits count awake time only, so a
  sleeping Mac (lid closed) causes no TIMEOUT.
- Travel hold: private/sibling_injtest/HOLD_AT = "2026-12-17 07:00" (Thursday). The run pauses then and stays paused
  until the file is removed; the log says when nothing is reading the SSD.
- Dev-star test of power, SSD and hold pauses before the restart. No rule, threshold or seed changed; lock md5 updated.

## 2026-12-13 — 29-hour idle gap in the real injection run (Claude's mistake)
What happened: on 2026-12-12 at 17:52 Claude stopped the real run to install the new hours rule and ran a dev-star test
of the pauses first. The dev test (6 noise runs per tier) failed S1 by design and stopped before the injection stage.
The script watching the test waited for injection-stage files with no time limit, so it waited forever, and the real
run was only to be restarted after the test. The real run sat idle from 2026-12-12 17:52 to 2026-12-13 22:40 (~29 h)
while it was allowed to run. Nothing was lost or changed: thresholds, the S1 result (normal 0/2,600, strict 0/2,512)
and the 10 finished injection stars are untouched; the 3 items open at the stop were marked "paused" and redone.
Why: (1) the real run was gated on a test; (2) the test watcher had no time cap; (3) nothing alarmed on no progress.
Fixes (Julien 2026-12-13: "make sure this never happens again"):
- Tests never block or pause the real run. They run in their own scratch folder alongside it.
- Every wait Claude sets has a time cap and reports when the cap is hit.
- Idle alarm, scripts/sibling_watch.sh: exits (so Claude tells Julien at once) if the real run saves no new result for
  more than 1 hour of allowed time (on power, SSD in, before the hold), if its driver is not running while allowed,
  at the travel hold, or at FINISHED/STOPPED.
- Real run restarted 2026-12-13 22:40 from its checkpoint (new hours rule, 3 workers, hold at 2026-12-17 07:00).
- Dev test of the new pauses (scratch folder; its validation S values were set to 0 there only so it reaches the
  injection stage): power, SSD and hold pauses each left 0 units running, 0 temp files, only whole lines, one
  "paused" mark per interrupted item, and no ERROR or TIMEOUT; the hold stayed paused until HOLD_AT was removed.
- 2026-12-13 23:00 follow-up (Julien: "make sure the dev test can never share a folder with the real run again"):
  the dev test and the real run had shared ~/exoplanet-data/sibling_tmp, and each driver cleared that whole folder at
  start-up. Checked: the dev test never cleared the real run's files (the dev driver started at 22:36, before the real
  run restarted at 22:40; the real driver's 22:40 start-up cleared only dev-test files). Real results checked intact:
  14 files, 1,485 lines, all whole and readable; 737 items ok, 0 ERROR, 0 TIMEOUT, 0 vetting ERROR; the 3 open items
  are the 3 running units; validation and threshold files untouched. Nothing needed redoing.
  Fixes: tests keep temporary files in their own folder (<test folder>/tmp); start-up removes only the temp folders
  of units that are no longer running; a test refuses to run with its folder inside private/, results/ or
  ~/exoplanet-data. The real run keeps its running code; the new code is used from its next restart.

## 2026-12-18 — injection test resumed after break
- 2026-12-14 to 12-16: manual daytime pauses at Julien's request (checkpoint pause, then eject); 12-16 23:00 a one-minute
  SSD dropout was handled as a pause. 12-17 07:00 travel hold paused cleanly with 93/146 injection stars done.
- Vetting errors at the hold: 15 of 3,716 vetted injections, all VizieR "504 Gateway Time-out" (network), on 6 stars.
  Per the locked rules they are reported as vetting errors and left out of the S3 rate. No item ERROR or TIMEOUT.
- 2026-12-18 02:22 (Julien: "resume real injection test ... run 24 hours a day whenever mac is power on with ssd. no
  more thursday hold pause. keep idle alarm"): plug-in check OK (SSD, AC power, 45 GB free); HOLD_AT removed (no hold
  now); run resumed. Checked after resume: the 93 finished stars' result files are byte-identical to before, no
  finished star was restarted, and the validation runs behind S1 (0/2,600 normal, 0/2,512 strict), the threshold runs
  and thresholds.json are unchanged. Idle alarm (scripts/sibling_watch.sh) running. When the test ends, every rule's
  pass/fail is reported to Julien; the sibling search does not start until Julien approves.

## 2026-12-19 — sibling injection test phase 1 finished: S3 FAILED (recorded as is)

All 146 stars finished at 06:47 (8,760 injections, 0 failed items; one unit was force-stopped at the 12-18 11:09
power unplug and its item redone cleanly). The S1 validation runs are unchanged (md5 e9c302af…).
Final rules (locked in docs/design_sibling_injection_test.md):
- T: thresholds normal 13.2, strict 30.1 (≤ 0.1% of noise runs at or above): PASS
- S1: false alarms 0/2,600 normal, 0/2,512 strict (≤ 0.2%): PASS
- S2: 97.8% recovered (n = 5,234; need ≥ 90%): PASS
- S3: 10.05% likely false positive overall (need ≤ 10%): FAIL. Bins ≤ 2,000 ppm (need ≤ 15% each):
  150–250 ppm 17.9% (n 369) FAIL, 250–400 16.2% (n 616) FAIL, 400–600 14.5% PASS, 600–1000 9.2%, 1000–1500 7.7%,
  1500–2000 5.7%; 2000–3000 7.0%. 15 vetting errors (VizieR 504) excluded as the rules say; even if all 15 were
  clean, overall S3 would be 10.02%, still a fail.
- M: 95.5% (n = 22; need ≥ 80%): PASS
- L: 0.0% (n = 146; need ≤ 1%): PASS
The driver stopped itself as the rules require. Nothing was tuned or re-run. The sibling search is not started;
next step is Julien's decision.

## 2026-12-19 — S3 diagnostic and options (diagnostic only; nothing changed, nothing started)
Julien: push bec9d67 and 8ae18f0 (done); break down the false-positive calls by check; list honest options.
- scripts/sibling_s3_diagnostic.py → results/sibling_injtest/S3_DIAGNOSTIC.md (counts only; per-star table in private/).
- Density check causes 442 of 557 false-positive calls (425 density alone). Without density-only calls the rate is
  ~2.3% in every depth bin. Density FAIL follows the vetting SNR (23% below SNR 15, 2–4% above 20), not impact
  parameter, and is spread over 105 of 143 stars. Eccentric vs circular can't be split: all injections were circular.
- Options with pros and cons in docs/sibling_s3_fail_options_2026-12-19.md. Locked rule: search set not searched; S3
  is never fixed by changing a frozen v3 check; Julien decides whether a check is advisory for shallow signals; any
  change is a new dated version, locked, and re-tested on new stars.

## 2026-12-19 — option B design draft (density profile rule), nothing run
Julien: push bb8dd2b (done); design option B with error bars; re-test plan; star choice; timing; v2 vs v3 density.
- docs/design_sibling_density_profile_2026-12-19.md (DRAFT, not locked). Rule: for likely-FP signals whose only strong
  failure is density, a profile-likelihood test (Kepler-law density grid, refit, Δχ²/β² + frozen 30% catalogue
  term); √T < 3 → needs follow-up. Sibling search only; v2/v3 frozen; no SNR cut-off.
- Found while designing (stored records only): v3 already applies a 3σ error-bar rule with the covariance error;
  488 found injections have a 16-sector vetting fit with depth 0 (vetting period drifts ~7.5 transit durations
  while the search period is right). They give 341 of 442 density FAILs and 344 of 557 FP calls. Correction added
  to S3_DIAGNOSTIC.md and the options doc (the earlier "low SNR" reading was mostly these fits).
- Proposed rules B-S2, B-S3, B-E1 (EB sim, R4 bar), B-E2 (dev fakes, D3 bar), B-H; T, S1, M, L carried over.
  Fresh stars: 100 of the 731 search stars kept blind (recommended). Re-test ≈ 2.5 days 24/7; search ≈ 1–1.5 days.

## 2026-12-19 — period-drift check (diagnostic only) and B1/B2/B3 comparison; nothing run or locked
Julien: push a8346a9 (done); check period drift in the v3 hunt, dev and v2 from stored records (never blind_v3);
compare density profile (B1), period guard (B2), both (B3). Julien's answers: the 100 test stars stay in the search
set; the eclipsing-binary checks run alongside the re-test.
- scripts/period_drift_diagnostic.py → results/period_drift_diagnostic_2026-12-19.md (counts only; per-target in
  private/period_drift/). Metric: per-sector alignment of the catalogue transits in the fit's fold (whole-cycle
  aliases across gaps not counted; ×k periods and uncertain catalogues counted separately).
- v3 16-sector fit, dev: smeared 16/448, total loss 2. v3 hunt: total loss 2 of 2,679; partial smear not stored
  (~95 estimated from the dev rate); pixel ephemeris smeared for 83 targets, 3 pixel FAILs (2 where the pixel FAIL
  is the only strong failure).
- Frozen v2: same mechanism. Smeared 75/2,892 in the v2 hunt, 7/187 in blind_v2. The 2 density-only blind planet
  losses (L7) are on well-aligned fits. Paper 1 numbers unchanged; suggested limitation L8 (not edited in).
- docs/period_drift_and_B_options_2026-12-19.md: recommendation B3 (B2 guard first, B1 on what's left), B2 alone
  second. Waiting on Julien.

## 2026-12-19 — candidate drift check, B3 draft, L7/L8 notes, paper-2 list (nothing run or locked)
Julien: push 258bc70 (done); check the 4 strong candidates for smeared fits; B3 chosen (B2 then B1), draft the
final rule and re-test rules; add L7 cross-reference and L8; list the hunt verdicts to re-examine for paper 2.
- Candidates (names in private/candidates/): none of the v2 or v3 fits behind the 4 flags is smeared (smear
  0.12–0.38); all 4 secondary-eclipse FAILs are also found independently by frozen v2. All 4 flags stand. One
  candidate's transit sits ≈ 18 h from the TOI ephemeris; its own period explains that (stale catalogue period most
  likely). Noted for the expert email.
- Correction: the frozen v2 hunt smear count assumed 2 sectors per v2 fit; some used 1. Corrected 75 → 66 (31 likely
  FP, 35 candidate) in the diagnostic, the options doc and L8. Dev, blind_v2 and v3-hunt counts unchanged.
- docs/design_sibling_B3_2026-12-19.md: DRAFT B3 rule text (period guard with tolerance D + 0.0083 d, then density
  profile √T < 3) and re-test rules B-S2, B-S3, B-E1, B-E2, B-H; T, S1, M, L carried over. Not locked.
- docs/PAPER_NOTES.md: L7 cross-reference (labelled v3 chain, not v2) and new L8 (v2 period refit).
- private/paper2_reexamine/: 2 lost-transit hunt fits, 2 pixel-only verdicts on a smeared ephemeris (+1 lower
  priority with other strong failures).

## 2026-12-19 — phase 1b (rule B3) LOCKED before any code or run
- Julien: push af3545d (done); check 4694.01's light curve (private note); if the 12-minute term predates phase 1,
  lock B3 and its re-test rules as written, then code, test and start the re-test and EB checks 24/7.
- 12-minute origin: the search grid step 0.05 d / (3 · span) → half a step = 0.0083 d. In the multi-sector design
  since 2026-11-24 (46c1448), in scripts/sibling_search.py since 067dd52 (2026-12-09 15:40) and locked in phase 1
  (7b68249, 16:03), before phase 1 ran. Nothing comes from phase-1 results → lock approved.
- Locked: docs/design_sibling_B3_2026-12-19.md (status LOCKED; §5 adds measurement details fixed before any code:
  fit-to-failure map, missing-fit handling, stage-2 data/noise/bounds, B-E1 = density catches in the density-only
  EB simulation, B-E2 = frozen re-run of the 125 caught dev fakes, stop rule, workers), the draw order
  data/sibling_retest_1b_order_2026-12-19.csv (712 eligible search stars after removing 19 dev stars; quotas
  7/21/11/22/9/30 = 100), seeds, and docs/sibling_injection_test_1b.lock. Code md5s are added to the lock before
  the run starts. No rule, bar or threshold changed.

## 2026-12-19 evening — phase 1b code written and smoke-tested (dev stars, scratch folders, smoke seeds only)
- scripts/sibling_class_b3.py (stage 1 guard, stage 2 profile), scripts/sibling_vet_1b.py (frozen v3 chain unchanged;
  records each fit by stage in this process only), scripts/sibling_injtest_1b.py (driver: tier + inject, blinded:
  only the matched detection is kept), scripts/sibling_b3_eb.py (B-E1, B-E2; writes STOPPED on a fail),
  scripts/sibling_watch_1b.sh (idle alarm). md5s added to docs/sibling_injection_test_1b.lock under "built after
  the lock"; no rule changed.
- Smoke tests: B-E1 on 16 + 4 simulated stars (smoke seeds 995,500,000+; profile ≈ 10 s per density FAIL);
  B-E2 on 2 caught dev fakes (redone secondary / odd/even / density statuses match the stored ones); driver on 5 dev
  stars in a scratch folder (tier-3 skip works; 6 found injections vetted; every fit recorded; in one case three
  vetting fits had locked onto the dev star's own real 0.797 d signal instead of the 0.812 d injection, and stage 1
  flagged exactly those fits). Nothing from the re-test stars was opened.

## 2026-12-19 23:00 — phase 1b: EB checks paused (seed text vs code), re-test continues

Julien asked to explain the B-E1/B-E2 counts against the lock, without looking at results, and to stop any check that
differs from the lock before scoring.
- B-E1 count: 8,000 = 1,000 EBs + 1,000 planets at each of N = 2, 4, 8, 16. The 4,000 EBs are the gated test; the
  4,000 planets are the "reported, not gated" planets of the locked doc (§2 list, §5 item 5). Matches the lock.
- B-E2 count: 218 dev fakes, of which frozen v3 calls 125 likely false positive; only those 125 are redone, drop is
  scored out of 218 (§5 item 6). Checked from verdicts.csv: 218 and 125. Matches the lock.
- Mismatch: the locked doc gives EB seeds as 280,000,000 + N·1,000,000 + i. The code uses + 1,000,000 more for EBs,
  because sims/density_v3b_sim.make_v3b always offsets EBs by 1,000,000 from planets (the code docstring says so, but
  the locked doc text does not). Per Julien's instruction the EB process was stopped at 4,872 of 8,000 B-E1 stars,
  nothing scored. B-E2 had not started; it is paused too, waiting for Julien. Re-test (3 workers) untouched.
- Idle alarm: the locked watcher would fire DEAD for the stopped EB process, so it was replaced by a copy without the
  EB-process check (re-test IDLE / DEAD / HOLD / DONE checks unchanged).

## 2026-12-19 23:20 — phase 1b: keep the code's EB seeds; errata; EB checks resume

Julien chose to keep the code's seeds. docs/sibling_injection_test_1b_errata.md (E1) records that the lock's B-E1
seed text left out the existing 1,000,000 EB offset, that the offset was in sims/density_v3b_sim.py since 82ea684
(2026-12-04, before the lock), and that no results were seen. The EB checks resume from the 4,872 finished B-E1
simulations (nothing redone), then B-E2. The original idle alarm (scripts/sibling_watch_1b.sh) is back on.

## 2026-12-20 02:35 — phase 1b: B-E2 FAILED, re-test stopped by the locked stop rule

Recorded as is (results/sibling_injtest_1b/eb_rules.json).
- **B-E1 PASS** at every N. EB density catches, frozen v3 → B3: N=2 11.1% → 8.0%; N=4 11.8% → 8.4%; N=8 11.8% → 9.4%;
  N=16 9.4% → 7.5% (limit: drop ≤ 5 points). Simulated planets wrongly failed, frozen → B3: 77→45, 77→47, 97→53, 91→62.
- **B-E2 FAIL.** Frozen v3 caught 125 of 218 dev fakes; B3 still catches 114. Drop 11/218 = 5.0% (limit 3%, ≤ 6).
  8 moved by stage 1 (period guard), 3 by stage 2 (density profile, √T 2.4–2.9). 0 errors. Redone fits reproduced the
  stored status for 124/125 secondary, 124/125 odd/even, 112/125 density.
- Diagnostic (dev stars only, private/sibling_injtest_1b/eb_e2.jsonl): in all 8 stage-1 drops **every** fit failed the
  guard against the catalogue ephemeris (offsets of days, or smears of days), i.e. the pipeline's fits follow a
  different eclipse or period than the catalogue lists, so all their strong failures were set aside.
- STOPPED written by the EB process; the re-test paused all units at 1,212 of 6,000 injections (19/100 stars).
  B-S2, B-S3 and B-H are not judged (§5 item 7: judged only when all 6,000 are done). Nothing else run.
- Per the lock, B3 is not adopted as it stands. Waiting for Julien.

## 2026-12-20 — phase 1c: run order LOCKED; B3b rule, fresh B-E2 set and re-test choice drafted (nothing run)

docs/design_sibling_B3b_2026-12-20.md. Julien: "Lock this order now." Locked order: B-E1 and a fresh B-E2 first; if
either fails, the sibling search runs with frozen v3 (S3 limitation as a dated deviation); if both pass, the
injection re-test; if it passes, the search uses B3b, otherwise frozen v3. Report and wait for Julien at each step.
Draft for approval: B3b stage 1 = self-consistency guard (per-sector timing of the fit's own model; lost only if
self-smear > T14 and the one-period test fails at 3σ; no outside reference), stage 2 unchanged; fresh B-E2 = every
in-frame FP TOI in no earlier table (~264 stars; blind_v3 excluded via its run's verdicts table, needs Julien's OK),
kept blind, pass bar drop ≤ 3 points; re-test reuses the 100 phase-1b stars with new injection seeds (the 1,212
phase-1b injection records stay sealed). Pool counted without opening any blind file (364 before blind exclusion).

## 2026-12-20 — phase 1c LOCKED: B3b, fresh B-E2 set (N = 267, pass bar ≤ 8), re-test stars (before any code or run)

Julien approved B3b, the fresh FP set and reusing the 100 test stars, with option 2 for the blind exclusion.
scripts/b3b_fresh_set.py (run once; counts only; an audit hook refuses any open of data/blind_v3*; the blind run's
results table was read for its star-ID column only): 627 FP stars in the frame, 367 in no earlier non-blind table,
100 blind_v3 stars removed (200 unique IDs read), 0 also in the v3 hunt lists → N = 267 (96 with an EB-type
comment). Pass bar K = floor(0.03 × 267) = 8. Lock: docs/sibling_injection_test_1c.lock; design §7 fixes the
implementation details. Next: code, smoke tests on dev and scratch only, then B-E1 and B-E2 24/7.

## 2026-12-20 — phase 1c: B3b code, smoke tests (dev and scratch only), code md5s added to the lock

- scripts/sibling_class_b3b.py: self-consistency guard (§1, §7); stage 1 / stage 2 reuse sibling_class_b3 unchanged.
  Synthetic check: a consistent fit and a fit on another eclipse (1.1 d offset, same period) both pass; a fit with a
  0.003 d period error over 4 sectors is flagged lost; no signal → can't measure (keeps failures).
- scripts/b3b_eb.py: B-E1 and B-E2 side by side; B-E2 runs frozen v3 (v3_blind_run.star_one) per star in its own
  process (60-min cap, one retry, re-queued if power or SSD drops), fits recorded in-process; audit hook refuses any
  open of data/blind_v3*; scorer prints counts only; FINISHED when both are done (then report and wait).
- Smoke tests (scratch folders, smoke seeds 995,600,000, dev FP stars from data/dev_v3.csv): B-E1 24 sims run, guard
  measured every density FAIL; B-E2 2 dev FPs: frozen v3 classes reproduce the stored dev re-run classes (2/2);
  full run path and scorer work. No fresh-set star or real seed touched.
- scripts/b3b_watch_1c.sh: idle alarm (IDLE 1 h / DEAD / DONE).

## 2026-12-20 (22:50) — pre-decided plan for every outcome of the EB checks (Julien), recorded before they finish

Julien, 2026-12-20: "follow a pre-decided plan for every outcome of the binary checks overnight, so the Mac doesn't
sit idle." Written and committed while B-E1 / B-E2 are still running; no EB result has been looked at (progress
counts only). "Exactly at the bar counts as a pass" (as locked: B-E2 drop ≤ 8; B-E1 B3b ≥ frozen − 5 points).

1. **Both B-E1 and B-E2 pass:** commit the results and start the injection re-test right away, exactly as locked
   (design_sibling_B3b §2, §4: the same 100 phase-1b stars, seeds 3,000,000 + search_row × 100 + n, B3b, rules
   B-S2 / B-S3 / B-H of 600bc24). Driver: scripts/sibling_injtest_1c.py (a copy of the phase-1b driver with only the
   locked phase-1c changes) + scripts/sibling_vet_1c.py (frozen v3 + B3b via b3b_eb.py's Spy and b3b_of); idle alarm
   scripts/sibling_watch_1c.sh. Their md5s go into the 1c lock (code only, no rule change) after the dev test.
2. **Either fails:** B3b is dropped, as locked. Write the dated deviation note for the S3 limitation. Start the
   sibling search with frozen v3 on the 731 stars **only if its search rules are already locked in a committed doc
   from before today**. Finding, checked now (before any result): the search itself is locked (design_sibling_
   injection_test.md §3, 2026-12-09; thresholds normal 13.2 / strict 30.1 from rule T, DEVLOG 2026-12-12 and
   results/sibling_injtest/rules_final.json), but the rules for running it on the 731 stars are not: how a real
   detection is vetted (the injection adapter's neutral PASS for pixel, neighbour depth, RUWE and Gaia checks is not
   right for real signals; design_sibling_search.md, 2026-11-24, is an unlocked proposal), what tier-3 stars report
   (§3.7 sets no threshold), and what is reported per detection. So on a fail **the search does not start**: I draft
   those rules for Julien and wait.
   **Density-only tag (bookkeeping only, decided now, before any search result):** in that search, every detection
   frozen v3 calls "likely false positive" whose list of strong failures (v3_verdict.strong_v3) is exactly
   ["density FAIL"] is tagged "density-only, re-vet with v4". Verdicts don't change. The list stays in private/.
3. **Anything off** (errors, a crash, unfinished stars, a mismatch with the lock, anything unusual): start nothing,
   notify Julien, wait. Concretely, before results: eb_rules.json missing, or a STOPPED file, or the driver ended
   without FINISHED; any B-E1 N with fewer than 1,000 EBs or any error; any B-E2 star missing; any B3b error; frozen
   v3 unable to run on more than 27 of the 267 stars (10%; fewer are counted and reported, as locked); any locked or
   frozen file whose md5 differs from the 1c lock or the v3 freeze manifest; anything else unusual.

Every case: 24/7 with the idle alarm on; a phone notification right away when a run pauses (battery, SSD, disk, the
driver not running) and every hour it stays paused; a phone notification with the pass/fail numbers and what was
started. Pushes are asked for in the report and not waited on.

## 2026-12-20 — phase 1c re-test code (for outcome 1 of the plan), dev-tested; md5s added to the 1c lock

(Time correction for the entry above: it was written at about 22:15, not 22:50.)
- scripts/sibling_injtest_1c.py: a copy of the phase-1b driver with only the locked phase-1c changes (seed base
  3,000,000; B3b vetting; new folders private/ and results/sibling_injtest_1c; the 1c lock in its md5 guard; the
  phase-1b noise-tier records copied read-only at start, noise only; the 1,212 phase-1b injection records never read).
- scripts/sibling_vet_1c.py: frozen v3 (sibling_vet.vet, unchanged) + B3b through b3b_eb.py's Spy and b3b_of (the
  code that B-E1/B-E2 use); the spy is removed after every vet.
- scripts/sibling_watch_1c.sh: idle alarm (IDLE 1 h / DEAD / DONE).
- Dev test (3 dev stars, 4 injections each, scratch folder): 12/12 injections ran, 2 found, both vetted by frozen v3
  and B3b, 0 errors; scorer runs (B-H "blocks" there is the expected result on 2 found injections, as in phase 1b's
  dev test). Real-run md5 guards pass; 101 phase-1b tier records found for the selection. Nothing real started.

## 2026-12-20 23:16 — phase 1c EB checks: B-E1 PASS, B-E2 PASS → plan outcome 1 (re-test starts)

Counts only (results/sibling_b3b_1c/eb_rules.json). Run 13:38–23:16 with two battery pauses (14:13–19:04,
23:10–23:12), resumed cleanly.
- **B-E1 PASS** (B3b EB catch ≥ frozen − 5 points at every N; 1,000 EBs and 1,000 planets per N, 0 errors):
  N = 2: frozen 0.104 → B3b 0.080; N = 4: 0.117 → 0.090; N = 8: 0.106 → 0.082; N = 16: 0.097 → 0.077.
  Planets wrongly failed (reported, not gated): N = 2: 61 → 31; N = 4: 95 → 67; N = 8: 78 → 50; N = 16: 92 → 69.
- **B-E2 PASS** (fresh blind set, N = 267, K = 8): ran 267, frozen v3 can't run 0, missing 0, fakes 207, frozen v3
  likely FP 111, B3b still likely FP 110, **drop 1 ≤ 8**; moved by stage 1: 1, by stage 2: 0; B3b errors 0. Stars
  with an EB-type comment: frozen likely FP 47, drop 1. No per-star record opened.
- "Anything off" checks (DEVLOG plan, before results): none. Every N complete with 0 errors; 267/267 stars ok;
  0 B3b errors; empty stderr logs; md5 guards on the freeze manifest and the 1c lock pass.
- Next, per the plan: commit, start the injection re-test exactly as locked (scripts/sibling_injtest_1c.py), idle
  alarm and pause watcher on.

## 2026-12-21 — sibling search run rules LOCKED; driver built and dev-tested; auto-start after the re-test

Julien, 2026-12-21 (morning, re-test still running, no rule result seen): "I approve the search-run draft, sections
2, 4 and 5 as written. Lock it and commit" (87e225a; e7f7625 typo only). Build, dev-test on dev stars only, then
follow the locked order on its own when the re-test ends: all of B-S2, B-S3, B-H pass → search with B3b; any fail →
frozen v3 + S3 deviation note + density-only tag; anything off → start nothing and wait.
- scripts/sibling_search_run.py: driver (one child per star, 3 workers, caps 2 h search / 30 min vetting / 6 h star,
  one retry, resume, pauses on power/SSD, md5 guards on the v3 manifest + 1c lock + this run's lock, 9 GB floor).
  Classifier fixed at first start (b3b|frozen). Per-signal records in private/sibling_search/; counts only in
  results/sibling_search/. Tier 3: strict threshold, "low confidence" only (§3 a).
- scripts/sibling_vet_real.py: frozen v3's star_one unchanged with every check on; only the data source is replaced
  in-process (the search's own light-curve files; pixel files by frozen v3's own fetch logic into
  ExoData/sibling_search_tp). B3b via b3b_eb's Spy/b3b_of when in use. Density-only tag recorded.
- Two implementation details settled in the dev test, before any real search (no rule change):
  (1) §2 match check: the fit's mid-transit is compared with the detection's ephemeris carried to the fit's own
  epoch (the detection is the reference, as the injection is in the recovered rule). Carrying the 2-sector fit to
  mid-data failed a clear match (period 0.004% off moved it > D/2 over ~60 cycles).
  (2) §4 order: the alias and harmonic checks are applied before the vetting outcome, so a detection that is an
  alias of a known TOI is reported as such even if its vetting fit did not match (dev star: the secondary eclipse
  of a known FP TOI at the same period). Neither can ever make a candidate.
- Dev tests (scratch folders; dev stars from data/blind_v2-era dev set; real-run guards on): b3b 3 stars, frozen 5
  stars, b3b 5 stars with known TOIs left unmasked (test-only switch) to exercise vetting: 13 detections vetted,
  0 errors, 0 timeouts; categories seen: alias of a known TOI, low confidence (tier 3), likely false positive,
  not vetted (fit locked onto another signal), needs-follow-up-only; pixel files downloaded and the pixel check ran
  (its own CANNOT_RUN outcomes: < 3 transits / S/N < 5). Pause/resume mid-vetting tested (FAKE_NO_POWER).
- scripts/sibling_chain_after_retest.py: waits for the re-test driver to end; "off" if rules_final.json is missing,
  not exactly one of FINISHED/STOPPED, STOPPED not for a rule result, any failed item or vetting error, not 100 stars
  / 6,000 injections, the re-test's md5s not those of the 1c lock, or md5 guards fail → CHAIN_HELD, nothing started.
  Otherwise commits the re-test's public results, writes the S3 deviation note if frozen, starts the search.
- scripts/sibling_watch_search.sh: idle alarm (as the 1c one). md5s of all four added to docs/sibling_search_run.lock.

## 2026-12-22 — phase 1c re-test finished; auto-start hold overridden; sibling search started with B3b
- Re-test (6,000 injections, 100 stars, 0 failed items): B-S2 PASS 0.967 (n 3,109); B-S3 PASS, B3b LFP 2.1%
  (n 3,340, every bin ≤ 3.3%); B-H does not block (frozen v3 S3 9.9% overall but the 150–250 ppm bin is 16.8%
  > 15%, so frozen v3 alone fails). Locked order → B3b.
- The auto-start held (by its lock: any vetting error → start nothing): 1 vetting error, the same injection in
  B3b and frozen v3, a VizieR read timeout (1 of 6,000). It is a network failure, not a pipeline error. Counting
  it as a failure in both classifiers leaves B-S2, B-S3 and B-H unchanged. Hold overridden by Julien
  (2026-12-22); the failed vetting was not re-run (no retry in the 1c lock). Results recorded as is (f348860).
- Search-run amendment 1 (Julien, 2026-12-22, before any search result): a search vetting that fails only because
  a server did not answer (timeout or connection error; our own time caps excluded) is "not vetted (network)";
  the search keeps going; those are re-run once at the end with the same frozen code, and the counts (first
  pass, re-run, still failed) are reported. Design doc §7 and the lock md5s updated. Dev test on dev stars, scratch
  folder: one record faked as a VizieR timeout → re-run pass re-vetted it to the same category as the original
  run; first pass 1, re-run 1, still failed 0.

## 2026-12-23 — sibling search follow-up diagnostics (counts only; per-signal details in private/)
Diagnostic only: no verdict, number, flag or locked rule changed.
- **6 needs-follow-up flags** (private one-pagers): none has a TOI or CTOI at its period on ExoFOP (2026-12-23).
  - 1 of 6 is the host star's own eclipsing binary: the star is in the TESS EB catalogue and the signal's period
    is P_EB/3 (< 0.001% off). Frozen v3 called it likely false positive on density alone; B3b set the density
    failure aside and moved it to needs follow-up. B3b let one known binary harmonic through.
  - 5 of 6 have P = 0.55–0.62 d, the longest search box (4.8 h), and hundreds of "transits". For all 5 the box
    is longer than the longest transit the star allows; for one the orbit would be inside the star. For 3 of
    them the vetting fit's SNR is 1.8–5.5 against a search SNR of 17–52. One star has variable stars at a
    similar period nearby (no period match). This looks like stellar variability, not transits.
  - Period ratios to the known planets: none within 1% of a small ratio (alias rule); one is within 0.22% of 5:2.
    Every pair is Hill-stable on paper (8.8–88 mutual Hill radii); that does not help when the signal is not a transit.
- **18 "fit locked onto another signal"**: 0 of 18 on the known planet's period (or ½×, 2×). 10 of 18 had the
  right period but the wrong transit time; 8 of 18 a period 1–3% off. Same measure in the 1c injection re-test
  (vetting period within 1% of the detection's): 89% agree there vs 57% in the search (under 1 d: 92% vs 56%).
  The difference comes from the signals: 50 of 60 search signals have P < 1 d (piled up above the 0.5 d floor)
  and 38 of 60 use the longest box, the signature of smooth variability with no single dip to fit; injections
  are clean transit shapes.
- **4 density-only tags**: B3b set the density failure aside on all 4 and called them needs follow-up. 3 are on
  tier-3 stars (reported only as low confidence); the 4th is the binary harmonic above.
- Draft (not locked, not run): docs/design_masked_vetting_2026-12-23.md — vetting with the known planets'
  transits masked, an M1/M2 injection test, about one day of computer time. The diagnostics say masking is unlikely
  to bring back most of the 18; it also notes a separate "duration too long for this star" check idea.

## 2026-12-23 (later) — masking test dropped; completeness and limits; v4 brief items; EB search draft
- **Masked-vetting test not built** (Julien, 2026-12-23): the diagnostics show 0 of 18 unmatched fits landed on the
  known planet's period, so masking the known planets has low expected payoff. docs/design_masked_vetting_2026-12-23.md
  stays as a draft for the record.
- Completeness table and sibling upper limits from the 1c re-test: results/sibling_completeness_2026-12-23/;
  PAPER_NOTES P2-R1.
- v4 brief: duration check, short-period variability filter, B3b's binary leak, scale-up condition.
- Eclipsing-binary search: design DRAFT docs/design_eb_search_2026-12-23.md (not locked, nothing run).

## 2026-12-23 — SSD cleanup (Julien approved; ExoData only) + SSD lines lowered + EB stage-A list
- Re-download manifest committed **before** deleting: results/ssd_cleanup_2026-12-23/ (4,886 hunt A/C pixel files with md5;
  covers both the deleted and the kept files, so the public file does not reveal the keep list, which is in private/).
- Deleting: 4,802 pixel files (231.4 GB) of finished hunt A/C stars. Kept: every light curve, the paper-1 stars,
  the evidence stars, the 6 sibling flags, hunt B/T, b3b_eb, sibling_search_tp, prepared, and all non-hunt cache files
  (blind and dev included, never opened).
- SSD lines (Julien): copying stops below 100 GB free (was 300), pixel files are not kept below 115 GB (was 315).
  scripts/v3_hunt_mover.py; all hunt lists are finished, so nothing in flight changes. The Mac floor stays at 9 GB.
- EB search setup (nothing searched): scripts/eb_stageA_targets.py → data/eb_stageA_targets_2026-12-23.csv, 3,347 stars.
- **Done:** 4,802 files deleted (231.4 GB of file data); the drive's free space went from 339 to 579 GB (drive blocks and
  macOS sidecar files account for the ~8 GB more than the file sizes). All 84 kept files were checked present; 0 deleted
  files remain. (Earlier reports' "317 GB free" were GiB from df; in GB that was 339.)

## 2026-12-23 — EB search: locked and started (Julien approved P1, P2, AWS×3 + prefetch, MAST pool, batch 2)
- Design §10 (additions) and §11 (P1 single-sector orbit split, longest period ~13 d; P2 flatten mask; downloads;
  batch 2) locked with every code and list md5 in docs/eb_search.lock before any test.
- Stage B: 10,000 stars (seed 20261223) from 588,387; batch 2: the next 39,978 of the same order (first 10,030
  re-checked identical). T1: 200 TESS-EB-catalogue binaries (100 detached). T2: 200 VSX variables (177 ROT).
- Speedup: AWS 3 streams 6,613 stars/h vs 53 baseline; files byte-identical.
- Auto chain: T1 → T2 → T3 → score; all pass → A → B → batch 2 (until 2027-01-02 18:00 PT).

## 2026-12-24 — EB search round 1 failed (T1, T3); round 2 fixes approved (F-a…F-e) and built
- Round 1 (counts): T1 detached 62/100 (bar 90), all 124/200 (bar 80) → FAIL; T2 0/200 binary, 11 EW-like → PASS;
  T3 264/3,347 flipped called binary (bar 1 %) → FAIL; edge pile-up flagged in all three. Nothing started.
  Diagnosis: results/eb_search/round1_2026-12-23/TESTS_DIAGNOSIS_2026-12-24.md.
- Julien approved F-a (timing halves test), F-b (sub-multiple check), F-c (doubling needs independent detection +
  within-sector odd/even), F-d (look-elsewhere secondary bar), F-e and fresh tests T1′/T2′/T3′ (1,200 flipped).
- **F-e is a change made after seeing the round-1 test results.** Edge pile-up now counts binary-class detections
  only. Physics reason: contact binaries and smooth variables are expected to fit the longest allowed box, so their
  edge detections do not mean the search is stuck. The check stays on (25 % bar) for binary-class detections.
- Eccentric binaries under F-c: still found by the secondary scan at P (design §12.6; synthetic check passed).
- **Build fixes a and b (approved by Julien 2026-12-24) are changes found during the build, before any fresh test
  star was drawn** (synthetic light curves and dev stars only):
  a. Corrected F-b. As drafted it wrongly multiplied 126 of 375 correct periods in simulation. Corrected (every slot
     ≥ 3 eclipses; empty = undetected, < ⅓ of the deepest slot and shallower at the look-elsewhere z over every pair of
     slots; repeated until no slot is empty): 0 of 375 changed, 175 of 180 sub-multiples brought to the true period.
     Reason: at the true period every slot holds an eclipse; "empty" must survive the number of comparisons made.
  b. Secondary scan skips phases whose box overlaps the primary. Reason: a box containing primary-eclipse points
     measures the primary. Round 1 had 15 of 132 T1 and 4 of 330 T3 EB-2 calls with this overlap.
- Fix c (one-parity doubling) tested by Julien's pre-set rule: 0 of 396 correct periods changed, but 0 of the 25
  benefit cases F-b missed were fixed (24 are one-sector 9–12 d stars that fail the halves test c also needs) → c is
  OFF, recorded as a future fix. Seen in passing: one benefit case where F-c doubled a true single-eclipse period on a
  chance 3.15σ odd/even (red noise, few eclipses); 0 such in the 396 safety cases. No change made.

## 2026-12-24 — EB search scale-up (Julien): goal 50,000, stretch 100,000; batch 3; school nights; 4th worker
- Batch 3 = positions 50,031–100,030 of the same order (49,973 stars; pool 588,387 rebuilt identical; stage B and
  batch 2 re-checked). T1′/T2′/T3′ stars are dropped from batch 3 at run time.
- After Jan 2 18:00 PT: nothing new starts, started stars finish, report; then school nights only (B rest → batch 2 →
  batch 3) until batch 3 is done or Julien says stop. Light curves kept only while the SSD has ≥ 150 GB free.
- Mac: Apple M3, 8 cores (4P + 4E), 8 GB. 4th-worker test (30 speedup stars, round-2 code): 3 workers 979 stars/h,
  4 workers 1,124 stars/h (+15 %), identical results 30/30, largest process 0.29 GB → 4 kept, but only while Julien
  is not using the Mac (10 min idle) and ≥ 3 GB memory is free; otherwise 3.
- Round-1 result files moved to results/eb_search/round1_2026-12-23/.
- Fresh tests drawn after the lock (344b5b7): T1′ 200 binaries (eligible 1,338 detached, 1,738 others); T2′ 200
  VSX variables (618 tried; 177 ROT, 11 ACV, 4 DSCT, 3 BY, 3 RRAB, 1 GDOR, 1 RRC); T3′ 1,200 stars at positions
  50,031–51,231 (2.81 sectors on average; dropped from batch 3 at run time → batch 3 runs 48,773 stars).
- 2026-12-24 evening, speed-only change (Julien: "find out why downloads are slow and speed them up without changing
  results"). Cause: not downloads. Every star's process searched the whole SSD for light-curve folders before starting
  (19–40 s of a ~38 s star); round-1 T3, with no downloads at all, ran at the same ~280 stars/h. Downloads use AWS,
  prefetch runs 6 stars ahead with 3 streams. Fix: the driver does the folder search once per stage and passes the list
  to each star; a star re-checks the stage's own download folders. Test: same folder list; 30/30 T3' stars identical
  search output; 30/30 stage-A stars identical files (results/eb_r2_build_2026-12-24/speed_fix_*). Applied after T3'
  was scored, with one planned stop/restart (STOPPED file); stars running at the stop are redone. No rule, threshold,
  order, storage floor, download method, stream count or prefetch setting changed; the lock gets the new eb_run.py md5.
- 2026-12-24 22:02 round-2 tests scored (counts only; results/eb_search/TESTS.md): T1′ FAIL — detached 75/100 at the
  catalogue period (bar ≥ 90 %), all 137/200 (bar ≥ 80 %); round 1 was 62/100 and 124/200. T2′ PASS (1/200 binary,
  10 EW-like). T3′ PASS (9/1,200 binary). Flagged as off: T3′ edge pile-up 4 of 10 binary-class detections. Nothing
  started; waiting for Julien. Diagnosis of the 25 detached misses, counts only, nothing changed: 10 no binary call
  (3 no detection, 3 EW-like, 3 "eclipse-like, not confirmed", 1 "variable"); 7 binary at 2× the catalogue period;
  6 binary at another period (¼, ⅕, 0.55, 0.8, 9×); 2 binary at the right period but off by 0.8–1.9 % (bar 0.5 %).
  The speed-only change (0024561) was applied after scoring, with no run going.
- 2026-12-24/25 round 3 (Julien: period clean-up, edge fix, pre-set fallback; design §14). Asked one question before
  locking: all round-2 edge flags were at the longest box, not the period edges; Julien chose the box-edge test (a
  change made after seeing results, labelled in §14.3). Built behind fixes_r3: (a) period clean-up — simulation 0/519
  correct periods changed, 304/320 wrong periods fixed (same counts on prototype and built code); (b) period-edge flag
  with the locked 1.1 bin width at both ends; box-edge test for the pile-up check; (c) F-c defers to (a) through
  Rule B (near-equal pairs at depth ratio 0.9 mostly become "P or 2P"). Fallback written into scoring. Checks:
  eccentric synthetics unchanged; 30 real stars 0 errors, identical; dev stars as round 2 except one false
  positive's period now at its catalogue value. Round-2 results moved to results/eb_search/round2_2026-12-24/.
- 2026-12-25 round-3 fresh tests drawn after the lock (d746c84): T1″ 200 binaries (eligible 1,238 detached, 1,638
  other); T2″ 200 VSX variables (650 tried; 173 ROT, 9 DSCT, 7 ACV, 5 BY, 4 GDOR, 1 RRC, 1 RRAB); T3″ 1,200 stars at
  positions 51,232–52,433 (2 test stars skipped; 2.94 sectors on average). No star used in any earlier test or stage A.
  Batch 3 runs 47573 stars.
- 2026-12-25 report-only breakdown (Julien; no rule change): scripts/eb_t1_breakdown.py splits T1 matches into exact
  period vs "P or 2P", same match rule as scoring. It is a separate script, so the locked eb_run.py is untouched
  while round 3 runs. Check on round-2 T1′ reproduces the scored totals: detached 75/100 = 64 exact + 11 "P or 2P";
  all 137/200 = 121 exact + 16 "P or 2P".
- 2026-12-25 04:28 round-3 tests scored (counts only; results/eb_search/TESTS.md): T1″ FAIL — detached 77/100 at the
  catalogue period (bar ≥ 90 %), all 132/200 (bar ≥ 80 %). T2″ PASS (2/200 binary, 13 EW-like). T3″ PASS (8/1,200).
  Errors 0/0/0; edge check fine (T1″ 1/160 binary-class). Fallback does NOT apply: binary at any period is detached
  87/100 (needs ≥ 90) and all 151/200 (needs ≥ 160). Nothing started; waiting for Julien.
  Breakdown (Julien's request, no rule change): detached 77 = 71 exact + 6 "P or 2P" (0 from Rule B); all 132 = 125
  exact + 7 "P or 2P" (0 from Rule B). Round 2 for comparison: detached 75 = 64 + 11; all 137 = 121 + 16.
  Misses (scripts/eb_t1_misses.py → results/eb_search/T1_misses.md, counts only): detached 23 = 7 binary at ½× the
  catalogue period, 2 at 2×, 1 just off, 4 no detection, 9 no binary call (6 "eclipse-like, not confirmed", 1 EW-like,
  1 edge, 1 variable). All 68: 23 EW-like, 17 "eclipse-like, not confirmed", 12 at ½×, 4 no detection, 4 variable,
  others ≤ 3.
  Finding: the period clean-up's Rule A changed 19 periods that were right before it to ½× (12 detached, 7 other),
  and fixed 27. All 19 are EB-2 near-twin pairs (secondary/primary depth 0.60–0.85, circular: phase 0.49–0.51, deep
  3–47 %); the Δχ² gains at ½× were 10²–2×10⁵ against a cut of ~14. The simulation said 0 of 519 — so on real, deep,
  high-signal eclipses the trapezoid shape does not fit well enough and the χ² test is far too confident. The design
  promise "never change a correct period" did not hold on real stars. Using the pre-clean-up periods would give
  detached 80/100, all 138/200 — still a fail; even perfect periods would cap at 87 and 151 (the any-period counts),
  below both bars. So the remaining gap is mostly stars never called a binary, not periods. Nothing was changed.
- 2026-12-25 round 4 (Julien; last round, no round 5): design §15, all changes made after seeing T1″. Period clean-up and
  F-c's deferral off. Causes of the 13 uncalled T1″ detached binaries: 6 lacked binary evidence (shallow, not V-shaped,
  no second eclipse), 2 smooth-wave rule, 1 edge, 4 no detection. Fixes: (b) distinct eclipses on a smooth wave, (c2)
  eclipsing body > 2.5 R_Jup. Tried and off: (c1) second-eclipse test at phase 0.5 (changed no star). First build of (b)
  added 3 false calls on used T3″ stars; two physical limits (depth ≤ 100 %, only eclipses left after the wave is removed)
  removed them. Final checks: nothing raised in simulation, dev stars or used T2/T3 sets; simulated detached binaries on a
  wave 22 → 52 of 60. Scoring rules §15.3–4 tested on six cases. Rule set before results: if T1‴ fails without the
  fallback, run round 4 if T2‴/T3‴ pass, else round 3 with the clean-up off. Round-3 results moved to
  results/eb_search/round3_2026-12-25/.
- 2026-12-25 round-4 fresh tests drawn after the lock (1175474), counts only; no star used in any earlier test, stage A, B or
  batch 2, and no overlap between the three (checked):
  T1p: eligible detached 1137, other 1538; drawn 200
  T2p: VSX candidates 41072, tried 673, kept 200; skipped {'no 2-min data': 356, 'no TIC within 2"': 38, "eclipsing type within 2'": 22, 'excluded': 57}
  types {'ROT': 180, 'DSCT': 6, 'ACV': 5, 'GDOR': 3, 'SPB': 3, 'RRC': 1, 'BY': 1, 'RRAB': 1}
  pool 588387; checks passed (stage B, batch 2, T3′ and T3″ match); T3‴: positions 52434–53633, 1200 stars, 0 test stars skipped; single-sector 600; mean sectors 2.88
- 2026-12-25 worker rule (Julien; design §16): 4 workers at all times, 3 only below 0.8 GB available memory or ≥ 1 GB/min
  of swap writes. Applied after the round-4 tests were scored, with one stop/restart at the start of stage A (stars
  running at the stop are redone). Speed only.
- 2026-12-25 13:39 round-4 tests scored (counts only; results/eb_search/TESTS.md): **T1‴ FAILS the pre-set bar** — detached
  81/100 (bar ≥ 90 %); all 160/200 (bar ≥ 80 %, met exactly). T2‴ PASS (2/200 binary, exactly at the 2 % bar; 15 EW-like).
  T3‴ PASS (8/1,200 binary; 80 EW-like, reported). Errors 0/0/0; edge check fine. Fallback does NOT apply: binary at any
  period is detached 89/100 (needs ≥ 90, missed by one star); all 179/200 (needs ≥ 160, met). So §15.4 applies as set
  before the results: the search runs with the round-4 configuration, T1 recorded as failed, no round 5.
  Measured completeness: detached 81 = 76 exact + 5 "P or 2P"; all 160 = 152 exact + 8 "P or 2P".
  Misses: detached 19 = 6 binary at 2× the catalogue period, 2 at an unrelated period, 4 no detection, 7 no binary call
  (3 "eclipse-like, not confirmed", 2 EW-like, 1 variable, 1 edge). All 40: 11 at 2×, 8 other wrong periods, 6 no
  detection, 15 no binary call (9 EW-like). Periods in the lists may be a harmonic of the true one.
  Round 3 → 4 used different stars, so part of any difference is chance.
- 2026-12-25 13:39 worker rule §16 applied (5fffb0d) with one planned stop/restart; stage A started 13:40, 3,341 stars.
- 2026-12-25 worker rule (Julien; design §17): up to 6 workers after 10 min without input, 4 while in use, same memory guard.
  Applied during stage A with one stop/restart (stars running at the stop are redone). Speed only.
- 2026-12-25 23:32 false idle alarm: the watcher's star counter (`ls` on a wildcard) failed once there were too many files
  and read 0. Now uses `find`. Alarm script only; the search kept running and is unchanged. Lock md5 updated.
- 2026-12-26 00:48 stage A finished: 3,347 stars, 0 errors, 0 network failures. Detections by class: 262 EB-2, 61 EB-1, 38 EB-T,
  85 EW-like, 83 "variable, not a binary", 2,013 "eclipse-like, not confirmed", 8 "edge, not confirmed". Pile-up check passed
  (501 stars, 45 counted, 0 at an edge). Counts only, nothing vetted; binary calls on planet or candidate hosts need manual
  review. Stage B (10,000 stars) started 00:49.
- 2026-12-26 **change to the approved worker rule** (Julien). The rule approved on 2026-12-25 morning (§16) was 4 workers, 3 when
  memory is low. That night Julien asked for 5 or "as much as possible" while away from the Mac; Claude chose the cap of 6
  (§17). Confirmed 2026-12-26: 6 is OK while Julien is away, if results are identical and available memory stays above the
  0.8 GB guard; 4 or fewer whenever the Mac is in use. First night: 4 → 5 at 00:50, 6 at 00:53, back to 4 at 08:53, the first
  check after the Mac was used; the 0.8 GB and swap guards did not trip while at 5–6.
- 2026-12-26 error filing fixed (Julien): MAST's "RemoteServiceError: Request failed" was filed as "error", which is never
  retried. Server and connection failures are now always filed as "network", by type as well as message, and get the stage's
  one re-run; 26 test cases right (results/eb_worker_away_2026-12-25/net_test.out). Applied 08:58 without stopping the run:
  each star starts from the file on disk; lock md5 updated. The 9 stage-B stars approved for a retry, plus a tenth with the same failure
  after the report, are refiled as "network" (old filing noted in each record) and retried once when stage B ends. Filing
  only; no search rule, threshold or star order changed.
- 2026-12-26 files per star checked (Julien): nothing is missing. The "2.9 sectors per star" figure counts every sector MAST lists;
  the locked rule (§10.3) uses at most the 6 earliest, which makes the average 2.24 for stage B and 2.23 for batches 2 and 3. All
  7,457 finished stage-B stars checked used exactly min(6, listed) files, and all of those were searched. 565 (7.6 %) have more than
  6 sectors; the rule leaves out 4,660 of 21,267 listed files.
- 2026-12-26 same results at 6 at once: 40 finished stars re-run with 6 going at once (4 from the live run + 2) gave exactly the
  stored search output: 20/20 T3‴ stars stored with 3 workers, 20/20 stage-B stars stored with 6 (10 detections among them;
  most stars have none). Search output only, not the catalogue look-up. Whether 6 is faster than 4 is not yet measured.
- 2026-12-26 **change to the storage rule of §13** (Julien): from now on the light curves of stage B, batch 2 and batch 3 stars that
  were searched without errors and have no detection of any kind are deleted for good, now and as the run goes
  (scripts/eb_cleanup.py, separate from the locked search code). Reason: at the 150 GB floor the locked mode stores files
  on the Mac, where files fetched ahead are not found and would be downloaded twice; cleaning keeps the run off the floor.
  The 150 GB floor stays as a backstop. Kept: any star with a detection of any class, failures, unfinished stars, stars
  in stage A or a test list, and a fixed random sample of 200 no-detection stars (seed 20261226, drawn before any deletion).
  Before every round all error-free stars and their sectors go into the committed re-download manifest. It lists every
  searched star, not only the cleaned ones, because naming those would publish per-star results; the exact list of
  deleted files is private. Safety test on a made-up folder: all checks right (results/eb_cleanup_2026-12-26/).
- 2026-12-26 09:33 cleanup on. Test on 5 real stars: 12 files deleted, downloaded again byte for byte the same, re-searched with
  identical results, 19,659 other finished records unchanged. First round: 6,590 stars, 14,003 files, SSD 399.1 → 473.1 GB free.
  Checked after it: every star with a detection and all 200 kept stars still have all their files; no star with a detection or a
  failure was cleaned. New rounds start when 1,500 stars are waiting. (File sizes sum to 27 GB; the drive's large blocks make
  them take 74 GB, so the free-space change is the figure to report.)
- 2026-12-26 12:30 **stage B finished**: 10,000 of 10,000 stars searched, 0 errors. 22 stars failed on the network the first time; all 22
  worked on their one re-run. Detections by class: 120 EB-2, 47 EB-T, 42 EB-1, 801 EW-like, 200 eclipse-like not confirmed,
  840 variable not a binary, 11 edge. By category: 24 new binary candidate, 70 new with the source not checked, 229 at a known
  binary (140 recovered, 89 with new period info). Candidates are not confirmed. Batch 2 started 12:31 (39,978 stars to do).
- 2026-12-26 catalogue look-up faults found while designing a separate cross-check (docs/design_eb_crosscheck_2026-12-26.md, draft, not
  run). (1) VizieR outages were saved as normal answers and read as "no catalogue match": 30 of stage B's 94 "new" signals (10 of 24
  candidates, 20 of 70 not source-checked) and 166 of 641 EW-like "no match" had a failed or incomplete look-up. So "0 errors" for
  stage B holds for the search, not for the catalogue look-up. (2) The VSX rule "type contains E" also accepts non-eclipsing types and planet
  hosts (EP): 46 of stage B's 229 "known binary" labels rest only on those. Labels are provisional until the cross-check. The run was not changed.
- 2026-12-26 15:11 **change to locked code** (scripts/eb_xmatch.py; Julien approved): a VizieR error page or an answer without its column
  header is now a network failure, so the star gets the stage's one re-run; a bad saved answer is asked for again. Before, both were
  read as "no catalogue match". It changes no search rule, threshold or star order. Applied without stopping the run; lock md5
  updated. Test: 295 saved bad answers refused, 2,295 good ones accepted and read the same, 150/150 finished signals keep their label
  (results/eb_crosscheck_2026-12-26/lookup_test.out). 24 of the header-less answers asked again: all complete now, 15 with entries.
- 2026-12-26 15:48 **catalogue cross-check, first round; corrected counts** (docs/design_eb_crosscheck_2026-12-26.md). All tests passed first: failures
  handled, known binaries 200/200 by TIC and by position, chance binary matches 1/200 (bar 10). 421 signals (A 55, B 337, batch 2 so far 29); every
  catalogue answered. All 22 "recovered" binaries with an incomplete first look-up came back as known, same period. Before → after:

  | | stage A | stage B | batch 2 to 15:33 |
  |---|---|---|---|
  | new binary candidate | 3 → 0 | 24 → 9 | 3 → 2 |
  | new, source not checked | 20 → 0 | 70 → 33 | 15 → 12 |
  | known binary | 79 → 50 | 229 → 215 | 67 → 58 |
  | nearby binary | 3 → 3 | 40 → 48 | 9 → 9 |
  | known variable, not listed as eclipsing | 0 → 0 | 0 → 128 | 0 → 13 |
  | nearby variable | 0 → 0 | 0 → 2 | 0 → 0 |
  | TOI/CTOI or planet host, manual review | 288 → 341 | 0 → 3 | 0 → 0 |
  | EW-like, no catalogue match | 53 → 52 | 641 → 566 | 111 → 111 |

  These replace the stage A counts logged at 00:48 and the stage B counts at 12:30. Stage B known binaries: 185 of 229 kept, 44 removed, 30 added.
  "Known variable" is not a verdict: none of the 43 "new" signals moved there has a matching period, so some may still be
  new binaries; they are looked at by hand. Signals not in the round, such as EW-like with a complete first look-up, were checked in the first three
  catalogues only. The search still writes its own first labels; this step corrects them daily.

**2026-12-26 18:06, two hung workers ended by hand (batch 2).** Two of the workers had waited about 21 min on silent
MAST connections (0% CPU). They were killed with the same signal the run itself sends at its 45-min limit, so the run
puts both stars back in the queue and searches them again; it counts as one of each star's 3 attempts. No code, rule,
threshold or star list changed; the two stars are searched later than their place in the order.

- 2026-12-26 18:42 **change to locked code** (scripts/eb_run.py; Julien approved): downloads. Light curves already came from AWS; the hangs were in the
  pixel check, which searched and downloaded from MAST with a 10-min limit per silent connection. Now (1) a connection with no data for 30 s
  (AWS) or 90 s (MAST) is given up, tried once more, then filed as network (the stage's one re-run); other failures keep their old tries;
  (2) pixel files come from AWS, sizes checked, with MAST as the fallback; the neighbour list still comes from MAST. It changes no search rule,
  threshold or star list. Applied without stopping the run; lock md5 updated; new pixel results carry "tp_from". Tests, all passed
  (results/eb_download_fix_2026-12-26/): fake server that goes silent; AWS names and sizes = MAST's for 140 of 140 stored stars; 18 stars'
  files byte-identical and pixel results identical; 4 whole stars identical (42, 8, 156, 102 s; first run 157, 542, 970, 466 s); MAST
  fallback 2 of 2 identical. The MAST limit was first 60 s and was raised to 90 s before the switch: MAST was overloaded from about 18:20
  to 18:36 and still gave good answers after 66 s. The file and whole-star tests ran with 60 s; only that number changed after them.

- 2026-12-27 07:29 catalogue cross-check, second round: 189 more batch 2 signals, every catalogue answered. Batch 2 so far, before → after:
  new binary candidate 34 → 28 (4 known binaries, 2 known variables); new, source not checked 119 → 82 (37 known variables). Provisional
  until batch 2 ends (results/eb_crosscheck_2026-12-26/COUNTS.md).

- 2026-12-27 11:15 **why batch 2 has more new candidates than stage B** (Julien asked; counts only; results/eb_b_vs_b2_2026-12-27/COUNTS.md).
  Unmatched signals per 10,000 stars: 42 in stage B, 75 in batch 2 (candidates alone 9 and 19). No processing cause found: repeat look-ups
  152 of 152 unchanged, same data per star, same total binary signals (209 per 10,000 in both), no step at either fix. Candidates alone are
  borderline for chance (p 0.045); both labels together are not well explained by chance (p 0.001; per star 0.004). Open; one repeat on
  stars not yet seen when batch 2 ends, test fixed in COUNTS.md. No rule changed.

- 2026-12-27 13:00 **added diagnostic for the stage B / batch 2 repeat test** (Julien asked; decided before the repeat test runs): counts of
  stars and new candidates whose 2-minute data are all later than the TESS catalogues' last sector (26, 45, 82). The repeat test itself is
  unchanged. Definitions and script fixed in results/eb_b_vs_b2_2026-12-27/; tested on made-up labels only; no real split looked at.

- 2026-12-27 23:40 **paper notes corrected (docs/PAPER_NOTES.md, R5 and R6; Julien asked).** The candidate significances and ratios there were v3
  fits; replaced by the frozen v2 values. "Every depth is far above the planet limit" is wrong for Candidate D (1.9-2.8 times). "No
  public comment calls any a false positive" is wrong for Candidate B (a user entry on ExoFOP). "None is in VSX" is wrong for one
  (rotational variable, no period; re-checked today). New rules at the top of the file: paper 1 quotes v2 hunt numbers only, and public
  files use Candidate A-D, never TOI or TIC numbers. No verdict or result changed. Git history is not rewritten.

- 2026-12-27 **names rule relaxed (Julien).** TOI numbers may appear in repo files; this replaces the labels-only rule recorded in the
  entry above. Still no ExoFOP posting and no public announcement of the four candidates until after the expert check.
  docs/PAPER_NOTES.md keeps the Candidate A-D labels for now; no other file is scrubbed and git history is not rewritten.

- 2026-12-28 07:36 catalogue cross-check, third round: 293 more batch 2 signals, every catalogue answered. Batch 2 so far, before → after:
  new binary candidate 82 → 60 (9 known binaries, 12 known variables, 1 nearby binary); new, source not checked 264 → 169 (1 known binary,
  93 known variables, 1 nearby binary). Provisional until batch 2 ends (results/eb_crosscheck_2026-12-26/COUNTS.md).

- 2026-12-28 12:15 **batch 2 finished; repeat test and sector check run once** (counts only). 39,978 stars ok, 0 errors, 307 of 307 network failures
  recovered. Final cross-check, before → after: new binary candidate 107 → 74; new, source not checked 334 → 207. Repeat test: unmatched
  signals 42 per 10,000 in stage B against 72 (as written, p 0.0012) and 68 (re-run stars by first try, p 0.0056): the gap repeated, but both
  tests share the stage B stars, so chance in stage B stays possible. Sectors do not explain it (61.0 and 61.1 % of stars first seen after sector
  26). Batch 3 started 12:03 with 46,373 stars: the total will be 99,698, as test stars are dropped (design §13). No rule changed.

- 2026-12-28 13:30 **batch 3 comparison test fixed (Julien asked), before any batch 3 label was looked at**: unmatched signals per 10,000 against stage B
  (42) and batch 2 (70); readings fixed in results/eb_b_vs_b2_2026-12-27/COUNTS.md. Batch 3 was at 1,457 stars, past the 1,000 aimed for, so only
  stars first tried after 14:00 count. Run once when batch 3 ends.

- 2026-12-28 13:27 **top-up to 100,000 fixed (Julien asked), before any batch 3 result was looked at**: the next 302 stars of the same order, positions
  100,031-100,334, drawn by scripts/eb_topup_draw.py after it rebuilt positions 1-100,030 exactly. Run after batch 3 with the same rules
  (docs/design_eb_topup_2026-12-28.md). The running search is not touched.

- 2026-12-29 07:25 catalogue cross-check, daily round: 208 batch 3 signals, every catalogue answered. Batch 3 so far, before → after: new binary
  candidate 39 → 20; new, source not checked 110 → 63. Provisional; the batch 3 comparison test waits until batch 3 ends, as fixed.
- 2026-12-30 07:20 catalogue cross-check, daily round: **incomplete**. 289 new batch 3 signals, all "look-up incomplete": both VizieR servers failed (the Harvard
  mirror redirects to itself since about 06:00; the Strasbourg site is degraded). The 208 signals of 2026-12-29 keep their outcomes. The 289 are asked again when
  VizieR answers.
- 2026-12-30 10:10 **retry rule changed (Julien), before batch 3's first pass ended, before any batch 3 retry and before the batch 3 comparison test.** A star that failed
  only because of a network or catalogue look-up error (status "network") may be retried up to 5 times (was: once), and only while the services are answering.
  Every try counts, also one lost to a new outage. Same code, settings, detection rules and thresholds for every try. It applies to batch 3 and the top-up; no other
  stage has failed stars. Until VizieR answers properly the retries and the top-up are held (batch 3's first pass goes on).
  Reason: only stars with a detection are looked up in the catalogues, so stars lost to the VizieR outage are mostly stars with detections; leaving them out would bias
  the batch 3 test low. The comparison test runs only after every recoverable star is done, and the number never recovered is reported with it.
  Already seen when this was decided: batch 3's daily class counts and one provisional cross-check round (2026-12-29). Not seen: the comparison test, or any rate after
  the outage. The rule does not look at a star's result, only at its status.
- 2026-12-30 10:15 built for the retry rule: scripts/eb_retry.py (holds and retries; uses the locked run_units() for every try, 60 stars at a time, services asked
  before each batch; self-test 9/9) and scripts/eb_watch_retry.sh (the watcher, which also accepts eb_retry.py as the running driver). When batch 3's first pass ends,
  eb_retry.py stops the driver with its own STOPPED file and does the retries itself, whether or not VizieR is up, because the driver would retry once only.
  No locked file changed. scripts/eb_watch.sh, which is locked, was edited by mistake for under a minute and restored to its committed, locked version (lock check OK);
  the running watcher used its old copy throughout and no search code was involved.
- 2026-12-30 10:10 eb_retry.py started and waiting for the first pass to end (the two entries above were written at 10:06 and 10:08; their times were rounded up).
- 2026-12-30 12:41 **crash and restart.** The Mac froze and was force-restarted (boot 12:15); the SSD was unplugged suddenly. Batch 3's first pass was 46,280 of 46,373 stars
  in; the last record is from 12:13:12. The Mac's log shows short charger drop-outs at 10:59 and around 12:11; the battery was full, so the cause of the freeze is not known.
  Checked before restarting: all 99,605 star records (A, B, batch 2, batch 3) open, none empty or cut off; shared lists and logs end on whole lines; the 1,455 batch 3 files
  written since 11:30 and 400 older ones, drawn at random, pass their FITS checksums (computed from the raw bytes; astropy's own check also fails on files that
  are intact, so it was not used); lock check OK; git intact. Not checked: the contents of older ExoData files outside batch 3, and the disk itself.
  2-4 stars were mid-run; they left no record and start again from scratch. No network retry had been used. All seven jobs were restarted at 12:40 with the same rules and
  settings (Julien's OK); retries and the top-up stay held until VizieR answers. A read-only verify of the SSD, without repairs, follows after the 100,000 stars and the
  batch 3 test (Julien).
- 2026-12-30 19:50 **catalogue server switched to VizieR's South Africa copy (Julien).** The Harvard server has redirected to itself since about 06:00 and the Strasbourg site is
  degraded. Rule fixed first (results/eb_vizier_mirror_2026-12-30/RULE.md): switch only if every answer is the same as before. Result: 300 signals of 240 stars, all 13
  catalogues, equal in every digit, same labels; the six whole tables the same; 400 of 400 look-ups of the search's own code the same; same VSX version (2026-10-18). PASS.
  Changed: the address in eb_xmatch.py (locked: lock updated, old md5 noted there); in eb_crosscheck.py the copy is asked first, then the two usual servers; the
  service check in eb_retry.py waits 100 s instead of 40 s, because the copy is slow. No detection rule, threshold, catalogue or matching rule changed.
  Held since 12:47 for 909 stars; no try had been used.
- 2026-12-31 00:20 **batch 3 finished: all 46,373 stars searched, none lost.** 909 stars had failed on network errors in the first pass; retried from 19:47 on the South Africa
  copy: 865 needed one try, 41 two, 3 three. Never recovered: 0. (Correction: the server switch was at 19:46, not 19:50 as the entry above says.)
  The final cross-check round (488 signals) started at 00:20; the batch 3 comparison test follows it, then the 302-star top-up.
  Top-up stage "B4" added to eb_run.py (lock updated), eb_cleanup.py and eb_crosscheck.py: stage name, star list and folder only, no search rule or threshold. Checked: the star
  lists, folders and storage lines of all earlier stages are unchanged; the 302 stars are in none of the stages A, B, batch 2 or batch 3.
- 2026-12-31 00:55 **batch 3 comparison test, run once: unresolved.** Final cross-check round 00:20-00:54, no failed catalogue. Unmatched signals per 10,000 stars: stage B 42.0,
  batch 2 70.3, batch 3 60.4 (268 of 44,394). Against stage B p = 0.027, against batch 2 p = 0.079. The rate is below the 63 fixed in advance for "stage B was a low draw", so the
  fixed reading is "unresolved". Recorded as is; nothing changes. The 302-star top-up started afterwards.
- 2026-12-31 01:22 **100,000 stars searched (stage A 3,347, B 10,000, batch 2 39,978, batch 3 46,373, top-up 302).** The top-up ran 00:55-01:19: 302 of 302 ok, 1 network failure,
  recovered on its first retry. Its cross-check (3 signals, every catalogue answered) left no unmatched signal. It is not part of the batch 3 test. The read-only check of the SSD
  (Julien, after the crash) started afterwards; the cleanup loop was stopped for it.
- 2026-12-31 01:25 **SSD check after the crash: OK.** Read-only file-system check of the whole volume (`diskutil verifyVolume`, no repairs), 01:22-01:25: "appears to be OK", exit code 0;
  drive mounted again, ExoData in place. It checks the drive's file index, not the contents of each file. The cleanup loop stays off: the search is over and 170 GB is free.
- 2026-12-31 **paper 2 background steps done** (rules locked first: docs/design_eb_paper2_background_2026-12-31.md; results/eb_paper2_background_2026-12-31/README.md). Source
  check on other sectors: 17 of 449 could be tried (the plan's "about 31" was wrong), 1 became WEAK, 16 still cannot run, 448 stay "source not checked". Pre-screen: 907 signals
  sorted, 907 private sheets, no verdicts. Tables and figures made from all 100,000 records. Nothing in the search changed.
