import os, sys, time
EX="/Volumes/Extreme SSD/ExoData"; MAN=sys.argv[1]; LOG=sys.argv[2]
assert open(EX+"/.exodata_marker").read()=="exoplanet-search ExoData 2026-11-30\n"
rows=[l.rstrip("\n").split("\t") for l in open(MAN)]
dele=[r for r in rows if r[5]=="d"]
done={l.split("\t")[0] for l in open(LOG)} if os.path.exists(LOG) else set()
n=0; freed=0
with open(LOG,"a") as lg:
    for path,tic,sec,b,md5,k in dele:
        if path in done: continue
        p=os.path.abspath(os.path.join(EX,path))
        assert p.startswith(EX+"/") and p.endswith("_tp.fits")
        if not os.path.exists(p): lg.write(f"{path}\tmissing\n"); continue
        assert os.path.getsize(p)==int(b), p
        os.remove(p); freed+=int(b)
        ad=os.path.join(os.path.dirname(p),"._"+os.path.basename(p))
        if os.path.exists(ad): os.remove(ad)
        lg.write(f"{path}\tdeleted\n"); n+=1
        if n%100==0: lg.flush(); os.sync(); time.sleep(0.5); print(n,len(dele),round(freed/1e9,1),flush=True)
os.sync(); print("DONE",n,round(freed/1e9,2),flush=True)
