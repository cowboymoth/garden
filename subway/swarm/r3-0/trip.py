# trip.py ROUTE "Station or [ID]" HH:MM [n=3]  -> full stop lists of next n trips of ROUTE from station
import pickle, sys
name, wk, trips = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl", "rb"))
rt, q, tm = sys.argv[1], sys.argv[2], sys.argv[3]; n = int(sys.argv[4]) if len(sys.argv) > 4 else 3
hh, mm = map(int, tm.split(":")); t0 = hh*3600+mm*60
ids = [q[1:-1]] if q.startswith("[") else [k for k, v in name.items() if v == q]
rows = []
for tid, v in trips.items():
    if wk[tid][0] != rt: continue
    for i, (_, s, t) in enumerate(v):
        if s in ids and i+1 < len(v):
            for tt in (t, t-86400, t+86400):
                if t0 <= tt < t0 + 4*3600: rows.append((tt, tid, i))
rows.sort()
f = lambda t: "%02d:%02d:%02d" % ((t//3600) % 24, t//60 % 60, t % 60)
for tt, tid, i in rows[:n]:
    v = trips[tid]; off = tt - v[i][2]
    print("== %s %s -> %s (%d stops)" % (f(tt), rt, wk[tid][1], len(v)-i-1))
    print("  " + " | ".join("%s %s[%s]" % (f(t+off)[:5], name[s], s) for _, s, t in v[i:]))
