import json, hashlib, os, sys, time
EX="/Volumes/Extreme SSD/ExoData"; P=json.load(open(sys.argv[1])); out=sys.argv[2]
allr=[dict(r,_k="d") for r in P["delete"]]+[dict(r,_k="k") for r in P["kept"]]
allr.sort(key=lambda r:r["path"])
done=set()
if os.path.exists(out):
    done={l.split("\t")[0] for l in open(out)}
t0=time.time(); n=0
with open(out,"a") as f:
    for r in allr:
        if r["path"] in done: continue
        h=hashlib.md5()
        with open(os.path.join(EX,r["path"]),"rb") as a:
            for b in iter(lambda:a.read(8<<20),b""): h.update(b)
        f.write(f'{r["path"]}\t{r["tic"]}\t{r["sector"]}\t{r["bytes"]}\t{h.hexdigest()}\t{r["_k"]}\n'); f.flush(); n+=1
        if n%200==0: print(n,len(allr),round(time.time()-t0),flush=True)
print("DONE",n,round(time.time()-t0),flush=True)
