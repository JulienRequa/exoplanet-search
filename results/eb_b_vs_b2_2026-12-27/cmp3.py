import json,pandas as pd,numpy as np,collections
o=pd.read_csv('private/eb_search/crosscheck/outcomes.csv'); o=o[o.stage.isin(['B','B2'])].copy()
o['new']=o.before.isin(['new binary candidate','new, source not checked']); o['m']=o.matches.map(json.loads)
o['grp']=np.where(o.stage=='B','B r1',np.where(o['round'].str.contains('1533'),'B2 r1','B2 r2'))
cats=sorted({x['cat'] for m in o.m for x in m})
for new in (True,False):
    print('NEW signals' if new else 'other rechecked'); q=o[o.new==new]
    t={}
    for g,x in q.groupby('grp'):
        t[g]={'n':len(x),'no entry at all':sum(not m for m in x.m)}
        for c in cats:
            t[g][c+' on']=sum(any(h['cat']==c and h['sep']<=21 for h in m) for m in x.m); t[g][c+' off']=sum(any(h['cat']==c and h['sep']>21 for h in m) for m in x.m)
    print(pd.DataFrame(t).to_string())
# position in the list within each round (batches of 60)
for r,x in o.groupby('round'):
    pass
a=pd.read_csv('private/eb_search/crosscheck/outcomes.csv')
for r in sorted(a['round'].unique()):
    l=pd.read_csv(f'private/eb_search/crosscheck/list_{r}.csv'); x=l.merge(a,on=['stage','tic','k'],how='left',suffixes=('','_o')); x['m']=x.matches.map(json.loads)
    pos=list(dict.fromkeys(zip(l.ra,l.dec))); idx={p:i//60 for i,p in enumerate(pos)}; x['b']=[idx[(p,q)] for p,q in zip(x.ra,x.dec)]
    print(r,'positions',len(pos)); print(pd.DataFrame({b:{'n':len(y),'none':sum(not m for m in y.m),**{c:sum(any(h['cat']==c for h in m) for m in y.m) for c in cats}} for b,y in x.groupby('b')}).to_string())
