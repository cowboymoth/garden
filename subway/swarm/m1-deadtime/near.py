import csv,math,sys
c={};n={}
for r in csv.DictReader(open('/Users/arakelian/Desktop/garden/subway/gtfs/stops.txt',encoding='utf-8-sig')):
    if r['location_type']=='1': c[r['stop_id']]=(float(r['stop_lat']),float(r['stop_lon']));n[r['stop_id']]=r['stop_name']
def d(a,b):
    (la1,lo1),(la2,lo2)=c[a],c[b];p=math.pi/180
    h=math.sin((la2-la1)*p/2)**2+math.cos(la1*p)*math.cos(la2*p)*math.sin((lo2-lo1)*p/2)**2
    return 2*6371000*math.asin(math.sqrt(h))
for a in sys.argv[1:]:
    print(a,n[a])
    for x,b in sorted((d(a,b),b) for b in c if b!=a)[:int(12)]:
        print('   ',b,n[b],int(x),'m',round((x*1.3/2.7+120)/60,1),'min')
