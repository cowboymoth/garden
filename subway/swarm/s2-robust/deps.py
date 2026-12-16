# deps.py: departures of ROUTE from STOP toward NEXTSTOP (must appear later in trip) between t0 and t1, per real day
# usage: python3 deps.py STOP NEXT ROUTE HH:MM HH:MM [days|tt]
import csv, sys, collections, os
S = '/Users/arakelian/Desktop/garden/subway'
a, b, route, t0, t1 = sys.argv[1:6]; which = sys.argv[6] if len(sys.argv) > 6 else 'train'
tos = lambda x: int(x.split(':')[0])*3600 + int(x.split(':')[1])*60 + (int(x.split(':')[2]) if x.count(':') == 2 else 0)
T0, T1 = tos(t0), tos(t1)
def scan(dirn, svc=None):
    rt = {r['trip_id']: r['route_id'] for r in csv.DictReader(open(f'{dirn}/trips.txt', encoding='utf-8-sig')) if (svc is None or r['service_id'] == svc) and (route == '*' or r['route_id'] == route)}
    st = collections.defaultdict(list)
    for r in csv.DictReader(open(f'{dirn}/stop_times.txt', encoding='utf-8-sig')):
        if r['trip_id'] in rt: st[r['trip_id']].append((int(r['stop_sequence']), r['stop_id'][:3], tos(r['departure_time']), tos(r['arrival_time'])))
    out = []
    for t, v in st.items():
        v.sort(); ids = [x[1] for x in v]
        if a in ids and b in ids[ids.index(a)+1:]:
            i = ids.index(a); j = ids.index(b, i+1)
            if T0 <= v[i][2] <= T1: out.append((v[i][2], v[j][3], rt[t]))
    return sorted(out)
f = lambda s: f'{s//3600:02d}:{s%3600//60:02d}'
if which == 'tt':
    print('tt', ' '.join(f'{f(x)}>{f(y)}{r}' for x, y, r in scan(S + '/gtfs', 'Weekday')))
else:
    for d in [l.split()[0] for l in open(f'{S}/realday/days_{which}.txt') if l.strip() and not l.startswith('#')]:
        print(d, ' '.join(f'{f(x)}>{f(y)}{r}' for x, y, r in scan(f'{S}/realday/{d}')))
