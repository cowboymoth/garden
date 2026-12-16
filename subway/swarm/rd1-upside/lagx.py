# lagx.py plan.txt [quick|train|DAY,DAY]: per timetable ride, real lateness at its end (matched by destination), and incremental lag.
import sys, os, re, subprocess, statistics
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'; ME=S+'/swarm/rd1-upside/out'
src=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'quick'
days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')] if which in('quick','train','test') else which.split(',')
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
    open(f'{ME}/{os.path.basename(src)[:-4]}.{d}.out','w').write(out)
    el=re.findall(r'covered (\d+)/(\d+).*elapsed (\S+)',out)
    return d,parse(out),(el[-1] if el else None)
with ThreadPoolExecutor(6) as ex: res=list(ex.map(one,days))
fmt=lambda s:'%s%02d:%02d'%('+' if s>=86400 else ' ',(s//3600)%24,s//60%60)
TR=[r for r in T if r[2]=='ride']
# match each tt ride to real rows: sequentially, by destination name
M={}
for d,rows,el in res:
    j=0; lags=[]
    for r in TR:
        k=j
        while k<len(rows) and not (rows[k][2]=='ride' and rows[k][5]==r[5]): k+=1
        if k<len(rows): lags.append((rows[k][1]-r[1])//60); j=k+1
        else: lags.append(None)
    M[d]=lags
print('%-5s %-6s %-3s %-22s %-22s %5s %5s | lag per day'%('cnt','tt','rt','from','to','med','dmed'))
print(' '*70+' '.join(d[5:] for d in days))
prevmed=0
for i,r in enumerate(TR):
    ls=[M[d][i] for d in days]
    ok=[x for x in ls if x is not None]
    inc=[]
    for d in days:
        a=M[d][i]; b=M[d][i-1] if i else 0
        if a is not None and b is not None: inc.append(a-b)
    med=statistics.median(ok) if ok else None; dm=statistics.median(inc) if inc else None
    print('%-5d %s %-3s %-22s %-22s %5s %5s | %s'%(r[7],fmt(r[1]),r[3],r[4][:22],r[5][:22],med,dm,' '.join('%5s'%('-' if x is None else x) for x in ls)))
for d,rows,el in res: print(d, el)
