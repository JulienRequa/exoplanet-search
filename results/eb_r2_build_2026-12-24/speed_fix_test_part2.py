import sys,os,json,glob,time,subprocess,random
P=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.expanduser("~/code/exoplanet-search")
sys.path[:0]=[P,ROOT+"/scripts",ROOT]; os.chdir(ROOT)
import eb_run as OLD, eb_run_patched as NEW, sibling_search as S
t=time.time(); g=sorted(glob.glob(os.path.join(OLD.X.EXODATA,"**","mastDownload","TESS"),recursive=True)); tg=time.time()-t
os.environ["EB_ROOTS"]=json.dumps(g); NEW.ROOTS=None
print(f"(1) folder list same as full search: {NEW.roots()==g} ({len(g)} folders; full search took {tg:.0f} s)",flush=True)
A=[int(r["tic"]) for r in OLD.rows("A")]; random.seed(2); A=random.sample(A,30); sa=0
for tic in A:
    out=json.loads(subprocess.run([sys.executable,P+"/same_test.py","one","A",str(tic)],capture_output=True,text=True).stdout.strip().splitlines()[-1])
    sa+= [list(x) for x in out["files"]]==[list(x) for x in S.star_files(tic,g)[:6]]
print(f"(3) stage-A stars with identical files: {sa}/30",flush=True)
