# lagg.py plan.txt [quick|train] : per planned ride, median LAG GROWTH (min) vs timetable across days, plus total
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
    rows={}
    for l in out.splitlines():
        m=pat.match(l)
        if not m: continue
        g=m.groups()
        t0=int(g[1])*3600+int(g[2])*60+int(g[3])+(86400 if g[0] else 0)
        if g[8]=='ride':
            k=(g[9],g[10].strip()[:16],g[11].strip()[:16])
            if k not in rows: rows[k]=t0
    el=re.findall(r'elapsed (\d+):(\d\d)',out)
    return d,(rows,int(el[-1][0])*60+int(el[-1][1]) if el else 9999)
with ThreadPoolExecutor(8) as ex: res=dict(ex.map(run,['TT']+days))
T,ttel=res.pop('TT')
good=sorted(days,key=lambda d:res[d][1])[:max(4,len(days)*2//5)]   # the better days only
fm=lambda s:'%02d:%02d'%(s//3600%24,s//60%60)
prev={d:0 for d in good}; tot=0
print('good days:',' '.join(d[5:] for d in good))
for k,t in T.items():
    gr=[];
    for d in good:
        if k in res[d][0]:
            lag=(res[d][0][k]-t)//60; gr.append(lag-prev[d]); prev[d]=lag
    if gr:
        m=statistics.median(gr); tot+=m
        print('%-40s %s  growth med %5.1f  cum %6.1f | %s'%(' '.join(k)[:40],fm(t),m,tot,' '.join('%4d'%x for x in gr)))
