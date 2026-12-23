# SSD cleanup 2026-12-23 (Julien's approval, ExoData folder only)

**What was deleted:** SPOC target-pixel files (`*_tp.fits`, plus their `._` macOS sidecars) of stars on hunt list A
(data/hunt_v2_targets_2026-11-25.csv) or hunt list C (data/hunt_v3C_apc_2026-12-06.csv). Both lists are finished, and
neither shares any star with a dev or blind sample (docs/v3_hunt_plan.md). The files came from ExoData/hunt_v3/A,
ExoData/hunt_v3/C and ExoData/lightkurve_cache. A short keep list was left in place: the 4 candidates, every other
paper-1 TOI, the evidence-folder stars, the catalogue-check stars and the 6 sibling flags. That list is in private/.

**Nothing else was touched:** no light curve anywhere; hunt B and T; prepared/; b3b_eb/; sibling_search_tp/; any
star not on hunt list A or C (so no blind, dev or other cached star); results, logs, code, private/ and git.

**REDOWNLOAD_MANIFEST.tsv** has one line for every hunt A/C pixel file that was on the SSD, whether it was deleted
or kept, so the public file does not show which stars were kept. Columns: path inside ExoData, TIC, sector, bytes,
md5 and MAST product name. To fetch a file again exactly:
`https://mast.stsci.edu/api/v0.1/Download/file?uri=mast:TESS/product/<mast_product>`. Save it at the same path and
check the md5. If the md5 differs, MAST has reprocessed the file. Record that; never hide it.

Counts: 4,886 files in the manifest; 4,802 deleted (231.4 GB); 84 kept.
Scripts: hash.py (md5), delete.py (checks the size against the manifest before each delete; log in private/).
