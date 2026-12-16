# flag recorded train segments that are physically implausible: consecutive stops <=10 s apart (incl. dwell)
import csv,sys,json,math,collections,os
S='/Users/arakelian/Desktop/garden/subway/'
geo={r['stop_id']:(float(r['stop_lat']),float(r['stop_lon'])) for r in csv.DictReader(open(S+'gtfs/stops.txt',encoding='utf-8-sig'))}
def dist(a,b):
    (la1,lo1),(la2,lo2)=geo.get(a[:3],(0,0)),geo.get(b[:3],(0,0))
    return math.hypot((la1-la2)*111000,(lo1-lo2)*84000)
def hms(t): h,m,s=map(int,t.split(':')); return h*3600+m*60+s
def bad_trips(day):
    by=collections.defaultdict(list)
    for r in csv.DictReader(open(f'{S}'+os.environ.get('RD','realday')+f'/{day}/stop_times.txt')):
        by[r['trip_id']].append((int(r['stop_sequence']),hms(r['arrival_time'] or r['departure_time']),r['stop_id']))
    bad={}
    for t,v in by.items():
        v.sort()
        for (s1,t1,a),(s2,t2,b) in zip(v,v[1:]):
            d=dist(a,b)
            if d>300 and (t2-t1)<=max(10,d/30):   # >30 m/s (~67 mph) between stations = impossible
                bad[t]=(a,b,t2-t1,int(d)); break
    return bad,len(by)
if __name__=='__main__':
    for day in sys.argv[1:]:
        bad,n=bad_trips(day)
        used=set()
        for f in (f'swarm/calib/catch_{day}.json',f'swarm/calib/plain_{day}.json',f'swarm/calib/fast_{day}.json'):
            try: used|={a['TripID'] for a in json.load(open(S+f))['actions'] if a['Kind']=='ride'}
            except Exception: pass
        print(day,'trips',n,'implausible',len(bad),f'({100*len(bad)/n:.1f}%)','| used in our run:',len(used&set(bad)),[(t,bad[t]) for t in used&set(bad)][:4])
