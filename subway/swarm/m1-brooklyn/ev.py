# ev.py: fast batch evaluation of plan variants via ./bsolver (one GTFS load, many decodes)
import json, subprocess, os
D='/Users/arakelian/Desktop/garden/subway/swarm/m1-brooklyn/'
C=json.load(open('/Users/arakelian/Desktop/garden/subway/.served.json')); name,served=C['name'],C['served']
_p=None
NOW=0
def proc():
    global _p
    if _p is None:
        _p=subprocess.Popen([D+'bsolver'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,env=dict(os.environ,BATCH='1',GOMAXPROCS='1'),bufsize=1)
        _p.stdout.readline()  # loaded line
    return _p
def parse(txt):
    t0=6000; legs=[]
    for ln in txt.splitlines():
        ln=ln.split('#')[0].strip()
        if not ln: continue
        if ln.startswith('T0'):
            h,m=ln.split()[1].split(':'); t0=int(h)*3600+int(m)*60; continue
        rt,a,b=[x.strip() for x in ln.split('|')]
        def res(n):
            if n.startswith('['): return n[1:-1]
            c=[s for s in served.get(rt,[]) if name.get(s)==n]
            assert len(c)==1,(rt,n,c); return c[0]
        legs.append((rt,res(a),res(b)))
    return t0,legs
def fmt(t0,legs):
    return 'T0 %02d:%02d\n'%(t0//3600,t0//60%60)+''.join(f'{r} | [{a}] | [{b}]\n' for r,a,b in legs)
def evaluate(t0,legs,out=None):
    p=proc()
    d={'T0':t0,'Legs':[{'Route':r,'From':a,'To':b} for r,a,b in legs]}
    if out: d['Out']=out
    p.stdin.write(json.dumps(d)+'\n'); p.stdin.flush()
    nv,el,bad,now,*miss=p.stdout.readline().split(' ')
    miss=miss[0].strip().split(',') if miss and miss[0].strip() else []
    global NOW; NOW=int(now)
    return int(nv),int(el),miss
def score(t0,legs):
    nv,el,miss=evaluate(t0,legs)
    if el<=0: el=10**6
    return el+7200*(475-nv),nv,el,miss
def hms(s): return '%d:%02d:%02d'%(s//3600,s//60%60,s%60)
