# gap.py STOP HH:MM HH:MM [route] : for every day, list departure times (non-fragment trips) at STOP in window
import sys, csv, collections
R='/Users/arakelian/Desktop/garden/subway/realday'
sp,a,b=sys.argv[1:4]; rt=sys.argv[4] if len(sys.argv)>4 else None
days=[l.split()[0] for k in ('train','test') for l in open(f'{R}/days_{k}.txt') if l.strip() and not l.startswith('#')]
for d in days:
    trips={r['trip_id']:r['route_id'] for r in csv.DictReader(open(f'{R}/{d}/trips.txt'))}
    cnt=collections.Counter(); hits=[]
    rows=[r for r in csv.DictReader(open(f'{R}/{d}/stop_times.txt'))]
    for r in rows: cnt[r['trip_id']]+=1
    for r in rows:
        if r['stop_id'][:-1]==sp and a<=r['departure_time']<=b and cnt[r['trip_id']]>1 and (not rt or trips[r['trip_id']]==rt):
            hits.append(r['departure_time'][:5]+trips[r['trip_id']]+r['stop_id'][-1])
    print(d, len(hits), ' '.join(sorted(hits)))
