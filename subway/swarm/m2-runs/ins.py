# Insert a block of legs at every position of a base plan; decode each; print best.
import subprocess,re,sys
from concurrent.futures import ThreadPoolExecutor
D="/Users/arakelian/Desktop/garden/subway"
base=open(sys.argv[1]).read().strip().split('\n'); t0=base[0]; legs=base[1:]
blocks=[b.split(';') for b in sys.argv[2:]]
jobs=[]
for bi,b in enumerate(blocks):
    for p in range(len(legs)+1):
        L=legs[:p]+[x.strip() for x in b]+legs[p:]
        f=f"ins/c{bi}_{p}.txt"; open(f,'w').write(t0+'\n'+'\n'.join(L)+'\n'); jobs.append((f,bi,p))
def run(j):
    out=subprocess.run(["python3",D+"/plan.py",j[0]],capture_output=True,text=True).stdout
    m=re.search(r"covered (\d+)/475.*elapsed (\d+):(\d\d):(\d\d)",out)
    return (int(m.group(1)), m.group(2)+':'+m.group(3)+':'+m.group(4), j) if m else (0,'x',j)
with ThreadPoolExecutor(2) as ex: res=list(ex.map(run,jobs))
res.sort(key=lambda r:(-r[0], r[1].zfill(8)))
for r in res[:int(__import__("os").environ.get("TOP","8"))]: print(r)
