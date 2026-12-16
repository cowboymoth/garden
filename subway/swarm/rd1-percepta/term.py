# term.py DAY A B : for trips that stop at A then B (in order), list times at A; and trips at A that don't reach B
import csv, sys
R='/Users/arakelian/Desktop/garden/subway/realday'
d,a,b=sys.argv[1:4]
rt={r['trip_id']:r['route_id'] for r in csv.DictReader(open(f'{R}/{d}/trips.txt'))}
trips={}
for r in csv.DictReader(open(f'{R}/{d}/stop_times.txt')):
    trips.setdefault(r['trip_id'],[]).append((int(r['stop_sequence']),r['stop_id'][:-1],r['departure_time']))
from collections import Counter
ok=Counter(); bad=Counter()
for tid,v in trips.items():
    v.sort(); s=[x[1] for x in v]
    if a in s:
        i=s.index(a); h=int(v[i][2][:2])
        # direction: only trips whose later stops are relevant (b after a) or ending soon
        if b in s[i+1:]: ok[h]+=1
        elif len(s)-i<40: bad[(h,rt[tid],s[-1])]+=1
print('hour: ok', sorted(ok.items()))
agg=Counter()
for (h,r,l),n in bad.items(): agg[h]+=n
print('hour: not reaching', sorted(agg.items()))
