# mkcounts.py: per day, count of stops by (route, stop_id, half-hour bin) -> counts.pkl (TT under key 'TT')
import csv, pickle, collections, os
from concurrent.futures import ProcessPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
days=[l.split()[0] for w in ('train','test') for l in open(f'{R}/days_{w}.txt') if l.strip() and not l.startswith('#')]
def ts(s): h,m,x=map(int,s.split(':')); return h*3600+m*60+x
def one(d):
    path=S+'/gtfs' if d=='TT' else f'{R}/{d}'
    rt={}
    for r in csv.DictReader(open(path+'/trips.txt')):
        if d!='TT' or r['service_id']=='Weekday': rt[r['trip_id']]=r['route_id']
    c=collections.Counter()
    for r in csv.DictReader(open(path+'/stop_times.txt')):
        x=rt.get(r['trip_id'])
        if x: 
            t=ts(r['arrival_time'] or r['departure_time'])//1800
            c[(x,r['stop_id'],t)]+=1
            if d=='TT' and t<12: c[(x,r['stop_id'],t+48)]+=1   # next-day early trips
    return d,c
if __name__=='__main__':
  with ProcessPoolExecutor(3) as ex: res=dict(ex.map(one,['TT']+days))
  pickle.dump(res,open('/Users/arakelian/Desktop/garden/subway/swarm/rd1-frequent/counts.pkl','wb'))
