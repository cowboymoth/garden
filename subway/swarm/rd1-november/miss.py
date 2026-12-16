# miss.py plan.legs [quick|train]: which stations the legs miss (before the end sweep), per day + frequency
import sys, os, re, subprocess, collections
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
legs=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'quick'
days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')]
def one(d):
    env=dict(os.environ,GTFS_DIR=f'{R}/{d}',NOCOPY='1',PLAN='1',GOMAXPROCS='1')
    try: out=subprocess.run([S+'/solver','-legs',legs],env=env,capture_output=True,text=True,timeout=60).stdout
    except subprocess.TimeoutExpired: out=''
    m=re.search(r'covered (\d+)/(\d+), first train (\S+), now (.+?), elapsed (\S+)\nMISSING:(.*)',out)
    return d,m
C=collections.Counter()
with ThreadPoolExecutor(8) as ex:
    for d,m in ex.map(one,days):
        if not m: print(d,'FAIL'); continue
        miss=re.findall(r' ([^\[]+?)\[(\w+)\]',m.group(6))
        for nm,i in miss: C[nm+'['+i+']']+=1
        print(d,m.group(1)+'/'+m.group(2),'end',m.group(4),'el',m.group(5),'|',', '.join(nm+'['+i+']' for nm,i in miss))
print(C.most_common(40))
