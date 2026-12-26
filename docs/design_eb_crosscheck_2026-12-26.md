# EB catalogue cross-check: design (approved by Julien 2026-12-26, all three decisions in §9)

A separate step after the search. It reads finished results and catalogues. It does not change the search, its locked files,
its star order or any saved record, and it does not stop or slow the run. No candidate has been compared with any new
catalogue yet: the radius and period rules below were fixed first.

## 1. Why it is needed

The run already looks up every binary-class or EW-like signal in the TESS EB catalogue, Gaia DR3 eclipsing binaries and VSX
(design §5). Asking the same three again in the same way would add nothing. Checking how those look-ups went (counts only) showed
two faults, and the list of catalogues can be longer.

**Fault 1: failed look-ups were read as "no match".** VizieR had outages on Dec 26 (saved answers from 03:00-05:59 and 09:00-11:59).
It answered with an error page marked as a normal reply; the locked code found no rows in it and recorded no match. No
error was counted. Some other answers came back without a table header ("incomplete"). Signals affected, as of 14:20:

| Signals | total | look-up failed | incomplete |
|---|---|---|---|
| Stage A: new binary candidate + new, source not checked | 23 | 0 | 0 |
| Stage B: new binary candidate | 24 | 9 | 1 |
| Stage B: new, source not checked | 70 | 20 | 0 |
| Batch 2 so far: both | 15 | 0 | 0 |
| Stage B: EW-like, no catalogue match | 641 | 149 | 17 |

**Fault 2: "contains the letter E" is too wide for VSX types.** It also accepts pulsating and Be stars (SXPHE, BCEP, DCEP, BE)
and EP, which is a star with a transiting *planet*. 84 of the 364 "known binary" labels so far (A, B, batch 2) rest only on such types.

## 2. Which signals

- **Group 1 (the request):** every "new binary candidate" and "new, source not checked" signal in stage A, B, batch 2 and batch 3.
- **Group 2 (repair):** every other signal whose look-up failed or was incomplete, about 200 so far, mostly EW-like.
- **Group 3 (repair):** "known binary" labels resting only on a non-eclipsing VSX type, 84 so far (may overlap group 2).

The list for each round is written to private/ and its md5 noted before any catalogue is read.

## 3. Catalogues (fixed list)

| | Catalogue | Source | Join |
|---|---|---|---|
| Eclipsing | TESS EB catalogue (Prša+ 2022) | J/ApJS/258/16 | TIC and position |
| | TESS Ten Thousand: 7,936 new + 2,065 known (Kostov+ 2025) | J/ApJS/279/50 | TIC (and position where given) |
| | TESS EA-type binaries (Shi+ 2022) | J/ApJS/259/50 | TIC |
| | TESS OBA binaries (IJspeert+ 2021) | J/A+A/652/A120 | TIC |
| | Kepler EB catalogue, 3rd revision (Kirk+ 2016) | J/AJ/151/68 | position |
| | Gaia DR3 eclipsing binaries | I/358/veb | position |
| | Gaia DR3 orbits of eclipsing type | I/357/tboeb | position |
| Variable | VSX, all types, version 2026-10-18 or later | B/vsx/vsx | position |
| | Gaia DR3 variable classes | I/358/vclassre | position |
| | ASAS-SN variables | II/366 | position |
| | ZTF periodic variables (Chen+ 2020) | J/ApJS/249/18 | position |
| | ATLAS candidate variables (Heinze+ 2018) | J/AJ/156/241 | position |
| Planets | ExoFOP TOI and CTOI | new dated copy | TIC |

Column names, and which table of each catalogue holds the binaries, are checked on test stars (§6) before use. A catalogue that cannot be read
correctly there is dropped and named in the report. The small TESS and Kepler tables are downloaded whole; the others are asked by position. Copies are dated.

**VSX types.** Split on / | +, drop ":". Eclipsing: E, EA, EB, EW, EC, ED, ESD, ELL or E-something. EP means planet host and goes to a manual
look. Everything else is a variable, not an eclipsing binary. ATLAS, ZTF, ASAS-SN and Gaia classes are mapped in a table written before the run.

## 4. Match rules (fixed)

**Radius.** On target: within 21″, one TESS pixel. Nearby: 21″ to 2′. Both are the locked search's values: TESS cannot separate
two stars in one pixel, and light from bright stars 2′ away reaches the aperture. Positions are moved to the catalogue's
epoch with Gaia proper motions first. The separation is always reported, and "same star" is said only at ≤ 3″ or for the same TIC.

