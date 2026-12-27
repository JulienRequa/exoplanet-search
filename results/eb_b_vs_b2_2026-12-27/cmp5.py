import pickle,sys,pandas as pd,numpy as np
from scipy import stats
sys.path[:0]=['.','scripts','sims']; import eb_crosscheck as X
S,D=pickle.load(open('/private/tmp/claude-501/s/214174869554/scratchpad/cmp.pkl','rb')); o=pd.read_csv('private/eb_search/crosscheck/outcomes.csv')
cut=pd.Timestamp('2026-12-27 07:15').timestamp()+8*3600; T=X.load_tables()
ok=S[S.ok&(S.done<cut)]; N=ok.groupby('s').size(); L={s:pd.read_csv(f) for s,f in (('B','data/eb_stageB_sample_2026-12-23.csv'),('B2','data/eb_batch2_order_2026-12-23.csv'))}
D=D[D.done<cut] if 'done' in D else D.merge(ok[['s','tic']],on=['s','tic'])
bt={s:set(D[(D.s==s)&D.cls.isin(['EB-2','EB-T','EB-1'])].tic) for s in N.index}; al={s:set(D[D.s==s].tic) for s in N.index}
def line(nm,a,b,na=N.B,nb=N.B2): print(f"{nm:42s} B {a:4d}/{na} ({a/na*1e4:6.1f}/10k)  B2 {b:4d}/{nb} ({b/nb*1e4:6.1f}/10k)  p={stats.fisher_exact([[a,na-a],[b,nb-b]])[1]:.3f}")
U=set()
for k in ('TESS EB','T10K new','T10K known','Shi EA','OBA EB'):
    t=set(T[k].tic.dropna().astype(int))-{-1}; U|=t; h={s:set(ok[ok.s==s].tic)&t for s in N.index}; line('in '+k,len(h['B']),len(h['B2']))
h={s:set(ok[ok.s==s].tic)&U for s in N.index}; line('in any TIC-joined binary table',len(h['B']),len(h['B2']))
f={s:h[s]&al[s] for s in h}; line('  of those, search found a binary/EW',len(f['B']),len(f['B2']),len(h['B']),len(h['B2']))
full=set(L['B2'][L['B2'].role=='batch2'].tic); print('whole batch 2 list in a table: %.1f/10k'%(len(full&U)/len(full)*1e4))
line('binary-class stars NOT in those tables',len(bt['B']-U),len(bt['B2']-U)); line('binary-class signals: no TIC/first match',0,0)
q=D[D.cls.isin(['EB-2','EB-T','EB-1'])].merge(o[['stage','tic','k','outcome','bad_lookup']].rename(columns={'stage':'s'}),on=['s','tic','k'],how='left')
new=q.cat.isin(['new binary candidate','new, source not checked']); nm=new&(q.outcome=='no match in any catalogue')
c={s:(q[nm&(q.s==s)]) for s in N.index}; line('new, no match, both labels',len(c['B']),len(c['B2'])); 
for lab in ('new binary candidate','new, source not checked'): line('  '+lab,(c['B'].cat==lab).sum(),(c['B2'].cat==lab).sum())
line('  share with a usable pixel check',(c['B'].cat=='new binary candidate').sum(),(c['B2'].cat=='new binary candidate').sum(),len(c['B']),len(c['B2']))
m={s:q[(q.s==s)&~nm] for s in N.index}; line('binary-class, some catalogue entry',len(m['B']),len(m['B2']))
line('  no match, >=3 sectors (rate among such stars)',*[int((c[s].merge(ok[ok.s==s][['tic','n']],on='tic').n>=3).sum()) for s in ('B','B2')],*[int((ok[ok.s==s].n>=3).sum()) for s in ('B','B2')])
line('  no match, <3 sectors',*[int((c[s].merge(ok[ok.s==s][['tic','n']],on='tic').n<3).sum()) for s in ('B','B2')],*[int((ok[ok.s==s].n<3).sum()) for s in ('B','B2')])
line('  low-confidence among no match',*[int(c[s].low.fillna(False).sum()) for s in ('B','B2')],len(c['B']),len(c['B2']))
tb=ok.merge(q[nm][['s','tic']].assign(h=1),on=['s','tic'],how='left'); dt={s:pd.Timestamp('2026-12-26 %s'%t).timestamp()+8*3600 for s,t in (('B','15:11'),('fix','18:42'))}
b=ok[ok.s=='B2']; bb=tb[(tb.s=='B2')&(tb.h==1)]
for a,z,l in ((0,dt['B'],'B2 before look-up fix'),(dt['B'],dt['fix'],'B2 between the two fixes'),(dt['fix'],1e18,'B2 after the download fix')):
    n=((b.done>=a)&(b.done<z)).sum(); k=((bb.done>=a)&(bb.done<z)).sum(); print(f'{l}: {k}/{n} = {k/n*1e4:.0f}/10k')
