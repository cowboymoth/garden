# for one run (plan json), check every ride: does the ridden stretch (or the boarding moment) rely on an implausible record?
import csv,sys,json,collections
sys.path.insert(0,'/Users/arakelian/Desktop/garden/subway/swarm'); from glitch import dist,hms
S='/Users/arakelian/Desktop/garden/subway/'
day,plan=sys.argv[1],sys.argv[2]
A=[a for a in json.load(open(plan))['actions'] if a['Kind']=='ride']
need={a['TripID'] for a in A}; by=collections.defaultdict(list)
for r in csv.DictReader(open(f'{S}'+__import__('os').environ.get('RD','realday')+f'/{day}/stop_times.txt')):
    if r['trip_id'] in need: by[r['trip_id']].append((int(r['stop_sequence']),hms(r['arrival_time'] or r['departure_time']),r['stop_id']))
flag=0
for a in A:
    v=sorted(by[a['TripID']]); ids=[x[2][:3] for x in v]
    try: i=next(k for k,x in enumerate(v) if x[2][:3]==a['FromID'] and abs(x[1]-a['T0s'])<5); j=next(k for k in range(i+1,len(v)) if v[k][2][:3]==a['ToID'])
    except StopIteration: print('  ? cannot locate',a['Route'],a['From'],a['To']); continue
    probs=[]
    for k in range(max(i-1,0),j):
        (s1,t1,x),(s2,t2,y)=v[k],v[k+1]; d=dist(x,y)
        if d>300 and t2-t1<=max(10,d/30): probs.append(f"{x[:3]}->{y[:3]} {t2-t1}s/{int(d)}m"+(" (just before boarding)" if k<i else ""))
    if probs:
        flag+=1; print(f"  {a['T0'][:5]} {a['Route']:3} {a['From'][:22]:22}->{a['To'][:22]:22} ride {a['T1s']-a['T0s']}s :", '; '.join(probs[:3]))
print(day,'rides',len(A),'with implausible records:',flag)
