import csv,sys
S='/Users/arakelian/Desktop/garden/subway'
base={r['day']:r['champ'] for r in csv.DictReader(open(S+'/swarm/matrix.csv'))}
f=lambda s:'FAIL' if s>=10**6 else f"{s//3600}:{s%3600//60:02d}:{s%60:02d}"; BIG=10**6
D=[]
for l in open(sys.argv[1]):
    p=l.split(); d=p[0]; v=int(p[1]) if p[1].isdigit() else BIG; b=int(base[d]) if base.get(d) else BIG; D.append((d,b,v))
q=lambda xs,p:sorted(xs)[int(len(xs)*p)]
for name,i in (('champion',1),(sys.argv[2],2)):
    xs=[x[i] for x in D]; print(f"{name:18} 1-in-4 {f(q(xs,.25))} median {f(q(xs,.5))} done {sum(x<BIG for x in xs)}/{len(xs)} under-Mo {sum(x<76482 for x in xs)} {[x[0][5:]+' '+f(x[i]) for x in D if x[i]<76482]}")
print('better',sum(v<b-60 for d,b,v in D),'worse',sum(v>b+60 for d,b,v in D),'same',sum(abs(v-b)<=60 for d,b,v in D))
print('gains:',[(d[5:],f(b),f(v)) for d,b,v in sorted(D,key=lambda x:x[2]-x[1])[:8] if v<b-60])
print('losses:',[(d[5:],f(b),f(v)) for d,b,v in sorted(D,key=lambda x:x[2]-x[1])[-8:] if v>b+60])
