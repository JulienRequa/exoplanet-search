import sys,numpy as np
sys.path.insert(0,"/Users/julienrequa/code/exoplanet-search/scripts")
import eb_search as E
E.SPLIT_SINGLE=E.FLAT_MASK=True; E.FIX_R2=E.FB_LEE=E.FB_REPEAT=E.SCAN_CLEAR=E.TWIN_ONE=True
rng=np.random.default_rng(3)
def trap(dt,d,T,Tf):
    a=np.abs(dt); return d*np.where(a<=Tf/2,1,np.clip((T/2-a)/(T/2-Tf/2),0,1))
def raw(P,ecl,nsec=3,sig=1.5e-3):
    out=[]
    for s in range(nsec):
        t=np.arange(1500+s*350.0,1500+s*350+27,2/1440); t=t[(t-t[0]<13)|(t-t[0]>14)]
        f=1+rng.normal(0,sig,t.size)+np.convolve(rng.normal(0,sig*0.3,t.size),np.ones(60)/60,"same")
        for phi,d,T in ecl:
            dt=((t-1500.3-phi*P)/P+0.5)%1-0.5; f-=trap(dt*P,d,T,0.4*T)
        out.append(dict(sector=s+1,t=t,f=f,e=np.full(t.size,sig)))
    return out
cases={"eccentric: 2% primary, 0.8% secondary at phase 0.35, 1.5x longer":(4.3,[(0,0.02,0.15),(0.35,0.008,0.225)]),
       "eccentric: 3% primary, 1.5% secondary at phase 0.62, 0.6x shorter":(7.1,[(0,0.03,0.2),(0.62,0.015,0.12)]),
       "eccentric: shallow 0.4% secondary at phase 0.71":(5.2,[(0,0.025,0.16),(0.71,0.004,0.16)]),
       "circular unequal: 3% and 1.2% at 0.5":(3.3,[(0,0.03,0.14),(0.5,0.012,0.14)]),
       "circular equal 6% (twin)":(2.6,[(0,0.06,0.12),(0.5,0.06,0.12)]),
       "pure noise":(3.0,[])}
for name,(P,ecl) in cases.items():
    o=E.search(raw(P,ecl),dict(R=np.nan,logg=np.nan))
    ds=o["detections"]
    print(name,"| true P",P)
    for d in ds[:2]:
        c=d["cls"]; print("    ",c["cls"],c["why"],"P_adopt %.4f"%c["P_adopt"],"phi2",None if c["phi2"] is None else round(c["phi2"],3),"sec_z %.1f zcrit %.2f"%(c["sec_z"] or -1,c["sec_z_crit"] or -1),"ambig",c["twin_ambiguous"],"fb",d.get("fb") is not None)
    if not ds: print("     no detection")
