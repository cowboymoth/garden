# sens.py PLAN.txt PLAN.json : for each leg, how much earlier must we be at its From for the end to improve
import subprocess,sys,json
lines=[l for l in open(sys.argv[1]) if l.strip() and not l.startswith('#') and not l.startswith('T0')]
legs=[l.split('#')[0].strip() for l in lines]
p=json.load(open(sys.argv[2]))
rides=[a for a in p['actions'] if a['Kind']=='ride']
base_end=None
def run(t0,k):
    txt="T0 %02d:%02d\n"%(t0//3600%24,t0//60%60)+"\n".join(legs[k:])+"\n"
    open('/private/tmp/claude-501/s/992272185261/scratchpad/ss.txt','w').write(txt)
    o=subprocess.run(['python3','../../plan.py','/private/tmp/claude-501/s/992272185261/scratchpad/ss.txt'],capture_output=True,text=True).stdout
    for l in o.splitlines():
        if l.startswith('covered'): return l.split('now ')[1].split(',')[0]
# map legs to ride actions: assume legs map 1:1 to decoder legs; use action with matching From for boarding time
acts=p['actions']
import re
k0=int(sys.argv[3]) if len(sys.argv)>3 else 0
XS=[int(x) for x in sys.argv[4].split(",")] if len(sys.argv)>4 else [0,5,10,15,20,30]
k1=int(sys.argv[5]) if len(sys.argv)>5 else 999
for k in range(k0,min(k1,len(legs))):
    # find first ride whose FromID matches leg From
    f=legs[k].split('|')[1].strip().strip('[]')
    cand=[a for a in rides if a['FromID']==f]
    if not cand: print(k,legs[k],'?'); continue
    a=cand[0]; dep=a['T0s']
    res=[]
    for X in XS:
        t0=dep-120-X*60
        res.append((X,run(t0,k)))
    print(k,legs[k][:24],a['T0'],res,flush=True)
