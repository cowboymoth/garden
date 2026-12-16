# near.py ID [km]: stations within km of ID, with run time in the fixed model (2.7 m/s, x1.3 detour, +120 s)
import csv, math, sys
S = {r["stop_id"]: (r["stop_name"], float(r["stop_lat"]), float(r["stop_lon"])) for r in csv.DictReader(open("/Users/arakelian/Desktop/garden/subway/gtfs/stops.txt", encoding="utf-8-sig")) if r["location_type"] == "1" and not r["stop_id"].startswith("S")}
def d(a, b):
    la1, lo1 = math.radians(a[1]), math.radians(a[2]); la2, lo2 = math.radians(b[1]), math.radians(b[2])
    h = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 6371*2*math.asin(math.sqrt(h))
s = sys.argv[1]; km = float(sys.argv[2]) if len(sys.argv) > 2 else 2.5
for k, v in sorted(S.items(), key=lambda kv: d(S[s], kv[1])):
    x = d(S[s], v)
    if x > km: break
    print(f"{k:4} {v[0]:32} {x:5.2f} km  run {(x*1000*1.3/2.7+120)/60:5.1f} min")
