# diag.py plan.txt [quick|train] : per-ride slip table, real-day board time minus timetable board time (minutes)
import sys, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
plan=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'quick'
tt=subprocess.run(['python3',S+'/plan.py',plan],capture_output=True,text=True).stdout
legs=plan[:-4]+'.legs'
days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')]
od=plan[:-4]+'_out'; os.makedirs(od,exist_ok=True)
def one(d):
    env=dict(os.environ,GTFS_DIR=f'{R}/{d}',NOCOPY='1',PLAN='1',COMPLETE='1',GOMAXPROCS='1')
    try: out=subprocess.run([S+'/solver','-legs',legs],env=env,capture_output=True,text=True,timeout=40).stdout
    except subprocess.TimeoutExpired: out='TIMEOUT'
    open(f'{od}/{d}.out','w').write(out); return out
with ThreadPoolExecutor(8) as ex: outs=list(ex.map(one,days))
pat=re.compile(r'^(\+1 )?(\d\d):(\d\d):(\d\d)-(\+1 )?(\d\d):(\d\d):(\d\d) (ride \S+|walk)\s+(.+?)\s+-> (.+?)\s+\+(\d+)\s+(\d+)')
def parse(o):
    r=[]
    for l in o.splitlines():
        m=pat.match(l)
        if m:
            t=(24*3600 if m.group(1) else 0)+int(m.group(2))*3600+int(m.group(3))*60+int(m.group(4))
            r.append((t,m.group(9).split()[0] if m.group(9)!='walk' else 'walk',m.group(10).strip(),m.group(11).strip(),int(m.group(12)),int(m.group(13))))
    return r
T=[x for x in parse(tt) if x[1]!='walk']
D=[parse(o) for o in outs]
print('%-46s %8s '%('timetable ride','tt')+' '.join(d[5:] for d in days))
ptr=[0]*len(days)
for t,k,a,b,n,c in T:
    row=[]
    for i,dd in enumerate(D):
        j=ptr[i]; f=None
        while j<len(dd):
            if dd[j][2]==a and dd[j][3]==b: f=dd[j]; ptr[i]=j+1; break
            j+=1
        row.append('%5d'%((f[0]-t)//60) if f else '    -')
    print('%-46s %8s '%((k+' '+a[:18]+'>'+b[:18])[:46],'%02d:%02d'%(t//3600,t//60%60))+' '.join(row))
for d,o in zip(days,outs):
    m=re.findall(r'covered (\d+)/(\d+), first train (\S+), now (.+?), elapsed (\S+)',o)
    print(d, m[-1] if m else 'FAIL')
# --- per-leg incremental slip (minutes added on that leg vs previous found leg), summed over days
print('\nINCREMENTS (loss added at each ride; mean over days where both found)')
ptr=[0]*len(days); prev=[None]*len(days); inc=[]
for t,k,a,b,n,c in T:
    vals=[]
    for i,dd in enumerate(D):
        j=ptr[i]; f=None
        while j<len(dd):
            if dd[j][2]==a and dd[j][3]==b: f=dd[j]; ptr[i]=j+1; break
            j+=1
        if f:
            s=(f[0]-t)/60
            if prev[i] is not None: vals.append(s-prev[i])
            prev[i]=s
    if vals: inc.append((sum(vals)/len(vals),max(vals),k+' '+a[:20]+'>'+b[:20],'%02d:%02d'%(t//3600,t//60%60),' '.join('%4.0f'%v for v in vals)))
for m,mx,nm,tt_,vs in sorted(inc,reverse=True)[:18]: print('%6.1f %6.1f  %-48s %s  %s'%(m,mx,nm,tt_,vs))
