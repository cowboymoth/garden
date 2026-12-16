# myscore.py plan.txt [daysetname|comma-separated days] : same replay as realday/realscore.py, but on my own day list
# (default q7 = the 8 quick days minus 2026-12-01, which times out for EVERY plan: the solver's greedy pre-pool wanders that day).
# Prints one compact line: p25 (index int(.25*n) like realscore), under-record count, median, best, and per-day times.
import sys, os, re, subprocess, statistics
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
SETS={'q7':'2026-11-03 2026-11-06 2026-11-10 2026-11-13 2026-11-17 2026-11-20 2026-12-03',
      't22':'2026-11-02 2026-11-03 2026-11-04 2026-11-05 2026-11-06 2026-11-09 2026-11-10 2026-11-11 2026-11-12 2026-11-13 2026-11-16 2026-11-17 2026-11-18 2026-11-19 2026-11-20 2026-11-23 2026-11-24 2026-11-25 2026-11-30 2026-12-02 2026-12-03 2026-12-04'}
src=sys.argv[1]; ds=sys.argv[2] if len(sys.argv)>2 else 'q7'
days=(SETS.get(ds) or ds.replace(',',' ')).split()
if src.endswith('.txt'):
    subprocess.run(['python3',S+'/plan.py',src],capture_output=True,text=True); src=src[:-4]+'.legs'
def one(d):
    env=dict(os.environ,GTFS_DIR=f'{R}/{d}',NOCOPY='1',PLAN='1',COMPLETE='1',GOMAXPROCS='1')
    try: out=subprocess.run([S+'/solver','-legs',src],env=env,capture_output=True,text=True,timeout=60).stdout
    except subprocess.TimeoutExpired: return 10**6
    m=re.findall(r'covered (\d+)/(\d+), first train (\S+), now (.+?), elapsed (\d+):(\d\d):(\d\d)',out)
    if not m or m[-1][0]!=m[-1][1]: return 10**6
    c,n,ft,fin,h,mi,s=m[-1]; return int(h)*3600+int(mi)*60+int(s)
with ThreadPoolExecutor(int(os.environ.get('PAR','4'))) as ex: els=list(ex.map(one,days))
f=lambda s:'FAIL' if s>=10**6 else f'{s//3600}:{s//60%60:02d}:{s%60:02d}'
srt=sorted(els); q=lambda p: srt[min(len(srt)-1,int(p*len(srt)))]
print(f"{os.path.basename(sys.argv[1])} {ds} p25 {f(q(.25))} under {sum(e<76482 for e in els)} med {f(int(statistics.median(srt)))} best {f(srt[0])} | "+' '.join(f(e)[:5] for e in els))
