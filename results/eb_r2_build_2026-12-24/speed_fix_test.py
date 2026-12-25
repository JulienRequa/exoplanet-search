"""Speed-only patch check: (1) folder list handed to stars == full SSD search; (2) 30 finished T3' stars re-run in
fresh processes with the patch give the same search output as their stored records; (3) 30 stage-A stars get the
same files. Counts only."""
import sys,os,json,glob,time,subprocess,random
P=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.expanduser("~/code/exoplanet-search")
sys.path[:0]=[P,ROOT+"/scripts",ROOT]; os.chdir(ROOT)
if sys.argv[1]=="one":
    t0=time.time(); import eb_run_patched as R, eb_search as E, sibling_search as S; R.set_flags(E)
    stage,tic=sys.argv[2],int(sys.argv[3]); row=next(r for r in R.rows(stage) if int(r["tic"])==tic)
    files=R.ensure_files(stage,row)
    if stage=="A": print(json.dumps(dict(files=files,s=time.time()-t0))); sys.exit()
    raw=S.load(files); star=R.header(files[0][1]); o=E.search(raw,star,flip=(stage in R.FLIPPED),timing={})
    print(json.dumps(dict(o=json.loads(json.dumps(o,default=str)),s=time.time()-t0,files=files),default=str)); sys.exit()
import eb_run as OLD, eb_run_patched as NEW
t=time.time(); g=sorted(glob.glob(os.path.join(OLD.X.EXODATA,"**","mastDownload","TESS"),recursive=True)); tg=time.time()-t
os.environ["EB_ROOTS"]=json.dumps(g); NEW.ROOTS=None
print(f"(1) folder list same as full search: {NEW.roots()==g} ({len(g)} folders; full search took {tg:.0f} s)")
random.seed(1); T3=random.sample(sorted(os.listdir("private/eb_search/T3p/stars")),30)
same=0; ts=[]
for f in T3:
    rec=json.load(open("private/eb_search/T3p/stars/"+f))
    out=json.loads(subprocess.run([sys.executable,__file__,"one","T3p",f[:-5]],capture_output=True,text=True).stdout.strip().splitlines()[-1])
    same+= json.dumps(out["o"],sort_keys=True)==json.dumps(json.loads(json.dumps(rec["search"],default=str)),sort_keys=True)
    ts.append(out["s"])
print(f"(2) T3' stars with identical search output: {same}/30; new time per star {sum(ts)/30:.1f} s (stored records: "
      f"{sum(json.load(open('private/eb_search/T3p/stars/'+f))['seconds'] for f in T3)/30:.1f} s)")
A=[int(r["tic"]) for r in OLD.rows("A")]; random.seed(2); A=random.sample(A,30); sa=0
OLD.ROOTS=g
for tic in A:
    out=json.loads(subprocess.run([sys.executable,__file__,"one","A",str(tic)],capture_output=True,text=True).stdout.strip().splitlines()[-1])
    sa+= [list(x) for x in out["files"]]==[list(x) for x in OLD.S.star_files(tic,g)[:6]] if hasattr(OLD,"S") else None
print(f"(3) stage-A stars with identical files: {sa}/30")
