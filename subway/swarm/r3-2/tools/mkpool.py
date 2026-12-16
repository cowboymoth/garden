# collect all legs from all plan .txt files in swarm (read-only), normalize to ids, dedupe
import glob,sys,json
sys.path.insert(0,'/Users/arakelian/Desktop/garden/subway/swarm/r3-2/tools')
import dl
S=set()
for f in glob.glob('/Users/arakelian/Desktop/garden/subway/swarm/*/*.txt')+glob.glob('/Users/arakelian/Desktop/garden/subway/*.txt'):
    try: lines=open(f).read().splitlines()
    except: continue
    for ln in lines:
        ln=ln.split('#')[0].strip()
        if ln.count('|')!=2: continue
        rt,a,b=[x.strip() for x in ln.split('|')]
        fa,fb=dl.res(rt,a),dl.res(rt,b)
        if fa and fb and fa!=fb: S.add((rt,fa,fb))
print(len(S))
json.dump(sorted(S),open('/Users/arakelian/Desktop/garden/subway/swarm/r3-2/tools/pool.json','w'))
