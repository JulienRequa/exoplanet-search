# v3 freeze checklist — DRAFT for Julien's review (2026-12-06)

v3 freezes by **2026-12-10**, whatever the open tests show. Status 2026-12-06: decisions settled, v3_rules.md built
and checked against the code, blind runner written and dev-tested. **Julien approved the freeze 2026-12-06: hashes, tag, push done; blind run started (v3, then v2).** The order matters: settings → rules document → tests → hashes → tag →
blind_v3. blind_v3 is opened only after the tag exists.

## 1. Final settings — DONE: docs/v3_rules.md R3–R6 (settings block generated from and checked against the code by
scripts/v3_rules_check.py; tests/test_v3_rules.py)

v3_rules.md today records only R1–R2 (detection thresholds). Every other adopted decision is in DEVLOG and the
design docs. Freezing means copying each one into v3_rules.md with: rule, number, who decided, when, evidence commit.

| Part | Frozen setting | Source |
|---|---|---|
| Detection | Two-tier SNR: normal ≥ 11.6 (follow-up band 10.0–11.6), strict ≥ 25.5, tier 3 listed separately; tier by beta_2h | v3_rules.md R2 |
| Detection sectors | up to 16 (coverage-chosen) | allsectors re-validation, 2026-12-01 |
| Pixel check | version 2 (combine, single_fail=False), **2 sectors** | pixel re-validation; N_max 2 |
| Secondary (b) | secondary_v3b, up to **4 sectors** | lc re-validation 2026-12-02, N_max 4 |
| Odd/even (a) | oddeven_v3c, \|z\| ≥ 4.47, up to **8 sectors**; 16 skipped | 5ad26c6, b70ca20, 98941b0 |
| Density | current rule (gaia_v3.density_status, v2 rule), up to **16 sectors**, catalogue side as the baseline (header/TIC, Gaia fallback) | lc re-validation; v3b NOT adopted (647ac0d) |
| Size | current rule (gaia_v3.size_status) | v3b NOT adopted |
| Gaia checks | RUWE, Gaia orbit (g2), radius agreement (g3) as in gaia_v3 | design (d) |
| Verdict (e) | **version 3** (density → follow-up NOT adopted: D3 failed, 2026-12-06) | c4e1d5c; results/density_followup_test_2026-12-06.md |
| Labels (f) | fp_label version 3; suggested type only ((f) dev rule 5 failed) | design (f) |
| Evidence score | NOT adopted (D1, D2 failed) | 647ac0d |
| Sector choice | most transits covered, ties lower sector; never by results | allsectors_dev_rerun.py header |

**Decisions for Julien before freezing:**
1. Verdict version: settled by the rule — version 3 (density → follow-up failed D3).
2. Detection normal-tier number: **11.6 confirmed** (Julien, 2026-12-06).
3. Density catalogue side, 39 dev stars with no stellar values: **note only, no change** (Julien, 2026-12-06).

Final dev scorecard to reproduce: results/allsectors_dev_rerun_2026-12-06/ (abb1217).

## 2. Files to freeze (code that produces a v3 verdict)

- pipeline.py (frozen v2 fit; unchanged — hash must match the v2-freeze tag)
- scripts/v3_verdict.py, scripts/v3_lc_checks.py, scripts/v3_pixel_check.py, scripts/gaia_v3.py,
  scripts/v3_dev_rerun.py (assemble), scripts/v3_eb_xmatch.py, scripts/allsectors_dev_rerun.py (sector choice,
  detect / lc / oe stages), two_tier_threshold_sim.py helpers used for the tier (beta2h, tier_of)
- docs/v3_rules.md (frozen rule set), docs/design_v3_vetting.md, this checklist
- Catalogue snapshots used at run time: data/v3_eb_xmatch_* (cross-match), the gaia_v3 snapshot directory
- environment: `conda list --explicit` of the exoplanet env saved to results/v3_freeze/env.txt

