# try tails: tt.py base.txt marker_line  < tails separated by '---'
import sys
sys.path.insert(0,'/Users/arakelian/Desktop/garden/subway/swarm/r3-2/tools')
import dl
s=open(sys.argv[1]).read()
i=s.index(sys.argv[2]); base=s[:i]
for n,tail in enumerate(sys.stdin.read().split('---')):
    t=base+tail.strip()+"\n"
    t0,legs=dl.parse_lines(t.splitlines())
    try: r=dl.Dec().ev(t0,legs,log=False)
    except Exception as e: print(n,'ERR',e); continue
    if not r: print(n,'BAD'); continue
    print(n,r['nvis'],dl.fmt(r['end']),dl.fmt(r['end']-r['first']),[dl.NAME[m]+m for m in r['miss']][:6])
    open(f'/Users/arakelian/Desktop/garden/subway/swarm/r3-2/tt_{n}.txt','w').write(t)
