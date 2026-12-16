# worst.py plan.txt [quick|train] : per day, the legs with the biggest lag growth vs timetable + sweep length
import sys, os, re, subprocess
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
    rows=[]
    for l in out.splitlines():
        m=pat.match(l)
        if not m: continue
        g=m.groups()
        t0=int(g[1])*3600+int(g[2])*60+int(g[3])+(86400 if g[0] else 0)
        t1=int(g[5])*3600+int(g[6])*60+int(g[7])+(86400 if g[4] else 0)
        if g[8]=='ride': rows.append(((g[9],g[10].strip()[:16],g[11].strip()[:16]),t0,t1))
    el=re.findall(r'elapsed (\S+)',out)
    return d,(rows,el[-1] if el else 'FAIL')
with ThreadPoolExecutor(8) as ex: res=dict(ex.map(run,['TT']+days))
T={k:t0 for k,t0,t1 in res['TT'][0]}; Tend=max(t1 for k,t0,t1 in res['TT'][0])
for d in days:
    rows,el=res[d]; prev=0; gr=[]; lastplanned=None
    for k,t0,t1 in rows:
        if k in T:
            lag=(t0-T[k])//60; gr.append((lag-prev,' '.join(k)[:30]+' @%02d:%02d'%(t0//3600%24,t0//60%60))); prev=lag; lastplanned=t1
    end=rows[-1][2] if rows else 0
    gr.sort(reverse=True)
    print(d[5:],el,'| sweep %dmin |'%((end-lastplanned)//60 if lastplanned else -1),' ; '.join('%+d %s'%g for g in gr[:4]))
