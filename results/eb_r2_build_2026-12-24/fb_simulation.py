import sys,numpy as np
sys.path.insert(0,"/Users/julienrequa/code/exoplanet-search/scripts")
import eb_search as E
rng=np.random.default_rng(11)
def lc(P,D,snr,nsec=3):
    t=np.concatenate([np.arange(s*400.0, s*400+27, 2/1440) for s in range(nsec)])
    f=1+rng.normal(0,1e-3,t.size); ph=(t-0.3+P/2)%P-P/2; inn=np.abs(ph)<D/2; f[inn]-=snr*1e-3/np.sqrt(inn.sum()); return t,f
def run(t,f,P,D):
    P0=P;t0=0.3
    for _ in range(10):
        r=E.empty_slot(t,f,P,t0,D)
        if not r: break
        P,t0=r[0]*P,r[1]
        if not E.FB_REPEAT: break
    return P
for mode in ("drafted","corrected"):
    E.FB_LEE=E.FB_REPEAT=(mode=="corrected")
    bad=0;N=0
    for P,D in ((0.3,0.03),(0.5,0.05),(1.5,0.08),(3,0.1),(8,0.15)):
        for snr in (13,20,40):
            for _ in range(25):
                t,f=lc(P,D,snr); N+=1; bad+= abs(run(t,f,P,D)/P-1)>1e-6
    print(mode,"correct period changed wrongly:",bad,"/",N)
    ok=0;M=0
    for Pc,D,m in ((3,0.1,3),(6,0.12,7),(8,0.15,8),(2,0.08,2),(10,0.2,4),(1,0.05,5)):
        for snr in (20,60):
            for _ in range(15):
                t,f=lc(Pc,D,snr*np.sqrt(m)); M+=1; ok+= abs(run(t,f,Pc/m,D)/Pc-1)<1e-6
    print(mode,"sub-multiples brought to the true period:",ok,"/",M)
