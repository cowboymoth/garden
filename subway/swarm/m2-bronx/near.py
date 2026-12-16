# near.py "Station or [ID]" [k]: nearest stations with modelled run time (top-40, <=5km)
import csv, math, sys, json
G="/Users/arakelian/Desktop/garden/subway/gtfs/"
C=json.load(open("/Users/arakelian/Desktop/garden/subway/.served.json"))
served=set(s for v in C["served"].values() for s in v)
st={}
for r in csv.DictReader(open(G+"stops.txt",encoding="utf-8-sig")):
    if r["location_type"]=="1" and r["stop_id"] in served: st[r["stop_id"]]=(r["stop_name"],float(r["stop_lat"]),float(r["stop_lon"]))
def hv(a,b):
    R=6371000;p1,p2=math.radians(a[1]),math.radians(b[1]);dp=p2-p1;dl=math.radians(b[2]-a[2])
    h=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2;return 2*R*math.asin(math.sqrt(h))
q=sys.argv[1];k=int(sys.argv[2]) if len(sys.argv)>2 else 15
ids=[q[1:-1]] if q.startswith("[") else [i for i,v in st.items() if v[0]==q]
for a in ids:
    d=sorted((hv(st[a],st[b]),b) for b in st if b!=a)
    print("==",a,st[a][0])
    for r,(m,b) in enumerate(d[:k]):
        print(f"  {r+1:2d} [{b}] {st[b][0]:32s} {m:6.0f} m  run {120+m*1.3/2.7:6.0f} s = {(120+m*1.3/2.7)/60:5.1f} min")
