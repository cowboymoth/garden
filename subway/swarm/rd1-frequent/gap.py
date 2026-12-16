# gap.py ROUTES H0 H1 [all]: scheduled vs real stop counts per station in [H0,H1) hours, train days.
# Flags (<<) stations where real service < 40% of schedule on >=2 days. 'all' prints every station.
import pickle, sys, csv
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
C=pickle.load(open(S+'/swarm/rd1-frequent/counts.pkl','rb'))
routes=set(sys.argv[1].split(',')); b0=int(float(sys.argv[2])*2); b1=int(float(sys.argv[3])*2)
days=[l.split()[0] for l in open(f'{R}/days_train.txt') if l.strip() and not l.startswith('#')]
names={r['stop_id']:r['stop_name'] for r in csv.DictReader(open(S+'/gtfs/stops.txt',encoding='utf-8-sig'))}
def agg(c):
    o={}
    for (r,s,b),n in c.items():
        if r in routes and b0<=b<b1: o[s]=o.get(s,0)+n
    return o
tt=agg(C['TT']); real={d:agg(C[d]) for d in days}
stops=sorted(set(tt)|{s for d in days for s in real[d]}, key=lambda s:(s[-1],s))
print('station'.ljust(33),' TT', ' '.join(d[8:] for d in days))
for s in stops:
    row=[real[d].get(s,0) for d in days]; t=tt.get(s,0)
    bad=sum(x<0.4*t for x in row)
    if bad>=2 or 'all' in sys.argv:
        print(f'{s:5s} {names.get(s,"")[:26]:26s} {t:3d} '+' '.join(f'{x:2d}' for x in row)+('  <<%d'%bad if bad>=2 else ''))
