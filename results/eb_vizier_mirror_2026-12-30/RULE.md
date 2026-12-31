# Can VizieR's South Africa copy replace the two servers that are down? (rule fixed before the test, 2026-12-30)

Asked by Julien. Copy: https://vizier.idia.ac.za/viz-bin/asu-tsv. Its answers are compared with answers saved from the usual servers (2026-12-26 to 12-29).

1. **Cross-check (scripts/eb_crosscheck.py, all 13 VizieR catalogues and the TIC motions).** At least 240 stars looked up without a failed catalogue: for each
   catalogue up to 25 stars with a match in it (all, if fewer), 40 stars without any match, then others at random; seed 20261230. The six whole tables
   are fetched again from the copy. The saved ExoFOP lists are used unchanged, as they do not come from VizieR.
2. **The search's own look-up (scripts/eb_xmatch.py, Gaia DR3 binaries and VSX).** 200 saved positions per catalogue, up to half of them with entries.

**Pass:** every catalogue answers, and every star has the same matches (catalogue, class, type, period, separation, period match) and the same final label; the six
tables and the saved look-ups have the same rows. Numbers count as the same within rounding: 1e-6 of a period, 0.01 arcsec. Row order does not count.
**Any other difference, whatever its cause: no switch.** The hold stays and the differences are reported.

Correction before the first run (no answer seen): test 2 replays the request saved in each file word for word. The file names hold rounded positions.
