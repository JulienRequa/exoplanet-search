import pickle,pandas as pd,numpy as np,collections
S,D=pickle.load(open('/private/tmp/claude-501/s/214174869554/scratchpad/cmp.pkl','rb')); o=pd.read_csv('private/eb_search/crosscheck/outcomes.csv')
cut=pd.Timestamp('2026-12-27 07:15').timestamp()+8*3600
ok=S[S.ok]; print(ok.groupby('s').agg(stars=('tic','size'),sec_mean=('n','mean'),sec_med=('n','median'),gt6=('n',lambda x:(x>6).mean()),tmag=('tmag','median'),teff=('teff','median'),R=('R','median')).round(3))
print('sectors',ok.groupby('s').n.apply(lambda x:np.round(np.bincount(np.clip(x.astype(int),1,7),minlength=8)[1:]/len(x),3).tolist()).to_dict())
nb2=((ok.s=='B2')&(ok.done<cut)).sum(); print('B2 done at 07:15',nb2)
o=o[o.stage.isin(['B','B2'])]; print(o.groupby(['stage','round','before','outcome']).size().to_string())
import ast
cc=collections.Counter()
for _,r in o.iterrows():
    if r.before in('new binary candidate','new, source not checked'):
        m=str(r.matches)
        cc[(r.stage,r['round'],'has matches' if m not in('nan','[]','') else 'none')]+=1
print(cc); print(o.matches.dropna().iloc[0][:0]); print('match format:',type(o.matches.dropna().iloc[0]), pd.Series([str(m).split('|')[0].split(':')[0][:12] for m in o.matches.dropna()]).value_counts().head(12).to_dict())
