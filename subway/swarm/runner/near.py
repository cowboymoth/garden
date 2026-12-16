# near.py "Station|[ID]" [maxkm=3] : nearby stations with run time (model: d*1.3/2.7+120s)
import sys, csv, math, json
G = "/Users/arakelian/Desktop/garden/subway/gtfs/"
C = json.load(open("/Users/arakelian/Desktop/garden/subway/.served.json"))
routes_at = {}
for r, ss in C["served"].items():
    for s in ss: routes_at.setdefault(s, []).append(r)
co, nm = {}, {}
for r in csv.DictReader(open(G+"stops.txt", encoding="utf-8-sig")):
    if r["location_type"] == "1": co[r["stop_id"]] = (float(r["stop_lat"]), float(r["stop_lon"])); nm[r["stop_id"]] = r["stop_name"]
def d(a, b):
    (la1, lo1), (la2, lo2) = co[a], co[b]; p = math.pi/180
    h = math.sin((la2-la1)*p/2)**2 + math.cos(la1*p)*math.cos(la2*p)*math.sin((lo2-lo1)*p/2)**2
    return 2*6371000*math.asin(math.sqrt(h))
q = sys.argv[1]; mx = float(sys.argv[2])*1000 if len(sys.argv) > 2 else 3000
ids = [q[1:-1]] if q.startswith("[") else [k for k, v in nm.items() if v == q]
for a in ids:
    print(f"== {nm[a]} [{a}] {','.join(sorted(routes_at.get(a,[])))}")
    L = sorted((d(a, b), b) for b in co if b != a and b in routes_at)
    for i, (x, b) in enumerate(L):
        if x > mx: break
        t = 120 + x*1.3/2.7
        print(f"  {x/1000:4.2f}km {int(t//60):3d}:{int(t%60):02d} {'' if i<40 else '(>40th!)'} {nm[b]} [{b}] {','.join(sorted(routes_at.get(b,[])))}")
