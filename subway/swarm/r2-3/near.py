# list stations near a given station with straight-line km and model run minutes
import csv, math, sys
G="/Users/arakelian/Desktop/garden/subway/gtfs/stops.txt"
S={}
for r in csv.DictReader(open(G,encoding="utf-8-sig")):
    if r["location_type"]=="1": S[r["stop_id"]]=(r["stop_name"],float(r["stop_lat"]),float(r["stop_lon"]))
q=sys.argv[1]; k=int(sys.argv[2]) if len(sys.argv)>2 else 15
ids=[q[1:-1]] if q.startswith("[") else [i for i,v in S.items() if v[0]==q]
for i in ids:
    n,la,lo=S[i]
    d=[]
    for j,(n2,la2,lo2) in S.items():
        dx=(lo2-lo)*111.32*math.cos(math.radians(la)); dy=(la2-la)*110.57
        km=math.hypot(dx,dy); d.append((km,j,n2))
    d.sort()
    print("==",i,n)
    for km,j,n2 in d[1:k+1]: print(f"  {km:5.2f} km  {km*1300/2.7/60+2:5.1f} min  [{j}] {n2}")
