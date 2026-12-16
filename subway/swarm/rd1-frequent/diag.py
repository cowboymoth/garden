# diag.py: per-ride waits on timetable vs real quick days. Usage: python3 diag.py plan.txt [days-file-tag]
import sys, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
src=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'quick'
if src.endswith('.txt'):
    subprocess.run(['python3',S+'/plan.py',src],capture_output=True); src=src[:-4]+'.legs'
days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')]
def tsec(s):
    p=0
    if s.startswith('+1 '): p=86400; s=s[3:]
    h,m,x=map(int,s.split(':')); return p+h*3600+m*60+x
pat=re.compile(r'^(\+1 )?(\d\d:\d\d:\d\d)-(\+1 )?(\d\d:\d\d:\d\d) (ride|walk) +(\S*) +(.{30}) -> (.{30}) \+(\d+) +(\d+)')
def run(d):
    env=dict(os.environ,NOCOPY='1',PLAN='1',COMPLETE='1',GOMAXPROCS='1')
    if d: env['GTFS_DIR']=f'{R}/{d}'
    try: out=subprocess.run([S+'/solver','-legs',src],env=env,capture_output=True,text=True,timeout=40).stdout
    except subprocess.TimeoutExpired as e: out=(e.stdout or b'').decode() if isinstance(e.stdout,bytes) else (e.stdout or '')
    rows=[]
    for l in out.splitlines():
        m=pat.match(l)
        if m:
            a=tsec((m[1] or '')+m[2]); b=tsec((m[3] or '')+m[4])
            rows.append((a,b,m[5],m[6],m[7].strip(),m[8].strip(),int(m[9]),int(m[10])))
    fin=re.findall(r'elapsed (\S+)',out); miss=re.findall(r'MISSING:(.*)',out)
    return d,rows,(fin[-1] if fin else 'FAIL'),(miss[-1] if miss else '')
with ThreadPoolExecutor(6) as ex: res=list(ex.map(run,[None]+days))
f=lambda s:f'{s//3600:02d}:{s//60%60:02d}'
# print ride waits table keyed by ride sequence (rides only)
base=res[0][1]
def rides(rows):
    out=[];prev=None
    for r in rows:
        if r[2]=='ride': out.append((r, r[0]-(prev if prev else r[0])))
        prev=r[1]
    return out
tab=[rides(r[1]) for r in res]
print('elapsed:', ' '.join(f'{(d or "TT")[5:]}={e}' for d,_,e,_ in res))
for i,(r,w) in enumerate(tab[0]):
    key=(r[3],r[4],r[5]); cells=[]
    for t in tab[1:]:
        hit=[(x,ww) for x,ww in t if (x[3],x[4],x[5])==key]
        cells.append(f'{f(hit[0][0][0])}/{hit[0][1]//60:3d}' if hit else '   --    ')
    print(f'{r[3]:2s} {r[4][:16]:16s}>{r[5][:16]:16s} TT {f(r[0])}/{w//60:3d} | '+' '.join(cells))
