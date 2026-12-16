# fs.py plan.txt [quick|train|test] : fast real-day score (my no-GRASP solver copy). Confirm with realscore.py.
import sys, os, re, subprocess, statistics
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'; F=S+'/swarm/rd1-midday/fsolver'
src=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'quick'
days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')]
if src.endswith('.txt'):
    o=subprocess.run(['python3',S+'/plan.py',src],capture_output=True,text=True).stdout
    tt=re.findall(r'elapsed (\S+)',o); src=src[:-4]+'.legs'
def one(d):
    env=dict(os.environ,GTFS_DIR=f'{R}/{d}',NOCOPY='1',PLAN='1',COMPLETE='1',GOMAXPROCS='1')
    try: out=subprocess.run([F,'-legs',src],env=env,capture_output=True,text=True,timeout=60).stdout
    except subprocess.TimeoutExpired: return d,None
    m=re.findall(r'covered (\d+)/(\d+), first train (\S+), now (.+?), elapsed (\d+):(\d\d):(\d\d)',out)
    if not m: return d,None
    c,n,ft,fin,h,mi,s=m[-1]
    return d,(int(h)*3600+int(mi)*60+int(s) if c==n else 10**6)
with ThreadPoolExecutor(8) as ex: res=list(ex.map(one,days))
f=lambda s:'FAIL' if s is None or s>=10**6 else f'{s//3600}:{s//60%60:02d}:{s%60:02d}'
els=sorted([r if r else 10**6 for d,r in res])
q=lambda p: els[min(len(els)-1,int(p*len(els)))]
print(' '.join(f'{d[5:]}={f(r)}' for d,r in res))
k=max(3,len(els)*2//5); soft=int(sum(els[1:k+1])/k) if els[k]<10**6 else 10**6
print(f'P25 {f(q(.25))}  SOFT {f(soft)}  MED {f(int(statistics.median(els)))}  best {f(els[0])}  under {sum(e<76482 for e in els)}/{len(els)}  {src}')
