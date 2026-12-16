# legfreq.py legs_file [days...]: for each leg, scheduled vs real trips/hour (route trips that serve From then To)
# by 2-hour window. Real data often drops terminal stops, so a leg ending at a terminal can be "rare" on real days.
import sys, csv, json, pickle, os, collections
S='/Users/arakelian/Desktop/garden/subway'; C=S+'/swarm/rd1-daystart/cache'
def load(d):
    p=f'{C}/{os.path.basename(d)}.pkl'
    if os.path.exists(p): return pickle.load(open(p,'rb'))
    svc=None
    if d.endswith('gtfs'): svc='Weekday'
    rt={}
    for r in csv.DictReader(open(d+'/trips.txt')):
        if svc and 'Weekday' not in r['service_id']: continue
        rt[r['trip_id']]=r['route_id']
    st=collections.defaultdict(list)
    for r in csv.DictReader(open(d+'/stop_times.txt')):
        if r['trip_id'] in rt:
            h,m,s=map(int,r['departure_time'].split(':'))
            st[r['trip_id']].append((int(r['stop_sequence']),r['stop_id'][:3],h*3600+m*60+s))
    out=collections.defaultdict(list)   # route -> list of [(stop,t)...]
    for t,s in st.items():
        s.sort(); out[rt[t]].append([(a,b) for _,a,b in s])
    out=dict(out); pickle.dump(out,open(p,'wb')); return out
def count(D,route,f,t):
    c=collections.Counter()
    for tr in D.get(route,[]):
        ids=[x[0] for x in tr]
        if f in ids:
            i=ids.index(f)
            if t in ids[i+1:]: c[tr[i][1]//7200]+=1
    return c
legs=json.load(open(sys.argv[1]))['Legs']
days=sys.argv[2:] or [l.split()[0] for l in open(S+'/realday/days_quick.txt') if l.strip() and not l.startswith('#')]
TT=load(S+'/gtfs'); R=[load(S+'/realday/'+d) for d in days]
print('leg'.ljust(16),' '.join(f'{h*2:02d}h ' for h in range(12)), ' (sched/real trips per 2h)')
for L in legs:
    a=count(TT,L['Route'],L['From'],L['To']); b=[count(D,L['Route'],L['From'],L['To']) for D in R]
    row=[]
    for h in range(12):
        s=a[h]; r=sum(x[h] for x in b)/len(b)
        row.append(f'{s:2d}/{r:4.1f}' if s or r else '   .   ')
    flag=' <<' if sum(a.values()) and sum(sum(x.values()) for x in b)/len(b) < 0.6*sum(a.values()) else ''
    print(f"{L['Route']:2} {L['From']}-{L['To']}".ljust(16),' '.join(row),flag)
