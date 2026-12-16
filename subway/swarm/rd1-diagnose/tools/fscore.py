# fast diagnostic scorer: same replay as realscore.py but uses a private solver build that
# skips the (plan-irrelevant) GRASP warm-up phase, so it is ~10x faster and never times out
# spuriously. Saves each day's full timeline to OUTDIR. NOT the official score; confirm with realscore.py.
import sys, os, re, subprocess, statistics
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
FS='/Users/arakelian/Desktop/garden/subway/swarm/rd1-diagnose/tools/fsolver'
src=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'train'; outdir=sys.argv[3] if len(sys.argv)>3 else None
days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')]
if src.endswith('.txt'):
    subprocess.run(['python3',S+'/plan.py',src],capture_output=True,text=True); src=src[:-4]+'.legs'
if outdir: os.makedirs(outdir,exist_ok=True)
def one(d):
    env=dict(os.environ,GTFS_DIR=f'{R}/{d}',NOCOPY='1',PLAN='1',COMPLETE='1',GOMAXPROCS='1')
    out=subprocess.run([FS,'-legs',src],env=env,capture_output=True,text=True,timeout=120).stdout
    if outdir: open(f'{outdir}/{d}.out','w').write(out)
    m=re.findall(r'covered (\d+)/(\d+), first train (\S+), now (.+?), elapsed (\d+):(\d\d):(\d\d)',out)
    c,n,ft,fin,h,mi,s=m[-1]
    return d,(int(h)*3600+int(mi)*60+int(s)) if c==n else 10**6, out
with ThreadPoolExecutor(4) as ex: res=list(ex.map(one,days))
f=lambda s:'FAIL' if s>=10**6 else f'{s//3600}:{s//60%60:02d}:{s%60:02d}'
els=[]
for d,e,out in res:
    els.append(e)
    # count legs executed before the sweep: find first line where plan diverges is hard; print n lines
    print(d,f(e))
els.sort(); q=lambda p:els[min(len(els)-1,int(p*len(els)))]
print(f"FAST p25 {f(q(.25))} median {f(int(statistics.median(els)))} best {f(els[0])} under-record {sum(e<76482 for e in els)}/{len(els)} fails {sum(e>=10**6 for e in els)}")
