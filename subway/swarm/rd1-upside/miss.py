# miss.py plan.legs [quick|train]: per day, elapsed at end of plan (no completion) + MISSING list, and final completed elapsed from out/ cache
import sys, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
S='/Users/arakelian/Desktop/garden/subway'; R=S+'/realday'
src=sys.argv[1]; which=sys.argv[2] if len(sys.argv)>2 else 'quick'
if src.endswith('.txt'):
    subprocess.run(['python3',S+'/plan.py',src],capture_output=True); src=src[:-4]+'.legs'
days=[l.split()[0] for l in open(f'{R}/days_{which}.txt') if l.strip() and not l.startswith('#')] if which in('quick','train','test') else which.split(',')
def one(d):
    env=dict(os.environ,GTFS_DIR=f'{R}/{d}',NOCOPY='1',PLAN='1',GOMAXPROCS='1')
    out=subprocess.run([S+'/solver','-legs',src],env=env,capture_output=True,text=True).stdout
    m=re.findall(r'covered (\d+)/(\d+).*elapsed (\S+)\nMISSING:(.*)',out)
    return d,m[-1] if m else None
with ThreadPoolExecutor(6) as ex:
    for d,m in ex.map(one,days):
        if m: print(d,m[0]+'/'+m[1],m[2],re.sub(r'\[\w+\]','',m[3])[:250])
        else: print(d,'FAIL')
