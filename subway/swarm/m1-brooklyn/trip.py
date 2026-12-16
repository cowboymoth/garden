# trip.py "Station or [ID]" HH:MM ROUTE [n=1] -> full remaining stop list with times for next n trips of ROUTE
import pickle,sys
name,wk,trips=pickle.load(open('/Users/arakelian/Desktop/garden/subway/.svc.pkl','rb'))
q=sys.argv[1]; hh,mm=map(int,sys.argv[2].split(':')); t0=hh*3600+mm*60; rt=sys.argv[3]; n=int(sys.argv[4]) if len(sys.argv)>4 else 1
ids=[q[1:-1]] if q.startswith('[') else [k for k,v in name.items() if v==q]
rows=[]
for tid,v in trips.items():
    if wk[tid][0]!=rt: continue
    for i,(_,s,t) in enumerate(v):
        if s in ids and i+1<len(v):
            for tt in (t,t-86400):
                if tt>=t0 and tt<t0+4*3600: rows.append((tt,tid,i,t-tt))
rows.sort()
f=lambda t:'%02d:%02d:%02d'%(t//3600%24,t//60%60,t%60)
for tt,tid,i,off in rows[:n]:
    v=trips[tid]; print(tid, wk[tid][1])
    print('  '+' | '.join(f'{name[s]}[{s}] {f(t-off)}' for _,s,t in v[i:]))
