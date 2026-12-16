# endsearch.py base.txt KEEP_N pool.txt maxdepth beam : exhaustive-ish beam over end-game legs
import ev,sys,itertools
t0,L=ev.parse(open(sys.argv[1]).read()); keep=int(sys.argv[2])
pool=[tuple(x.strip().strip('[]') for x in ln.split('#')[0].split('|')) for ln in open(sys.argv[3]) if '|' in ln]
maxd=int(sys.argv[4]); B=int(sys.argv[5])
P=L[:keep]
nv,el,miss=ev.evaluate(t0,P); print('prefix',nv,ev.hms(el),'now',ev.hms(ev.NOW-t0),len(miss),'missing')
beam=[([],nv,ev.NOW)]; best=None
for d in range(maxd):
    nxt=[]
    for S,nv0,now0 in beam:
        for l in pool:
            if S and l==S[-1]: continue
            S2=S+[l]
            try: nv,el,miss=ev.evaluate(t0,P+S2)
            except Exception: continue
            if nv<=nv0: continue
            if nv==475:
                if best is None or el<best[0]:
                    best=(el,S2); print('FULL',ev.hms(el),S2,flush=True)
            else: nxt.append((S2,nv,ev.NOW))
    # keep diverse: best by (missing, now)
    nxt.sort(key=lambda x:(ev.NOW and 0, x[2]+240*(475-x[1])))
    beam=nxt[:B]
print('best',best and ev.hms(best[0]))
if best and len(sys.argv)>6: open(sys.argv[6],'w').write(ev.fmt(t0,P+best[1]))
