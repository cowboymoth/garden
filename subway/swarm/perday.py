# per-day elapsed for one route + env settings -> stdout "day secs"
import os,subprocess,re,sys,concurrent.futures as cf
S='/Users/arakelian/Desktop/garden/subway'; legs=sys.argv[1]
days=[l.strip() for l in open(sys.argv[2]) if l.strip()]
def run(d):
    env=dict(os.environ,GTFS_DIR=f'{S}/'+os.environ.get('RD','realday')+f'/{d}',NOCOPY='1',PLAN='1',COMPLETE='1',GOMAXPROCS='1')
    o=subprocess.run(['nice',os.environ['SOLVER'],'-legs',legs]+os.environ.get('SFLAGS','').split(),env=env,capture_output=True,text=True,timeout=500).stdout
    m=re.search(r'covered (\d+)/472.*elapsed (\d+):(\d\d):(\d\d)',o); sw=re.search(r'look switches: (\d+)',o)
    return d,(int(m[2])*3600+int(m[3])*60+int(m[4]) if m and m[1]=='472' else 'X'),(sw[1] if sw else '-')
with cf.ThreadPoolExecutor(int(os.environ.get('T','8'))) as ex:
    for d,v,sw in ex.map(run,days): print(d,v,sw,flush=True)
