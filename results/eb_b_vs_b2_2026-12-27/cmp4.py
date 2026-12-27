import pickle,pandas as pd,numpy as np
from scipy import stats
S,D=pickle.load(open('/private/tmp/claude-501/s/214174869554/scratchpad/cmp.pkl','rb')); o=pd.read_csv('private/eb_search/crosscheck/outcomes.csv')
cut=pd.Timestamp('2026-12-27 07:15').timestamp()+8*3600
D=D.merge(o[['stage','tic','k','outcome','bad_lookup','round']].rename(columns={'stage':'s'}),on=['s','tic','k'],how='left').merge(S[['s','tic','order','n','done','tmag','teff','R','ra','dec']],on=['s','tic'])
D=D[D.done<cut]; ok=S[S.ok&(S.done<cut)]; N=ok.groupby('s').size(); print(N.to_dict())
D['fin']=D.outcome.fillna(D['cat']); B=D[D.cls.isin(['EB-2','EB-T','EB-1'])]
for name,q in (('binary classes',B),('by class',None)):
    if q is not None:
        t=pd.crosstab(q.fin,q.s); 
        for s in ('B','B2'): t[s+'/10k']=(t[s]/N[s]*1e4).round(1)
        t['p']=[round(stats.fisher_exact([[a,N.B-a],[b,N.B2-b]])[1],4) for a,b in zip(t.B,t.B2)]; print(t.to_string())
t=pd.crosstab(B.cls,B.s); print(t); print('binary signals/10k',(B.groupby('s').size()/N*1e4).round(1).to_dict())
nm=B[B.fin=='no match in any catalogue'].copy(); print('no match by class'); print(pd.crosstab(nm.cls,nm.s))
print(nm.groupby('s')[['P','snr','depth','n','tmag','teff','R']].describe(percentiles=[.25,.5,.75]).T.round(4).to_string())
print('low conf',pd.crosstab(nm.low.fillna(False),nm.s)); print(pd.crosstab(nm.pix.fillna('none'),nm.s)); print('sectors',pd.crosstab(nm.n.clip(upper=7),nm.s,normalize='columns').round(2))
# along the order, 2,500 stars at a time, and by hour of processing
for s in ('B','B2'):
    x=ok[ok.s==s].sort_values('done').reset_index(drop=True); x['c']=x.index//2500; y=x[['tic','c']].merge(nm[nm.s==s][['tic']],on='tic'); b=x[['tic','c']].merge(B[B.s==s][['tic']],on='tic')
    print(s,'no-match per 2,500 in time order',y.c.value_counts().sort_index().to_dict(),'binary',b.c.value_counts().sort_index().to_dict(), pd.to_datetime(x.groupby('c').done.min()-8*3600,unit='s').dt.strftime('%d %H:%M').tolist())
