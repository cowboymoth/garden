# For each plan leg and each real day: would the replay's canonical trip be a "wrong" one?
# The solver tries direction 0 first; any dir-0 trip of that route with From before To (garbled
# realtime trips do this) becomes the canon and the replay then waits for that weird trip.
# usage: hijack.py plan.legs [days-file-key ...]
import sys, json, csv, collections, glob, os
legs = json.load(open(sys.argv[1]))['Legs']
keys = sys.argv[2:] or ['train', 'test']
R = '/Users/arakelian/Desktop/garden/subway/realday'
days = [l.split()[0] for k in keys for l in open(f'{R}/days_{k}.txt') if l.strip() and not l.startswith('#')]
need = collections.defaultdict(list)
for i, L in enumerate(legs): need[L['Route']].append(i)
for d in days:
    trips = {r['trip_id']: r for r in csv.DictReader(open(f'{R}/{d}/trips.txt')) if r['route_id'] in need}
    st = collections.defaultdict(list)
    for r in csv.DictReader(open(f'{R}/{d}/stop_times.txt')):
        if r['trip_id'] in trips: st[r['trip_id']].append((int(r['stop_sequence']), r['stop_id'][:-1] if r['stop_id'][-1] in 'NS' else r['stop_id'], r['departure_time']))
    # canon emulation: first trip departing From at/after 12:00 (else any) with To later, dir0 first
    for i, L in enumerate(legs):
        res = {}
        for dr in ('0', '1'):
            best = None
            for t, v in st.items():
                if trips[t]['route_id'] != L['Route'] or trips[t]['direction_id'] != dr: continue
                v.sort(); ids = [x[1] for x in v]
                if L['From'] in ids:
                    p = ids.index(L['From'])
                    if L['To'] in ids[p+1:]:
                        q = ids.index(L['To'], p+1); dep = v[p][2]
                        key = (0 if dep >= '12:00:00' else 1, dep)
                        if best is None or key < best[0]: best = (key, t, dep, q-p+1)
            res[dr] = best
        b0, b1 = res['0'], res['1']
        if b0 and b1:
            # both directions have a trip: dir0 wins. Suspicious if dir0's trip is far from noon or rare
            n0 = b0[3]; n1 = b1[3]
            if b0[0][0] == 1 or b0[2] > '20:00:00' or n0 != n1:
                print(f"{d} leg{i:2d} {L['Route']} {L['From']}>{L['To']}: dir0 canon {b0[1]} dep {b0[2]} n={n0}  vs dir1 {b1[1]} dep {b1[2]} n={n1}")