## 3. Checks before the tag

- [x] tests/ pass (pytest: 81 passed 2026-12-06, including test_v3_verdict.py and test_v3_rules.py). Re-run on the freeze commit.
- [x] docs/v3_rules.md settings block = the code (scripts/v3_rules_check.py check: 36 settings, 34 behaviour checks).
- [x] Final dev scorecard reproduces from a clean checkout (9141d5c, same code as the freeze commit): verdicts.csv byte for byte (2026-12-06).
- [x] grep: data/blind_v3* is opened only by the blind runner (real mode) and by the existing dev-side overlap
  assertions (gaia_v3, v3_dev_prep, v3_dev_checks, v3_ephem_match, prefetch_sibling_pool, sampling), which read the TIC
  column only to prove no dev star is in it, print nothing and never run on blind stars. The runner's dev test is
  guarded by an audit hook that raises on any blind_v3 open.
- [x] No private data in the repo (ADS token, private/, personal info); .gitignore covers results/sim_logs.
- [x] DEVLOG entry "v3 frozen" listing every setting above with its commit.

## 4. Hashes and tag

- md5 of every file in section 2 → results/v3_freeze/MANIFEST.md5 (committed).
- blind_v3.csv md5 re-checked against the lock value (1cfefce0…, 3fea7cb) **by the runner, without reading the
  rows** — proves the blind list did not change since the lock.
- Annotated tag `v3-freeze` on the freeze commit, message: settings summary + MANIFEST md5 + blind_v3 md5
  (same form as `v2-freeze`). Pushed only with Julien's OK.

## 5. blind_v3 run plan (after the tag; run once)

- **DONE (dev-tested): one runner, written and committed BEFORE the tag** (scripts/v3_blind_run.py; settings in
  scripts/v3_frozen.py). Real mode refuses unless HEAD is the v3-freeze tag with a clean tree, the blind_v3 md5 matches,
  and no earlier blind run exists. Dev tests (dev stars only): results/v3_blind_devtest/ 8/8 and results/v3_blind_devtest_wide/ 24/24 (every
  failure type, known planets up to 16 sectors) give the same class AND the same individual check results as the
  final dev scorecard; no errors after one fix (named stars took the TIC from the name; blind stars are all "TIC n").: reads data/blind_v3.csv,
  checks its md5, downloads/reads light curves and pixel files (read-only from the drive where present, else MAST
  with timeouts and a watchdog — the hunt v2 freeze lesson), runs exactly the frozen v3 at the frozen sector limits,
  writes results/v3_blind_<date>/ (verdicts.csv, SUMMARY.md).
  It is smoke-tested on dev stars only (a flag that swaps in a dev list), never on blind stars.
- **Metrics (pre-registered in design_v3_vetting.md):** share of planets and of FPs in each of the three classes,
  with binomial 95% intervals; plus v2 on the same stars for the comparison. No other metric decides anything.
- **Run once** on the tag's commit. If it crashes, fix only the crash (logged), never a rule; re-run from the start.
- Blind stars are never named in any output that leaves the Mac.
- **Timing:** dev test ran ~30 s–2 min per star with 3–4 workers → 200 stars ≈ 1–3 h, dominated by downloads.
  Weekend hours (until Mon 07:00) or weeknight 18:00–07:00.
- **Disk (Mac, ~/exoplanet-data/v3_blind/):** ≈ 22 GB (light curves ≈ 2.5 GB, 2 pixel files per star ≈ 19.4 GB;
  worst case ≈ 25 GB), from the measured dev file sizes. 50 GB free on 2026-12-06; the runner stops below 9 GB.
- Report to Julien: the scorecard next to v2's blind_v2 numbers. Nothing posted until Julien approves.

## 6. After the freeze

- v3 numbers go to paper 2 (docs/PAPER2_NOTES.md); paper 1 stays on frozen v2.
- Any later idea goes to docs/v3_list.md as v4 material.
