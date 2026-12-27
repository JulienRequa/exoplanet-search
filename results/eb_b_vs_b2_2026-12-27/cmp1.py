import json,glob,os,time,collections,numpy as np,pandas as pd,pickle
C=collections.Counter; rows=[]; S=[]
lists={'B':pd.read_csv('data/eb_stageB_sample_2026-12-23.csv'),'B2':pd.read_csv('data/eb_batch2_order_2026-12-23.csv')}
order={s:dict(zip(d.tic,d.order)) for s,d in lists.items()}; ns={s:dict(zip(d.tic,d.n_sectors_mast)) for s,d in lists.items()}
for s in ('B','B2'):
    for f in glob.glob(f'private/eb_search/{s}/stars/*.json'):
        if f.endswith('first_network.json'): continue
        d=json.load(open(f)); t=d['tic']; m=os.path.getmtime(f)
        st=time.mktime(time.strptime(d['started'],'%Y-%m-%d %H:%M:%S')) if d.get('started') else m
        S.append(dict(s=s,tic=t,ok=d['status']=='ok',order=order[s].get(t),n=ns[s].get(t),done=m,started=st,**{k:(d.get('star') or {}).get(k) for k in('ra','dec','R','teff','tmag')}))
        if d['status']!='ok': continue
        for i,x in enumerate(d['search']['detections']):
            if x.get('category') is None: continue
            rows.append(dict(s=s,tic=t,k=i,cls=x['cls']['cls'],cat=x['category'],P=x['cls']['P_adopt'],snr=x['snr'],depth=x['cls']['depth1'],pix=(x.get('pixel') or {}).get('status'),pd=(x.get('pixel') or {}).get('detail'),low=x.get('low_confidence')))
S=pd.DataFrame(S); D=pd.DataFrame(rows); pickle.dump((S,D),open('/private/tmp/claude-501/s/214174869554/scratchpad/cmp.pkl','wb'))
