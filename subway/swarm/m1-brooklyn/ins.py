# ins.py base.txt "del1;del2" "blockleg1;blockleg2" : delete legs (by 'R|A|B' w/ ids) then try inserting block at every position
import ev,sys
t0,L=ev.parse(open(sys.argv[1]).read())
dels=[tuple(x.strip() for x in d.split('|')) for d in sys.argv[2].split(';') if d.strip()]
for d in dels:
    L.remove(d)
blk=[tuple(x.strip() for x in d.split('|')) for d in sys.argv[3].split(';') if d.strip()]
base=ev.score(t0,L)
print('after delete',ev.hms(base[2]),base[1])
res=[]
for i in range(len(L)+1):
    M=L[:i]+blk+L[i:]
    s=ev.score(t0,M); res.append((s[0],i,s))
res.sort()
for sc,i,s in res[:5]: print(i,ev.hms(s[2]),s[1],s[3][:6])
if len(sys.argv)>4:
    i=res[0][1]; open(sys.argv[4],'w').write(ev.fmt(t0,L[:i]+blk+L[i:]))
