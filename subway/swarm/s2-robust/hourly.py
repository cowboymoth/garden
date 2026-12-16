# hourly.py: count recorded trips by first-departure hour (all routes, and per route) in a built real day
import csv, sys, collections
for d in sys.argv[1:]:
    first = {}
    for r in csv.DictReader(open(f'/Users/arakelian/Desktop/garden/subway/realday/{d}/stop_times.txt')):
        h, m, s = map(int, r['departure_time'].split(':')); t = h*3600+m*60+s
        if r['trip_id'] not in first or t < first[r['trip_id']]: first[r['trip_id']] = t
    rt = {r['trip_id']: r['route_id'] for r in csv.DictReader(open(f'/Users/arakelian/Desktop/garden/subway/realday/{d}/trips.txt'))}
    c = collections.Counter(t//3600 for t in first.values())
    print(d, 'all-routes trips starting per hour 0..47:', ' '.join(f'{h}:{c[h]}' for h in range(0, 48) if c[h]))
    for route in ('2', '7', 'A', 'L', 'N'):
        cc = collections.Counter(first[t]//3600 for t in first if rt.get(t) == route)
        print('  ', route, ' '.join(f'{h}:{cc[h]}' for h in range(0, 48) if cc[h]))