**Period.** Match = within 0.5 % of P, P/2, 2P, P/3 or 3P, as in the locked search. Factors of 2 and 3 cover the usual mix-ups
(equal eclipses, missed eclipses). By chance, one unrelated entry with a period spread evenly in log P over 0.2-27 d matches
about 1 % of the time (5 windows of 1 % each in a ln range of 4.9), so a match is strong evidence but not proof.

**No tuning.** Neither value changes after any candidate result is seen.

## 5. Outcome (first line that fits)

1. **Look-up incomplete**: any catalogue failed. Never called "no match"; tried again next round.
2. **Planet host or TOI/CTOI**: on target. Manual review before any binary call.
3. **Known binary, same period**: eclipsing entry on target, period matches.
4. **Known binary, other period**: eclipsing entry on target, no period or a different one. Looked at by hand.
5. **Nearby binary**: eclipsing entry 21″-2′ away, period matches. Probably that star's light.
6. **Known variable, not listed as eclipsing**: on target; noted whether the period matches. Looked at by hand.
7. **Nearby variable**: non-eclipsing entry 21″-2′ away, period matches. Looked at by hand.
8. **No match in any catalogue**: stays a candidate. This does not confirm it.

Repeats of one star across catalogues count once. For outcome 8 the original pixel-check result stands. A stage-B star that never got a
pixel check because of a wrong "known" label is listed for one, not checked here. Original labels stay in the records; new ones go in a separate file.

## 6. Tests before any candidate is looked up

- **Failures:** saved VizieR error page, answer without a header, answer cut off, time-out, more rows than the limit. All must give "look-up incomplete".
- **Empty sky:** a complete answer with no rows must give "no match".
- **Known binaries:** the 200 T1‴ stars at their catalogue period. The TIC and position joins to the TESS EB catalogue must each find ≥ 98 %.
- **Chance matches:** the same 200 stars and periods, positions moved 10′. Outcomes 3 and 5 together on ≤ 5 % of stars.
- **Types:** a hand-made list of VSX types, all sorted correctly.

If a test fails, nothing is run on candidates and Julien is told. Fixing a coding mistake is allowed; changing the radius or period is not.

## 7. Running it

- One process at low priority, one request at a time, 60 s cap per request, 3 tries, then the second VizieR address. It waits
  while available memory is below 1.1 GB. It never touches the run's workers, files or lock.
- An answer counts only if it has no error status, has its column header, and has fewer rows than the limit.
- First round: stage A, stage B and batch 2 so far. Then once a day before the 8 am report.
- Look-ups send sky positions to VizieR, as the search already does. No names, periods or results are sent.

## 8. Records

Names, matches and outcomes: private/eb_search/crosscheck/ only. Public: this design, the script, test results, and counts per outcome.
Nothing goes to ExoFOP or VSX.

## 9. For Julien to decide

1. Approve this design (then it is locked, tested, and run on group 1).
2. Include groups 2 and 3, the repairs? Recommended.
3. Separate small fix to the locked look-up code, so that later outages count as network failures and get the one re-run.
   It changes no search rule, threshold or star order. Without it, this step still catches the failures afterwards. Recommended.

## 10. Details fixed while building (2026-12-26, before any candidate was looked up)

- Approved by Julien: all three points of §9. Groups 1, 2 and 3 cover stage A, stage B and batch 2 so far.
- 60 positions per request, plus one control position known to hold an entry; if the control comes back empty, the whole answer
  is not trusted. Row limit 20,000.
- Proper motions come from TIC 8.2. Gaia positions are compared at 2016. The ground surveys and tables give no epoch, so
  the smaller of the separations at 2000 and 2016 is used.
- Tables: Kostov+ 2025 tables 3 and 4 (not table 2, about 900,000 unvetted targets); IJspeert+ `eb-cat` (eclPer); Kirk+ `catalog`; Chen+ table 2.
- Class maps. ASAS-SN: as VSX. ZTF: EA, EW eclipsing. ATLAS: CBF, CBH, DBF, DBH eclipsing, "dubious" ignored. Gaia: ECL eclipsing, EP
  planet, GALAXY and AGN ignored. Every other class: variable.
- The second VizieR address (CDS) did not answer on Dec 26. It stays in the code; without it a failed answer is "look-up incomplete".
- Known-binary test: TIC join 200/200, position join 200/200, every catalogue answered. 120 of the 200 would also be found, with a
  matching period, without the TESS EB catalogue.
