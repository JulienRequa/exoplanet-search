"""Diagnostic only (no rule change, nothing re-run): which v3 check made found injections 'likely false positive',
by depth bin, impact parameter, noise tier and star. Reads private/sibling_injtest/inject/*.jsonl.
Writes counts (no star names) to results/sibling_injtest/S3_DIAGNOSTIC.md; per-star table stays in private/."""
import json, glob, os, collections as C
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BINS = ["150-250", "250-400", "400-600", "600-1000", "1000-1500", "1500-2000", "2000-3000"]
rows = []
for f in sorted(glob.glob(os.path.join(ROOT, "private/sibling_injtest/inject/*.jsonl"))):
    star = os.path.basename(f)[:-6]
    for l in open(f):
        r = json.loads(l)
        if r.get("status") == "ok" and "inj" in r and r.get("recovered") == "yes" \
                and r.get("vet", {}).get("v3_class") not in (None, "ERROR"):
            r["star"] = star; rows.append(r)

def cause(r):
    s = r["vet"]["strong"] or ""
    if "density" in s and s.strip() == "density FAIL": return "density only"
    if "density" in s: return "density + other"
    if "secondary" in s: return "secondary eclipse"
    if "odd/even" in s: return "odd/even"
    if "size" in s: return "size"
    return "other: " + s
fp = [r for r in rows if r["vet"]["v3_class"] == "likely false positive"]
CAUSES = ["density only", "density + other", "secondary eclipse", "odd/even", "size"]
out = ["# S3 diagnostic — sibling injection test phase 1 (diagnostic only; no rule changed, nothing re-run)", "",
       f"Found injections with a vetting verdict: {len(rows)}; called likely false positive: {len(fp)} "
       f"({len(fp)/len(rows):.2%}).", "",
       "Pixel, centroid, neighbour-depth, RUWE and Gaia checks are held neutral in this test (sibling_vet.py), so "
       "they cannot cause a false-positive call here. All injections are circular orbits (design §, 'circular'), "
       "so an eccentric-vs-circular split is not possible from this test.", "",
       "## Which check triggered it, by depth bin (counts of false-positive calls / found injections in bin)", "",
       "| depth bin (ppm) | found | FP | FP rate | " + " | ".join(CAUSES) + " | FP rate without density-only |",
       "|---|---|---|---|" + "---|" * len(CAUSES) + "---|"]
for i, b in enumerate(BINS):
    rb = [r for r in rows if r["depth_bin"] == i]; fb = [r for r in fp if r["depth_bin"] == i]
    c = C.Counter(cause(r) for r in fb)
    nd = len(fb) - c["density only"]
    out.append(f"| {b} | {len(rb)} | {len(fb)} | {len(fb)/len(rb):.1%} | " + " | ".join(str(c[k]) for k in CAUSES)
               + f" | {nd/len(rb):.1%} |")
c = C.Counter(cause(r) for r in fp)
out.append(f"| all | {len(rows)} | {len(fp)} | {len(fp)/len(rows):.1%} | " + " | ".join(str(c[k]) for k in CAUSES)
           + f" | {(len(fp)-c['density only'])/len(rows):.1%} |")
out += ["", "## Density check result by injected impact parameter b (all found injections)", "",
        "| b range | found | density FAIL | rate | FP rate (any cause) |", "|---|---|---|---|---|"]
for lo, hi in [(0, .3), (.3, .5), (.5, .7), (.7, .8), (.8, .9), (.9, 1.5)]:
    rb = [r for r in rows if lo <= r["inj"]["b"] < hi]
    if not rb: continue
    d = sum(r["vet"]["dens_status"] == "FAIL" for r in rb); f_ = sum(r["vet"]["v3_class"] == "likely false positive" for r in rb)
    out.append(f"| {lo}–{hi} | {len(rb)} | {d} | {d/len(rb):.1%} | {f_/len(rb):.1%} |")
out += ["", "## Density FAIL by depth bin × b (rate, n)", "", "| depth bin | b < 0.7 | b ≥ 0.7 |", "|---|---|---|"]
for i, b in enumerate(BINS):
    cells = []
    for sel in (lambda x: x < .7, lambda x: x >= .7):
        rb = [r for r in rows if r["depth_bin"] == i and sel(r["inj"]["b"])]
        d = sum(r["vet"]["dens_status"] == "FAIL" for r in rb)
        cells.append(f"{d/len(rb):.1%} ({len(rb)})" if rb else "—")
    out.append(f"| {b} | " + " | ".join(cells) + " |")
out += ["", "## By the vetting fit's SNR (v3 detection SNR on up to 16 sectors)", "",
        "| vet SNR | found | density FAIL rate | FP rate (any cause) |", "|---|---|---|---|"]
for lo, hi in [(0, 15), (15, 20), (20, 30), (30, 50), (50, 100), (100, 1e9)]:
    rb = [r for r in rows if lo <= r["vet"]["snr"] < hi]
    if rb:
        out.append(f"| {lo}–{'' if hi > 1e8 else hi} | {len(rb)} | "
                   f"{np.mean([r['vet']['dens_status']=='FAIL' for r in rb]):.1%} | "
                   f"{np.mean([r['vet']['v3_class']=='likely false positive' for r in rb]):.1%} |")
out += ["", "## By noise tier", "", "| tier | found | FP rate | density FAIL rate |", "|---|---|---|---|"]
for t in ("normal", "strict", "tier3"):
    rb = [r for r in rows if r["vet"]["tier"] == t]
    out.append(f"| {t} | {len(rb)} | {np.mean([r['vet']['v3_class']=='likely false positive' for r in rb]):.1%} | "
               f"{np.mean([r['vet']['dens_status']=='FAIL' for r in rb]):.1%} |")
# per star concentration
per = C.defaultdict(lambda: [0, 0, 0])
for r in rows:
    p = per[r["star"]]; p[0] += 1; p[1] += r["vet"]["dens_status"] == "FAIL"; p[2] += r["vet"]["v3_class"] == "likely false positive"
dens_by_star = sorted((v[1] for v in per.values()), reverse=True)
tot = sum(dens_by_star)
cum = np.cumsum(dens_by_star)
out += ["", "## Is density FAIL concentrated on a few stars?", "",
        f"Stars with found injections: {len(per)}; stars with ≥ 1 density FAIL: {sum(d > 0 for d in dens_by_star)}.",
        f"Share of all {tot} density FAILs from the worst 5 stars: {cum[4]/tot:.0%}; worst 10: {cum[9]/tot:.0%}; "
        f"worst 20: {cum[19]/tot:.0%}.",
        f"Stars where ≥ 50% of found injections fail density: "
        f"{sum(v[1] >= .5*v[0] for v in per.values())}."]
open(os.path.join(ROOT, "results/sibling_injtest/S3_DIAGNOSTIC.md"), "w").write("\n".join(out) + "\n")
with open(os.path.join(ROOT, "private/sibling_injtest/diagnostic/per_star.tsv"), "w") as g:
    g.write("star\tfound\tdensity_fail\tfp\n")
    for s, v in sorted(per.items(), key=lambda kv: -kv[1][1]):
        g.write(f"{s}\t{v[0]}\t{v[1]}\t{v[2]}\n")
print("\n".join(out))
