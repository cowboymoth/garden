# rsvc.py: real-day departures at a station. Usage: python3 rsvc.py DAY "[ID]"|name HH:MM [min] [route]
import csv, sys, os, pickle
S='/Users/arakelian/Desktop/garden/subway'
day=sys.argv[1]; D=f'{S}/realday/{day}/'
name={}; parent={}
for r in csv.DictReader(open(S+'/gtfs/stops.txt',encoding='utf-8-sig')):
    parent[r['stop_id']]=r['parent_station'] or r['stop_id']
    if r['location_type']=='1': name[r['stop_id']]=r['stop_name']
P=f'/private/tmp/claude-501/s/992272185261/scratchpad/rsvc_{day}.pkl'
if not os.path.exists(P):
    wk={r['trip_id']:r['route_id'] for r in csv.DictReader(open(D+'trips.txt'))}
    trips={}
    for r in csv.DictReader(open(D+'stop_times.txt')):
        h,m,s=map(int,r['departure_time'].split(':'))
        trips.setdefault(r['trip_id'],[]).append((int(r['stop_sequence']),parent.get(r['stop_id'],r['stop_id'][:-1]),h*3600+m*60+s))
    for v in trips.values(): v.sort()
    os.makedirs(os.path.dirname(P),exist_ok=True); pickle.dump((wk,trips),open(P,'wb'))
wk,trips=pickle.load(open(P,'rb'))
q=sys.argv[2]; hh,mm=map(int,sys.argv[3].split(':')); t0=hh*3600+mm*60
win=int(sys.argv[4])*60 if len(sys.argv)>4 else 3600
rf=sys.argv[5].split(',') if len(sys.argv)>5 else None
ids=[q[1:-1]] if q.startswith('[') else [k for k,v in name.items() if v==q]
rows=[]
for tid,v in trips.items():
    if rf and wk[tid] not in rf: continue
    for i,(_,s,t) in enumerate(v):
        if s in ids and i+1<len(v) and t0<=t<t0+win:
            nxt=', '.join(name.get(x[1],x[1]) for x in v[i+1:i+6])
            rows.append((t,wk[tid],v[-1][1],nxt,len(v)-i-1))
for t,r,dst,nxt,n in sorted(rows):
    print(f"{t//3600:02d}:{t//60%60:02d}:{t%60:02d} {r:3s} to {name.get(dst,dst)[:22]:22s} next: {nxt} (+{n})")
