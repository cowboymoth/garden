# show.py plan.txt : decode via batch solver, write .json, print legs summary (compact)
import ev,sys,subprocess
t0,L=ev.parse(open(sys.argv[1]).read())
out=sys.argv[1].rsplit('.',1)[0]+'.json'
nv,el,miss=ev.evaluate(t0,L,out)
print(nv,ev.hms(el),miss)
if len(sys.argv)>2: subprocess.run(['python3','/Users/arakelian/Desktop/garden/subway/swarm/m1-brooklyn/an2.py',out]+sys.argv[2:])
