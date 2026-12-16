# skipchk.py: per day, for ROUTE trips passing A then B, how many (by hour) also stop at C
import csv, sys, collections
S = '/Users/arakelian/Desktop/garden/subway'
route, a, b, c, h0, h1 = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]), int(sys.argv[6])
which = sys.argv[7] if len(sys.argv) > 7 else 'train'
for d in [l.split()[0] for l in open(f'{S}/realday/days_{which}.txt') if l.strip() and not l.startswith('#')]:
    rt = {r['trip_id']: r['direction_id'] for r in csv.DictReader(open(f'{S}/realday/{d}/trips.txt')) if r['route_id'] == route}
    st = collections.defaultdict(dict)
    for r in csv.DictReader(open(f'{S}/realday/{d}/stop_times.txt')):
        if r['trip_id'] in rt: st[r['trip_id']][r['stop_id'][:3]] = r['departure_time']
    cnt = collections.defaultdict(lambda: [0, 0])
    for t, s in st.items():
        if a in s and b in s and s[a] < s[b]:
            h = int(s[a][:2])
            if h0 <= h < h1: cnt[h][0] += 1; cnt[h][1] += c in s
    print(d, ' '.join(f'{h}h:{cnt[h][1]}/{cnt[h][0]}' for h in sorted(cnt)))
