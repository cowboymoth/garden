# lag.py plan.txt [quick|train] : per timetable leg, median lateness of real days (when real run reaches same station count)
import sys, os, re, subprocess, statistics
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
src=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'quick'
days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')]
tt=subprocess.run(['python3',S+'/plan.py',src],capture_output=True,text=True).stdout
legs=src[:-4]+'.legs'
pat=re.compile(r'^(\+1 )?(\d\d):(\d\d):(\d\d)-(\+1 )?(\d\d):(\d\d):(\d\d) (\w+)\s+(\S*)\s+(.{30}) -> (.{30}) \+(\d+)\s+(\d+)')
def parse(out):
    rows=[]
    for l in out.splitlines():
        m=pat.match(l)
        if not m: continue
        g=m.groups()
        t0=int(g[1])*3600+int(g[2])*60+int(g[3])+(86400 if g[0] else 0)
        t1=int(g[5])*3600+int(g[6])*60+int(g[7])+(86400 if g[4] else 0)
        rows.append((t0,t1,g[8],g[9],g[10].strip(),g[11].strip(),int(g[12]),int(g[13])))
    return rows
T=parse(tt)
def one(d):
    env=dict(os.environ,GTFS_DIR=f'{R}/{d}',NOCOPY='1',PLAN='1',COMPLETE='1',GOMAXPROCS='1')
    try: out=subprocess.run([S+'/solver','-legs',legs],env=env,capture_output=True,text=True,timeout=40).stdout
    except subprocess.TimeoutExpired: out=''
    m=re.findall(r'covered \d+/(\d+)',out)
    return d,(parse(out),475-int(m[-1]) if m else 3)
with ThreadPoolExecutor(6) as ex: res=list(ex.map(one,days))
def reach(rows,c):
    for r in rows:
        if r[7]>=c: return r[1]
    return None
fmt=lambda s:'%s%02d:%02d'%('+' if s>=86400 else ' ',(s//3600)%24,s//60%60)
print('%-5s %-6s %-4s %-28s %-28s %8s  lag per day (min)'%('cnt','tt','rt','from','to','medlag'))
prev=None
for r in T:
    if r[2]!='ride' or r[6]==0: continue
    c=r[7]
    lags=[]
    for d,(rows,off) in res:
        t=reach(rows,c-off if c>15 else c); lags.append(None if t is None else (t-r[1])//60)
    ok=[x for x in lags if x is not None]
    med=statistics.median(ok) if ok else None
    print('%-5d %s %-4s %-28s %-28s %8s  %s'%(c,fmt(r[1]),r[3],r[4][:28],r[5][:28],med,' '.join('%4s'%('-' if x is None else x) for x in lags)))
for d,(rows,off) in res:
    print(d, fmt(rows[-1][1]) if rows else 'NONE', rows[-1][7] if rows else '')
