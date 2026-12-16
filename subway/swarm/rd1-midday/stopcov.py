# stopcov.py ROUTES STATION [dir_hint_next_station] : trips per hour stopping at STATION on each train day (+TT)
import sys
S='/Users/arakelian/Desktop/garden/subway'
R,a=sys.argv[1],sys.argv[2].strip('[]'); nxt=sys.argv[3].strip('[]') if len(sys.argv)>3 else None
sys.argv=['x',R,a,a,'00:00','1']
exec(open(S+'/swarm/rd1-midday/rt.py').read().split('rt=sys.argv[1]')[0])
days=['TT']+[l.split()[0] for l in open(S+'/realday/days_train.txt') if l.strip() and not l.startswith('#')]
print('hour       ',' '.join('%2d'%h for h in range(0,30)))
for d in days:
    wk,trips=load(d); cnt=[0]*60
    for tid,v in trips.items():
        if wk[tid] not in R.split(','): continue
        st=[x[1] for x in v]
        if a in st:
            i=st.index(a)
            if nxt and nxt not in st[i+1:]: continue
            cnt[v[i][2]//3600]+=1
    print('%-11s'%d[-5:],' '.join('%2d'%c for c in cnt[0:30]))
