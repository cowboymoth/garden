# var.py base.txt i j "legs;legs" [show_from] : replace L[i:j] with given legs, evaluate
import ev,sys,subprocess
t0,L=ev.parse(open(sys.argv[1]).read()); i,j=int(sys.argv[2]),int(sys.argv[3])
new=[tuple(x.strip() for x in l.split('|')) for l in sys.argv[4].split(';') if l.strip()]
M=L[:i]+new+L[j:]
nv,el,miss=ev.evaluate(t0,M,'/Users/arakelian/Desktop/garden/subway/swarm/m1-brooklyn/var_out.json')
print(nv,ev.hms(el) if el>0 else el,miss)
open('/Users/arakelian/Desktop/garden/subway/swarm/m1-brooklyn/var_out.txt','w').write(ev.fmt(t0,M))
if len(sys.argv)>5: subprocess.run(['python3','/Users/arakelian/Desktop/garden/subway/swarm/m1-brooklyn/an2.py','/Users/arakelian/Desktop/garden/subway/swarm/m1-brooklyn/var_out.json',sys.argv[5]])
