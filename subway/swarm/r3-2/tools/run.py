# run.py ID1 ID2 ... : running minutes between station pairs (model), or 'near ID' list
import csv,math,sys
G='/Users/arakelian/Desktop/garden/subway/gtfs/stops.txt'
P={};N={}
for r in csv.DictReader(open(G,encoding='utf-8-sig')):
    if r['location_type']=='1': P[r['stop_id']]=(float(r['stop_lat']),float(r['stop_lon']));N[r['stop_id']]=r['stop_name']
def hv(a,b):
    la1,lo1=map(math.radians,a);la2,lo2=map(math.radians,b)
    d=math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 2*6371000*math.asin(math.sqrt(d))
def rt(a,b): d=hv(P[a],P[b]); return d,(120+d*1.3/2.7)/60
if sys.argv[1]=='near':
    a=sys.argv[2]; L=sorted(P,key=lambda b:hv(P[a],P[b]))[1:int(sys.argv[3]) if len(sys.argv)>3 else 15]
    for b in L: d,m=rt(a,b); print(f'{b:5} {N[b][:28]:28} {d:6.0f}m {m:5.1f}min')
else:
    a=sys.argv[1]
    for b in sys.argv[2:]: d,m=rt(a,b); print(f'{N[a]} -> {N[b]}: {d:.0f}m {m:.1f}min')
