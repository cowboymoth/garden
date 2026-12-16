# legstat.py plan.txt [quick|train] : per ride (route,from,to): TT start/wait/ride vs real-day median wait/ride (+ per-day waits)
import sys, os, re, subprocess, statistics
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'; F=S+'/swarm/rd1-midday/fsolver'
src=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'quick'
days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')]
subprocess.run(['python3',S+'/plan.py',src],capture_output=True); legs=src[:-4]+'.legs'
pat=re.compile(r'^(\+1 )?(\d\d):(\d\d):(\d\d)-(\+1 )?(\d\d):(\d\d):(\d\d) (\w+)\s+(\S*)\s+(.{30}) -> (.{30}) \+(\d+)')
def run(d):
    env=dict(os.environ,NOCOPY='1',PLAN='1',COMPLETE='1',GOMAXPROCS='1')
    if d!='TT': env['GTFS_DIR']=f'{R}/{d}'
    out=subprocess.run([F,'-legs',legs],env=env,capture_output=True,text=True,timeout=60).stdout
    rows={}; prev=None
    for l in out.splitlines():
        m=pat.match(l)
        if not m: continue
        g=m.groups()
        t0=int(g[1])*3600+int(g[2])*60+int(g[3])+(86400 if g[0] else 0)
        t1=int(g[5])*3600+int(g[6])*60+int(g[7])+(86400 if g[4] else 0)
        if g[8]=='ride':
            k=(g[9],g[10].strip()[:16],g[11].strip()[:16])
            if k not in rows: rows[k]=(t0,(t0-prev) if prev else 0,t1-t0,int(g[12]))
        prev=t1
    return d,rows
with ThreadPoolExecutor(8) as ex: res=dict(ex.map(run,['TT']+days))
T=res.pop('TT')
fm=lambda s:'%02d:%02d'%(s//3600%24,s//60%60)
print('%-38s %5s %4s %4s | %5s %5s | waits per day'%('leg','TTst','TTw','TTr','medW','medR'))
allk=list(T.keys())
for k in allk:
    t=T[k]; ws=[res[d][k][1]//60 if k in res[d] else None for d in days]; rs=[res[d][k][2]//60 for d in days if k in res[d]]
    okw=[w for w in ws if w is not None]
    print('%-38s %5s %4d %4d | %5s %5s | %s'%(' '.join(k)[:38],fm(t[0]),t[1]//60,t[2]//60,statistics.median(okw) if okw else '-',statistics.median(rs) if rs else '-',' '.join('%3s'%('-' if w is None else w) for w in ws)))
