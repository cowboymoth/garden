# dist.py ID [ID2...]: nearest stations w/ run time (2.7m/s*1.3 detour +120s), or pairwise
import csv, math, sys
S = {}
for r in csv.DictReader(open("/Users/arakelian/Desktop/garden/subway/gtfs/stops.txt", encoding="utf-8-sig")):
    if r["location_type"] == "1": S[r["stop_id"]] = (r["stop_name"], float(r["stop_lat"]), float(r["stop_lon"]))
def hv(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (S[a][1], S[a][2], S[b][1], S[b][2]))
    h = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 6371000*2*math.asin(math.sqrt(h))
def rt(m): return m*1.3/2.7 + 120
a = sys.argv[1]
if len(sys.argv) > 2:
    for b in sys.argv[2:]: print(a, b, S[b][0], "%.0fm" % hv(a, b), "%.1fmin" % (rt(hv(a, b))/60))
else:
    for b in sorted(S, key=lambda b: hv(a, b))[1:25]: print(b, S[b][0], "%.0fm" % hv(a, b), "%.1fmin" % (rt(hv(a, b))/60))
