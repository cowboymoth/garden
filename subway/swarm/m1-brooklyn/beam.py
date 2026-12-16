# beam.py base.txt SPLIT_INDEX BEAM W secs out.txt [extra_legs_file]
# keeps base legs[:SPLIT] fixed, beam-searches the rest from a leg library
import ev, pickle, glob, json, sys, time
name,wk,trips=pickle.load(open('/Users/arakelian/Desktop/garden/subway/.svc.pkl','rb'))
src,split,B,W,secs,outp=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]),sys.argv[6]
t0,L=ev.parse(open(src).read())
lib=set()
for f in glob.glob('/Users/arakelian/Desktop/garden/subway/swarm/**/*.legs',recursive=True):
    try:
        for l in json.load(open(f))['Legs']: lib.add((l['Route'],l['From'],l['To']))
    except Exception: pass
if len(sys.argv)>7:
    for ln in open(sys.argv[7]):
        ln=ln.split('#')[0].strip()
        if ln and '|' in ln: lib.add(tuple(x.strip().strip('[]') for x in ln.split('|')))
# canonical coverage: a trip of route with a before b, prefer one departing near midday
idx={}
for tid,v in trips.items():
    r=wk[tid][0]
    idx.setdefault(r,[]).append(v)
cov={}
for (r,a,b) in list(lib):
    best=None
    for v in idx.get(r,[]):
        st=[x[1] for x in v]
        if a in st and b in st and st.index(a)<st.index(b):
            dt=abs(v[st.index(a)][2]-12*3600)
            if best is None or dt<best[0]: best=(dt,set(st[st.index(a):st.index(b)+1]))
    if best: cov[(r,a,b)]=best[1]
lib=[l for l in lib if l in cov]
print('lib',len(lib),flush=True)
P=L[:split]
def ev_seq(S):
    nv,el,miss=ev.evaluate(t0,P+S)
    return nv,el,set(miss),ev.NOW
nv,el,miss,now=ev_seq([])
beam=[(now+W*len(miss),[],miss,now)]
bestfull=None; T=time.time(); depth=0
while beam and time.time()-T<secs:
    depth+=1; cand={}
    for sc,S,miss,now in beam:
        opts=sorted(lib,key=lambda l:-len(cov[l]&miss))
        opts=[l for l in opts if len(cov[l]&miss)>=(2 if len(miss)>6 else 1)][:45]
        for l in opts:
            S2=S+[l]; nv,el,m2,n2=ev_seq(S2)
            if len(m2)>=len(miss): continue
            if not m2:
                if bestfull is None or el<bestfull[0]:
                    bestfull=(el,S2); print(f'FULL {ev.hms(el)} depth{depth} {time.time()-T:.0f}s',flush=True)
                    open(outp,'w').write(ev.fmt(t0,P+S2))
                continue
            key=(frozenset(m2),l[2])
            s2=n2+W*len(m2)
            if key not in cand or cand[key][0]>s2: cand[key]=(s2,S2,m2,n2)
    beam=sorted(cand.values(),key=lambda x:x[0])[:B]
    if beam: print('depth',depth,'best partial',ev.hms(beam[0][3]-t0),len(beam[0][2]),'missing',f'{time.time()-T:.0f}s',flush=True)
print('done',bestfull and ev.hms(bestfull[0]))
