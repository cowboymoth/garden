# legdiag.py plan.legs [quick|train] : per plan leg, the clock time the leg ends on the timetable and each real day
import sys, os, re, json, csv, subprocess
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
legs=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'quick'
days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')]
nm={r['stop_id']:r['stop_name'] for r in csv.DictReader(open(S+'/gtfs/stops.txt'))}
L=json.load(open(legs))['Legs']
def run(d):
    env=dict(os.environ, NOCOPY='1', PLAN='1', GOMAXPROCS='1')
    if d!='TT': env['GTFS_DIR']=f'{R}/{d}'
    try: out=subprocess.run([S+'/solver','-legs',legs],env=env,capture_output=True,text=True,timeout=60).stdout
    except subprocess.TimeoutExpired: out=''
    lines=[l for l in out.splitlines() if ' ride ' in l]
    res=[]; j=0
    def sec(t):
        p=0
        if t.startswith('+1 '): p=86400; t=t[3:]
        h,m,s=map(int,t.split(':')); return p+h*3600+m*60+s
    for g in L:
        target=nm.get(g['To'],g['To'])[:30].strip(); src=nm.get(g['From'],g['From'])[:30].strip()
        found=None
        for k in range(j,min(j+4,len(lines))):
            m=re.match(r'(.*?)-(\+1 )?(\d\d:\d\d:\d\d) ride (\S+)\s+(.{30}) -> (.{30})',lines[k])
            if m and m.group(6).strip()==target:
                t0=m.group(1); found=(sec(t0), sec((m.group(2) or '')+m.group(3))); j=k+1; break
        res.append(found)
    return d,res
cols=['TT']+days
with ThreadPoolExecutor(6) as ex: R2=dict(ex.map(run,cols))
f=lambda s: '   --   ' if s is None else f'{s//3600:02d}:{s//60%60:02d}'
print('%-28s'%'leg', ' '.join('%6s'%c[-5:] for c in cols), ' meanDelay  dDelay')
prev=0
for i,g in enumerate(L):
    tt=R2['TT'][i]
    ds=[R2[d][i][1]-tt[1] for d in days if R2[d][i] and tt]
    md=sum(ds)/len(ds)/60 if ds else 0
    print('%-28s'%(f"{g['Route']} {nm.get(g['From'],'')[:11]}>{nm.get(g['To'],'')[:11]}"), ' '.join('%6s'%(f(R2[c][i][1]) if R2[c][i] else '--') for c in cols), '%7.0f %7.0f'%(md, md-prev), len(ds))
    prev=md
