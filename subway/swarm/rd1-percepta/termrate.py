# termrate.py : for (penultimate, terminal) pairs, fraction of real trips that record the terminal after the penultimate stop
import csv, sys
R='/Users/arakelian/Desktop/garden/subway/realday'
days=[l.split()[0] for l in open(f'{R}/days_quick.txt') if l.strip() and not l.startswith('#')]
pairs=[x.split(',') for x in sys.argv[1:]]
from collections import defaultdict
res=defaultdict(lambda:[0,0])
for d in days:
    trips={}
    for r in csv.DictReader(open(f'{R}/{d}/stop_times.txt')):
        trips.setdefault(r['trip_id'],[]).append((int(r['stop_sequence']),r['stop_id'][:-1],r['departure_time']))
    for v in trips.values():
        v.sort(); s=[x[1] for x in v]
        for p,t in pairs:
            if p in s:
                i=s.index(p)
                if i==len(s)-1 or s[i+1]==t:
                    h=int(v[i][2][:2])%24; band='night' if h<6 or h>=22 else 'day'
                    res[(p,t,band)][0]+=1
                    if i<len(s)-1: res[(p,t,band)][1]+=1
for k in sorted(res): print(k, res[k][1],'/',res[k][0], '%.0f%%'%(100*res[k][1]/res[k][0]))
