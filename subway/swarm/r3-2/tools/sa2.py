# SA over leg list (fast decoder), with fixed prefix/suffix. usage: sa2.py seed.txt minutes rngseed out.txt FP FS [PEN]
import sys,random,math,time,json
sys.path.insert(0,'/Users/arakelian/Desktop/garden/subway/swarm/r3-2/tools')
import dl
seedf,mins,rs,outf=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
FP=int(sys.argv[5]); FS=int(sys.argv[6]); PEN=float(sys.argv[7]) if len(sys.argv)>7 else 1800
random.seed(rs)
t0,legs=dl.parse_lines(open(seedf).read().splitlines())
def norm(l):
    rt,a,b=l; return (rt,'['+dl.res(rt,a)+']','['+dl.res(rt,b)+']')
legs=[norm(l) for l in legs]
PRE=legs[:FP]; SUF=legs[len(legs)-FS:] if FS else []; legs=legs[FP:len(legs)-FS]
pool=[(rt,'['+a+']','['+b+']') for rt,a,b in json.load(open('/Users/arakelian/Desktop/garden/subway/swarm/r3-2/tools/pool.json'))]
pool+= [l for l in legs if l not in pool]
byrt={}
for p in pool: byrt.setdefault(p[0],[]).append(p)
d=dl.Dec(); cache={}
def ev(L):
    k=tuple(L)
    if k in cache: return cache[k]
    r=d.ev(t0,PRE+list(L)+SUF)
    v=(1e12,99,0) if not r else ((r['end']-r['first'])+PEN*len(r['miss']),len(r['miss']),r['end']-r['first'])
    if len(cache)>300000: cache.clear()
    cache[k]=v; return v
def hm(s): s=int(s); return f"{s//3600}:{s//60%60:02d}:{s%60:02d}"
def save(L):
    open(outf,'w').write(f"T0 {t0//3600:02d}:{t0//60%60:02d}\n"+"\n".join(" | ".join(x) for x in PRE+list(L)+SUF)+"\n")
cur=ev(legs); best=(cur,list(legs)); print('start',cur[1],hm(cur[2]),flush=True)
end=time.time()+mins*60; it=0; T=float(sys.argv[8]) if len(sys.argv)>8 else 400.0; T0=T
while time.time()<end:
    it+=1; L=list(legs); n=len(L); mv=random.random()
    if mv<0.12 and n>2: del L[random.randrange(n)]
    elif mv<0.30: L.insert(random.randrange(n+1),random.choice(pool))
    elif mv<0.48:
        i=random.randrange(n); x=L.pop(i); j=max(0,min(n-1,i+random.randint(-6,6))); L.insert(j,x)
    elif mv<0.58:
        i=random.randrange(n); j=max(0,min(n-1,i+random.randint(-3,3))); L[i],L[j]=L[j],L[i]
    elif mv<0.72: L[random.randrange(n)]=random.choice(pool)
    elif mv<0.90:
        i=random.randrange(n); c=byrt.get(L[i][0])
        if c:
            p=random.choice(c); L[i]=(L[i][0],p[1],L[i][2]) if random.random()<.5 else (L[i][0],L[i][1],p[2])
    else:
        # block move: move a run of 2-5 legs elsewhere
        k=random.randint(2,5); i=random.randrange(max(1,n-k)); B=L[i:i+k]; del L[i:i+k]; j=random.randrange(len(L)+1); L[j:j]=B
    v=ev(L)
    if v[0]<=cur[0] or random.random()<math.exp(-(v[0]-cur[0])/T):
        legs,cur=L,v
        if v[0]<best[0][0]:
            best=(v,list(L)); save(L); print(f'it {it} miss {v[1]} {hm(v[2])}',flush=True)
    if it%2000==0:
        T=max(20,T*0.97)
        if cur[0]>best[0][0]+3*T: legs,cur=list(best[1]),best[0]
print('DONE',it,best[0][1],hm(best[0][2]))
