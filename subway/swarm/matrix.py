# per-day score matrix: every candidate route on every built real day (fast runner, blend rule). -> swarm/matrix.csv
import os,subprocess,re,sys,csv,concurrent.futures as cf
S='/Users/arakelian/Desktop/garden/subway'
R=dict(champ='swarm/m1-bronx/best_224300.legs',struct='swarm/struct/best_243153.legs',percepta='swarm/calib/percepta_may26.legs',
 near1='swarm/near1/rsa_val220546.legs',near2='swarm/near2/rsa_val220114.legs',near3='swarm/near3/rsa_213100.legs',
 dec8='swarm/fast/2026-12-08_a/rsa_211352.legs',sep10=sorted(__import__('glob').glob(S+'/swarm/fast/2026-09-10_a/rsa_*.legs'))[0])
days=sorted(d for d in os.listdir(S+'/realday') if re.match(r'2026-\d\d-\d\d$',d) and os.path.exists(f'{S}/realday/{d}/stop_times.txt'))
def run(rd):
    r,d=rd; env=dict(os.environ,GTFS_DIR=f'{S}/realday/{d}',NOCOPY='1',PLAN='1',COMPLETE='1',BLEND_WAIT='7200',GOMAXPROCS='1',WALK_OVR=S+'/swarm/calib/percepta_walks_fast.json')
    try: o=subprocess.run(['nice',S+'/solver_blend','-legs',R[r] if R[r].startswith('/') else S+'/'+R[r],'-chg','30','-mps','4.2'],env=env,capture_output=True,text=True,timeout=60).stdout
    except Exception: return r,d,''
    m=re.search(r'covered (\d+)/472.*elapsed (\d+):(\d\d):(\d\d)',o)
    return r,d,(int(m[2])*3600+int(m[3])*60+int(m[4]) if m and m[1]=='472' else '')
jobs=[(r,d) for r in R for d in days]
res={}
with cf.ThreadPoolExecutor(int(os.environ.get('T','3'))) as ex:
    for r,d,v in ex.map(run,jobs): res[(r,d)]=v
w=csv.writer(open(S+'/swarm/matrix.csv','w')); w.writerow(['day']+list(R))
for d in days: w.writerow([d]+[res[(r,d)] for r in R])
print('days',len(days))
