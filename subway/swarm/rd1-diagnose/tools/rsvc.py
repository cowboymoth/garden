# real-day departures: rsvc.py DAY STOPPREFIX HH:MM HH:MM [route]
# prints trips departing that stop in the window, with count of stops and the following stops
import sys, csv, collections
d, sp, a, b = sys.argv[1:5]; rt = sys.argv[5] if len(sys.argv) > 5 else None
R = f'/Users/arakelian/Desktop/garden/subway/realday/{d}'
trips = {r['trip_id']: r for r in csv.DictReader(open(R + '/trips.txt'))}
st = collections.defaultdict(list)
for r in csv.DictReader(open(R + '/stop_times.txt')): st[r['trip_id']].append(r)
out = []
for t, v in st.items():
    if rt and trips[t]['route_id'] != rt: continue
    v.sort(key=lambda r: int(r['stop_sequence']))
    for i, r in enumerate(v):
        if r['stop_id'][:-1] == sp and a <= r['departure_time'] <= b:
            out.append((r['departure_time'], trips[t]['route_id'], len(v) - i, ' '.join(x['stop_id'][:-1] for x in v[i:]), v[-1]['arrival_time']))
for o in sorted(out): print(o[0], o[1], 'n=%d' % o[2], 'end', o[4], '|', o[3][:200])
