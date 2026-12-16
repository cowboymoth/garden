# dist.py ID [N]: nearest stations to ID with straight km and model run minutes (1.3 detour, 2.7 m/s, +120 s)
import csv, sys, math
S = {r["stop_id"]: (r["stop_name"], float(r["stop_lat"]), float(r["stop_lon"])) for r in csv.DictReader(open("/Users/arakelian/Desktop/garden/subway/gtfs/stops.txt", encoding="utf-8-sig")) if r["location_type"] == "1"}
def d(a, b):
    la1, lo1 = math.radians(a[1]), math.radians(a[2]); la2, lo2 = math.radians(b[1]), math.radians(b[2])
    x = (lo2-lo1)*math.cos((la1+la2)/2); y = la2-la1; return 6371*math.hypot(x, y)
a = S[sys.argv[1]]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 12
for k, v in sorted(S.items(), key=lambda kv: d(a, kv[1]))[1:n+1]:
    km = d(a, v); print(f"{k:5s} {v[0]:32s} {km:5.2f} km  {(km*1300/2.7+120)/60:5.1f} min")
