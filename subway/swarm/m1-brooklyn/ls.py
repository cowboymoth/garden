# ls.py: single-thread hill climb over a plan's leg list using the fast batch decoder.
import ev, pickle, random, sys, time, glob, json
name,wk,trips=pickle.load(open('/Users/arakelian/Desktop/garden/subway/.svc.pkl','rb'))
# route -> list of distinct stop sequences (by stations)
seqs={}
for tid,v in trips.items():
    r=wk[tid][0]; s=tuple(x[1] for x in v)
    seqs.setdefault(r,set()).add(s)
seqs={r:sorted(v,key=len,reverse=True)[:12] for r,v in seqs.items()}
def alts(r,a,b):
    out=set()
    for s in seqs.get(r,[]):
        if a in s and b in s and s.index(a)<s.index(b):
            i,j=s.index(a),s.index(b)
            for k in range(j+1,len(s)): out.add((r,a,s[k]))
            for k in range(i+1,j): out.add((r,a,s[k]))
            for k in range(0,i): out.add((r,s[k],b))
            for k in range(i+1,j): out.add((r,s[k],b))
    out.discard((r,a,b)); return list(out)
lib=set()
for f in glob.glob('/Users/arakelian/Desktop/garden/subway/swarm/**/*.legs',recursive=True):
    try:
        for l in json.load(open(f))['Legs']: lib.add((l['Route'],l['From'],l['To']))
    except Exception: pass
for ln in open('/Users/arakelian/Desktop/garden/subway/swarm/m1-brooklyn/bk_legs.txt'):
    if '|' in ln: lib.add(tuple(x.strip() for x in ln.split('|')))
lib=list(lib)
src=sys.argv[1]; secs=float(sys.argv[2]); outp=sys.argv[3]; seed=int(sys.argv[4]) if len(sys.argv)>4 else 1
random.seed(seed)
t0,L=ev.parse(open(src).read())
best=ev.score(t0,L); print('start',ev.hms(best[2]),best[1],flush=True)
T=time.time(); n=0
while time.time()-T<secs:
    n+=1; M=list(L); tt=t0; mv=random.random()
    if mv<0.15 and len(M)>2:
        del M[random.randrange(len(M))]
    elif mv<0.35:
        i=random.randrange(len(M)); x=M.pop(i); j=random.randrange(len(M)+1); M.insert(j,x)
    elif mv<0.45:
        i=random.randrange(len(M)-1); M[i],M[i+1]=M[i+1],M[i]
    elif mv<0.75:
        i=random.randrange(len(M)); a=alts(*M[i])
        if not a: continue
        M[i]=random.choice(a)
    elif mv<0.85:
        k=random.choice([1,1,2])
        for _ in range(k):
            i=random.randrange(len(M)+1); M.insert(i,random.choice(lib))
        for _ in range(random.choice([0,1,1,2])):
            if len(M)>2: del M[random.randrange(len(M))]
    elif mv<0.92:
        tt=t0+random.choice([-1,1])*60*random.randint(1,15)
    else:
        i=random.randrange(len(M)); r,a,b=M[i]; a2=alts(r,b,a)
        M[i]=(r,b,a)
    try: s=ev.score(tt,M)
    except Exception as e: continue
    if s[0]<=best[0]:
        if s[0]<best[0]: print(f'{time.time()-T:6.0f}s it{n} {ev.hms(s[2])} nv{s[1]}',flush=True)
        best,L,t0=s,M,tt
        open(outp,'w').write(ev.fmt(t0,L))
print('end',ev.hms(best[2]),best[1],'iters',n)
