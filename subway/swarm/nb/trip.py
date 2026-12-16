# trip.py STATION_ID HH:MM ROUTE : print full stop list of trips of ROUTE departing STATION in [HH:MM, +window min]
import pickle, sys
name, wk, trips = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl", "rb"))
sid = sys.argv[1]; hh, mm = map(int, sys.argv[2].split(":")); t0 = hh*3600+mm*60; rt = sys.argv[3]
win = int(sys.argv[4])*60 if len(sys.argv) > 4 else 60
f = lambda t: f"{t//3600:02d}:{t//60%60:02d}:{t%60:02d}"
for tid, v in trips.items():
    if wk[tid][0] != rt: continue
    for i, (_, s, t) in enumerate(v):
        if s == sid and t0 <= t < t0+win and i+1 < len(v):
            print(f"== {tid} {f(t)} {len(v)-i} stops")
            for _, s2, t2 in v[i:]: print("  ", f(t2), s2, name[s2])
