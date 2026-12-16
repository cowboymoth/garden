# trip.py "Station|[ID]" HH:MM ROUTE [minutes]  -> full stop list with times for each matching departure
import pickle, sys
name, wk, trips = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl", "rb"))
q = sys.argv[1]; hh, mm = map(int, sys.argv[2].split(":")); t0 = hh*3600+mm*60
rt = sys.argv[3]; win = int(sys.argv[4])*60 if len(sys.argv) > 4 else 1800
ids = [q[1:-1]] if q.startswith("[") else [k for k, v in name.items() if v == q]
f = lambda t: f"{t//3600%24:02d}:{t//60%60:02d}"
for tid, v in sorted(trips.items(), key=lambda kv: kv[1][0][2]):
    if wk[tid][0] != rt: continue
    for i, (_, s, t) in enumerate(v):
        tt = t if t0 <= t < t0+win else t-86400
        if s in ids and t0 <= tt < t0+win and i+1 < len(v):
            print(f"--- {f(t)} {rt} to {wk[tid][1]} ({len(v)-i-1} stops)")
            print("  " + " | ".join(f"{f(x[2])} {name[x[1]]}[{x[1]}]" for x in v[i:]))
