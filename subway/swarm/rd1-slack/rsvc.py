# real-day departures: rsvc.py STATION_ID HH:MM MINUTES day1 [day2 ...]  (prints route, dep, next stops, last stop)
import csv, sys, collections
R='/Users/arakelian/Desktop/garden/subway/realday/'
st=sys.argv[1]; hh,mm=map(int,sys.argv[2].split(':')); t0=hh*3600+mm*60; win=int(sys.argv[3])*60
for d in sys.argv[4:]:
    rt={r['trip_id']:r['route_id'] for r in csv.DictReader(open(R+d+'/trips.txt'))}
    trips=collections.defaultdict(list)
    for r in csv.DictReader(open(R+d+'/stop_times.txt')):
        h,m,s=map(int,r['departure_time'].split(':')); trips[r['trip_id']].append((int(r['stop_sequence']),r['stop_id'][:-1] if r['stop_id'][-1] in 'NS' else r['stop_id'],h*3600+m*60+s))
    out=[]
    for t,v in trips.items():
        v.sort()
        for i,(_,s,tm) in enumerate(v):
            if s==st and t0<=tm<t0+win:
                out.append((tm,rt[t],[x[1] for x in v[i+1:i+5]],v[-1][1],len(v)-i-1, v[-1][2]))
    print('==',d)
    for tm,r,nx,last,n,lt in sorted(out):
        print(f"  {tm//3600:02d}:{tm//60%60:02d}:{tm%60:02d} {r:3s} next {' '.join(nx):24s} ... last {last} (+{n}) at {lt//3600:02d}:{lt//60%60:02d}")
