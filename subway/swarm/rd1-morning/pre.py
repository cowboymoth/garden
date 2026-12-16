# pre.py plan.legs day k : run first k legs on a real day (no completion), print last lines
import sys,json,os,subprocess
S='/Users/arakelian/Desktop/garden/subway'
L=json.load(open(sys.argv[1])); d=sys.argv[2]; k=int(sys.argv[3])
f=f'/private/tmp/claude-501/s/992272185261/scratchpad/pre_{os.getpid()}.legs'
json.dump(dict(L,Legs=L['Legs'][:k]),open(f,'w'))
env=dict(os.environ,GTFS_DIR=f'{S}/realday/{d}',NOCOPY='1',PLAN='1',GOMAXPROCS='1')
out=subprocess.run([S+'/solver','-legs',f],env=env,capture_output=True,text=True).stdout
print(L['Legs'][k-1]); print('\n'.join(l[:115] for l in out.splitlines()[-(int(sys.argv[4]) if len(sys.argv)>4 else 4):]))
