# rsvc.py DAY "[ID]" HH:MM [min] [route]: real departures at station on recorded day(s). DAY may be comma list or 'quick'
import csv, sys, os
R='/Users/arakelian/Desktop/garden/subway/realday'
days=sys.argv[1]
if days in('quick','train'): days=[l.split()[0] for l in open(f'{R}/days_{days}.txt') if l.strip() and not l.startswith('#')]
else: days=days.split(',')
sid=sys.argv[2].strip('[]'); hh,mm=map(int,sys.argv[3].split(':')); t0=hh*3600+mm*60
win=int(sys.argv[4])*60 if len(sys.argv)>4 else 3600
rf=sys.argv[5] if len(sys.argv)>5 else None
for d in days:
    rt={r['trip_id']:r['route_id'] for r in csv.DictReader(open(f'{R}/{d}/trips.txt'))}
    trips={}
    for r in csv.DictReader(open(f'{R}/{d}/stop_times.txt')):
        trips.setdefault(r['trip_id'],[]).append((int(r['stop_sequence']),r['stop_id'],r['departure_time']))
    out=[]
    for tid,v in trips.items():
        v.sort()
        for i,(_,s,t) in enumerate(v):
            if s[:-1]==sid or s==sid:
                h,m,ss=map(int,t.split(':')); tt=h*3600+m*60+ss
                if t0<=tt<t0+win and (not rf or rt[tid]==rf):
                    nxt=' '.join(x[1] for x in v[i+1:i+6])
                    out.append((tt,f'{t} {rt[tid]:3} {s[-1]} -> {nxt} ... {v[-1][1]}'))
    print('==',d)
    for _,l in sorted(out): print(' ',l)
