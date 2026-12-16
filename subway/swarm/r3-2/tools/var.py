# var.py base.txt : reads variants from stdin, each "LINE_NO|replacement lines (\\n separated)" blocks split by '---'
# a block: first line "@N" (replace line N, 1-based incl T0) or "@N+" (insert after N), rest = new lines
import sys
sys.path.insert(0,'/Users/arakelian/Desktop/garden/subway/swarm/r3-2/tools')
import dl
base=open(sys.argv[1]).read().splitlines()
for n,blk in enumerate(sys.stdin.read().split('---')):
    L=list(base); ops=[]
    cur=None
    for ln in blk.strip().splitlines():
        if ln.startswith('@'): cur=[ln[1:],[]]; ops.append(cur)
        else: cur[1].append(ln)
    for key,new in sorted(ops,key=lambda o:-int(o[0].rstrip('+-'))):
        k=int(key.rstrip('+-'))
        if key.endswith('+'): L[k:k]=new
        elif key.endswith('-'): del L[k-1]
        else: L[k-1:k]=new
    t0,legs=dl.parse_lines(L)
    try: r=dl.Dec().ev(t0,legs,log=False)
    except Exception as e: print(n,'ERR',e); continue
    if not r: print(n,'BAD'); continue
    print(n,r['nvis'],dl.fmt(r['end']),dl.fmt(r['end']-r['first']),[dl.NAME[m]+m for m in r['miss']][:5])
    open(f'/Users/arakelian/Desktop/garden/subway/swarm/r3-2/v_{n}.txt','w').write("\n".join(L)+"\n")
