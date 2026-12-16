# legcheck.py plan.legs FIRSTLEG LASTLEG H0 H1 : for each leg (index range), per day max gap (min) between departures of ROUTE from From that reach To, within [H0,H1)h
import pickle,json,sys
S='/Users/arakelian/Desktop/garden/subway'
days=[l.split()[0] for w in ('train','test') for l in open(f'{S}/realday/days_{w}.txt') if l.strip() and not l.startswith('#')]
L=json.load(open(sys.argv[1]))['Legs']; a,b=int(sys.argv[2]),int(sys.argv[3]); h0=float(sys.argv[4])*3600; h1=float(sys.argv[5])*3600
D={d:pickle.load(open(f'/private/tmp/claude-501/s/992272185261/scratchpad/rsvc_{d}.pkl','rb')) for d in days}
for i in range(a,min(b+1,len(L))):
    l=L[i]; row=[]
    for d in days:
        wk,trips=D[d]; ts=[]
        for tid,v in trips.items():
            if wk[tid]!=l['Route']: continue
            st=[x[1] for x in v]
            if l['From'] in st and l['To'] in st[st.index(l['From'])+1:]:
                t=v[st.index(l['From'])][2]
                if h0<=t<h1: ts.append(t)
        ts=sorted([h0]+ts+[h1]); g=int(max(y-x for x,y in zip(ts,ts[1:]))//60)
        row.append(g)
    print(f"{i:2d} {l['Route']:2s} {l['From']:4s}->{l['To']:4s} maxgap/day:", ' '.join(f'{g:3d}' for g in row))
