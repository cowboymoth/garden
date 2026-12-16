# trip.py "Station|[ID]" HH:MM route [n]  -> full stop list with times of the next n trips of route leaving there
import pickle, sys
name, wk, trips = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl", "rb"))
q, hm, route = sys.argv[1], sys.argv[2], sys.argv[3]
n = int(sys.argv[4]) if len(sys.argv) > 4 else 1
hh, mm = map(int, hm.split(":")); t0 = hh*3600+mm*60
ids = [q[1:-1]] if q.startswith("[") else [k for k, v in name.items() if v == q]
c = []
for tid, v in trips.items():
    if wk[tid][0] != route: continue
    for i, (_, s, t) in enumerate(v):
        if s in ids and i+1 < len(v) and t >= t0: c.append((t, tid, i))
c.sort()
f = lambda t: f"{t//3600:02d}:{t//60%60:02d}:{t%60:02d}"
for t, tid, i in c[:n]:
    print("==", tid, wk[tid])
    print("  ".join(f"{f(tt)} {name[s]}[{s}]" for _, s, tt in trips[tid][i:]))
