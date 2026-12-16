# diag.py plan.txt [days...]: per-ride start times on timetable + real days, side by side
import sys, os, subprocess, re
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
src=sys.argv[1]
days=sys.argv[2:] or [l.split()[0] for l in open(R+'/days_quick.txt') if l.strip() and not l.startswith('#')]
if src.endswith('.txt'):
    subprocess.run(['python3',S+'/plan.py',src],capture_output=True); src=src[:-4]+'.legs'
def run(d):
    env=dict(os.environ,NOCOPY='1',PLAN='1',COMPLETE='1',GOMAXPROCS='1')
    if d!='TT': env['GTFS_DIR']=f'{R}/{d}'
    try: out=subprocess.run([S+'/solver','-legs',src],env=env,capture_output=True,text=True,timeout=40).stdout
    except Exception: return d,{},'TIMEOUT'
    rows={}
    for l in out.splitlines():
        m=re.match(r'(\+1 )?(\d\d:\d\d):\d\d-(\+1 )?(\d\d:\d\d):\d\d ride (\S+)\s+(.{30}) -> (.{30})\s+\+(\d+)\s+(\d+)',l)
        if m:
            k=(m.group(5),m.group(6).strip()[:14],m.group(7).strip()[:14])
            if k not in rows: rows[k]=(('+' if m.group(1) else '')+m.group(2), int(m.group(9)))
    fin=re.findall(r'elapsed (\S+)',out)
    return d,rows,(fin[-1] if fin else 'FAIL')
with ThreadPoolExecutor(6) as ex: res=list(ex.map(run,['TT']+days))
keys=list(res[0][1].keys())
print('%-36s'%'leg'+''.join('%7s'%d[-5:] for d,_,_ in res))
for k in keys:
    print('%-36s'%(' '.join(k)[:36])+''.join('%7s'%(r.get(k,('-',0))[0][-6:]) for _,r,_ in res))
print('%-36s'%'ELAPSED'+''.join('%7s'%f[:5] for _,_,f in res))
