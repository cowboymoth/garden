# trip.py "Station" HH:MM [route] [minutes] : full stop lists of trips leaving station
import sys, pickle
name, wk, trips = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl", "rb"))
q = sys.argv[1]; hh, mm = map(int, sys.argv[2].split(":")); t0 = hh*3600+mm*60
rt = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != "-" else None
win = int(sys.argv[4])*60 if len(sys.argv) > 4 else 1800
ids = [q[1:-1]] if q.startswith("[") else [k for k, v in name.items() if v == q]
f = lambda t: f"{t//3600%24:02d}:{t//60%60:02d}"
out = []
for tid, v in trips.items():
    if rt and wk[tid][0] != rt: continue
    for i, (_, s, t) in enumerate(v):
        if s in ids and i+1 < len(v):
            for tt in (t, t-86400):
                if t0 <= tt < t0+win: out.append((tt, tid, i))
for tt, tid, i in sorted(out):
    v = trips[tid]
    print(f"{f(tt)} {wk[tid][0]} -> {wk[tid][1]} ({len(v)-i-1} stops)")
    print("   " + " | ".join(f"{name[s]}[{s}] {f(t)}" for _, s, t in v[i:]))
