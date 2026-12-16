# svcgap.py ROUTE[,ROUTE] H0 H1 : for each station the timetable says route(s) stop at in [H0,H1) (hours, may be >24),
# count scheduled vs real stops per train day -> spots where real service is missing (planned work / data gaps).
import csv, sys, collections
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
routes=set(sys.argv[1].split(',')); h0=float(sys.argv[2])*3600; h1=float(sys.argv[3])*3600
which=sys.argv[4] if len(sys.argv)>4 else 'train'
days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')]
def ts(s): h,m,x=map(int,s.split(':')); return h*3600+m*60+x
def count(path, wk=None):
    rt={}
    for r in csv.DictReader(open(path+'/trips.txt')):
        if r['route_id'] in routes and (wk is None or r['service_id']==wk): rt[r['trip_id']]=r['route_id']
    c=collections.Counter()
    for r in csv.DictReader(open(path+'/stop_times.txt')):
        if r['trip_id'] in rt:
            t=ts(r['arrival_time'] or r['departure_time'])
            if wk: # timetable: also count previous-night trips shifted
                pass
            if h0<=t<h1: c[r['stop_id']]+=1
    return c
tt=count(S+'/gtfs','Weekday')
names={r['stop_id']:r['stop_name'] for r in csv.DictReader(open(S+'/gtfs/stops.txt',encoding='utf-8-sig'))}
real={d:count(f'{R}/{d}') for d in days}
print('stop'.ljust(34),'TT', ' '.join(d[5:] for d in days))
for s in sorted(tt, key=lambda s:(s[-1],s)):
    row=[real[d][s] for d in days]
    flag='  <<' if sum(x < 0.4*tt[s] for x in row)>=2 else ''
    print(f'{s:5s} {names.get(s,"")[:27]:27s} {tt[s]:3d} '+' '.join(f'{x:5d}' for x in row)+flag)
