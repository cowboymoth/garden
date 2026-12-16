# print full stop list of trips of ROUTE leaving STATION near HH:MM
import pickle, sys
name, wk, trips = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl", "rb"))
rt, q, hm = sys.argv[1], sys.argv[2], sys.argv[3]
win = int(sys.argv[4]) if len(sys.argv) > 4 else 10
hh, mm = map(int, hm.split(":")); t0 = hh*3600+mm*60
ids = [q[1:-1]] if q.startswith("[") else [k for k, v in name.items() if v == q]
f = lambda t: f"{t//3600:02d}:{t//60%60:02d}:{t%60:02d}"
for tid, v in trips.items():
    if wk[tid][0] != rt: continue
    for i, (_, s, t) in enumerate(v):
        if s in ids and (t0 <= t < t0+win*60 or t0 <= t-86400 < t0+win*60):
            print("TRIP", tid, wk[tid][1], len(v)-i-1)
            for _, s2, t2 in v[i:]: print("  ", f(t2), s2, name[s2])
