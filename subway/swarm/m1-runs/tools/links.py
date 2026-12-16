# links.py: station pairs < MAXD m apart where running beats the subway (midday, + 5 min per boarding)
import pickle, csv, math, heapq, sys
name, wk, trips = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl", "rb"))
S = {}
for r in csv.DictReader(open("/Users/arakelian/Desktop/garden/subway/gtfs/stops.txt", encoding="utf-8-sig")):
    if r["location_type"] == "1": S[r["stop_id"]] = (r["stop_name"], float(r["stop_lat"]), float(r["stop_lon"]))
def hv(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[1], a[2], b[1], b[2]))
    h = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 2*6371000*math.asin(math.sqrt(h))
# graph: node = (station, route) ride edges min time; boarding cost 300 s
E = {}
for tid, v in trips.items():
    t0 = v[0][2]
    if not (10*3600 <= t0 <= 15*3600): continue
    r = wk[tid][0]
    for (_, a, ta), (_, b, tb) in zip(v, v[1:]):
        k = ((a, r), (b, r)); d = tb - ta
        if d >= 0 and (k not in E or E[k] > d): E[k] = d
adj = {}
for (u, w), d in E.items(): adj.setdefault(u, []).append((w, d))
routes = {}
for (a, r), _ in E: routes.setdefault(a, set()).add(r)
for (_, (b, r)) in E: routes.setdefault(b, set()).add(r)
def sp(src):
    src = (src, ''); dist = {src: 0}; pq = [(0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, 9e9): continue
        if d > 7200: break
        if u[1]:
            nbrs = list(adj.get(u, [])) + [((u[0], ''), 0)]
        else:
            nbrs = [((u[0], r), 300) for r in routes.get(u[0], ())]
        for w, c in nbrs:
            if d + c < dist.get(w, 9e9): dist[w] = d + c; heapq.heappush(pq, (d + c, w))
    return dist
MAXD = float(sys.argv[1]) if len(sys.argv) > 1 else 2500
out = []
ids = [s for s in S if s in routes]
for a in ids:
    da = sp(a)
    for b in ids:
        if b <= a: continue
        d = hv(S[a], S[b])
        if d > MAXD: continue
        run = 120 + d*1.3/2.7
        tr = da.get((b, ''), 9e9)
        if run < tr < 9e8: out.append((tr - run, a, b, d, run, tr))
out.sort(reverse=True)
for g, a, b, d, run, tr in out[:int(sys.argv[2]) if len(sys.argv) > 2 else 120]:
    print(f"{S[a][0][:26]:26s}[{a}] {S[b][0][:26]:26s}[{b}] {d:5.0f}m run {run/60:5.1f} train {min(tr,9999)/60:6.1f} gain {g/60:5.1f}")
