# near.py "Station or [ID]" [n]: nearest stations with run time (2.7 m/s x1.3 detour + 120 s)
import csv,math,sys
G='/Users/arakelian/Desktop/garden/subway/gtfs/'
S={r['stop_id']:(r['stop_name'],float(r['stop_lat']),float(r['stop_lon'])) for r in csv.DictReader(open(G+'stops.txt',encoding='utf-8-sig')) if r['location_type']=='1'}
q=sys.argv[1]; n=int(sys.argv[2]) if len(sys.argv)>2 else 12
ids=[q[1:-1]] if q.startswith('[') else [k for k,v in S.items() if v[0]==q]
def d(a,b):
    p=math.pi/180;(_,la1,lo1),(_,la2,lo2)=S[a],S[b]
    h=math.sin((la2-la1)*p/2)**2+math.cos(la1*p)*math.cos(la2*p)*math.sin((lo2-lo1)*p/2)**2
    return 2*6371000*math.asin(math.sqrt(h))
for i in ids:
    print('==',S[i][0],i)
    for m,k in sorted((d(i,k),k) for k in S if k!=i)[:n]:
        print(f'  {S[k][0]:35s} [{k}] {m:6.0f} m  run {(m*1.3/2.7+120)/60:5.1f} min')
