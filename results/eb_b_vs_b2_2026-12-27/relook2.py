import sys,json,time; sys.path[:0]=['.','scripts','sims']
import pandas as pd, eb_crosscheck as X
at=X.CONES.pop('ATLAS'); t0=time.time()
o=pd.read_csv('private/eb_search/crosscheck/outcomes.csv'); o=o[o.stage.isin(['B','B2'])&o.before.isin(['new binary candidate','new, source not checked'])&(o.outcome=='no match in any catalogue')].sample(frac=1,random_state=6).reset_index(drop=True)
T=X.load_tables(); c=X.controls(); M,f=X.lookup(o,T,c); print('failed',f,round(time.time()-t0),'s')
new=[X.OUTCOMES[X.outcome(m,False,f)] for m in M]; old=[[h for h in json.loads(m) if h['cat']!='ATLAS'] for m in o.matches]
key=lambda m:sorted((h['cat'],str(h['type']),round(h['sep'],1)) for h in m)
print(pd.crosstab(o.stage,pd.Series(new)).to_string()); print('same entries, no ATLAS',sum(key(a)==key(b) for a,b in zip(M,old)),'of',len(o))
X.CONES.clear(); X.CONES['ATLAS']=at; M,f=X.lookup(o,T,c); print('ATLAS alone: failed',f,'on-target entries',sum(any(h['cat']=='ATLAS' and h['sep']<=21 for h in m) for m in M))
