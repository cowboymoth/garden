# tryins.py plan.txt "blk1 ; blk2 ..." where each blk = legs separated by ','  ; optional "del:" legs to delete
import ev,sys
t0,L=ev.parse(open(sys.argv[1]).read())
dels=[]; blks=[]
for b in sys.argv[2].split(';'):
    b=b.strip()
    if b.startswith('del:'):
        dels+= [tuple(x.strip() for x in l.split('|')) for l in b[4:].split(',')]
    elif b: blks.append([tuple(x.strip() for x in l.split('|')) for l in b.split(',')])
for d in dels: L.remove(d)
print('base',ev.hms(ev.score(t0,L)[2]))
res=[]
for blk in blks:
    for p in range(len(L)+1):
        s=ev.score(t0,L[:p]+blk+L[p:]); res.append((s[0],p,blk))
res.sort()
for r in res[:6]: print(ev.hms(r[0]) if r[0]<10**5 else 'X',r[1],r[2])
if len(sys.argv)>3 and res[0][0]<10**5:
    _,p,blk=res[0]; open(sys.argv[3],'w').write(ev.fmt(t0,L[:p]+blk+L[p:]))
