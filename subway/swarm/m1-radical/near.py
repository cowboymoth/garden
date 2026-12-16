import csv,math,sys
S={r['stop_id']:(r['stop_name'],float(r['stop_lat']),float(r['stop_lon'])) for r in csv.DictReader(open('/Users/arakelian/Desktop/garden/subway/gtfs/stops.txt',encoding='utf-8-sig')) if r['location_type']=='1'}
def d(a,b):
  la=math.radians((S[a][1]+S[b][1])/2); return math.hypot((S[a][1]-S[b][1])*111195,(S[a][2]-S[b][2])*111195*math.cos(la))
for a in sys.argv[1:]:
  near=sorted(S,key=lambda b:d(a,b))[:12]
  print(a,S[a][0]); [print('   ',b,S[b][0],int(d(a,b)),'m', round((d(a,b)*1.3/2.7+120)/60,1),'min') for b in near[1:]]
