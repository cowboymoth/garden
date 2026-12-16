# rt.py STOP from to [quick|train|all] [route] : real departures at STOP (parent id like H15) per day
import sys, csv, collections
R='/Users/arakelian/Desktop/garden/subway/realday'
stop, a, b = sys.argv[1], sys.argv[2], sys.argv[3]
which = sys.argv[4] if len(sys.argv)>4 else 'quick'
rf = sys.argv[5] if len(sys.argv)>5 else None
days=[l.split()[0] for w in (['train','test'] if which=='all' else [which]) for l in open(f'{R}/days_{w}.txt') if l.strip() and not l.startswith('#')]
def sec(t): h,m,s=map(int,t.split(':')); return h*3600+m*60+s
A,B=sec(a+':00'),sec(b+':00')
for d in days:
    route={r['trip_id']:r['route_id'] for r in csv.DictReader(open(f'{R}/{d}/trips.txt'))}
    trips=collections.defaultdict(list)
    for r in csv.DictReader(open(f'{R}/{d}/stop_times.txt')):
        trips[r['trip_id']].append((int(r['stop_sequence']),r['stop_id'],r['departure_time']))
    out=[]
    for t,st in trips.items():
        st.sort()
        for i,(q,s,tm) in enumerate(st):
            if s[:-1]==stop or s==stop:
                x=sec(tm)
                if A<=x<=B and (rf is None or route[t]==rf) and i<len(st)-1:
                    out.append((x,route[t],tm,s[-1],st[-1][1], len(st)-i-1))
    out.sort()
    print(d, ' '.join(f"{o[1]}{o[3]}@{o[2][:5]}->{o[4]}({o[5]})" for o in out))
