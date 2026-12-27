import json,os,sys,time,glob,collections,pandas as pd,numpy as np
from scipy import stats
sys.path[:0]=['.','scripts','sims']; import eb_crosscheck as X
T=X.load_tables(); U=set()
for k in ('TESS EB','T10K new','T10K known','Shi EA','OBA EB'): U|=set(T[k].tic.dropna().astype(int))-{-1}
TE=T['TESS EB']; TE=TE[TE.tic>0].drop_duplicates('tic').set_index('tic')
cut=time.mktime((2026,12,27,7,15,0,0,0,0)); P=[]; R=[]; keys=collections.defaultdict(collections.Counter)
ns={s:dict(zip(d.tic,d.lc_files.str.split().str.len())) for s,d in (('B',pd.read_csv('data/eb_stageB_sample_2026-12-23.csv')),('B2',pd.read_csv('data/eb_batch2_order_2026-12-23.csv')))}
for s in ('B','B2'):
    for f in glob.glob(f'private/eb_search/{s}/stars/*.json'):
        if f.endswith('first_network.json') or os.path.getmtime(f)>cut: continue
        d=json.load(open(f))
        if d['status']!='ok': continue
        o=d['search']; t=d['tic']; dets=o['detections']
        P.append((s,t,d['n_files'],ns[s][t],o.get('n_sectors'),o.get('M'),o.get('T'),o.get('S_first'),o.get('tier'),o['status'],len(dets)))
        keys[s][tuple(sorted(k for k in o if k!='detections'))]+=1
        if t in U:
            cl=[x['cls']['cls'] for x in dets]; b=any(c in('EB-2','EB-T','EB-1','EW-like') for c in cl)
            hm=any(any(abs(x['cls']['P_adopt']/(TE.P.get(t,np.nan)*h)-1)<.005 for h in(1,.5,2,1/3,3)) for x in dets) if t in TE.index else None
            R.append((s,b,'binary/EW' if b else (cl[0] if cl else 'nothing found'),TE.P.get(t,np.nan),d['n_files'],o['S_first'],hm))
P=pd.DataFrame(P,columns='s tic nf list nsec M T S tier status nd'.split()); print('record layout',{s:dict((len(k),v) for k,v in c.items()) for s,c in keys.items()})
P['full']=P.nf==P['list'].clip(upper=6); print('all listed files used (max 6):',P.groupby('s').full.agg(['sum','size']).to_string())
print(P.groupby('s').nsec.apply(lambda x:x.eq(P.loc[x.index].nf).mean()).to_dict(),'tier',pd.crosstab(P.tier,P.s,normalize='columns').round(4).to_dict())
print(P.groupby('s')[['M','T','S']].median().round(3).to_string()); print('detections per star',P.groupby('s').nd.mean().round(4).to_dict(), 'KS S_first p',round(stats.ks_2samp(P[P.s=='B'].S,P[P.s=='B2'].S).pvalue,3))
R=pd.DataFrame(R,columns='s ok what Pcat nf S hm'.split()); print(pd.crosstab(R.what,R.s).to_string()); print('TESS EB period found',R.dropna(subset=['hm']).groupby('s').hm.agg(['sum','size']).to_string())
m=R[~R.ok]; print('missed: catalogue period >27 d or unknown',m.groupby('s').apply(lambda x:((x.Pcat>27)|x.Pcat.isna()).sum()).to_dict(),'1 sector',m.groupby('s').apply(lambda x:(x.nf==1).sum()).to_dict()); print('median cat P all',R.groupby('s').Pcat.median().to_dict(),'P>27',R.groupby('s').apply(lambda x:(x.Pcat>27).sum()).to_dict())
