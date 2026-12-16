import csv,math,sys
S={}
for r in csv.DictReader(open('/Users/arakelian/Desktop/garden/subway/gtfs/stops.txt',encoding='utf-8-sig')):
    if r['location_type']=='1': S[r['stop_id']]=(r['stop_name'],float(r['stop_lat']),float(r['stop_lon']))
def d(a,b):
    la1,lo1=S[a][1:];la2,lo2=S[b][1:]
    return math.hypot((lo2-lo1)*math.cos(math.radians((la1+la2)/2))*111320,(la2-la1)*110540)
for p in sys.argv[1:]:
    a,b=p.split('-'); m=d(a,b); print(f"{S[a][0]}[{a}] -> {S[b][0]}[{b}] {m:.0f} m  run {(m*1.3/2.7+120)/60:.1f} min")
