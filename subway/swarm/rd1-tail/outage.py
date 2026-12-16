# outage.py H0 H1 [plan.json]: stations whose train count in [H0,H1) is < 25% of their median across days -> per-day outage map
import pickle,sys,json,csv,statistics
S='/Users/arakelian/Desktop/garden/subway'
days=[l.split()[0] for w in ('train','test') for l in open(f'{S}/realday/days_{w}.txt') if l.strip() and not l.startswith('#')]
h0=float(sys.argv[1])*3600; h1=float(sys.argv[2])*3600
name={r['stop_id']:r['stop_name'] for r in csv.DictReader(open(S+'/gtfs/stops.txt',encoding='utf-8-sig')) if r['location_type']=='1'}
C={}
for d in days:
    wk,trips=pickle.load(open(f'/private/tmp/claude-501/s/992272185261/scratchpad/rsvc_{d}.pkl','rb'))
    c={}
    for v in trips.values():
        for _,s,t in v:
            if h0<=t<h1: c[s]=c.get(s,0)+1
    C[d]=c
allst=sorted({s for c in C.values() for s in c})
out={}
for s in allst:
    xs=[C[d].get(s,0) for d in days]; med=statistics.median(xs)
    bad=[d[5:] for d,x in zip(days,xs) if x<0.25*med]
    if bad and med>=4: out[s]=bad
grp={}
for s,b in out.items(): grp.setdefault(tuple(b),[]).append(s)
for b,ss in sorted(grp.items(),key=lambda x:-len(x[1])):
    print(len(b),'days', ' '.join(b), '::', ', '.join(f"{name.get(s,s)}[{s}]" for s in ss))
