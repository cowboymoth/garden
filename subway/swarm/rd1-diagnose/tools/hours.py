# hours.py STOP[,STOP2] H0 H1 [route] [N|S]: per day, number of real (multi-stop) trips calling at STOP each hour
import sys, csv, collections, pickle, os
R='/Users/arakelian/Desktop/garden/subway/realday'
sps=sys.argv[1].split(','); h0,h1=int(sys.argv[2]),int(sys.argv[3]); rt=sys.argv[4] if len(sys.argv)>4 and sys.argv[4]!='-' else None
dr=sys.argv[5] if len(sys.argv)>5 else None
days=[l.split()[0] for k in ('train','test') for l in open(f'{R}/days_{k}.txt') if l.strip() and not l.startswith('#')]
C='/Users/arakelian/Desktop/garden/subway/swarm/rd1-diagnose/tools/cache'
os.makedirs(C,exist_ok=True)
def idx(d):
    f=f'{C}/{d}.pkl'
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    trips={r['trip_id']:r['route_id'] for r in csv.DictReader(open(f'{R}/{d}/trips.txt'))}
    cnt=collections.Counter(); rows=[]
    for r in csv.DictReader(open(f'{R}/{d}/stop_times.txt')):
        cnt[r['trip_id']]+=1; rows.append((r['stop_id'],r['departure_time'],r['trip_id']))
    by=collections.defaultdict(list)
    for s,t,tr in rows:
        if cnt[tr]>1:
            h,m,x=map(int,t.split(':')); by[s].append((h*3600+m*60+x,trips[tr]))
    by=dict(by); pickle.dump(by,open(f,'wb')); return by
print('day        '+' '.join('%3d'%(h%24) for h in range(h0,h1)))
for d in days:
    by=idx(d); c=collections.Counter()
    for sp in sps:
        for suf in ('N','S'):
            if dr and suf!=dr: continue
            for t,r in by.get(sp+suf,[]):
                if (not rt or r==rt or r in rt.split('/')) and h0*3600<=t<h1*3600: c[t//3600]+=1
    print(d,' '.join('%3d'%c[h] for h in range(h0,h1)))
