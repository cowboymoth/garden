# lossdiag.py plan.txt [days]: per-leg extra delay vs timetable, i.e. growth of (real start - TT start) between consecutive legs
import sys, os, subprocess, re
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
src=sys.argv[1]
days=(sys.argv[2] if len(sys.argv)>2 else '2026-11-03,2026-11-06,2026-11-10,2026-11-13,2026-11-17,2026-11-20,2026-12-03').split(',')
if src.endswith('.txt'):
    subprocess.run(['python3',S+'/plan.py',src],capture_output=True); src=src[:-4]+'.legs'
def tsec(pl,hm):
    h,m,s=map(int,hm.split(':')); return h*3600+m*60+s+(86400 if pl else 0)
def run(d):
    env=dict(os.environ,NOCOPY='1',PLAN='1',COMPLETE='1',GOMAXPROCS='1')
    if d!='TT': env['GTFS_DIR']=f'{R}/{d}'
    try: out=subprocess.run([S+'/solver','-legs',src],env=env,capture_output=True,text=True,timeout=60).stdout
    except Exception: return d,[]
    rows=[]
    for l in out.splitlines():
        m=re.match(r'(\+1 )?(\d\d:\d\d:\d\d)-(\+1 )?(\d\d:\d\d:\d\d) (ride|walk) (\S*)\s+(.{30}) -> (.{30})\s+\+(\d+)\s+(\d+)',l)
        if m: rows.append((tsec(m.group(1),m.group(2)),tsec(m.group(3),m.group(4)),m.group(5),m.group(6),m.group(7).strip(),m.group(8).strip(),int(m.group(10))))
    return d,rows
with ThreadPoolExecutor(4) as ex: res=dict(ex.map(run,['TT']+days))
# key = station count reached; for TT, time at which count first reaches k
def curve(rows):
    c={}
    for a,b,k,r,f,t,n in rows:
        if n not in c: c[n]=b
    return c
tt=res['TT']; ttc=curve(tt)
print('ride (TT)'.ljust(52)+'TTend  '+' '.join(d[5:] for d in days)+'   avg growth of lag (min)')
prev={d:0 for d in days}
for a,b,k,r,f,t,n in tt:
    if k!='ride': continue
    line=f'{r:2} {f[:22]:22}->{t[:22]:22} {b//3600%24:02d}:{b//60%60:02d} '
    gs=[]
    for d in days:
        c=curve(res[d]); ks=[x for x in c if x>=n]
        if not ks: line+='   -  '; continue
        lag=(c[min(ks)]-b)//60; gs.append(lag-prev[d]); prev[d]=lag; line+=f'{lag:5d} '
    print(line+'  %+.0f'%(sum(gs)/max(1,len(gs))))
