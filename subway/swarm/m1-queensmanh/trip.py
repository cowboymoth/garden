# trip.py "Station or [ID]" HH:MM ROUTE  -> full stop list with times of the first ROUTE trip departing there at/after HH:MM
import sys, pickle
name, wk, trips = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl", "rb"))
q, hm, rt = sys.argv[1], sys.argv[2], sys.argv[3]
n = int(sys.argv[4]) if len(sys.argv) > 4 else 1
hh, mm = map(int, hm.split(":")); t0 = hh*3600+mm*60
ids = [q[1:-1]] if q.startswith("[") else [k for k, v in name.items() if v == q]
c = []
for tid, v in trips.items():
    if wk[tid][0] != rt: continue
    for i, (_, s, t) in enumerate(v):
        if s in ids and i+1 < len(v):
            for tt in (t, t-86400):
                if tt >= t0: c.append((tt, tid, i))
c.sort()
for tt, tid, i in c[:n]:
    v = trips[tid]; off = tt - v[i][2]
    print("TRIP", tid, wk[tid])
    for _, s, t in v[i:]:
        t += off
        print(f"  {t//3600:02d}:{t//60%60:02d}:{t%60:02d} [{s}] {name[s]}")
