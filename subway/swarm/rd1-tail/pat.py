# pat.py ROUTE FROMID "ID1,ID2,.." H0 H1 [days file]: per day, for trips of ROUTE leaving FROMID in [H0,H1) h, show dep time and how many of the listed stations they stop at
import csv,sys,os,pickle,glob
S='/Users/arakelian/Desktop/garden/subway'
rt,fr,lst,h0,h1=sys.argv[1:6]; lst=lst.split(','); h0=float(h0)*3600; h1=float(h1)*3600
days=[l.split()[0] for l in open(S+'/realday/days_train.txt') if l.strip() and not l.startswith('#')]
parent={r['stop_id']:(r['parent_station'] or r['stop_id']) for r in csv.DictReader(open(S+'/gtfs/stops.txt',encoding='utf-8-sig'))}
for day in days:
    P=f'/private/tmp/claude-501/s/992272185261/scratchpad/rsvc_{day}.pkl'
    if not os.path.exists(P):
        D=f'{S}/realday/{day}/'
        wk={r['trip_id']:r['route_id'] for r in csv.DictReader(open(D+'trips.txt'))}
        trips={}
        for r in csv.DictReader(open(D+'stop_times.txt')):
            h,m,s=map(int,r['departure_time'].split(':'))
            trips.setdefault(r['trip_id'],[]).append((int(r['stop_sequence']),parent.get(r['stop_id'],r['stop_id'][:-1]),h*3600+m*60+s))
        for v in trips.values(): v.sort()
        pickle.dump((wk,trips),open(P,'wb'))
    wk,trips=pickle.load(open(P,'rb'))
    out=[]
    for tid,v in trips.items():
        if wk[tid] not in rt.split(','): continue
        for i,s in enumerate(v[:-1]):
            if s[1]==fr and h0<=s[2]<h1:
                later={x[1] for x in v[i+1:]}
                out.append((s[2],sum(x in later for x in lst)))
    out.sort()
    print(day,' '.join(f"{t//3600:02d}:{t//60%60:02d}/{n}" for t,n in out))
