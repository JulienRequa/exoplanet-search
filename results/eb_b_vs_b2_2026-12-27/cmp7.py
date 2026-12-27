import pickle,json,pandas as pd,numpy as np
from scipy import stats
S,D=pickle.load(open('/private/tmp/claude-501/s/214174869554/scratchpad/cmp.pkl','rb')); o=pd.read_csv('private/eb_search/crosscheck/outcomes.csv')
cut=pd.Timestamp('2026-12-27 07:15').timestamp()+8*3600; ok=S[S.ok&(S.done<cut)]
new=o[o.stage.isin(['B','B2'])&o.before.isin(['new binary candidate','new, source not checked'])&(o.outcome=='no match in any catalogue')]
h=ok.merge(new[['stage','tic']].rename(columns={'stage':'s'}).drop_duplicates().assign(h=1),on=['s','tic'],how='left'); h['h']=h.h.fillna(0)
rng=np.random.default_rng(20261227); y=h.h.values.astype(int); nb=(h.s=='B').sum(); obs=y[h.s=='B2'].mean()-y[h.s=='B'].mean()
d=np.array([(lambda p:p[nb:].mean()-p[:nb].mean())(rng.permutation(y)) for _ in range(20000)]); print('stars with ≥1:',h.groupby('s').h.sum().to_dict(),'shuffle p (two-sided)',(abs(d)>=obs-1e-12).mean())
for q,l in ((h.n>=7,'>6 sectors'),((h.n>=3)&(h.n<7),'3-6'),(h.n==2,'2'),(h.n==1,'1'),(h.tmag<8,'Tmag<8'),((h.tmag>=8)&(h.tmag<12),'8-12'),(h.tmag>=12,'>12'),(h.R>=5,'R>=5 giants'),(h.R<5,'R<5'),(h.R.isna(),'no R')):
    g=h[q].groupby('s').h.agg(['sum','size']); print(f"{l:12s}",{s:f"{int(r['sum'])}/{int(r['size'])} = {r['sum']/r['size']*1e4:.0f}/10k" for s,r in g.iterrows()})
c=h.sort_values(['s','order']); b=c[c.s=='B'].reset_index(drop=True); b2=c[c.s=='B2'].reset_index(drop=True); print('per 2,500 in list order B',b.groupby(b.index//2500).h.sum().tolist(),'B2',b2.groupby(b2.index//2500).h.sum().tolist())
cand=o[(o.outcome=='no match in any catalogue')&(o.before=='new binary candidate')]; k=[(cand.stage==s).sum() for s in ('B','B2')]; n=[10000,14647]
print('candidates',k,'pooled %.1f/10k'%(sum(k)/sum(n)*1e4),'expected in B',round(sum(k)*n[0]/sum(n),1),'95% B',[round(x,1) for x in (stats.chi2.ppf(.025,2*k[0])/2,stats.chi2.ppf(.975,2*k[0]+2)/2)],'95% B2/10k',[round(x/n[1]*1e4,1) for x in (stats.chi2.ppf(.025,2*k[1])/2,stats.chi2.ppf(.975,2*k[1]+2)/2)])
