# trip.py "Station or [ID]" HH:MM ROUTE  -> print full stop list of the first ROUTE trip departing at/after HH:MM
import pickle, sys
name, wk, trips = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl", "rb"))
q, hm, rt = sys.argv[1], sys.argv[2], sys.argv[3]
hh, mm = map(int, hm.split(":")); t0 = hh*3600+mm*60
ids = [q[1:-1]] if q.startswith("[") else [k for k, v in name.items() if v == q]
best = None
for tid, v in trips.items():
    if wk[tid][0] != rt: continue
    for i, (_, s, t) in enumerate(v):
        if s in ids and i+1 < len(v):
            for tt in (t, t-86400):
                if tt >= t0 and (best is None or tt < best[0]): best = (tt, tid, i)
tt, tid, i = best
v = trips[tid]
for _, s, t in v[i:]:
    print(f"{t//3600:02d}:{t//60%60:02d}:{t%60:02d} [{s}] {name[s]}")
