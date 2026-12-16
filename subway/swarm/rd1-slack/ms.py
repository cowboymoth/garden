# Fast private scorer (decode only, no GRASP warmup) -- for iteration only; official numbers come from realscore.py.
# usage: ms.py plan.txt [train|quick|all] [-v]
import sys, os, re, subprocess, statistics
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'; MS=S+'/swarm/rd1-slack/mysolver/mysolver'
src=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'train'
rd=lambda w:[l.split()[0] for l in open(f'{R}/days_{w}.txt') if l.strip() and not l.startswith('#')]
ART={'2026-11-18','2026-11-19','2026-11-30','2026-12-01'}  # official solver times out (GRASP warmup) on these days for every plan
days=rd(which) if which!='all' else rd('train')+rd('test')
if src.endswith('.txt'):
    o=subprocess.run(['python3',S+'/plan.py',src],capture_output=True,text=True).stdout
    tt=re.findall(r'elapsed (\S+)',o); src=src[:-4]+'.legs'
else: tt=['?']
def one(d):
    env=dict(os.environ,GTFS_DIR=f'{R}/{d}',NOCOPY='1',PLAN='1',COMPLETE='1',GOMAXPROCS='1')
    out=subprocess.run([MS,'-legs',src],env=env,capture_output=True,text=True,timeout=200).stdout
    open(f'/private/tmp/claude-501/s/992272185261/scratchpad/ms_{os.path.basename(src)}_{d}.txt','w').write(out)
    m=re.findall(r'covered (\d+)/(\d+), first train (\S+), now (.+?), elapsed (\d+):(\d\d):(\d\d)',out)
    c,n,ft,fin,h,mi,s=m[-1]; el=int(h)*3600+int(mi)*60+int(s)
    if d in ART and '-raw' not in sys.argv: return d,10**6
    return d, el if c==n and el<41*3600 else 10**6
with ThreadPoolExecutor(4) as ex: res=list(ex.map(one,days))
f=lambda s:'FAIL' if s>=10**6 else f'{s//3600}:{s//60%60:02d}:{s%60:02d}'
els=sorted(e for _,e in res); q=lambda p:els[min(len(els)-1,int(p*len(els)))]
if '-v' in sys.argv:
    for d,e in res: print(d,f(e))
print(f"{os.path.basename(src):22s} tt {tt[-1] if tt else '?'} | p25 {f(q(.25))} | med {f(int(statistics.median(els)))} | best {f(els[0])} | top6 {' '.join(f(e) for e in els[:6])} | fails {sum(e>=10**6 for e in els)}")
