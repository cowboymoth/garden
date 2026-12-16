# bb.py: branch-and-bound over orderings of macro groups for a block of the plan
import ev,sys,time,json,pickle
name,wk,trips=pickle.load(open('/Users/arakelian/Desktop/garden/subway/.svc.pkl','rb'))
src=sys.argv[1]; i0,i1=int(sys.argv[2]),int(sys.argv[3]); groups=json.load(open(sys.argv[4])); secs=float(sys.argv[5])
t0,L=ev.parse(open(src).read()); P,S=L[:i0],L[i1:]
G=[[tuple(m) if isinstance(m[0],str) else [tuple(x) for x in m] for m in g] for g in groups]
def legs(m): return [m] if isinstance(m,tuple) else m
# lower bound duration per macro: min ride time over trips (midday) a->b
def dur(r,a,b):
    best=10**9
    for tid,v in trips.items():
        if wk[tid][0]!=r: continue
        st=[x[1] for x in v]
        if a in st and b in st:
            i,j=st.index(a),st.index(b)
            if i<j: best=min(best,v[j][2]-v[i][2])
    return best if best<10**9 else 0
LB=[min(sum(dur(*l) for l in legs(m)) for m in g) for g in G]
print('LB',LB,flush=True)
nv,base_el,miss=ev.evaluate(t0,L); print('base',ev.hms(base_el),flush=True)
best=[base_el,None]; T=time.time(); cnt=[0]
def rec(seq,used):
    if time.time()-T>secs: return
    flat=[l for m in seq for l in legs(m)]
    if len(used)==len(G):
        nv,el,miss=ev.evaluate(t0,P+flat+S); cnt[0]+=1
        if nv==475 and el<best[0]:
            best[0]=el; best[1]=flat; print('BEST',ev.hms(el),seq,flush=True)
            open(sys.argv[6],'w').write(ev.fmt(t0,P+flat+S))
        return
    if seq:
        nv,el,miss=ev.evaluate(t0,P+flat); cnt[0]+=1
        now=ev.NOW
        rem=sum(LB[k] for k in range(len(G)) if k not in used)
        if now+rem-t0 > best_block[0]+600: return
    cands=[]
    for k in range(len(G)):
        if k in used: continue
        for m in G[k]:
            nv,el,miss=ev.evaluate(t0,P+flat+legs(m)); cnt[0]+=1
            cands.append((ev.NOW,k,m))
    cands.sort(key=lambda x:x[0])
    for now,k,m in cands[:int(sys.argv[7]) if len(sys.argv)>7 else 4]:
        rec(seq+[m],used|{k})
# block end time of base
nv,el,miss=ev.evaluate(t0,L[:i1]); best_block=[ev.NOW-t0]
print('base block end',ev.hms(best_block[0]),flush=True)
rec([],frozenset())
print('done',ev.hms(best[0]),'evals',cnt[0])
