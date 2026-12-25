import sys, os, csv, time, json, glob
sys.path[:0]=[os.path.expanduser("~/code/exoplanet-search/scripts")]
import numpy as np, eb_search as E, sibling_search as S
E.SPLIT_SINGLE = E.FLAT_MASK = True; E.FIX_R2 = E.FB_LEE = E.FB_REPEAT = E.SCAN_CLEAR = True; E.FIX_R3 = (sys.argv[1]=="r3")
N=int(sys.argv[2])
roots=[p for p in glob.glob("/Volumes/Extreme SSD/ExoData/**/mastDownload/TESS", recursive=True)]
rows=list(csv.DictReader(open(os.path.expanduser("~/code/exoplanet-search/data/dev_v3.csv"))))
import random; random.Random(1).shuffle(rows); pick=[r for r in rows if r["group"]=="FP"][:N]+[r for r in rows if r["group"]!="FP"][:N]
for r in pick:
    tic=int(r["TIC ID"]); files=S.star_files(tic, roots)[:E.MAX_SEC]
    if not files: print(r["TOI"],"no files"); continue
    raw=S.load(files); t0=time.time(); tm={}
    o=E.search(raw, dict(R=np.nan, logg=np.nan), timing=tm)
    print(r["group"], r["TOI"], "Pcat", round(float(r["Period (days)"]),4), "depth", r["Depth (ppm)"][:6], "nsec", len(files), "tier", o.get("tier"), f"{time.time()-t0:.0f}s", "nper", tm.get("n_periods"))
    for d in o["detections"]:
        c=d["cls"]; print("   ", c["cls"], c["why"], "P", round(c["P_adopt"],4), "Pbls", round(d["P"],4), "snr", round(d["snr"],1), "d1", round(c["depth1"],4), "sec z", None if c["sec_z"] is None else round(c["sec_z"],1), "dbic", round(c["dbic"],0), "duty", round(c["duty"],2) if c["duty"]==c["duty"] else None, "same", d["same_system_as"])
