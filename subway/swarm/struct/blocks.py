# block-level structure search: cut a seed route into blocks, permute/flip them, decode on the timetable
# (one solver process at a time), keep the best. usage: python3 blocks.py N_samples out_prefix
import json, random, re, subprocess, sys, os
S='/Users/arakelian/Desktop/garden/subway'
seed=json.load(open(S+'/swarm/rd1-november/best_real_274137.legs'))['Legs']
cuts=[0,5,6,13,18,24,29,36,41,46]   # B1 Rockaways | B2 1 line | B3 Lex+Bronx | B4 Bk IRT | B5 L/J/M | B6 Queens | B7 Midtown | B8 Dtn Bk | B9 N tail
B=[seed[cuts[i]:cuts[i+1]] for i in range(len(cuts)-1)]
def flip(b): return [{'Route':l['Route'],'From':l['To'],'To':l['From']} for l in reversed(b)]
def decode(path):
    env=dict(os.environ,PLAN='1',COMPLETE='1',GOMAXPROCS='1')
    out=subprocess.run(['nice',S+'/solver','-legs',path],env=env,capture_output=True,text=True,timeout=60).stdout
    m=re.search(r'covered (\d+)/(\d+), first train .*elapsed (\d+):(\d\d):(\d\d)',out)
    if not m or m.group(1)!=m.group(2): return 10**6
    return int(m.group(3))*3600+int(m.group(4))*60+int(m.group(5))
random.seed(int(os.environ.get('SEED','1')))
N=int(sys.argv[1]); pre=sys.argv[2]; res=[]
first=[int(x) for x in os.environ.get('FIRST','0,1,2,3,8').split(',')]
t0s=[int(x) for x in os.environ.get('T0S','2400,4800,7200,9600').split(',')]
for k in range(N):
    order=list(range(9)); random.shuffle(order)
    f=random.choice(first); order.remove(f); order.insert(0,f)
    if os.environ.get('NOTAIL')=='1' and order[-1]==8: order[-1],order[-2]=order[-2],order[-1]
    fl=[random.random()<0.5 for _ in range(9)]
    legs=sum([flip(B[i]) if fl[i] else B[i] for i in order],[])
    t0=random.choice(t0s)
    p=f'{pre}_tmp.legs'; json.dump({'T0':t0,'Legs':legs},open(p,'w'))
    e=decode(p); tag=''.join(f"{i}{'r' if fl[i] else ''}" for i in order)
    res.append((e,t0,tag,legs)); print(f'{k} {e//3600}:{e//60%60:02d} T0={t0//3600:02d}:{t0//60%60:02d} {tag}',flush=True)
res.sort(key=lambda r:r[0])
for i,(e,t0,tag,legs) in enumerate(res[:8]):
    json.dump({'T0':t0,'Legs':legs},open(f'{pre}_top{i}.legs','w')); print('TOP',i,e//3600,e//60%60,tag,t0)
