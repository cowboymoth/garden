# dist.py ID1 ID2 ... -> pairwise run time estimate (min) under model: 120s + d*1.3/2.7
import csv, sys, math
P = {}
for r in csv.DictReader(open("/Users/arakelian/Desktop/garden/subway/gtfs/stops.txt", encoding="utf-8-sig")):
    if r["location_type"] == "1": P[r["stop_id"]] = (float(r["stop_lat"]), float(r["stop_lon"]), r["stop_name"])
def d(a, b):
    la1, lo1, _ = P[a]; la2, lo2, _ = P[b]
    x = (lo2-lo1)*math.cos(math.radians((la1+la2)/2))*111320; y = (la2-la1)*110540
    return math.hypot(x, y)
ids = sys.argv[1:]
if len(ids) == 1:
    a = ids[0]; L = sorted((d(a, b), b) for b in P if b != a)[:15]
    for m, b in L: print(f"{b:5s} {P[b][2]:30s} {m:6.0f} m {(120+m*1.3/2.7)/60:5.1f} min")
else:
    for i in range(0, len(ids)-1, 2):
        a, b = ids[i], ids[i+1]; m = d(a, b)
        print(f"{P[a][2]} -> {P[b][2]}: {m:.0f} m, {(120+m*1.3/2.7)/60:.1f} min")
