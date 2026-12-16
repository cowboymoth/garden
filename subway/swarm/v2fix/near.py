# near.py "Station" [n]: nearest stations with run minutes (dist*1.3/2.7+120s)
import csv, sys, math
S={}
for r in csv.DictReader(open("/Users/arakelian/Desktop/garden/subway/gtfs/stops.txt",encoding="utf-8-sig")):
    if r["location_type"]=="1": S[r["stop_id"]]=(r["stop_name"],float(r["stop_lat"]),float(r["stop_lon"]))
def d(a,b):
    la1,lo1=math.radians(a[1]),math.radians(a[2]);la2,lo2=math.radians(b[1]),math.radians(b[2])
    h=math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 2*6371000*math.asin(math.sqrt(h))
q=sys.argv[1]; n=int(sys.argv[2]) if len(sys.argv)>2 else 12
ids=[q[1:-1]] if q.startswith("[") else [k for k,v in S.items() if v[0]==q]
for i in ids:
    print("==",S[i][0],i)
    L=sorted((d(S[i],v),k) for k,v in S.items() if k!=i)[:n]
    for dist,k in L: print(f"   {S[k][0]:32s}[{k}] {dist:6.0f} m  {(dist*1.3/2.7+120)/60:5.1f} min")
