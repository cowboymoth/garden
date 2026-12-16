# trip.py "Station or [ID]" HH:MM ROUTE [n]: print full stop list (with times) of the next n departures of ROUTE
import pickle, sys
name, wk, trips = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl", "rb"))
q, hm, rt = sys.argv[1], sys.argv[2], sys.argv[3]; n = int(sys.argv[4]) if len(sys.argv) > 4 else 1
h, m = map(int, hm.split(":")); t0 = h*3600+m*60
ids = [q[1:-1]] if q.startswith("[") else [k for k, v in name.items() if v == q]
rows = []
for tid, v in trips.items():
    if wk[tid][0] != rt: continue
    for i, (_, s, t) in enumerate(v):
        if s in ids and t >= t0 and i+1 < len(v): rows.append((t, tid, i))
for t, tid, i in sorted(rows)[:n]:
    v = trips[tid]
    print(f"--- {rt} {t//3600:02d}:{t//60%60:02d} {wk[tid][1]} ({len(v)-i-1} stops)")
    print("  " + ", ".join(f"{name[s]}[{s}] {tt//3600:02d}:{tt//60%60:02d}" for _, s, tt in v[i:]))
