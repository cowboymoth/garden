# pair.py plan.txt "legA" "legB" : insert two legs at all position pairs
import ev,sys
t0,L=ev.parse(open(sys.argv[1]).read())
A=[tuple(x.strip() for x in l.split('|')) for l in sys.argv[2].split(';')]
B=[tuple(x.strip() for x in l.split('|')) for l in sys.argv[3].split(';')]
res=[]
for a in A:
  for b in B:
    for i in range(len(L)+1):
        M=L[:i]+[a]+L[i:]
        for j in range(len(M)+1):
            N=M[:j]+[b]+M[j:]
            s=ev.score(t0,N)
            if s[1]==475: res.append((s[2],i,j,a,b))
res.sort()
for r in res[:8]: print(ev.hms(r[0]),r[1:])
if res and len(sys.argv)>4:
    _,i,j,a,b=res[0]; M=L[:i]+[a]+L[i:]; N=M[:j]+[b]+M[j:]; open(sys.argv[4],'w').write(ev.fmt(t0,N))
