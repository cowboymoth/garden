# try variants of a block: python3 var.py base.txt "START_LINE" "END_LINE" variants.txt
# replaces lines strictly between START_LINE and END_LINE (exact text) by each variant (separated by '--')
import sys
sys.path.insert(0,'/Users/arakelian/Desktop/garden/subway/swarm/r2-3')
import dl
base=open(sys.argv[1]).read().splitlines()
i=base.index(sys.argv[2]); j=base.index(sys.argv[3])
vs=open(sys.argv[4]).read().split('\n--\n')
d=dl.Dec()
for k,v in enumerate(vs):
    lines=base[:i+1]+[x for x in v.splitlines() if x.strip()]+base[j:]
    t0,legs=dl.parse_lines(lines)
    r=d.ev(t0,legs,log=True)
    if r is None: print(k,"BAD"); continue
    key=[l for l in r['log'] if ('-> Norwood' in l) or ('ride Q   Coney' in l)]
    print(k, dl.fmt(r['end']), 'miss',len(r['miss']), [dl.NAME[m] for m in r['miss']][:6], ' | '.join(x[:20] for x in key))
    if len(sys.argv)>5 and int(sys.argv[5])==k:
        print("\n".join(r['log']))
