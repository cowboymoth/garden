# rt.py ROUTE "[FROM]" "[TO]" HH:MM [min] : real running time + headway From->To across days (and TT)
import csv, sys, os, pickle, statistics
S='/Users/arakelian/Desktop/garden/subway'
parent={}
for r in csv.DictReader(open(S+'/gtfs/stops.txt',encoding='utf-8-sig')):
    parent[r['stop_id']]=r['parent_station'] or r['stop_id']
def load(day):
    D=f'{S}/realday/{day}/' if day!='TT' else S+'/gtfs/'
    P=f'/private/tmp/claude-501/s/992272185261/scratchpad/rsvc_{day}.pkl'
    if not os.path.exists(P):
        wk={r['trip_id']:r['route_id'] for r in csv.DictReader(open(D+'trips.txt'))}
        trips={}
        for r in csv.DictReader(open(D+'stop_times.txt')):
            h,m,s=map(int,r['departure_time'].split(':'))
            trips.setdefault(r['trip_id'],[]).append((int(r['stop_sequence']),parent.get(r['stop_id'],r['stop_id'][:-1]),h*3600+m*60+s))
        for v in trips.values(): v.sort()
        pickle.dump((wk,trips),open(P,'wb'))
    return pickle.load(open(P,'rb'))
rt=sys.argv[1].split(','); a=sys.argv[2].strip('[]'); b=sys.argv[3].strip('[]')
hh,mm=map(int,sys.argv[4].split(':')); t0=hh*3600+mm*60; win=int(sys.argv[5])*60 if len(sys.argv)>5 else 3600
days=sys.argv[6].split(',') if len(sys.argv)>6 else ['TT']+[l.split()[0] for l in open(S+'/realday/days_quick.txt') if l.strip() and not l.startswith('#')]
f=lambda t:'%02d:%02d'%(t//3600%24,t//60%60)
for d in days:
    wk,trips=load(d); rows=[]
    for tid,v in trips.items():
        if wk[tid] not in rt: continue
        st=[x[1] for x in v]
        if a in st and b in st:
            i=st.index(a); j=st.index(b)
            if i<j and t0<=v[i][2]<t0+win: rows.append((v[i][2],v[j][2]-v[i][2],j-i,wk[tid]))
    rows.sort()
    print('%-11s'%d[-5:], ' '.join('%s/%d%s'%(f(t),r//60,'' if len(rt)==1 else w) for t,r,n,w in rows))
