# LNS optimizer: ruin (remove legs) & recreate (greedy best insertion of pool legs covering missing stations)
# usage: lns.py seed.txt minutes rngseed out.txt [fixprefix N] [fixsuffix M]
import sys,json,random,math,time
sys.path.insert(0,'/Users/arakelian/Desktop/garden/subway/swarm/r3-2/tools')
import dl
seedf,mins,rs,outf=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
FP=int(sys.argv[5]) if len(sys.argv)>5 else 0   # number of leading legs kept fixed
FS=int(sys.argv[6]) if len(sys.argv)>6 else 0   # number of trailing legs kept fixed
random.seed(rs)
t0,legs=dl.parse_lines(open(seedf).read().splitlines())
def norm(l):
    rt,a,b=l; return (rt,'['+dl.res(rt,a)+']','['+dl.res(rt,b)+']')
legs=[norm(l) for l in legs]
PC=json.load(open('/Users/arakelian/Desktop/garden/subway/swarm/r3-2/tools/poolcov.json'))
POOL=[]; BY={}
for k,v in PC.items():
    rt,a,b=k.split('|'); L=(rt,'['+a+']','['+b+']'); POOL.append(L)
    for s in v: BY.setdefault(s,[]).append(L)
d=dl.Dec(); PEN=2400
cache={}
def ev(t0,L):
    k=(t0,tuple(L))
    if k in cache: return cache[k]
    r=d.ev(t0,list(L))
    if not r: v=(1e12,[],0)
    else: v=((r['end']-r['first'])+PEN*len(r['miss']),r['miss'],r['end']-r['first'])
    if len(cache)>400000: cache.clear()
    cache[k]=v; return v
def hm(s): s=int(s); return f"{s//3600}:{s//60%60:02d}:{s%60:02d}"
def save(fn,t0,L):
    open(fn,'w').write(f"T0 {t0//3600:02d}:{t0//60%60:02d}\n"+"\n".join(" | ".join(x) for x in L)+"\n")
def recreate(t0,L,maxins=8):
    cur=ev(t0,L)
    for _ in range(maxins):
        if not cur[1]: break
        m=random.choice(cur[1]); C=BY.get(m,[])
        if not C: break
        C=random.sample(C,min(14,len(C)))
        best=None
        lo,hi=FP,len(L)-FS
        for c in C:
            for p in range(lo,hi+1):
                L2=L[:p]+[c]+L[p:]
                v=ev(t0,L2)
                if best is None or v[0]<best[0][0]: best=(v,L2)
        if best is None or best[0][0]>=cur[0]: break
        L=best[1]; cur=best[0]
    return L,cur
def cleanup(t0,L):
    cur=ev(t0,L); i=FP
    while i<len(L)-FS:
        L2=L[:i]+L[i+1:]; v=ev(t0,L2)
        if v[0]<=cur[0]: L,cur=L2,v
        else: i+=1
    for dt in (-1200,-600,-300,300,600,1200):
        v=ev(t0+dt,L)
        if v[0]<cur[0]: t0,cur=t0+dt,v
    return t0,L,cur
t0,legs,cur=cleanup(t0,legs)
legs,cur=recreate(t0,legs,30)
best=(cur,t0,list(legs)); print('start',len(cur[1]),hm(cur[2]),flush=True)
end=time.time()+mins*60; it=0; T=300.0
while time.time()<end:
    it+=1; L=list(legs); n=len(L)
    lo,hi=FP,n-FS
    if hi-lo<2: break
    mv=random.random()
    if mv<0.5:
        k=random.randint(1,4); i=random.randrange(lo,max(lo+1,hi-k+1)); del L[i:i+k]
    elif mv<0.75:
        for _ in range(random.randint(1,3)):
            if len(L)-FS>FP: del L[random.randrange(FP,len(L)-FS)]
    elif mv<0.9:
        i=random.randrange(lo,hi); x=L.pop(i); j=random.randrange(lo,hi); L.insert(j,x)
    else:
        i=random.randrange(lo,hi-1) if hi-lo>1 else lo; L[i],L[i+1]=L[i+1],L[i]
    L,v=recreate(t0,L)
    nt0,L,v=cleanup(t0,L)
    if v[0]<cur[0] or random.random()<math.exp(-(v[0]-cur[0])/T):
        legs,t0,cur=L,nt0,v
        if v[0]<best[0][0]:
            best=(v,nt0,list(L)); save(outf,nt0,L)
            print(f'it {it} t={time.time()%10000:.0f} miss {len(v[1])} {hm(v[2])}',flush=True)
    if cur[0]>best[0][0]+1800: cur,t0,legs=best[0],best[1],list(best[2])
    T=max(30,T*0.999)
print('DONE',it,len(best[0][1]),hm(best[0][2]))
