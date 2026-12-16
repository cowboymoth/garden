# miss.py plan.txt [quick|train] : stations still MISSING after the planned legs (no sweep), counted over days
import sys, os, re, subprocess, collections
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'; F=S+'/swarm/rd1-midday/fsolver'
src=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'quick'
days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')]
subprocess.run(['python3',S+'/plan.py',src],capture_output=True); legs=src[:-4]+'.legs'
def run(d):
    env=dict(os.environ,NOCOPY='1',PLAN='1',GOMAXPROCS='1')
    if d!='TT': env['GTFS_DIR']=f'{R}/{d}'
    out=subprocess.run([F,'-legs',legs],env=env,capture_output=True,text=True,timeout=60).stdout
    m=re.findall(r'MISSING:(.*)',out); fin=re.findall(r'now (.+?), elapsed',out)
    return d,(m[-1].strip() if m else '?', fin[-1] if fin else '?')
with ThreadPoolExecutor(8) as ex: res=dict(ex.map(run,['TT']+days))
c=collections.Counter()
for d in ['TT']+days:
    ms,fin=res[d]; print(d[5:] if d!='TT' else 'TT   ', 'end', fin, '|', ms[:300])
    if d!='TT': c.update(re.findall(r'\[(\w+)\]',ms))
print(c.most_common(40))
