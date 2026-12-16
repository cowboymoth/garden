# Run a plan on several real days; print, per plan step (station+route), the wait before each ride
# on every day, so we can see which connections blow up. Usage: diag.py plan.txt [quick|train]
import sys, os, re, subprocess, collections
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
src=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'quick'
days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')] if which in ('quick','train','test') else which.split(',')
subprocess.run(['python3',S+'/plan.py',src],capture_output=True); legs=src[:-4]+'.legs'
tt=subprocess.run(['python3',S+'/plan.py',src],capture_output=True,text=True).stdout
def parse(out):
    rows=[]
    for l in out.splitlines():
        m=re.match(r'(\+1 )?(\d\d):(\d\d):(\d\d)-(\+1 )?(\d\d):(\d\d):(\d\d) (ride|walk)\s+(\S*)\s+(.{30}) -> (.{30}) \+(\d+)',l)
        if m:
            t0=int(m[2])*3600+int(m[3])*60+int(m[4])+(86400 if m[1] else 0)
            t1=int(m[6])*3600+int(m[7])*60+int(m[8])+(86400 if m[5] else 0)
            rows.append((t0,t1,m[9],m[10],m[11].strip(),m[12].strip(),int(m[13])))
    return rows
def one(d):
    env=dict(os.environ,GTFS_DIR=f'{R}/{d}',NOCOPY='1',PLAN='1',COMPLETE='1',GOMAXPROCS='1')
    try: out=subprocess.run([S+'/swarm/rd1-slack/mysolver/mysolver','-legs',legs],env=env,capture_output=True,text=True,timeout=40).stdout
    except subprocess.TimeoutExpired as e: out=(e.stdout or b'').decode() if isinstance(e.stdout,bytes) else (e.stdout or '')
    open(f'/private/tmp/claude-501/s/992272185261/scratchpad/diag_{d}.txt','w').write(out)
    return d,parse(out)
with ThreadPoolExecutor(8) as ex: res=list(ex.map(one,days))
f=lambda s:f'{s//3600:02d}:{s//60%60:02d}'
sched=parse(tt)
print('SCHED key rides: (start, route, from)')
# for each scheduled ride, find on each day the first ride with same route-ish and same from station; print delay
print(f"{'sched':6s} {'rt':3s} {'from':24s} "+' '.join(d[5:] for d,_ in res))
for r in sched:
    if r[2]!='ride': continue
    cells=[]
    for d,rows in res:
        c='  -  '
        for x in rows:
            if x[2]=='ride' and x[4]==r[4] and x[0]>=r[0]-3600:
                prev=max([y[1] for y in rows if y[1]<=x[0]] or [x[0]])
                c=f"{(x[0]-r[0])//60:+4d}w{(x[0]-prev)//60:<3d}"[:9]; break
        cells.append(f'{c:9s}')
    print(f"{f(r[0])} {r[3]:3s} {r[4][:24]:24s} "+' '.join(cells))
