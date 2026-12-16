# near.py "Station|[ID]" [k] -> nearest stations with model run time (2.7 m/s, x1.3 detour, +120 s)
import csv, sys, math
G = "/Users/arakelian/Desktop/garden/subway/gtfs/stops.txt"
S = {}
for r in csv.DictReader(open(G, encoding="utf-8-sig")):
    if r["location_type"] == "1": S[r["stop_id"]] = (r["stop_name"], float(r["stop_lat"]), float(r["stop_lon"]))
def hv(a, b):
    R = 6371000; la1, lo1, la2, lo2 = map(math.radians, (a[1], a[2], b[1], b[2]))
    h = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 2*R*math.asin(math.sqrt(h))
q = sys.argv[1]; k = int(sys.argv[2]) if len(sys.argv) > 2 else 15
ids = [q[1:-1]] if q.startswith("[") else [i for i, v in S.items() if v[0] == q]
for i in ids:
    print("==", i, S[i][0])
    for d, j in sorted((hv(S[i], S[j]), j) for j in S if j != i)[:k]:
        t = 120 + d*1.3/2.7
        print(f"  {j:5s} {S[j][0]:32s} {d:6.0f} m  run {int(t//60)}:{int(t%60):02d}")
