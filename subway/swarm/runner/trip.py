# trip.py "Station|[ID]" HH:MM ROUTE [n=1] : print full remaining stops of next n departures of ROUTE
import sys, pickle
name, wk, trips = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl", "rb"))
q, hm, rt = sys.argv[1], sys.argv[2], sys.argv[3]
n = int(sys.argv[4]) if len(sys.argv) > 4 else 1
hh, mm = map(int, hm.split(":")); t0 = hh*3600+mm*60
ids = [q[1:-1]] if q.startswith("[") else [k for k, v in name.items() if v == q]
rows = []
for tid, v in trips.items():
    if wk[tid][0] != rt: continue
    for i, (_, s, t) in enumerate(v):
        if s in ids and i+1 < len(v):
            for off in (0, -86400):
                if t+off >= t0: rows.append((t+off, tid, i)); break
rows.sort()
f = lambda t: f"{(t//3600)%24:02d}:{t//60%60:02d}"
for t, tid, i in rows[:n]:
    v = trips[tid]; off = t - v[i][2]
    print(f"--- {rt} {f(t)} to {wk[tid][1]} ({len(v)-i-1} stops)")
    print(" | ".join(f"{f(x[2]+off)} {name[x[1]]}[{x[1]}]" for x in v[i:]))
