# cov.py ROUTE FROM TO : trips per hour (5..23) From->To on each train day, to spot data gaps
import sys
S='/Users/arakelian/Desktop/garden/subway'
R,a,b=sys.argv[1],sys.argv[2].strip('[]'),sys.argv[3].strip('[]')
sys.argv=['x',R,a,b,'00:00','1']
exec(open(S+'/swarm/rd1-midday/rt.py').read().split('rt=sys.argv[1]')[0])
days=[l.split()[0] for l in open(S+'/realday/days_train.txt') if l.strip() and not l.startswith('#')]
print('hour       ',' '.join('%2d'%h for h in range(5,24)))
for d in days:
    wk,trips=load(d); cnt=[0]*60
    for tid,v in trips.items():
        if wk[tid] not in R.split(','): continue
        st=[x[1] for x in v]
        if a in st and b in st and st.index(a)<st.index(b): cnt[v[st.index(a)][2]//3600]+=1
    print('%-11s'%d[-5:],' '.join('%2d'%c for c in cnt[5:24]))
